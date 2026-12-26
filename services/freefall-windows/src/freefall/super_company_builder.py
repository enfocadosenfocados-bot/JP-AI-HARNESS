from __future__ import annotations

import json
import re
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from freefall.bot_factory import architect_company_from_goal
from freefall.skill_learner import (
    AGENTS_SKILLS_DIR,
    REPO_ROOT,
    _slugify,
    find_rust_engine,
    inject_skill_to_bots,
    rust_clean_temp,
    rust_scrape_urls,
    synthesize_skill_with_llm,
)
from freefall.web_skill_researcher import (
    RESEARCH_TMP_ROOT,
    _ddg_search_urls,
    _youtube_search_urls,
    research_topic_to_skills,
)
from freefall.andromeda_openclaw_dsh import _quick_llm_call


SUPER_DIR = REPO_ROOT / "downloads" / "andromeda_super_companies"
SCHEDULES_FILE = SUPER_DIR / "refresh_schedules.json"

_JOBS_LOCK = threading.RLock()
_JOBS: dict[str, dict[str, Any]] = {}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_schedules() -> list[dict[str, Any]]:
    if not SCHEDULES_FILE.exists():
        return []
    try:
        return json.loads(SCHEDULES_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def _save_schedules(items: list[dict[str, Any]]) -> None:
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
            # Blend heuristic base estimate with measured pace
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


def _plan_research_pillars(goal: str, count: int = 3) -> list[str]:
    """Use LLM to split a company goal into concrete research pillars (fast fallback if offline)."""
    sys_p = (
        "Eres el Director de Investigación de ANDROMEDA. Dado un objetivo empresarial, "
        f"devuelve SOLO un JSON con exactamente {count} sub-temas concretos y actuales para investigar en Web, YouTube y PDFs: "
        '{"pillars":["tema 1","tema 2","tema 3"]}'
    )
    _, raw = _quick_llm_call(sys_p, f"Objetivo empresarial: {goal}")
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
) -> None:
    rust_bin = find_rust_engine()
    engine_label = "jp-rust-engine" if rust_bin else "python-fallback"
    temp_dir = RESEARCH_TMP_ROOT / f"super_{job_id}"
    temp_dir.mkdir(parents=True, exist_ok=True)

    synthesized_skills: list[dict[str, Any]] = []
    all_sources: list[str] = []
    total_cleanup = {"removed_files": 0, "freed_mb": 0.0, "engine": engine_label}

    try:
        # Phase 1: Research pillars
        _update_job(job_id, phase="Fase 1/6 · Definiendo pilares de investigación", progress=10, engineUsed=engine_label)
        _append_log(job_id, f"🦀 Motor activo: {engine_label}. Analizando meta: {goal}")
        pillars = _plan_research_pillars(goal, count=max(2, min(4, research_pillars)))
        _append_log(job_id, f"📚 Pilares detectados ({len(pillars)}): " + " | ".join(pillars))
        _update_job(job_id, phase="Fase 2/6 · Descargando e investigando Web, YouTube y PDFs en paralelo", progress=22, pillars=pillars)

        # Phase 2 & 3: Research all pillars IN PARALLEL via persistent SQLite queue + RAM guard + retries
        from freefall.persistent_swarm_queue import run_parallel_tasks

        _append_log(job_id, f"⚡ Lanzando {len(pillars)} pilares en paralelo con cola persistente SQLite y reintentos...")
        def _research_pillar(task: dict[str, Any]) -> dict[str, Any]:
            p_txt = str(task["pillar"])
            _append_log(job_id, f"🔎 Worker investigando pilar: {p_txt}")
            return research_topic_to_skills(
                topic=p_txt,
                include_web=include_web,
                include_youtube=include_youtube,
                include_pdfs=include_pdfs,
                max_sources=3,
                target_language=target_language,
                search_languages=search_languages or ["es", "en", "zh", "fr", "de"],
                include_baidu=include_baidu,
                use_browser=use_browser,
            )

        swarm_out = run_parallel_tasks(
            kind="super_company",
            title=f"Super Empresa: {goal[:80]}",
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
                pillar_name = tinfo.get("role", "")
                synthesized_skills.append({
                    "slug": res.get("skillSlug", ""),
                    "topic": pillar_name,
                    "path": res.get("skillPath", ""),
                    "sourcesCount": res.get("sourcesAnalyzed", 0),
                    "markdown": res.get("markdown", ""),
                })
                all_sources.extend(res.get("sources") or [])
                cl = res.get("cleanup") or {}
                total_cleanup["removed_files"] += int(cl.get("removed_files", 0) or 0)
                total_cleanup["freed_mb"] = round(total_cleanup["freed_mb"] + float(cl.get("freed_mb", 0.0) or 0.0), 3)
                _append_log(
                    job_id,
                    f"✅ Skill creada en paralelo: `{res.get('skillSlug')}` ({res.get('sourcesAnalyzed', 0)} fuentes, intentos={tinfo.get('attempts', 1)}).",
                )

        # Phase 4: Design Super Company with injected skills
        _update_job(job_id, phase="Fase 4/6 · Diseñando Super Empresa e inyectando skills a cada bot", progress=70)
        _append_log(job_id, f"🏢 Diseñando organigrama de {bot_count} bots especialistas con las {len(synthesized_skills)} skills aprendidas...")

        skills_context = "\n".join(
            f"- {s['slug']}: {s['topic']}" for s in synthesized_skills
        )
        enriched_goal = (
            f"{goal}\n\n"
            f"CONOCIMIENTO Y SKILLS RECIÉN INVESTIGADAS QUE LOS BOTS DEBEN DOMINAR E INTEGRAR:\n{skills_context}"
        )
        arch = architect_company_from_goal(
            goal=enriched_goal,
            company_name=company_name,
            bot_count=bot_count,
        )
        if not arch.get("ok"):
            raise RuntimeError(arch.get("error") or "Error diseñando la Super Empresa")

        # Enrich each bot's prompt with the newly researched skills references
        skill_slugs = [s["slug"] for s in synthesized_skills if s.get("slug")]
        skill_footer = (
            "\n\nSKILLS DE SUPER EMPRESA INYECTADAS (AUTO-ACTUALIZABLES):\n"
            + "\n".join(f"- `skill-{slug}` (aprendida de investigación web/YouTube/PDF)" for slug in skill_slugs)
        )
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

        # Phase 5: Final Rust temp cleanup
        _update_job(job_id, phase="Fase 5/6 · Auto-limpieza de temporales en Rust (RAM y disco libres)", progress=90)
        final_clean = rust_clean_temp(temp_dir)
        total_cleanup["removed_files"] += int(final_clean.get("removed_files", 0) or 0)
        total_cleanup["freed_mb"] = round(total_cleanup["freed_mb"] + float(final_clean.get("freed_mb", 0.0) or 0.0), 3)
        _append_log(
            job_id,
            f"🧹 Limpieza Rust finalizada: {total_cleanup['removed_files']} archivo(s) borrados ({total_cleanup['freed_mb']} MB liberados).",
        )

        # Optional: Register recurring auto-refresh schedule
        schedule_info = None
        if refresh_hours and refresh_hours > 0:
            schedule_info = register_company_refresh_schedule(
                group_name=final_group,
                goal=goal,
                pillars=pillars,
                interval_hours=refresh_hours,
            )
            _append_log(job_id, f"🔄 Auto-mejora periódica activada cada {refresh_hours}h para `{final_group}`.")

        # Phase 6: Completed
        SUPER_DIR.mkdir(parents=True, exist_ok=True)
        blueprint_path = SUPER_DIR / f"{_slugify(final_group)}.json"
        blueprint = {
            "jobId": job_id,
            "goal": goal,
            "groupName": final_group,
            "createdAt": _now_iso(),
            "engineUsed": engine_label,
            "llmUsed": arch.get("llmUsed", ""),
            "pillars": pillars,
            "skills": [{"slug": s["slug"], "topic": s["topic"], "sourcesCount": s["sourcesCount"]} for s in synthesized_skills],
            "sourcesCount": len(all_sources),
            "cleanup": total_cleanup,
            "botCount": len(enriched_bots),
            "schedule": schedule_info,
        }
        blueprint_path.write_text(json.dumps(blueprint, indent=2, ensure_ascii=False), encoding="utf-8")

        _append_log(job_id, f"🚀 Super Empresa `{final_group}` lista ({len(enriched_bots)} bots + {len(synthesized_skills)} skills). Haz clic en Desplegar.")
        _update_job(
            job_id,
            status="completed",
            phase="Fase 6/6 · ¡Super Empresa lista para desplegar en 1 clic!",
            progress=100,
            result={
                "ok": True,
                "groupName": final_group,
                "botCount": len(enriched_bots),
                "bots": enriched_bots,
                "promptText": final_prompt_text,
                "skills": [{"slug": s["slug"], "topic": s["topic"], "sourcesCount": s["sourcesCount"]} for s in synthesized_skills],
                "sourcesCount": len(all_sources),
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
        _update_job(job_id, status="failed", phase="Error en construcción", error=str(exc))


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
) -> dict[str, Any]:
    clean_goal = (goal or "").strip()
    if not clean_goal:
        return {"ok": False, "error": "Describe la meta de tu Super Empresa."}

    job_id = uuid.uuid4().hex[:10]
    pillars_clamped = max(2, min(4, int(research_pillars or 3)))
    base_est = float(18 + pillars_clamped * 14)

    with _JOBS_LOCK:
        _JOBS[job_id] = {
            "jobId": job_id,
            "status": "running",
            "goal": clean_goal,
            "companyName": company_name,
            "progress": 5,
            "phase": "Iniciando motor Rust + Investigación profunda...",
            "elapsedSeconds": 0,
            "etaSeconds": int(base_est),
            "engineUsed": "jp-rust-engine" if find_rust_engine() else "python-fallback",
            "logs": [f"[{datetime.now().strftime('%H:%M:%S')}] 🚀 Job Super Empresa creado ({job_id})."],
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
            str(target_language or "es"),
            search_languages or ["es", "en", "zh", "fr", "de"],
            bool(include_baidu),
            bool(use_browser),
        ),
        daemon=True,
    )
    t.start()
    return {"ok": True, "jobId": job_id, "etaSeconds": int(base_est)}


def get_super_company_job(job_id: str) -> dict[str, Any]:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if not job:
            return {"ok": False, "error": f"Job no encontrado: {job_id}"}
        snap = {k: v for k, v in job.items() if not k.startswith("_")}
        if snap["status"] == "running":
            elapsed = max(0.1, time.monotonic() - job["_startedMono"])
            pct = max(1, min(99, int(snap["progress"])))
            est_total = max(job["_baseEstSec"], elapsed / (pct / 100.0))
            snap["elapsedSeconds"] = int(round(elapsed))
            snap["etaSeconds"] = max(2, int(round(est_total - elapsed)))
        return {"ok": True, "job": snap}


def register_company_refresh_schedule(
    group_name: str,
    goal: str,
    pillars: list[str] | None = None,
    interval_hours: int = 72,
) -> dict[str, Any]:
    items = _load_schedules()
    slug = _slugify(group_name or goal[:24])
    now_ts = time.time()
    entry = {
        "id": slug,
        "groupName": group_name or slug.upper(),
        "goal": goal,
        "pillars": pillars or [goal],
        "intervalHours": max(1, int(interval_hours or 72)),
        "lastRunAt": _now_iso(),
        "nextRunEpoch": now_ts + max(1, int(interval_hours or 72)) * 3600,
        "runsCount": 1,
    }
    items = [x for x in items if x.get("id") != slug]
    items.append(entry)
    _save_schedules(items)
    return entry


def list_company_refresh_schedules() -> list[dict[str, Any]]:
    return _load_schedules()


def run_company_refresh_now(schedule_id: str) -> dict[str, Any]:
    items = _load_schedules()
    target = next((x for x in items if x.get("id") == schedule_id or x.get("groupName") == schedule_id), None)
    if not target:
        return {"ok": False, "error": f"No existe programación para: {schedule_id}"}

    refreshed: list[dict[str, Any]] = []
    for pillar in (target.get("pillars") or [target["goal"]])[:3]:
        res = research_topic_to_skills(
            topic=f"{pillar} 2026 latest trends updates",
            include_web=True,
            include_youtube=True,
            include_pdfs=True,
            max_sources=4,
            target_group=target["groupName"],
        )
        if res.get("ok"):
            refreshed.append({
                "skillSlug": res.get("skillSlug"),
                "sources": res.get("sourcesAnalyzed", 0),
                "cleanup": res.get("cleanup"),
            })

    target["lastRunAt"] = _now_iso()
    target["nextRunEpoch"] = time.time() + int(target.get("intervalHours", 72)) * 3600
    target["runsCount"] = int(target.get("runsCount", 0)) + 1
    _save_schedules(items)
    return {"ok": True, "groupName": target["groupName"], "refreshedSkills": refreshed}


class SuperCompanyRefreshDaemon:
    def __init__(self) -> None:
        self._started = False

    def start(self) -> None:
        if self._started:
            return
        self._started = True

        def _loop() -> None:
            while True:
                try:
                    now = time.time()
                    for item in _load_schedules():
                        if now >= float(item.get("nextRunEpoch", now + 3600)):
                            run_company_refresh_now(str(item["id"]))
                except Exception:
                    pass
                time.sleep(300)

        threading.Thread(target=_loop, daemon=True).start()


SUPER_REFRESH_DAEMON = SuperCompanyRefreshDaemon()
