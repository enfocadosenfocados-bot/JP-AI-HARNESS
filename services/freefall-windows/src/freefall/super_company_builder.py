from __future__ import annotations

import json
import re
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from freefall.bot_factory import architect_company_from_goal, save_bot_group_manifest, write_bot_files
from freefall.skill_learner import (
    AGENTS_SKILLS_DIR,
    REPO_ROOT,
    _slugify,
    find_rust_engine,
    inject_skill_to_bots,
    rust_clean_temp,
)
from freefall.web_skill_researcher import (
    RESEARCH_TMP_ROOT,
    research_topic_to_skills,
)
from freefall.andromeda_openclaw_dsh import _quick_llm_call


SUPER_DIR = REPO_ROOT / "downloads" / "andromeda_super_companies"
SCHEDULES_FILE = SUPER_DIR / "refresh_schedules.json"

_JOBS_LOCK = threading.RLock()
_JOBS: dict[str, dict[str, Any]] = {}
_SCHEDULES_LOCK = threading.RLock()
_RUNNING_SCHEDULES_LOCK = threading.RLock()
_RUNNING_SCHEDULES: set[str] = set()
_REFRESH_JOBS_LOCK = threading.RLock()
_REFRESH_JOBS: dict[str, dict[str, Any]] = {}

_LANG_LABELS = {
    "es": "Spanish (Español)",
    "en": "English",
    "fr": "French (Français)",
    "de": "German (Deutsch)",
    "pt": "Portuguese (Português)",
    "zh": "Simplified Chinese",
    "ja": "Japanese",
    "ko": "Korean",
    "ru": "Russian",
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _epoch_to_iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat()


def _norm_lang(code: str | None) -> str:
    raw = (code or "es").strip().lower().replace("_", "-").split("-", 1)[0]
    return raw if raw in _LANG_LABELS else "es"


def _load_schedules() -> list[dict[str, Any]]:
    with _SCHEDULES_LOCK:
        if not SCHEDULES_FILE.exists():
            return []
        try:
            data = json.loads(SCHEDULES_FILE.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []


def _save_schedules(items: list[dict[str, Any]]) -> None:
    with _SCHEDULES_LOCK:
        SCHEDULES_FILE.parent.mkdir(parents=True, exist_ok=True)
        SCHEDULES_FILE.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")


def _update_job(job_id: str, **fields: Any) -> None:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if not job:
            return
        job.update(fields)
        elapsed = max(0.1, time.monotonic() - job["_startedMono"])
        pct = max(1, min(100, int(job.get("progress", 1))))
        if job.get("status") in ("completed", "failed"):
            eta = 0
        elif pct >= 95:
            eta = 2
        else:
            est_total = max(job.get("_baseEstSec", 45.0), elapsed / (pct / 100.0))
            eta = max(2, int(round(est_total - elapsed)))
        job["elapsedSeconds"] = int(round(elapsed))
        job["etaSeconds"] = eta


def _append_log(job_id: str, msg: str) -> None:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if not job:
            return
        ts = datetime.now().strftime("%H:%M:%S")
        job.setdefault("logs", []).append(f"[{ts}] {msg}")


def _plan_research_pillars(goal: str, count: int = 3, target_language: str = "es") -> list[str]:
    """Use LLM to split a company goal into concrete research pillars in the target language."""
    t_code = _norm_lang(target_language)
    lang_label = _LANG_LABELS.get(t_code, "Spanish (Español)")
    if t_code == "en":
        sys_p = (
            "You are ANDROMEDA's Chief Research Director. Given a company goal, "
            f"return ONLY valid JSON with exactly {count} concrete, modern research sub-topics written in {lang_label} "
            'to investigate across Web, Baidu, YouTube, and PDFs: {"pillars":["topic 1","topic 2","topic 3"]}'
        )
        user_p = f"Company goal: {goal}"
    else:
        sys_p = (
            f"Eres el Director de Investigación de ANDROMEDA. Dado un objetivo empresarial, "
            f"devuelve SOLO un JSON con exactamente {count} sub-temas concretos y actuales redactados en {lang_label} "
            'para investigar en Web, Baidu, YouTube y PDFs: {"pillars":["tema 1","tema 2","tema 3"]}'
        )
        user_p = f"Objetivo empresarial: {goal}"

    _, raw = _quick_llm_call(sys_p, user_p)
    try:
        m = re.search(r"\{[\s\S]*\}", raw)
        if m:
            data = json.loads(m.group(0))
            pillars = [str(x).strip() for x in (data.get("pillars") or []) if str(x).strip()]
            if pillars:
                return pillars[:count]
    except Exception:
        pass
    base = goal[:60].strip()
    if t_code == "en":
        return [
            f"{base} customer acquisition traffic and go-to-market strategy",
            f"{base} technical architecture automation and operations tooling",
            f"{base} unit economics compliance retention and global scaling",
        ][:count]
    return [
        f"{base} estrategia de adquisicion clientes y trafico",
        f"{base} arquitectura tecnica automatizacion y herramientas",
        f"{base} finanzas margenes retencion y escalado",
    ][:count]


def _run_super_company_pipeline(
    job_id: str,
    goal: str,
    company_name: str,
    bot_count: int,
    include_web: bool,
    include_youtube: bool,
    include_pdfs: bool,
    research_pillars: int,
    refresh_hours: int,
    target_language: str = "es",
    search_languages: list[str] | None = None,
    include_baidu: bool = True,
    use_browser: bool = True,
    auto_deploy_bots: bool = True,
) -> None:
    t_lang = _norm_lang(target_language)
    s_langs = list(dict.fromkeys(_norm_lang(x) for x in (search_languages or ["es", "en", "zh", "fr", "de"])))
    if not s_langs:
        s_langs = ["es", "en", "zh", "fr", "de"]

    rust_bin = find_rust_engine()
    engine_label = "jp-rust-engine" if rust_bin else "python-fallback"
    temp_dir = RESEARCH_TMP_ROOT / f"super_{job_id}"
    temp_dir.mkdir(parents=True, exist_ok=True)

    synthesized_skills: list[dict[str, Any]] = []
    all_sources: list[str] = []
    merged_sources_by_lang: dict[str, int] = {l: 0 for l in s_langs}
    merged_engines: set[str] = set()
    translated_queries_by_pillar: dict[str, dict[str, str]] = {}
    total_cleanup = {"removed_files": 0, "freed_mb": 0.0, "engine": engine_label, "temp_dir_deleted": True}

    try:
        _update_job(
            job_id,
            phase="Phase 1/6 · Defining research pillars" if t_lang == "en" else "Fase 1/6 · Definiendo pilares de investigación",
            progress=10,
            engineUsed=engine_label,
            targetLanguage=t_lang,
            searchLanguages=s_langs,
        )
        _append_log(job_id, f"🦀 Engine: {engine_label} | Target lang: {t_lang} | Search langs: {s_langs} | Baidu: {include_baidu}")
        pillars = _plan_research_pillars(goal, count=max(2, min(4, research_pillars)), target_language=t_lang)
        _append_log(job_id, f"📚 Pillars ({len(pillars)}): " + " | ".join(pillars))
        _update_job(
            job_id,
            phase="Phase 2/6 · Multilingual research across Web, Baidu, Blood Browser, YouTube & PDFs" if t_lang == "en" else "Fase 2/6 · Investigación multilingüe en Web, Baidu, Blood Browser, YouTube y PDFs",
            progress=22,
            pillars=pillars,
        )

        from freefall.persistent_swarm_queue import run_parallel_tasks

        def _research_pillar(task: dict[str, Any]) -> dict[str, Any]:
            p_txt = str(task["pillar"])
            _append_log(job_id, f"🔎 Worker researching pillar: {p_txt}")
            return research_topic_to_skills(
                topic=p_txt,
                include_web=include_web,
                include_youtube=include_youtube,
                include_pdfs=include_pdfs,
                max_sources=3,
                target_language=t_lang,
                search_languages=s_langs,
                include_baidu=include_baidu,
                use_browser=use_browser,
            )

        swarm_out = run_parallel_tasks(
            kind="super_company",
            title=f"Super Company: {goal[:80]}",
            tasks=[{"pillar": p, "role": f"pilar-{i}"} for i, p in enumerate(pillars, start=1)],
            worker_fn=_research_pillar,
            job_id=f"sc_{job_id}",
            max_workers=4,
            max_retries=2,
            ram_limit_mb=1536,
        )
        _update_job(job_id, progress=65, swarmJobId=swarm_out.get("jobId"), queueStats=swarm_out.get("summary"))
        for tinfo in swarm_out.get("tasks") or []:
            res = tinfo.get("output") or {}
            if tinfo.get("status") == "completed" and isinstance(res, dict) and res.get("ok"):
                pillar_role = str(tinfo.get("role", ""))
                tq = res.get("translatedQueries") or {}
                sbl = res.get("sourcesByLanguage") or {}
                engs = list(res.get("enginesUsed") or [])
                if tq:
                    translated_queries_by_pillar[pillar_role] = tq
                for lg, cnt in sbl.items():
                    merged_sources_by_lang[lg] = merged_sources_by_lang.get(lg, 0) + int(cnt or 0)
                for eg in engs:
                    merged_engines.add(str(eg))
                cl = res.get("cleanup") or {}
                total_cleanup["removed_files"] += int(cl.get("removed_files", 0) or 0)
                total_cleanup["freed_mb"] = round(total_cleanup["freed_mb"] + float(cl.get("freed_mb", 0.0) or 0.0), 4)
                if cl.get("temp_dir_deleted") is False:
                    total_cleanup["temp_dir_deleted"] = False
                synthesized_skills.append({
                    "slug": res.get("skillSlug", ""),
                    "topic": pillar_role,
                    "path": res.get("skillPath", ""),
                    "sourcesCount": res.get("sourcesAnalyzed", 0),
                    "targetLanguage": res.get("targetLanguage", t_lang),
                    "languagesSearched": res.get("languagesSearched", s_langs),
                    "translatedQueries": tq,
                    "sourcesByLanguage": sbl,
                    "enginesUsed": engs,
                    "cleanup": cl,
                    "markdown": res.get("markdown", ""),
                })
                all_sources.extend(res.get("sources") or [])
                _append_log(
                    job_id,
                    f"✅ Skill created: `{res.get('skillSlug')}` ({res.get('sourcesAnalyzed', 0)} sources, lang={t_lang}, engines={engs}).",
                )

        _update_job(
            job_id,
            phase="Phase 4/6 · Designing AI team & injecting translated skills" if t_lang == "en" else "Fase 4/6 · Diseñando Super Empresa e inyectando skills traducidas",
            progress=72,
        )
        skills_context = "\n".join(f"- {s['slug']}: {s['topic']}" for s in synthesized_skills)
        if t_lang == "en":
            enriched_goal = (
                f"{goal}\n\n"
                f"NEWLY RESEARCHED MULTILINGUAL SKILLS TO INTEGRATE:\n{skills_context}"
            )
            skill_footer = (
                "\n\nINJECTED SUPER COMPANY SKILLS (AUTO-UPDATING):\n"
                + "\n".join(f"- `{slug}` (learned & translated from multilingual Web/Baidu/YouTube/PDF)" for slug in [s["slug"] for s in synthesized_skills if s.get("slug")])
            )
        else:
            enriched_goal = (
                f"{goal}\n\n"
                f"CONOCIMIENTO Y SKILLS RECIÉN INVESTIGADAS QUE LOS BOTS DEBEN DOMINAR E INTEGRAR:\n{skills_context}"
            )
            skill_footer = (
                "\n\nSKILLS DE SUPER EMPRESA INYECTADAS (AUTO-ACTUALIZABLES):\n"
                + "\n".join(f"- `{slug}` (aprendida y traducida de investigación multilingüe Web/Baidu/YouTube/PDF)" for slug in [s["slug"] for s in synthesized_skills if s.get("slug")])
            )

        arch = architect_company_from_goal(
            goal=enriched_goal,
            company_name=company_name,
            bot_count=bot_count,
            target_language=t_lang,
        )
        if not arch.get("ok"):
            raise RuntimeError(arch.get("error") or "Error designing Super Company")

        skill_slugs = [s["slug"] for s in synthesized_skills if s.get("slug")]
        enriched_blocks: list[str] = []
        enriched_bots: list[dict[str, Any]] = []
        for idx, b in enumerate(arch.get("bots") or [], start=1):
            full_prompt = f"{b.get('prompt', '').strip()}{skill_footer}"
            b_copy = dict(b)
            b_copy["prompt"] = full_prompt
            b_copy["skills"] = list(dict.fromkeys((b.get("skills") or []) + skill_slugs))
            enriched_bots.append(b_copy)
            enriched_blocks.append(f"{idx}. {b_copy['name']} — {b_copy['nickname']}\n{full_prompt}")

        final_prompt_text = "\n\n".join(enriched_blocks)
        final_group = str(arch.get("groupName") or company_name or "SUPER-EMPRESA").strip()

        deployed_bots: list[dict[str, Any]] = []
        if auto_deploy_bots and enriched_bots:
            _update_job(
                job_id,
                phase="Phase 4.5/6 · Deploying bots & skills on disk" if t_lang == "en" else "Fase 4.5/6 · Desplegando bots y skills en disco",
                progress=84,
            )
            for b in enriched_bots:
                try:
                    wres = write_bot_files(
                        folder=str(b.get("slug") or b.get("name") or "agent"),
                        name=str(b.get("name") or "Agent"),
                        nickname=str(b.get("nickname") or ""),
                        prompt=str(b.get("prompt") or ""),
                        skills=list(b.get("skills") or []),
                        avatar=str(b.get("avatar") or "mascot:M1"),
                    )
                    if wres.get("ok"):
                        deployed_bots.append({
                            "id": wres.get("id", ""),
                            "folder": wres.get("folder", ""),
                            "name": wres.get("name", ""),
                            "botDir": wres.get("botDir", ""),
                            "skills": wres.get("skills", []),
                        })
                except Exception as dep_exc:
                    _append_log(job_id, f"Warn deploying bot {b.get('name')}: {dep_exc}")
            if deployed_bots:
                try:
                    save_bot_group_manifest(
                        group_name=final_group,
                        members=deployed_bots,
                        orchestrator_note=goal[:500],
                    )
                except Exception as man_exc:
                    _append_log(job_id, f"Warn saving group manifest: {man_exc}")
                _append_log(
                    job_id,
                    f"Deployed {len(deployed_bots)} bots + group manifest on disk for `{final_group}`."
                    if t_lang == "en"
                    else f"{len(deployed_bots)} bots + manifiesto de grupo desplegados en disco para `{final_group}`.",
                )

        _update_job(
            job_id,
            phase="Phase 5/6 · Final Rust temp cleanup" if t_lang == "en" else "Fase 5/6 · Auto-limpieza de temporales en Rust",
            progress=90,
        )
        final_clean = rust_clean_temp(temp_dir)
        total_cleanup["removed_files"] += int(final_clean.get("removed_files", 0) or 0)
        total_cleanup["freed_mb"] = round(total_cleanup["freed_mb"] + float(final_clean.get("freed_mb", 0.0) or 0.0), 4)
        total_cleanup["temp_dir_deleted"] = bool(total_cleanup["temp_dir_deleted"] and (not temp_dir.exists()))

        schedule_info = None
        if refresh_hours and refresh_hours > 0:
            schedule_info = register_company_refresh_schedule(
                group_name=final_group,
                goal=goal,
                pillars=pillars,
                interval_hours=refresh_hours,
                target_language=t_lang,
                search_languages=s_langs,
                include_baidu=include_baidu,
                use_browser=use_browser,
                include_web=include_web,
                include_youtube=include_youtube,
                include_pdfs=include_pdfs,
            )
            _append_log(job_id, f"🔄 Periodic auto-learning active every {refresh_hours}h for `{final_group}` (lang={t_lang}).")

        SUPER_DIR.mkdir(parents=True, exist_ok=True)
        blueprint_path = SUPER_DIR / f"{_slugify(final_group)}.json"
        skills_summary = [
            {
                "slug": s["slug"],
                "topic": s["topic"],
                "path": s["path"],
                "sourcesCount": s["sourcesCount"],
                "targetLanguage": s["targetLanguage"],
                "languagesSearched": s["languagesSearched"],
                "translatedQueries": s["translatedQueries"],
                "sourcesByLanguage": s["sourcesByLanguage"],
                "enginesUsed": s["enginesUsed"],
                "cleanup": s["cleanup"],
            }
            for s in synthesized_skills
        ]
        blueprint = {
            "jobId": job_id,
            "goal": goal,
            "groupName": final_group,
            "targetLanguage": t_lang,
            "searchLanguages": s_langs,
            "includeBaidu": include_baidu,
            "useBrowser": use_browser,
            "createdAt": _now_iso(),
            "engineUsed": engine_label,
            "enginesUsed": sorted(merged_engines),
            "llmUsed": arch.get("llmUsed", ""),
            "pillars": pillars,
            "skills": skills_summary,
            "sourcesCount": len(all_sources),
            "sourcesByLanguage": merged_sources_by_lang,
            "translatedQueries": translated_queries_by_pillar,
            "cleanup": total_cleanup,
            "botCount": len(enriched_bots),
            "bots": enriched_bots,
            "deployedBots": deployed_bots,
            "schedule": schedule_info,
        }
        blueprint_path.write_text(json.dumps(blueprint, indent=2, ensure_ascii=False), encoding="utf-8")

        _append_log(job_id, f"🚀 Super Company `{final_group}` ready ({len(enriched_bots)} bots + {len(synthesized_skills)} skills).")
        _update_job(
            job_id,
            status="completed",
            phase="Phase 6/6 · Ready to deploy in 1 click!" if t_lang == "en" else "Fase 6/6 · ¡Super Empresa lista para desplegar en 1 clic!",
            progress=100,
            result={
                "ok": True,
                "groupName": final_group,
                "targetLanguage": t_lang,
                "searchLanguages": s_langs,
                "includeBaidu": include_baidu,
                "useBrowser": use_browser,
                "botCount": len(enriched_bots),
                "bots": enriched_bots,
                "deployedBots": deployed_bots,
                "promptText": final_prompt_text,
                "skills": skills_summary,
                "sourcesCount": len(all_sources),
                "sourcesByLanguage": merged_sources_by_lang,
                "enginesUsed": sorted(merged_engines),
                "translatedQueries": translated_queries_by_pillar,
                "cleanup": total_cleanup,
                "engineUsed": engine_label,
                "llmUsed": arch.get("llmUsed", ""),
                "schedule": schedule_info,
                "blueprintPath": str(blueprint_path),
            },
        )
    except Exception as exc:
        rust_clean_temp(temp_dir)
        _append_log(job_id, f"❌ Error: {exc}")
        _update_job(job_id, status="failed", phase="Error", error=str(exc))


def start_super_company_job(
    goal: str,
    company_name: str = "",
    bot_count: int = 8,
    include_web: bool = True,
    include_youtube: bool = True,
    include_pdfs: bool = True,
    research_pillars: int = 3,
    refresh_hours: int = 72,
    target_language: str = "es",
    search_languages: list[str] | None = None,
    include_baidu: bool = True,
    use_browser: bool = True,
    auto_deploy_bots: bool = True,
) -> dict[str, Any]:
    clean_goal = (goal or "").strip()
    if not clean_goal:
        return {"ok": False, "error": "Describe the goal for your Super Company."}

    t_lang = _norm_lang(target_language)
    s_langs = list(dict.fromkeys(_norm_lang(x) for x in (search_languages or ["es", "en", "zh", "fr", "de"])))
    if not s_langs:
        s_langs = ["es", "en", "zh", "fr", "de"]

    job_id = uuid.uuid4().hex[:10]
    pillars_clamped = max(2, min(4, int(research_pillars or 3)))
    base_est = float(18 + pillars_clamped * 14)

    with _JOBS_LOCK:
        _JOBS[job_id] = {
            "jobId": job_id,
            "status": "running",
            "goal": clean_goal,
            "companyName": company_name,
            "targetLanguage": t_lang,
            "searchLanguages": s_langs,
            "includeBaidu": bool(include_baidu),
            "useBrowser": bool(use_browser),
            "progress": 5,
            "phase": "Starting Rust engine + multilingual research..." if t_lang == "en" else "Iniciando motor Rust + Investigación multilingüe...",
            "elapsedSeconds": 0,
            "etaSeconds": int(base_est),
            "engineUsed": "jp-rust-engine" if find_rust_engine() else "python-fallback",
            "logs": [f"[{datetime.now().strftime('%H:%M:%S')}] 🚀 Super Company job created ({job_id}, lang={t_lang})."],
            "result": None,
            "error": None,
            "createdAt": _now_iso(),
            "_startedMono": time.monotonic(),
            "_baseEstSec": base_est,
        }

    t = threading.Thread(
        target=_run_super_company_pipeline,
        args=(
            job_id,
            clean_goal,
            company_name,
            max(4, min(16, int(bot_count or 8))),
            bool(include_web),
            bool(include_youtube),
            bool(include_pdfs),
            pillars_clamped,
            int(refresh_hours or 0),
            t_lang,
            s_langs,
            bool(include_baidu),
            bool(use_browser),
            bool(auto_deploy_bots),
        ),
        daemon=True,
    )
    t.start()
    return {"ok": True, "jobId": job_id, "targetLanguage": t_lang, "searchLanguages": s_langs, "etaSeconds": int(base_est)}


def _blueprint_to_job_snapshot(bp: dict[str, Any], path: Path) -> dict[str, Any]:
    jid = str(bp.get("jobId") or path.stem)
    group = str(bp.get("groupName") or path.stem)
    bots = bp.get("bots") if isinstance(bp.get("bots"), list) else []
    deployed = bp.get("deployedBots") if isinstance(bp.get("deployedBots"), list) else []
    skills = bp.get("skills") if isinstance(bp.get("skills"), list) else []
    t_lang = _norm_lang(bp.get("targetLanguage"))
    return {
        "jobId": jid,
        "status": "completed",
        "goal": str(bp.get("goal") or ""),
        "companyName": group,
        "targetLanguage": t_lang,
        "searchLanguages": bp.get("searchLanguages") or ["es", "en", "zh", "fr", "de"],
        "progress": 100,
        "phase": "Completed (saved blueprint)" if t_lang == "en" else "Completada (guardada en disco)",
        "elapsedSeconds": 0,
        "etaSeconds": 0,
        "engineUsed": str(bp.get("engineUsed") or "jp-rust-engine"),
        "logs": [f"Blueprint loaded: {group} ({bp.get('botCount', len(bots))} bots, {len(skills)} skills)"],
        "error": None,
        "createdAt": str(bp.get("createdAt") or ""),
        "result": {
            "ok": True,
            "groupName": group,
            "targetLanguage": t_lang,
            "botCount": int(bp.get("botCount") or len(bots)),
            "bots": bots,
            "deployedBots": deployed,
            "skills": skills,
            "sourcesCount": int(bp.get("sourcesCount") or 0),
            "cleanup": bp.get("cleanup") or {"removed_files": 0, "freed_mb": 0.0},
            "engineUsed": str(bp.get("engineUsed") or "jp-rust-engine"),
            "schedule": bp.get("schedule"),
            "blueprintPath": str(path),
        },
        "persisted": True,
    }


def list_super_company_jobs(limit: int = 12) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_groups: set[str] = set()
    with _JOBS_LOCK:
        live_rows = list(_JOBS.values())
    for job in live_rows:
        snap = {k: v for k, v in job.items() if not k.startswith("_")}
        if snap.get("status") == "running":
            elapsed = max(0.1, time.monotonic() - job["_startedMono"])
            pct = max(1, min(99, int(snap.get("progress") or 5)))
            est_total = max(job.get("_baseEstSec", 60.0), elapsed / (pct / 100.0))
            snap["elapsedSeconds"] = int(round(elapsed))
            snap["etaSeconds"] = max(2, int(round(est_total - elapsed)))
        jid = str(snap.get("jobId") or "")
        grp = str((snap.get("result") or {}).get("groupName") or snap.get("companyName") or "").lower().strip()
        if jid:
            seen_ids.add(jid)
        if grp:
            seen_groups.add(grp)
        items.append(snap)

    if SUPER_DIR.exists():
        for fp in sorted(SUPER_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            if fp.name == "refresh_schedules.json":
                continue
            try:
                bp = json.loads(fp.read_text(encoding="utf-8"))
                if not isinstance(bp, dict):
                    continue
                jid = str(bp.get("jobId") or fp.stem)
                grp = str(bp.get("groupName") or fp.stem).lower().strip()
                if jid in seen_ids or (grp and grp in seen_groups):
                    continue
                seen_ids.add(jid)
                if grp:
                    seen_groups.add(grp)
                items.append(_blueprint_to_job_snapshot(bp, fp))
            except Exception:
                continue

    running = sorted([x for x in items if x.get("status") == "running"], key=lambda x: str(x.get("createdAt") or ""), reverse=True)
    others = sorted([x for x in items if x.get("status") != "running"], key=lambda x: str(x.get("createdAt") or ""), reverse=True)
    return (running + others)[: max(1, min(50, int(limit or 12)))]


def get_super_company_job(job_id: str) -> dict[str, Any]:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if job:
            snap = {k: v for k, v in job.items() if not k.startswith("_")}
            if snap["status"] == "running":
                elapsed = max(0.1, time.monotonic() - job["_startedMono"])
                pct = max(1, min(99, int(snap["progress"])))
                est_total = max(job["_baseEstSec"], elapsed / (pct / 100.0))
                snap["elapsedSeconds"] = int(round(elapsed))
                snap["etaSeconds"] = max(2, int(round(est_total - elapsed)))
            return {"ok": True, "job": snap}

    if SUPER_DIR.exists():
        for fp in SUPER_DIR.glob("*.json"):
            if fp.name == "refresh_schedules.json":
                continue
            try:
                bp = json.loads(fp.read_text(encoding="utf-8"))
                if isinstance(bp, dict) and (str(bp.get("jobId") or "") == job_id or fp.stem == job_id):
                    return {"ok": True, "job": _blueprint_to_job_snapshot(bp, fp)}
            except Exception:
                continue
    return {"ok": False, "error": f"Job not found: {job_id}"}


def register_company_refresh_schedule(
    group_name: str,
    goal: str,
    pillars: list[str] | None = None,
    interval_hours: int = 72,
    target_language: str = "es",
    search_languages: list[str] | None = None,
    include_baidu: bool = True,
    use_browser: bool = True,
    include_web: bool = True,
    include_youtube: bool = True,
    include_pdfs: bool = True,
) -> dict[str, Any]:
    slug = _slugify(group_name or goal[:24])
    now_ts = time.time()
    hrs = max(1, int(interval_hours or 72))
    next_ep = now_ts + hrs * 3600
    t_lang = _norm_lang(target_language)
    s_langs = list(dict.fromkeys(_norm_lang(x) for x in (search_languages or ["es", "en", "zh", "fr", "de"])))
    if not s_langs:
        s_langs = ["es", "en", "zh", "fr", "de"]

    entry = {
        "id": slug,
        "groupName": group_name or slug.upper(),
        "goal": goal,
        "pillars": pillars or [goal],
        "intervalHours": hrs,
        "targetLanguage": t_lang,
        "searchLanguages": s_langs,
        "includeBaidu": bool(include_baidu),
        "useBrowser": bool(use_browser),
        "includeWeb": bool(include_web),
        "includeYoutube": bool(include_youtube),
        "includePdfs": bool(include_pdfs),
        "lastRunAt": _now_iso(),
        "nextRunEpoch": next_ep,
        "nextRunAt": _epoch_to_iso(next_ep),
        "runsCount": 1,
        "lastStatus": "scheduled",
        "lastError": "",
        "lastRefreshedSkills": [],
    }
    with _SCHEDULES_LOCK:
        items = _load_schedules()
        items = [x for x in items if x.get("id") != slug]
        items.append(entry)
        _save_schedules(items)
    return entry


def delete_company_refresh_schedule(schedule_id: str) -> dict[str, Any]:
    sid = (schedule_id or "").strip()
    if not sid:
        return {"ok": False, "error": "scheduleId required"}
    with _SCHEDULES_LOCK:
        items = _load_schedules()
        kept = [x for x in items if x.get("id") != sid and x.get("groupName") != sid]
        deleted = len(items) - len(kept)
        _save_schedules(kept)
    return {"ok": True, "deleted": deleted, "schedules": kept}


def list_company_refresh_schedules() -> list[dict[str, Any]]:
    return _load_schedules()


def _refresh_job_snapshot(job: dict[str, Any]) -> dict[str, Any]:
    snap = {k: v for k, v in job.items() if not k.startswith("_")}
    if isinstance(snap.get("logs"), list):
        snap["logs"] = list(snap["logs"])
    if isinstance(snap.get("refreshedSkills"), list):
        snap["refreshedSkills"] = list(snap["refreshedSkills"])
    if isinstance(snap.get("errors"), list):
        snap["errors"] = list(snap["errors"])
    if snap.get("status") == "running":
        elapsed = max(0.1, time.monotonic() - float(job.get("_startedMono") or time.monotonic()))
        pct = max(3, min(98, int(snap.get("progress") or 5)))
        base_est = float(job.get("_baseEstSec") or 45.0)
        est_total = max(base_est, elapsed / (pct / 100.0))
        snap["elapsedSeconds"] = int(round(elapsed))
        snap["etaSeconds"] = max(2, int(round(est_total - elapsed)))
    return snap


def _prune_refresh_jobs(max_keep: int = 30) -> None:
    if len(_REFRESH_JOBS) <= max_keep:
        return
    ordered = sorted(
        _REFRESH_JOBS.items(),
        key=lambda kv: (kv[1].get("status") == "running", str(kv[1].get("createdAt") or "")),
        reverse=True,
    )
    keep_keys = {k for k, _ in ordered[:max_keep]}
    for k in list(_REFRESH_JOBS.keys()):
        if k not in keep_keys:
            _REFRESH_JOBS.pop(k, None)


def _update_refresh_job(job_id: str, **fields: Any) -> None:
    with _REFRESH_JOBS_LOCK:
        job = _REFRESH_JOBS.get(job_id)
        if not job:
            return
        job.update(fields)
        if job.get("status") == "running":
            elapsed = max(0.1, time.monotonic() - float(job.get("_startedMono") or time.monotonic()))
            pct = max(3, min(98, int(job.get("progress") or 5)))
            base_est = float(job.get("_baseEstSec") or 45.0)
            est_total = max(base_est, elapsed / (pct / 100.0))
            job["elapsedSeconds"] = int(round(elapsed))
            job["etaSeconds"] = max(2, int(round(est_total - elapsed)))
        else:
            job["elapsedSeconds"] = int(round(max(0.1, time.monotonic() - float(job.get("_startedMono") or time.monotonic()))))
            job["etaSeconds"] = 0


def _append_refresh_log(job_id: str, msg: str) -> None:
    ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
    with _REFRESH_JOBS_LOCK:
        job = _REFRESH_JOBS.get(job_id)
        if not job:
            return
        logs = job.setdefault("logs", [])
        logs.append(f"[{ts}] {msg}")
        if len(logs) > 40:
            del logs[:-40]


def _create_refresh_job(target: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    sid = str(target["id"])
    pillars = list((target.get("pillars") or [target.get("goal") or sid])[:3])
    total_pillars = max(1, len(pillars))
    job_id = f"rf-{uuid.uuid4().hex[:10]}"
    now_iso = _now_iso()
    base_est = max(18.0, total_pillars * 16.0)
    job = {
        "jobId": job_id,
        "scheduleId": sid,
        "groupName": str(target.get("groupName") or sid),
        "status": "running",
        "progress": 5,
        "phase": f"Preparando actualización de {total_pillars} pilar(es) para {target.get('groupName') or sid}...",
        "currentPillar": 0,
        "totalPillars": total_pillars,
        "currentPillarName": "",
        "elapsedSeconds": 0,
        "etaSeconds": int(round(base_est)),
        "logs": [f"[{datetime.now(timezone.utc).strftime('%H:%M:%S')}] Inicio de auto-mejora: {target.get('groupName') or sid} ({total_pillars} pilares)"],
        "refreshedSkills": [],
        "errors": [],
        "targetLanguage": _norm_lang(str(target.get("targetLanguage") or "es")),
        "createdAt": now_iso,
        "finishedAt": "",
        "ok": None,
        "_startedMono": time.monotonic(),
        "_baseEstSec": base_est,
    }
    with _REFRESH_JOBS_LOCK:
        _REFRESH_JOBS[job_id] = job
        _prune_refresh_jobs(30)
        return job_id, _refresh_job_snapshot(job)


def get_refresh_job(job_id: str) -> dict[str, Any]:
    jid = (job_id or "").strip()
    if not jid:
        return {"ok": False, "error": "jobId required"}
    with _REFRESH_JOBS_LOCK:
        job = _REFRESH_JOBS.get(jid)
        if not job:
            return {"ok": False, "error": f"Refresh job not found: {jid}"}
        return {"ok": True, "job": _refresh_job_snapshot(job)}


def list_refresh_jobs(limit: int = 12) -> list[dict[str, Any]]:
    with _REFRESH_JOBS_LOCK:
        snaps = [_refresh_job_snapshot(j) for j in _REFRESH_JOBS.values()]
    running = sorted([x for x in snaps if x.get("status") == "running"], key=lambda x: str(x.get("createdAt") or ""), reverse=True)
    others = sorted([x for x in snaps if x.get("status") != "running"], key=lambda x: str(x.get("createdAt") or ""), reverse=True)
    return (running + others)[: max(1, min(50, int(limit or 12)))]


def _execute_refresh_job(job_id: str, target: dict[str, Any]) -> dict[str, Any]:
    sid = str(target["id"])
    gname = str(target.get("groupName") or sid)
    try:
        t_lang = _norm_lang(str(target.get("targetLanguage") or "es"))
        s_langs = list(dict.fromkeys(_norm_lang(x) for x in (target.get("searchLanguages") or ["es", "en", "zh", "fr", "de"])))
        inc_baidu = bool(target.get("includeBaidu", True))
        use_br = bool(target.get("useBrowser", True))
        inc_web = bool(target.get("includeWeb", True))
        inc_yt = bool(target.get("includeYoutube", True))
        inc_pdf = bool(target.get("includePdfs", True))
        pillars = list((target.get("pillars") or [target["goal"]])[:3])
        total_p = max(1, len(pillars))

        refreshed: list[dict[str, Any]] = []
        errors: list[str] = []
        langs_txt = "/".join(s_langs[:5])

        for idx, pillar in enumerate(pillars, start=1):
            p_short = str(pillar)[:68]
            pct_start = min(88, 10 + int(((idx - 1) / total_p) * 78))
            _update_refresh_job(
                job_id,
                progress=pct_start,
                currentPillar=idx,
                totalPillars=total_p,
                currentPillarName=p_short,
                phase=f"Investigando pilar {idx}/{total_p}: {p_short} ({langs_txt})...",
            )
            _append_refresh_log(job_id, f"Pilar {idx}/{total_p}: buscando fuentes ({langs_txt}) -> {p_short}")
            try:
                res = research_topic_to_skills(
                    topic=f"{pillar} 2026 latest updates best practices",
                    include_web=inc_web,
                    include_youtube=inc_yt,
                    include_pdfs=inc_pdf,
                    max_sources=3,
                    target_group=gname,
                    target_language=t_lang,
                    search_languages=s_langs,
                    include_baidu=inc_baidu,
                    use_browser=use_br,
                )
                if res.get("ok"):
                    item = {
                        "skillSlug": res.get("skillSlug"),
                        "skillPath": res.get("skillPath"),
                        "targetLanguage": res.get("targetLanguage", t_lang),
                        "languagesSearched": res.get("languagesSearched", s_langs),
                        "translatedQueries": res.get("translatedQueries", {}),
                        "sourcesByLanguage": res.get("sourcesByLanguage", {}),
                        "enginesUsed": res.get("enginesUsed", []),
                        "sources": res.get("sourcesAnalyzed", 0),
                        "injection": res.get("injection"),
                        "cleanup": res.get("cleanup"),
                    }
                    refreshed.append(item)
                    _append_refresh_log(
                        job_id,
                        f"OK pilar {idx}/{total_p}: SKILL {item['skillSlug']} ({item['sources']} fuentes, idioma {item['targetLanguage']})",
                    )
                else:
                    err_txt = str(res.get("error") or "unknown error")
                    errors.append(err_txt)
                    _append_refresh_log(job_id, f"Error pilar {idx}/{total_p}: {err_txt[:140]}")
            except Exception as exc:
                errors.append(str(exc))
                _append_refresh_log(job_id, f"Excepción pilar {idx}/{total_p}: {str(exc)[:140]}")

            pct_done = min(92, 10 + int((idx / total_p) * 82))
            _update_refresh_job(
                job_id,
                progress=pct_done,
                refreshedSkills=[
                    {"skillSlug": r["skillSlug"], "sources": r["sources"], "targetLanguage": r["targetLanguage"]}
                    for r in refreshed
                ],
                errors=list(errors),
                phase=f"Pilar {idx}/{total_p} procesado · {len(refreshed)} skill(s) sintetizadas",
            )

        _update_refresh_job(job_id, progress=95, phase="Guardando programación y limpiando archivos temporales...")
        now_ep = time.time()
        hrs = max(1, int(target.get("intervalHours", 72) or 72))
        next_ep = now_ep + hrs * 3600
        with _SCHEDULES_LOCK:
            fresh_items = _load_schedules()
            for row in fresh_items:
                if row.get("id") == sid:
                    row["lastRunAt"] = _now_iso()
                    row["nextRunEpoch"] = next_ep
                    row["nextRunAt"] = _epoch_to_iso(next_ep)
                    row["runsCount"] = int(row.get("runsCount", 0)) + 1
                    row["lastStatus"] = "completed" if refreshed else "error"
                    row["lastError"] = "; ".join(errors[:3])
                    row["lastRefreshedSkills"] = [
                        {"skillSlug": r["skillSlug"], "sources": r["sources"], "targetLanguage": r["targetLanguage"]}
                        for r in refreshed
                    ]
                    target = row
                    break
            _save_schedules(fresh_items)

        temp_cleaned = all((r.get("cleanup") or {}).get("temp_dir_deleted", True) for r in refreshed)
        final_ok = bool(refreshed)
        final_phase = (
            f"Completado: {len(refreshed)} skill(s) actualizadas de {gname}"
            if final_ok
            else f"Finalizado con error: {'; '.join(errors[:2]) or 'sin resultados'}"
        )
        _append_refresh_log(job_id, final_phase)
        _update_refresh_job(
            job_id,
            status="completed" if final_ok else "error",
            ok=final_ok,
            progress=100,
            phase=final_phase,
            finishedAt=_now_iso(),
            refreshedSkills=[
                {"skillSlug": r["skillSlug"], "sources": r["sources"], "targetLanguage": r["targetLanguage"]}
                for r in refreshed
            ],
            errors=list(errors),
        )
        return {
            "ok": final_ok,
            "jobId": job_id,
            "scheduleId": sid,
            "groupName": target["groupName"],
            "targetLanguage": t_lang,
            "searchLanguages": s_langs,
            "runsCount": int(target.get("runsCount", 0)),
            "lastRunAt": target.get("lastRunAt"),
            "nextRunAt": target.get("nextRunAt"),
            "refreshedSkills": refreshed,
            "errors": errors,
            "tempCleaned": temp_cleaned,
        }
    except Exception as exc:
        _append_refresh_log(job_id, f"Error fatal: {str(exc)[:180]}")
        _update_refresh_job(
            job_id,
            status="error",
            ok=False,
            progress=100,
            phase=f"Error al refrescar: {str(exc)[:120]}",
            finishedAt=_now_iso(),
            errors=[str(exc)],
        )
        return {"ok": False, "jobId": job_id, "scheduleId": sid, "groupName": gname, "error": str(exc)}
    finally:
        with _RUNNING_SCHEDULES_LOCK:
            _RUNNING_SCHEDULES.discard(sid)


def start_company_refresh_job(schedule_id: str) -> dict[str, Any]:
    with _RUNNING_SCHEDULES_LOCK:
        items = _load_schedules()
        target = next((x for x in items if x.get("id") == schedule_id or x.get("groupName") == schedule_id), None)
        if not target:
            return {"ok": False, "statusCode": 404, "error": f"No refresh schedule found for: {schedule_id}"}
        sid = str(target["id"])
        if sid in _RUNNING_SCHEDULES:
            with _REFRESH_JOBS_LOCK:
                existing = next(
                    (_refresh_job_snapshot(j) for j in _REFRESH_JOBS.values() if j.get("scheduleId") == sid and j.get("status") == "running"),
                    None,
                )
            return {
                "ok": True,
                "alreadyRunning": True,
                "jobId": existing.get("jobId") if existing else "",
                "job": existing,
            }
        _RUNNING_SCHEDULES.add(sid)
        job_id, snap = _create_refresh_job(target)

    threading.Thread(target=_execute_refresh_job, args=(job_id, dict(target)), daemon=True).start()
    return {"ok": True, "jobId": job_id, "job": snap}


def run_company_refresh_now(schedule_id: str) -> dict[str, Any]:
    with _RUNNING_SCHEDULES_LOCK:
        items = _load_schedules()
        target = next((x for x in items if x.get("id") == schedule_id or x.get("groupName") == schedule_id), None)
        if not target:
            return {"ok": False, "error": f"No refresh schedule found for: {schedule_id}"}
        sid = str(target["id"])
        if sid in _RUNNING_SCHEDULES:
            return {"ok": False, "error": f"Refresh already running for: {sid}", "busy": True}
        _RUNNING_SCHEDULES.add(sid)
        job_id, _ = _create_refresh_job(target)

    return _execute_refresh_job(job_id, dict(target))


class SuperCompanyRefreshDaemon:
    def __init__(self) -> None:
        self._started = False

    def tick_once(self) -> list[dict[str, Any]]:
        now = time.time()
        results: list[dict[str, Any]] = []
        for item in _load_schedules():
            sid = str(item.get("id") or "")
            if not sid:
                continue
            due_epoch = float(item.get("nextRunEpoch", now + 3600))
            if now >= due_epoch:
                results.append(run_company_refresh_now(sid))
        return results

    def start(self) -> None:
        if self._started:
            return
        self._started = True

        def _loop() -> None:
            while True:
                try:
                    now = time.time()
                    for item in _load_schedules():
                        sid = str(item.get("id") or "")
                        if sid and now >= float(item.get("nextRunEpoch", now + 3600)):
                            threading.Thread(target=run_company_refresh_now, args=(sid,), daemon=True).start()
                except Exception:
                    pass
                time.sleep(60)

        threading.Thread(target=_loop, daemon=True).start()


SUPER_REFRESH_DAEMON = SuperCompanyRefreshDaemon()
