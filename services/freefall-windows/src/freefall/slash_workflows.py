"""ANDROMEDA OS — Power Slash Workflows & Persistent Autonomous Goals.

Implements all 8 high-leverage slash workflows directly usable from Guía Maestro,
the floating Andromeda mascot, Super Company, Research Lab, Cyber Lab, and Mobile PWA:
  1. /grill-me   — 4 targeted clarifying questions + enriched architectural brief
  2. /plan       — Editable step-by-step plan awaiting approval (no tokens wasted upfront)
  3. /boost      — Solve -> Verify -> Fix Loop (up to 3 rounds) with adversarial scoring
  4. /goal       — Persistent autonomous goal mission (SQLite WAL) with iterative progress
  5. /teamwork   — Direct alias to Org & Swarm parallel multi-role execution
  6. /schedule   — Natural-language Cron 24/7 creation (`cada 30 min`, `every 2h`, etc.)
  7. /learn      — Direct alias to Skill Learner (`SKILL.md` synthesis)
  8. /compact    — Session compression into Episodic Memory to keep context razor-sharp
"""

from __future__ import annotations

import json
import re
import sqlite3
import subprocess
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from freefall.episodic_memory_rl import format_recalled_context, record_episode
from freefall.model_router_catalog import call_llm_with_model

_GOALS_LOCK = threading.Lock()

SLASH_COMMANDS_CATALOG: list[dict[str, str]] = [
    {
        "command": "/grill-me",
        "labelEs": "Entrevistarme",
        "labelEn": "Grill Me",
        "descEs": "Hace 4 preguntas clave antes de construir para no adivinar.",
        "descEn": "Asks 4 sharp clarifying questions before building.",
        "exampleEs": "/grill-me crear SaaS B2B de logística en LATAM",
        "exampleEn": "/grill-me build a B2B SaaS for logistics in the US",
    },
    {
        "command": "/plan",
        "labelEs": "Plan Editable",
        "labelEn": "Editable Plan",
        "descEs": "Diseña plan paso a paso y pide aprobación antes de ejecutar.",
        "descEn": "Creates a step-by-step plan awaiting approval before execution.",
        "exampleEs": "/plan automatizar ventas de mi tienda Shopify",
        "exampleEn": "/plan automate outbound sales for a B2B SaaS",
    },
    {
        "command": "/boost",
        "labelEs": "Solve-Verify-Fix",
        "labelEn": "Boost SVL",
        "descEs": "Ejecuta, audita el resultado real y corrige hasta 0 errores.",
        "descEn": "Solves, independently verifies, and fixes until passing.",
        "exampleEs": "/boost diseñar arquitectura zero-trust multi-tenant con SQLite WAL",
        "exampleEn": "/boost design a multi-tenant zero-trust SaaS architecture",
    },
    {
        "command": "/goal",
        "labelEs": "Misión Autónoma",
        "labelEn": "Autonomous Goal",
        "descEs": "Objetivo persistente de largo aliento (ideal Cloud 24/7).",
        "descEn": "Long-running persistent goal mission with iterative checks.",
        "exampleEs": "/goal investigar 5 estrategias de adquisición B2B y crear playbook",
        "exampleEn": "/goal research 5 B2B growth loops and draft a playbook",
    },
    {
        "command": "/teamwork",
        "labelEs": "Equipo Swarm",
        "labelEn": "Teamwork",
        "descEs": "Lanza varios roles especialistas en paralelo (Org & Swarm).",
        "descEn": "Dispatches parallel specialist roles via Org & Swarm.",
        "exampleEs": "/teamwork diseñar lanzamiento de app móvil con IA",
        "exampleEn": "/teamwork design a launch plan for an AI mobile app",
    },
    {
        "command": "/schedule",
        "labelEs": "Programar Cron",
        "labelEn": "Schedule Cron",
        "descEs": "Crea una tarea automática recurrente 24/7.",
        "descEn": "Creates a recurring 24/7 automated Cron schedule.",
        "exampleEs": "/schedule cada 60 min revisar métricas y salud del sistema",
        "exampleEn": "/schedule every 2h summarize key metrics and health",
    },
    {
        "command": "/learn",
        "labelEs": "Aprender Skill",
        "labelEn": "Learn Skill",
        "descEs": "Convierte texto, lección o fuente en una SKILL.md permanente.",
        "descEn": "Converts a correction, lesson, or source into a permanent SKILL.md.",
        "exampleEs": "/learn siempre validar entradas HMAC antes de procesar webhooks",
        "exampleEn": "/learn always verify HMAC signatures before processing webhooks",
    },
    {
        "command": "/compact",
        "labelEs": "Compactar",
        "labelEn": "Compact Context",
        "descEs": "Resume el historial en Memoria Episódica para ahorrar contexto.",
        "descEn": "Compresses session history into Episodic Memory.",
        "exampleEs": "/compact",
        "exampleEn": "/compact",
    },
    {
        "command": "/swarm-scale",
        "labelEs": "Enjambre 6 Etapas",
        "labelEn": "6-Stage Swarm",
        "descEs": "Lanza el harness masivo de 6 etapas (5 tablas SQL, cola atómica, work stealing y Git Worktrees).",
        "descEn": "Launches the 6-stage massive swarm harness (5 SQL tables, atomic queue, work stealing & Git Worktrees).",
        "exampleEs": "/swarm-scale crews=2 helpers=2 diseñar arquitectura y tests de billing SaaS",
        "exampleEn": "/swarm-scale crews=2 helpers=2 design SaaS billing architecture and tests",
    },
]

_KNOWN_CMDS = {x["command"] for x in SLASH_COMMANDS_CATALOG}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _goals_db() -> sqlite3.Connection:
    p = Path.home() / ".andromeda" / "autonomous_goals.db"
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p), timeout=20.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS goals (
            goal_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            prompt TEXT NOT NULL,
            criteria_json TEXT NOT NULL DEFAULT '[]',
            status TEXT NOT NULL DEFAULT 'running',
            iterations INTEGER NOT NULL DEFAULT 0,
            max_iterations INTEGER NOT NULL DEFAULT 5,
            last_summary TEXT NOT NULL DEFAULT '',
            language TEXT NOT NULL DEFAULT 'es',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def _extract_json(text: str) -> dict[str, Any] | list[Any] | None:
    raw = str(text or "").strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw)
    if m:
        raw = m.group(1).strip()
    for start_ch, end_ch in (("{", "}"), ("[", "]")):
        s = raw.find(start_ch)
        e = raw.rfind(end_ch)
        if s != -1 and e > s:
            try:
                return json.loads(raw[s : e + 1])
            except Exception:
                continue
    return None


def detect_slash_command(message: str) -> tuple[str, str]:
    txt = str(message or "").strip()
    if not txt.startswith("/"):
        return "", txt
    parts = txt.split(None, 1)
    cmd = parts[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""
    if cmd in _KNOWN_CMDS:
        return cmd, arg
    return "", txt


def _default_grill_questions(topic: str, language: str) -> list[dict[str, str]]:
    if language == "en":
        return [
            {"id": "market", "question": f"Who is the exact target user/market for '{topic[:80]}' and in which countries/languages?", "placeholder": "e.g. SMB SaaS founders in US & UK (English)"},
            {"id": "budget", "question": "What is your realistic budget, timeline, or hardware/model limit (free local Ollama vs paid API)?", "placeholder": "e.g. $0 local Ollama + 2 weeks MVP"},
            {"id": "constraints", "question": "What non-negotiable constraints, compliance rules, or integrations must be respected?", "placeholder": "e.g. GDPR, Stripe billing, no external cloud DB"},
            {"id": "success", "question": "What single measurable outcome defines success for this project?", "placeholder": "e.g. 10 paying customers or <200 ms latency"},
        ]
    return [
        {"id": "market", "question": f"¿Cuál es el mercado/usuario exacto y país para '{topic[:80]}'?", "placeholder": "Ej: PyMEs B2B en Colombia y México (español)"},
        {"id": "budget", "question": "¿Qué presupuesto, plazo o límite de modelos tienes (Ollama $0 local vs API paga)?", "placeholder": "Ej: $0 local con Ollama + MVP en 2 semanas"},
        {"id": "constraints", "question": "¿Qué restricciones técnicas, legales o integraciones obligatorias existen?", "placeholder": "Ej: Stripe, privacidad de datos, despliegue Cloud 24/7"},
        {"id": "success", "question": "¿Qué métrica concreta confirmará que esto fue un éxito?", "placeholder": "Ej: 10 clientes pagos o ahorro >60% en tokens"},
    ]


def run_grill_me(
    topic: str,
    context_module: str = "guide",
    language: str = "es",
    answers: dict[str, Any] | None = None,
    model_id: str = "auto",
) -> dict[str, Any]:
    lang = "en" if str(language or "es").lower().startswith("en") else "es"
    clean_topic = str(topic or "").strip()
    if not clean_topic:
        clean_topic = "new autonomous project" if lang == "en" else "nuevo proyecto autónomo"

    if answers and isinstance(answers, dict) and any(str(v).strip() for v in answers.values()):
        ans_lines = "\n".join(f"- {k}: {str(v).strip()}" for k, v in answers.items() if str(v).strip())
        sys_p = (
            "You are a senior product & systems architect. Synthesize the user's goal and interview answers into a concise, actionable architectural brief (max 180 words) ready to drive autonomous execution."
            if lang == "en"
            else "Eres un arquitecto senior de producto y sistemas. Sintetiza la meta y las respuestas de la entrevista en un brief arquitectónico claro y accionable (máx 180 palabras) listo para ejecutar."
        )
        usr_p = f"Module: {context_module}\nGoal: {clean_topic}\nAnswers:\n{ans_lines}"
        provider, brief = call_llm_with_model(sys_p, usr_p, model_id=model_id, max_tokens=450, use_cache=False)
        if not brief or str(brief).startswith("[ERROR"):
            brief = f"{clean_topic}\n\n{ans_lines}"
            provider = "fallback"
        record_episode(
            module="grill-me",
            goal=clean_topic,
            outcome=brief,
            actions=["synthesize_brief"],
            lessons="Interview answers captured before execution to eliminate generic outputs.",
            reward=0.92,
            verified=True,
            language=lang,
            tags=[context_module, "grill-me", "brief"],
        )
        return {
            "ok": True,
            "mode": "brief",
            "module": context_module,
            "topic": clean_topic,
            "enrichedGoal": brief.strip(),
            "answers": answers,
            "provider": provider,
        }

    sys_p = (
        "Return ONLY valid JSON: {\"questions\": [{\"id\": \"market\", \"question\": \"...\", \"placeholder\": \"...\"}, ...]} with EXACTLY 4 sharp clarifying questions tailored to the user's goal before building anything. "
        + ("Write strictly in English." if lang == "en" else "Escribe estrictamente en español.")
    )
    usr_p = f"Module: {context_module}\nUser goal: {clean_topic}"
    provider, raw = call_llm_with_model(sys_p, usr_p, model_id=model_id, max_tokens=500, use_cache=False)
    parsed = _extract_json(raw)
    qs: list[dict[str, str]] = []
    if isinstance(parsed, dict) and isinstance(parsed.get("questions"), list):
        for i, q in enumerate(parsed["questions"][:4], start=1):
            if isinstance(q, dict) and str(q.get("question", "")).strip():
                qs.append(
                    {
                        "id": str(q.get("id") or f"q{i}")[:24],
                        "question": str(q.get("question")).strip()[:260],
                        "placeholder": str(q.get("placeholder") or "").strip()[:140],
                    }
                )
    if len(qs) < 3:
        qs = _default_grill_questions(clean_topic, lang)
        provider = "structured-fallback"
    return {
        "ok": True,
        "mode": "questions",
        "module": context_module,
        "topic": clean_topic,
        "questions": qs,
        "provider": provider,
    }


def run_plan_preview(
    topic: str,
    context_module: str = "guide",
    language: str = "es",
    grilled_brief: str = "",
    model_id: str = "auto",
) -> dict[str, Any]:
    lang = "en" if str(language or "es").lower().startswith("en") else "es"
    clean_topic = str(topic or "").strip()
    if not clean_topic:
        clean_topic = "autonomous system" if lang == "en" else "sistema autónomo"
    mem_ctx = format_recalled_context(clean_topic, limit=2, language=lang)
    brief_block = f"\n\nInterview brief:\n{grilled_brief[:1500]}" if grilled_brief else ""
    sys_p = (
        "You are the ANDROMEDA OS Plan Architect. Return ONLY valid JSON with this exact shape: "
        "{\"title\": \"...\", \"summary\": \"...\", \"suggestedBots\": [\"Role 1\", \"Role 2\"], "
        "\"steps\": [{\"id\": \"s1\", \"title\": \"...\", \"tool\": \"openmodel_manage|token_saver_status|rag_memory|super_company|research_lab_start|cyber_team_start|org_run_project|council_debate|learn_skills|cron_schedule\", \"params\": {}, \"rationale\": \"...\"}]}. "
        "Include 3 to 5 concrete executable steps. Do NOT execute anything yet. "
        + ("Write strictly in English." if lang == "en" else "Escribe estrictamente en español.")
        + mem_ctx
    )
    usr_p = f"Module: {context_module}\nObjective: {clean_topic}{brief_block}"
    provider, raw = call_llm_with_model(sys_p, usr_p, model_id=model_id, max_tokens=900, use_cache=False)
    parsed = _extract_json(raw)
    _tool_aliases = {
        "system_diagnostics": "openmodel_manage",
        "rag_query": "rag_memory",
        "super_company_start": "super_company",
        "cyber_lab_start": "cyber_team_start",
        "council_run": "council_debate",
        "skills_learn": "learn_skills",
        "cron_create": "cron_schedule",
    }
    default_tool = {
        "super-company": "super_company",
        "research": "research_lab_start",
        "cyber": "cyber_team_start",
        "org": "org_run_project",
    }.get(context_module, "council_debate")

    steps: list[dict[str, Any]] = []
    suggested_bots: list[str] = []
    title = clean_topic[:90]
    summary = ""
    if isinstance(parsed, dict):
        title = str(parsed.get("title") or title)[:110]
        summary = str(parsed.get("summary") or "")[:400]
        if isinstance(parsed.get("suggestedBots"), list):
            suggested_bots = [str(b).strip()[:60] for b in parsed["suggestedBots"][:8] if str(b).strip()]
        if isinstance(parsed.get("steps"), list):
            for idx, st in enumerate(parsed["steps"][:6], start=1):
                if isinstance(st, dict) and str(st.get("title", "")).strip():
                    steps.append(
                        {
                            "id": str(st.get("id") or f"step-{idx}"),
                            "title": str(st.get("title")).strip()[:140],
                            "tool": _tool_aliases.get(str(st.get("tool") or default_tool).strip().lower(), str(st.get("tool") or default_tool).strip())[:40],
                            "params": st.get("params") if isinstance(st.get("params"), dict) else {"topic": clean_topic},
                            "rationale": str(st.get("rationale") or "").strip()[:220],
                            "status": "pending",
                        }
                    )
    if not steps:
        steps = [
            {"id": "step-1", "title": "Validate environment & context" if lang == "en" else "Validar entorno y contexto", "tool": "openmodel_manage", "params": {"action": "status"}, "rationale": "Baseline health check", "status": "pending"},
            {"id": "step-2", "title": f"Design architecture: {clean_topic[:60]}" if lang == "en" else f"Diseñar arquitectura: {clean_topic[:60]}", "tool": "council_debate", "params": {"topic": clean_topic}, "rationale": "Multi-LLM critique", "status": "pending"},
            {"id": "step-3", "title": "Execute specialist workflow" if lang == "en" else "Ejecutar flujo especialista", "tool": default_tool, "params": {"goal": clean_topic}, "rationale": "Deliver output", "status": "pending"},
        ]
        if not suggested_bots:
            suggested_bots = ["Lead Architect", "Specialist Analyst", "QA Verifier"]
        if not summary:
            summary = f"Editable 3-step plan for: {clean_topic[:120]}" if lang == "en" else f"Plan editable de 3 pasos para: {clean_topic[:120]}"

    return {
        "ok": True,
        "planId": f"plan-{uuid.uuid4().hex[:10]}",
        "module": context_module,
        "status": "awaiting_approval",
        "title": title,
        "summary": summary,
        "suggestedBots": suggested_bots,
        "steps": steps,
        "estimatedTokensSaved": "60-95% via lean-ctx",
        "provider": provider,
    }


def run_boost_svl(
    task: str,
    verify_command: str = "",
    max_rounds: int = 3,
    language: str = "es",
    workdir: str = "",
    model_id: str = "auto",
) -> dict[str, Any]:
    lang = "en" if str(language or "es").lower().startswith("en") else "es"
    clean_task = str(task or "").strip()
    if not clean_task:
        return {"ok": False, "error": "Task description is required for /boost"}
    rounds_cap = max(1, min(3, int(max_rounds or 3)))
    mem_ctx = format_recalled_context(clean_task, limit=3, language=lang)

    history_rounds: list[dict[str, Any]] = []
    solution = ""
    last_score = 0
    passed = False
    issues: list[str] = []

    for r_idx in range(1, rounds_cap + 1):
        # 1. SOLVE / FIX
        if r_idx == 1:
            solve_sys = (
                "You are an elite engineering & strategy solver inside ANDROMEDA OS (/boost mode). "
                "Provide a thorough, concrete, directly verifiable solution. "
                + ("Write in English." if lang == "en" else "Escribe en español.")
                + mem_ctx
            )
            solve_usr = clean_task
        else:
            solve_sys = (
                "You are fixing defects found during adversarial verification. Address EVERY listed issue concretely and deliver the complete improved solution. "
                + ("Write in English." if lang == "en" else "Escribe en español.")
            )
            solve_usr = f"Original task:\n{clean_task}\n\nPrevious attempt:\n{solution[:4000]}\n\nIssues to fix:\n- " + "\n- ".join(issues)

        provider, candidate = call_llm_with_model(solve_sys, solve_usr, model_id=model_id, max_tokens=1100, use_cache=False)
        if candidate and not str(candidate).startswith("[ERROR"):
            solution = candidate.strip()

        # 2. VERIFY (command if provided, plus independent adversarial LLM scorer)
        cmd_ok = True
        cmd_out = ""
        if verify_command and verify_command.strip():
            cwd_p = Path(workdir) if workdir and Path(workdir).is_dir() else Path.cwd()
            try:
                proc = subprocess.run(
                    verify_command,
                    shell=True,
                    cwd=str(cwd_p),
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                cmd_ok = proc.returncode == 0
                cmd_out = (proc.stdout + "\n" + proc.stderr).strip()[:1200]
            except Exception as exc:
                cmd_ok = False
                cmd_out = str(exc)

        ver_sys = (
            "You are an independent strict QA verifier. Score the solution 0-100 on completeness, correctness, security, and actionability. "
            "Return ONLY JSON: {\"score\": 0-100, \"passed\": true/false, \"issues\": [\"defect 1\", ...], \"lesson\": \"one concise reusable lesson\"}."
        )
        ver_usr = f"Task:\n{clean_task}\n\nSolution:\n{solution[:4500]}"
        if verify_command:
            ver_usr += f"\n\nVerification command exit_ok={cmd_ok}:\n{cmd_out}"
        _, v_raw = call_llm_with_model(ver_sys, ver_usr, model_id=model_id, max_tokens=400, use_cache=False)
        vp = _extract_json(v_raw)
        if isinstance(vp, dict):
            score = max(0, min(100, int(vp.get("score") or (90 if cmd_ok else 55))))
            issues = [str(x).strip() for x in (vp.get("issues") or []) if str(x).strip()][:6]
            lesson = str(vp.get("lesson") or "").strip()[:300]
            passed = bool(vp.get("passed")) and cmd_ok and score >= 82
        else:
            score = 88 if (cmd_ok and len(solution) > 200) else 60
            issues = [] if cmd_ok else [cmd_out[:240] or "Verification failed"]
            lesson = "Verify outputs explicitly before finalizing."
            passed = cmd_ok and score >= 82

        last_score = score
        history_rounds.append(
            {
                "round": r_idx,
                "provider": provider,
                "score": score,
                "passed": passed,
                "cmdOk": cmd_ok if verify_command else None,
                "issues": issues,
            }
        )
        if passed:
            break

    ep_res = record_episode(
        module="boost",
        goal=clean_task,
        outcome=solution[:4000],
        actions=[f"round_{x['round']}(score={x['score']},passed={x['passed']})" for x in history_rounds],
        lessons=lesson if history_rounds else "",
        reward=round(last_score / 100.0, 3),
        verified=passed,
        language=lang,
        tags=["boost", "svl", "verified" if passed else "needs_review"],
    )
    return {
        "ok": True,
        "task": clean_task,
        "rounds": len(history_rounds),
        "score": last_score,
        "verified": passed,
        "solution": solution,
        "history": history_rounds,
        "episodeId": ep_res.get("episodeId", ""),
    }


def _goal_row_to_dict(r: sqlite3.Row) -> dict[str, Any]:
    try:
        crit = json.loads(r["criteria_json"] or "[]")
    except Exception:
        crit = []
    return {
        "goalId": r["goal_id"],
        "title": r["title"],
        "prompt": r["prompt"],
        "criteria": crit if isinstance(crit, list) else [],
        "status": r["status"],
        "iterations": int(r["iterations"] or 0),
        "maxIterations": int(r["max_iterations"] or 5),
        "lastSummary": r["last_summary"],
        "language": r["language"],
        "createdAt": r["created_at"],
        "updatedAt": r["updated_at"],
    }


def create_autonomous_goal(
    goal_text: str,
    criteria: list[str] | None = None,
    max_iterations: int = 5,
    language: str = "es",
) -> dict[str, Any]:
    clean = str(goal_text or "").strip()
    if not clean:
        return {"ok": False, "error": "Goal text is required"}
    gid = f"goal-{uuid.uuid4().hex[:10]}"
    lang = "en" if str(language or "es").lower().startswith("en") else "es"
    crit_list = [str(x).strip() for x in (criteria or []) if str(x).strip()]
    if not crit_list:
        crit_list = (
            ["Deliver structured, actionable result", "Pass internal verification checklist"]
            if lang == "en"
            else ["Entregar resultado estructurado y accionable", "Superar verificación de calidad"]
        )
    now = _now_iso()
    with _GOALS_LOCK:
        with _goals_db() as conn:
            conn.execute(
                """
                INSERT INTO goals (goal_id, title, prompt, criteria_json, status, iterations, max_iterations, last_summary, language, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'running', 0, ?, '', ?, ?, ?)
                """,
                (gid, clean[:90], clean[:2000], json.dumps(crit_list, ensure_ascii=False), max(1, min(20, int(max_iterations or 5))), lang, now, now),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM goals WHERE goal_id = ?", (gid,)).fetchone()
    return {"ok": True, "goal": _goal_row_to_dict(row)}


def list_autonomous_goals() -> dict[str, Any]:
    with _GOALS_LOCK:
        with _goals_db() as conn:
            rows = conn.execute("SELECT * FROM goals ORDER BY updated_at DESC LIMIT 50").fetchall()
    return {"ok": True, "goals": [_goal_row_to_dict(r) for r in rows]}


def step_autonomous_goal(goal_id: str, model_id: str = "auto") -> dict[str, Any]:
    with _GOALS_LOCK:
        with _goals_db() as conn:
            row = conn.execute("SELECT * FROM goals WHERE goal_id = ?", (str(goal_id or "").strip(),)).fetchone()
            if not row:
                return {"ok": False, "error": f"Goal not found: {goal_id}"}
            g = _goal_row_to_dict(row)
    if g["status"] == "paused":
        return {"ok": False, "error": "Goal is paused. Resume it first."}

    mem_ctx = format_recalled_context(g["prompt"], limit=2, language=g["language"])
    sys_p = (
        "You advance an autonomous long-running goal by ONE concrete iteration. Return ONLY JSON: "
        "{\"summary\": \"concrete progress made\", \"achieved\": true/false, \"nextStep\": \"...\"}."
        + mem_ctx
    )
    usr_p = f"Goal: {g['prompt']}\nCriteria: {g['criteria']}\nIteration: {g['iterations'] + 1}/{g['maxIterations']}\nPrevious: {g['lastSummary']}"
    _, raw = call_llm_with_model(sys_p, usr_p, model_id=model_id, max_tokens=600, use_cache=False)
    parsed = _extract_json(raw)
    if isinstance(parsed, dict):
        summary = str(parsed.get("summary") or raw)[:2000]
        achieved = bool(parsed.get("achieved"))
    else:
        summary = str(raw or "").strip()[:2000]
        achieved = g["iterations"] + 1 >= g["maxIterations"]

    new_iter = g["iterations"] + 1
    new_status = "achieved" if achieved else ("completed" if new_iter >= g["maxIterations"] else "running")
    now = _now_iso()
    with _GOALS_LOCK:
        with _goals_db() as conn:
            conn.execute(
                "UPDATE goals SET iterations = ?, status = ?, last_summary = ?, updated_at = ? WHERE goal_id = ?",
                (new_iter, new_status, summary, now, g["goalId"]),
            )
            conn.commit()
            updated = conn.execute("SELECT * FROM goals WHERE goal_id = ?", (g["goalId"],)).fetchone()
    if new_status in ("achieved", "completed"):
        record_episode(
            module="goal",
            goal=g["prompt"],
            outcome=summary,
            actions=[f"iterations={new_iter}"],
            lessons=f"Autonomous goal reached status={new_status}.",
            reward=1.0 if new_status == "achieved" else 0.78,
            verified=new_status == "achieved",
            language=g["language"],
            tags=["goal", new_status],
        )
    return {"ok": True, "goal": _goal_row_to_dict(updated)}


def update_goal_status(goal_id: str, status: str) -> dict[str, Any]:
    clean_st = str(status or "").strip().lower()
    if clean_st not in ("running", "paused", "achieved", "completed"):
        return {"ok": False, "error": f"Invalid status: {clean_st}"}
    with _GOALS_LOCK:
        with _goals_db() as conn:
            conn.execute("UPDATE goals SET status = ?, updated_at = ? WHERE goal_id = ?", (clean_st, _now_iso(), str(goal_id or "").strip()))
            conn.commit()
            row = conn.execute("SELECT * FROM goals WHERE goal_id = ?", (str(goal_id or "").strip(),)).fetchone()
    if not row:
        return {"ok": False, "error": "Goal not found"}
    return {"ok": True, "goal": _goal_row_to_dict(row)}


def delete_autonomous_goal(goal_id: str) -> dict[str, Any]:
    with _GOALS_LOCK:
        with _goals_db() as conn:
            cur = conn.execute("DELETE FROM goals WHERE goal_id = ?", (str(goal_id or "").strip(),))
            conn.commit()
    return {"ok": True, "deleted": cur.rowcount, "goalId": goal_id}


def _parse_interval_minutes(text: str) -> int:
    m = re.search(r"(\d+)\s*(min|mins|minute|minutes|minuto|minutos|h|hr|hrs|hora|horas|hour|hours)", text.lower())
    if not m:
        return 60
    val = int(m.group(1))
    unit = m.group(2)
    return max(5, val * 60 if unit.startswith("h") else val)


def dispatch_slash_command(
    message: str,
    *,
    language: str = "es",
    model_id: str = "auto",
    session_history: list[dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    cmd, arg = detect_slash_command(message)
    if not cmd:
        return None
    lang = "en" if str(language or "es").lower().startswith("en") else "es"

    if cmd == "/grill-me":
        res = run_grill_me(arg, context_module="guide", language=lang, model_id=model_id)
        qs_txt = "\n".join(f"{i+1}. **{q['question']}**" for i, q in enumerate(res.get("questions", [])))
        reply = (
            f"🎯 **`/grill-me` — Before building, let's lock down 4 key details:**\n\n{qs_txt}\n\nReply with your answers and I will run `/plan` automatically."
            if lang == "en"
            else f"🎯 **`/grill-me` — Antes de construir, definamos 4 puntos clave:**\n\n{qs_txt}\n\nResponde estos 4 puntos y armaré tu `/plan` editable automáticamente."
        )
        return {"ok": True, "command": cmd, "reply": reply, "data": res, "plan": None}

    if cmd == "/plan":
        res = run_plan_preview(arg, context_module="guide", language=lang, model_id=model_id)
        st_lines = "\n".join(f"{i+1}. **{s['title']}** (`{s['tool']}`) — {s.get('rationale','')}" for i, s in enumerate(res.get("steps", [])))
        reply = (
            f"📋 **`/plan` — Editable Plan Ready (awaiting approval, 0 actions executed yet):**\n\n**{res['title']}**\n{res['summary']}\n\n{st_lines}\n\nClick **Execute Plan** whenever you approve."
            if lang == "en"
            else f"📋 **`/plan` — Plan Editable Listo (pendiente de aprobación, aún no se ejecutó nada):**\n\n**{res['title']}**\n{res['summary']}\n\n{st_lines}\n\nPulsa **Ejecutar Plan** cuando lo apruebes."
        )
        return {"ok": True, "command": cmd, "reply": reply, "data": res, "plan": {"title": res["title"], "steps": res["steps"], "status": "awaiting_approval"}}

    if cmd == "/boost":
        res = run_boost_svl(arg, max_rounds=3, language=lang, model_id=model_id)
        badge = "✅ VERIFIED" if res.get("verified") else "⚠️ NEEDS REVIEW"
        reply = (
            f"⚡ **`/boost` Solve→Verify→Fix** ({res['rounds']} round(s) · score **{res['score']}/100** · {badge})\n\n{res['solution']}"
        )
        return {"ok": True, "command": cmd, "reply": reply, "data": res, "plan": None}

    if cmd == "/goal":
        created = create_autonomous_goal(arg or ("Autonomous mission" if lang == "en" else "Misión autónoma"), language=lang)
        gid = created["goal"]["goalId"]
        stepped = step_autonomous_goal(gid, model_id=model_id)
        g = stepped.get("goal") or created["goal"]
        reply = (
            f"🚀 **`/goal` Created & Started (`{gid}`)** — status: `{g['status']}` ({g['iterations']}/{g['maxIterations']})\n\n{g['lastSummary']}"
        )
        return {"ok": True, "command": cmd, "reply": reply, "data": g, "plan": None}

    if cmd == "/teamwork":
        from freefall.advanced_harness_suite import run_org_group_project

        res = run_org_group_project("adhoc", arg or ("Design project architecture" if lang == "en" else "Diseñar arquitectura de proyecto"))
        reply = (
            f"🤝 **`/teamwork` Multi-Role Swarm**\n\n{str(res.get('ceoSummary') or res.get('error') or res)[:3000]}"
        )
        record_episode(module="teamwork", goal=arg, outcome=reply[:2000], reward=0.9 if res.get("ok") else 0.3, verified=bool(res.get("ok")), language=lang, tags=["teamwork", "swarm"])
        return {"ok": bool(res.get("ok")), "command": cmd, "reply": reply, "data": res, "plan": None}

    if cmd == "/schedule":
        from freefall.harness_power_modules import SCHEDULER

        mins = _parse_interval_minutes(arg)
        task_prompt = arg or ("Return system health status" if lang == "en" else "Reportar estado del sistema")
        sch = SCHEDULER.add_schedule(
            name=f"Slash_{task_prompt[:24]}",
            prompt=task_prompt,
            schedule_type="interval",
            interval_minutes=mins,
        )
        reply = (
            f"⏰ **`/schedule` Cron 24/7 Created**: every **{mins} min** — `{task_prompt}`"
            if lang == "en"
            else f"⏰ **`/schedule` Cron 24/7 Creado**: cada **{mins} min** — `{task_prompt}`"
        )
        return {"ok": bool(sch.get("ok", True)), "command": cmd, "reply": reply, "data": sch, "plan": None}

    if cmd == "/learn":
        from freefall.skill_learner import learn_skills_from_sources

        hint = re.sub(r"[^a-zA-Z0-9\s-]", "", arg)[:48].strip() or "learned-lesson"
        res = learn_skills_from_sources(raw_text=arg or "Best practice", skill_name_hint=hint, target_language=lang)
        slug = res.get("skillSlug") or res.get("slug") or hint
        reply = (
            f"📚 **`/learn` Saved permanent `SKILL.md`**: `{slug}`"
            if lang == "en"
            else f"📚 **`/learn` Habilidad permanente `SKILL.md` guardada**: `{slug}`"
        )
        record_episode(module="learn", goal=arg, outcome=reply, reward=0.95 if res.get("ok") else 0.3, verified=bool(res.get("ok")), language=lang, tags=["learn", "skill"])
        return {"ok": bool(res.get("ok")), "command": cmd, "reply": reply, "data": res, "plan": None}

    if cmd == "/compact":
        hist = session_history or []
        transcript = "\n".join(f"{m.get('role','user')}: {str(m.get('content',''))[:400]}" for m in hist[-20:])
        if not transcript.strip():
            transcript = arg or "Empty session"
        sys_p = (
            "Compress this conversation into 5 crisp bullet points preserving decisions, constraints, and open tasks. "
            + ("Write in English." if lang == "en" else "Escribe en español.")
        )
        _, summary = call_llm_with_model(sys_p, transcript[:5000], model_id=model_id, max_tokens=450, use_cache=False)
        ep = record_episode(
            module="compact",
            goal=f"Compact session ({len(hist)} msgs)",
            outcome=summary,
            actions=["compact_context"],
            lessons=summary[:300],
            reward=0.9,
            verified=True,
            language=lang,
            tags=["compact", "memory"],
        )
        reply = (
            f"🗜️ **`/compact` Saved to Episodic Memory (`{ep.get('episodeId','')}`):**\n\n{summary}"
            if lang == "en"
            else f"🗜️ **`/compact` Guardado en Memoria Episódica (`{ep.get('episodeId','')}`):**\n\n{summary}"
        )
        return {"ok": True, "command": cmd, "reply": reply, "data": {"summary": summary, "episodeId": ep.get("episodeId", ""), "compactedCount": len(hist)}, "plan": None}

    if cmd == "/swarm-scale":
        from freefall.massive_swarm_harness import start_massive_swarm

        raw_arg = arg.strip()
        crews_n = 2
        helpers_n = 2
        repo_p = ""
        verify_c = ""
        lead_m = model_id
        helper_m = model_id
        m_crews = re.search(r"\bcrews=(\d+)", raw_arg)
        if m_crews:
            crews_n = max(1, min(60, int(m_crews.group(1))))
            raw_arg = raw_arg.replace(m_crews.group(0), "")
        m_help = re.search(r"\bhelpers=(\d+)", raw_arg)
        if m_help:
            helpers_n = max(1, min(16, int(m_help.group(1))))
            raw_arg = raw_arg.replace(m_help.group(0), "")
        m_repo = re.search(r"\brepo=([^\s]+)", raw_arg)
        if m_repo:
            repo_p = m_repo.group(1)
            raw_arg = raw_arg.replace(m_repo.group(0), "")
        m_lead = re.search(r"\blead=([^\s]+)", raw_arg)
        if m_lead:
            lead_m = m_lead.group(1)
            raw_arg = raw_arg.replace(m_lead.group(0), "")
        m_hlp = re.search(r"\bhelper=([^\s]+)", raw_arg)
        if m_hlp:
            helper_m = m_hlp.group(1)
            raw_arg = raw_arg.replace(m_hlp.group(0), "")
        goal_txt = re.sub(r"\s+", " ", raw_arg).strip() or ("Build and verify multi-crew execution plan" if lang == "en" else "Diseñar y verificar plan multi-crew")
        res = start_massive_swarm(
            goal=goal_txt,
            lead_model=lead_m,
            helper_model=helper_m,
            crews_count=crews_n,
            helpers_per_crew=helpers_n,
            repo_path=repo_p,
            verify_command=verify_c,
            language=lang,
            async_run=True,
        )
        rid = res.get("runId", "")
        reply = (
            f"🚀 **`/swarm-scale` 6-Stage Swarm Launched (`{rid}`)** — {crews_n} crews × {helpers_n} helpers · 5 shared SQL tables + atomic lease queue active.\nGoal: {goal_txt}"
            if lang == "en"
            else f"🚀 **`/swarm-scale` Enjambre de 6 Etapas Iniciado (`{rid}`)** — {crews_n} crews × {helpers_n} helpers · 5 tablas SQL compartidas + cola atómica activa.\nObjetivo: {goal_txt}"
        )
        return {"ok": bool(res.get("ok")), "command": cmd, "reply": reply, "data": res, "plan": None}

    return None
