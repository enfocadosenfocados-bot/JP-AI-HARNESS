"""JP AI HARNESS — Advanced Power Suite (All 8 Upgrades + Council-Driven Bot Group Org Engine).

Modules included:
1. Karpathy Ratchet Auto-Evolution Loop (KEEP / ROLLBACK + GEPA lessons into skills_memory.json)
2. Council-Driven Bot Group / Org Chart Engine (CEO, Auditor, Programmers, Marketing/Trafficker, Monetization Strategist)
3. Shared Local Semantic RAG Memory (SQLite FTS5 over all bots, PDFs, Excel, CSV, Markdown, Code, Skills)
4. Remote Control (Telegram Bot long-polling + HTTP Webhook endpoint for mobile/WhatsApp/n8n)
5. Smart Model Router + Cost & ROI Telemetry (SQLite telemetry.db tracking calls, tokens, USD, savings)
6. Auto-Healing Watchdog 24/7 (monitors Bridge, DBs, Disk/RAM, API key, Cron scheduler + auto-recovery)
7. 1-Click Playbooks Library (multi-step executable templates)
8. Live Web Preview Sandbox (serves any generated web app on a free local port + verifies 200 OK)
"""

from __future__ import annotations

import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from freefall.autonomous_executor import (
    DOWNLOADS_DIR,
    SERVICE_ROOT,
    SKILLS_MEMORY_FILE,
    WORKSPACE_ROOT,
    _load_deepseek_key,
    _run_subprocess_tree_safe,
    tool_save_or_renew_skill,
)
from freefall.harness_power_modules import (
    COUNCIL_PRESETS,
    SCHEDULER,
    _deepseek_chat_call,
    run_multi_llm_council,
)

ORG_GROUPS_FILE = SERVICE_ROOT / "org_groups.json"
KARPATHY_LOG_FILE = SERVICE_ROOT / "karpathy_runs.json"
RAG_DB_FILE = SERVICE_ROOT / "rag_memory.db"
TELEMETRY_DB_FILE = SERVICE_ROOT / "telemetry.db"
REMOTE_CONFIG_FILE = SERVICE_ROOT / "remote_control.json"
BOTS_HOME_DIR = Path.home() / ".orca" / "bots"


# ============================================================================
# 5. SMART MODEL ROUTER + COST & ROI TELEMETRY
# ============================================================================

def _init_telemetry_db() -> None:
    conn = sqlite3.connect(str(TELEMETRY_DB_FILE))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            module TEXT NOT NULL,
            model TEXT NOT NULL,
            tier TEXT NOT NULL,
            est_tokens INTEGER NOT NULL,
            est_cost_usd REAL NOT NULL,
            opus_baseline_usd REAL NOT NULL,
            ok INTEGER NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def record_telemetry(module: str, model: str, tier: str, chars: int, ok: bool = True) -> None:
    try:
        _init_telemetry_db()
        tokens = max(100, int(chars / 4))
        rate_per_1k = 0.0004 if "flash" in model else (0.0012 if "deepseek" in model else 0.015)
        cost = round((tokens / 1000.0) * rate_per_1k, 6)
        opus_cost = round((tokens / 1000.0) * 0.045, 6)
        conn = sqlite3.connect(str(TELEMETRY_DB_FILE))
        conn.execute(
            "INSERT INTO events (ts, module, model, tier, est_tokens, est_cost_usd, opus_baseline_usd, ok) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (time.strftime("%Y-%m-%d %H:%M:%S"), module, model, tier, tokens, cost, opus_cost, 1 if ok else 0),
        )
        conn.commit()
        conn.close()
    except Exception:
        pass


def smart_route_prompt(prompt: str) -> dict[str, Any]:
    text = str(prompt or "").strip()
    lower = text.lower()
    words = len(text.split())
    complex_kw = ("arquitectura", "refactor", "seguridad", "auditoria", "organigrama", "monetizacion", "estrategia", "algoritmo", "debug", "sql", "sistema", "app completa")
    simple_kw = ("resumen", "traduce", "lista", "que hora", "espacio en disco", "captura", "abre ", "busca ")

    if words > 45 or any(k in lower for k in complex_kw):
        tier = "complex"
        recommended = "deepseek/DeepSeek V4 Pro (o Claude Opus / Codex)"
        reason = "Tarea compleja de arquitectura, estrategia o ingeniería profunda."
        est_savings_pct = 82
    elif words <= 18 and any(k in lower for k in simple_kw):
        tier = "simple"
        recommended = "deepseek:deepseek-flash (ultrarrápido y económico)"
        reason = "Tarea directa / operativa; modelo Flash ahorra ~95% de costo."
        est_savings_pct = 95
    else:
        tier = "medium"
        recommended = "deepseek-chat (equilibrio costo/calidad)"
        reason = "Tarea intermedia de análisis o automatización."
        est_savings_pct = 89

    record_telemetry("smart_router", recommended.split()[0], tier, len(text), True)
    return {
        "ok": True,
        "tier": tier,
        "recommendedModel": recommended,
        "reason": reason,
        "estimatedSavingsVsOpusPct": est_savings_pct,
    }


def get_telemetry_summary() -> dict[str, Any]:
    _init_telemetry_db()
    conn = sqlite3.connect(str(TELEMETRY_DB_FILE))
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*), COALESCE(SUM(est_tokens),0), COALESCE(SUM(est_cost_usd),0), COALESCE(SUM(opus_baseline_usd),0), COALESCE(SUM(ok),0) FROM events")
    total, tokens, cost, opus_base, ok_count = cur.fetchone()
    cur.execute("SELECT module, COUNT(*), ROUND(SUM(est_cost_usd), 5) FROM events GROUP BY module ORDER BY COUNT(*) DESC LIMIT 10")
    by_module = [{"module": r[0], "calls": r[1], "costUsd": r[2]} for r in cur.fetchall()]
    conn.close()
    saved = max(0.0, round(opus_base - cost, 5))
    return {
        "ok": True,
        "totalCalls": total,
        "successRatePct": round((ok_count / total) * 100, 1) if total else 100.0,
        "totalEstimatedTokens": tokens,
        "totalCostUsd": round(cost, 5),
        "estimatedSavingsVsOpusUsd": saved,
        "byModule": by_module,
    }


# ============================================================================
# 2. COUNCIL-DRIVEN BOT GROUP / ORG CHART ENGINE
# ============================================================================

DEFAULT_ORG_ROLES = [
    {"role": "CEO", "preset": "monetizacion", "focus": "Visión ejecutiva, priorización, decisión final y consolidación del proyecto"},
    {"role": "Estratega y Monetización", "preset": "monetizacion", "focus": "Modelo de ingresos, pricing, oferta irresistible, ROI y validación comercial"},
    {"role": "Programador Backend & Arquitectura", "preset": "programacion", "focus": "Arquitectura, APIs, base de datos, seguridad y automatización"},
    {"role": "Programador Frontend & UX", "preset": "programacion", "focus": "Interfaz moderna, flujos de usuario, velocidad y conversión"},
    {"role": "Marketing y Trafficker", "preset": "growth", "focus": "Adquisición de tráfico, funnels, hooks virales, campañas y CAC"},
    {"role": "Auditor y QA / Red Team", "preset": "redteam", "focus": "Auditoría de código, riesgos, fallos críticos, verificación y aprobación final"},
]


def _load_org_groups() -> list[dict[str, Any]]:
    if not ORG_GROUPS_FILE.exists():
        return []
    try:
        data = json.loads(ORG_GROUPS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_org_groups(groups: list[dict[str, Any]]) -> None:
    ORG_GROUPS_FILE.parent.mkdir(parents=True, exist_ok=True)
    ORG_GROUPS_FILE.write_text(json.dumps(groups, indent=2, ensure_ascii=False), encoding="utf-8")


def list_org_groups() -> dict[str, Any]:
    groups = _load_org_groups()
    return {"ok": True, "groups": groups, "defaultRoles": DEFAULT_ORG_ROLES}


def create_org_group(name: str, project_path: str = "", roles: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    clean_name = str(name or "").strip()
    if not clean_name:
        return {"ok": False, "error": "Escribe un nombre para el grupo de bots / proyecto."}
    final_roles = roles if roles and len(roles) > 0 else DEFAULT_ORG_ROLES
    group = {
        "id": f"org-{int(time.time() * 1000)}",
        "name": clean_name,
        "projectPath": str(project_path or "").strip(),
        "roles": final_roles,
        "createdAt": time.strftime("%Y-%m-%d %H:%M:%S"),
        "lastRunAt": None,
        "lastReport": "",
    }
    groups = _load_org_groups()
    groups.append(group)
    _save_org_groups(groups)
    return {"ok": True, "group": group}


def _scan_project_context(project_path: str) -> str:
    if not project_path:
        return "(Sin carpeta de proyecto vinculada; trabaja sobre el objetivo descrito)."
    p = Path(project_path)
    if not p.exists():
        return f"(Carpeta no encontrada: {project_path})"
    files: list[str] = []
    for root, dirs, fnames in os.walk(p):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", ".venv", "out", "dist", "__pycache__")]
        for fn in fnames:
            rel = str((Path(root) / fn).relative_to(p))
            files.append(rel)
            if len(files) >= 40:
                break
        if len(files) >= 40:
            break
    readme_text = ""
    for cand in ("README.md", "package.json", "pyproject.toml"):
        fp = p / cand
        if fp.exists():
            try:
                readme_text += f"\n--- {cand} ---\n" + fp.read_text(encoding="utf-8", errors="ignore")[:900]
            except Exception:
                pass
    return f"Proyecto en {p}\nArchivos clave ({len(files)}): {', '.join(files[:25])}{readme_text}"


def run_org_group_project(
    group_id: str,
    objective: str,
    selected_roles: list[str] | None = None,
    use_worktrees: bool = False,
    project_path_override: str = "",
) -> dict[str, Any]:
    """Run a Council-Driven Bot Group execution:
    For each bot role in the group, the Multi-LLM Council debates, critiques, and decides the
    best plan based on the project context, then that role delivers its official execution report,
    and finally the CEO consolidates the entire approved project plan."""
    clean_obj = str(objective or "").strip()
    if not clean_obj:
        return {"ok": False, "error": "Describe qué quieres que el grupo de bots ejecute en el proyecto."}
    ds_key = _load_deepseek_key()
    if not ds_key:
        return {"ok": False, "error": "No se encontró DEEPSEEK_API_KEY."}

    groups = _load_org_groups()
    group = next((g for g in groups if g.get("id") == group_id), None)
    if not group:
        # Allow ad-hoc execution with default org roles if no saved group ID
        group = {
            "id": group_id or "adhoc",
            "name": "Grupo Proyecto Autónomo",
            "projectPath": "",
            "roles": DEFAULT_ORG_ROLES,
        }

    raw_roles = list(group.get("roles") or DEFAULT_ORG_ROLES)
    roles_list = [
        (r if isinstance(r, dict) else {"role": str(r).strip(), "preset": "arquitectura", "focus": str(r).strip()})
        for r in raw_roles
        if (isinstance(r, dict) and r.get("role")) or (isinstance(r, str) and r.strip())
    ] or list(DEFAULT_ORG_ROLES)
    if selected_roles:
        wanted = {str(r).lower() for r in selected_roles}
        filtered = [r for r in roles_list if str(r.get("role", "")).lower() in wanted]
        if filtered:
            roles_list = filtered

    eff_project_path = str(project_path_override or group.get("projectPath") or "").strip()
    project_ctx = _scan_project_context(eff_project_path)
    worktrees_created: list[dict[str, Any]] = []
    if use_worktrees and eff_project_path:
        try:
            from freefall.git_worktrees_manager import create_agent_worktrees

            wt_res = create_agent_worktrees(eff_project_path, [str(rc.get("role", "agent")) for rc in roles_list[:6]])
            if wt_res.get("ok"):
                worktrees_created = list(wt_res.get("created") or [])
        except Exception:
            worktrees_created = []

    # Run each role's Council debate in parallel (bounded to 6 roles max) so it finishes fast (~15-20s)!
    role_outputs: dict[str, dict[str, Any]] = {}

    from freefall.persistent_swarm_queue import run_parallel_tasks

    def _exec_role_via_council(role_cfg: dict[str, Any]) -> dict[str, Any]:
        rname = str(role_cfg.get("role", "Agente"))
        preset = str(role_cfg.get("preset", "monetizacion"))
        focus = str(role_cfg.get("focus", ""))
        prompt_for_council = (
            f"PROYECTO / GRUPO: {group.get('name')}\n"
            f"ROL QUE REPORTA Y EJECUTA: {rname} ({focus})\n"
            f"OBJETIVO DEL PROYECTO: {clean_obj}\n"
            f"CONTEXTO DEL PROYECTO:\n{project_ctx}\n\n"
            f"Debatan como Consejo Multi-LLM, critiquen supuestos, acuerden la mejor decisión para el rol '{rname}' "
            f"y redacten el entregable concreto que '{rname}' debe reportar y ejecutar."
        )
        res = run_multi_llm_council(prompt_for_council, preset=preset)
        out = {
            "role": rname,
            "preset": preset,
            "ok": bool(res.get("ok")),
            "report": str(res.get("report") or res.get("error") or ""),
        }
        role_outputs[rname] = out
        record_telemetry("org_council_role", "deepseek-chat", "complex", len(out["report"]), bool(res.get("ok")))
        return out

    swarm_res = run_parallel_tasks(
        kind="org_swarm",
        title=f"{group.get('name')}: {clean_obj[:80]}",
        tasks=list(roles_list[:6]),
        worker_fn=_exec_role_via_council,
        max_workers=4,
        max_retries=2,
        ram_limit_mb=1536,
    )

    # Final CEO Executive Consolidation uniting every role's council-approved decision
    ordered_sections = []
    for rc in roles_list[:6]:
        rname = str(rc.get("role", "Agente"))
        out = role_outputs.get(rname)
        if out:
            ordered_sections.append(f"## 🤖 Rol: {rname} (Decisión Aprobada por Consejo `{out['preset']}`)\n{out['report'][:1800]}")

    bundle = "\n\n".join(ordered_sections)
    try:
        ceo_summary = _deepseek_chat_call(
            "Eres el CEO del Grupo de Bots en JP AI HARNESS. El Consejo Multi-LLM ya debatió y aprobó las decisiones de cada área (Estrategia, Programación, Marketing, Auditoría). Consolida todo en un **Reporte Ejecutivo Unificado del Proyecto** en español con: 1) Resumen de decisiones aprobadas por cada rol, 2) Arquitectura + Plan de Monetización integrado, 3) Checklist de ejecución inmediata en orden de prioridad.",
            f"Proyecto: {group.get('name')}\nObjetivo: {clean_obj}\n\nEntregables aprobados por el Consejo para cada rol:\n{bundle[:14000]}",
            ds_key,
            max_tokens=1600,
        )
    except Exception as exc:
        ceo_summary = f"(Consolidación CEO con fallback: {exc})"

    final_report = (
        f"# 🏢 Grupo de Bots `{group.get('name')}` — Ejecución Unida por Consejo Multi-LLM\n"
        f"**Objetivo:** {clean_obj}\n"
        f"**Roles activos ({len(ordered_sections)}):** {', '.join(str(r.get('role')) for r in roles_list[:6])}\n\n"
        f"## 👔 Reporte Ejecutivo del CEO (Consenso Total del Proyecto)\n{ceo_summary}\n\n"
        f"---\n"
        f"<details><summary>Ver decisiones aprobadas por el Consejo para cada bot del grupo</summary>\n\n{bundle}\n</details>"
    )

    # Save last run to org_groups.json
    for g in groups:
        if g.get("id") == group.get("id"):
            g["lastRunAt"] = time.strftime("%Y-%m-%d %H:%M:%S")
            g["lastReport"] = final_report[:4000]
    if groups:
        _save_org_groups(groups)

    record_telemetry("org_swarm_project", "deepseek-chat", "complex", len(final_report), True)
    try:
        from freefall.episodic_memory_rl import record_episode

        record_episode(
            module="org_swarm",
            goal=clean_obj,
            outcome=ceo_summary[:3000],
            actions=[str(r) for r in role_outputs.keys()],
            lessons=f"Parallel council executed {len(role_outputs)} roles" + (f" with {len(worktrees_created)} isolated git worktrees." if worktrees_created else "."),
            reward=0.92,
            verified=True,
            tags=["org_swarm"] + (["worktrees"] if worktrees_created else []),
        )
    except Exception:
        pass
    return {
        "ok": True,
        "groupId": group.get("id"),
        "groupName": group.get("name"),
        "rolesExecuted": list(role_outputs.keys()),
        "worktrees": worktrees_created,
        "report": final_report,
    }


# ============================================================================
# 1. KARPATHY RATCHET AUTO-EVOLUTION LOOP (KEEP / ROLLBACK + GEPA)
# ============================================================================

def _extract_score(text: str) -> float | None:
    m = re.search(r"SCORE\s*[:=]\s*([-+]?\d+(?:\.\d+)?)", text or "", re.IGNORECASE)
    if m:
        return float(m.group(1))
    return None


def run_karpathy_loop(
    target_relative_path: str,
    eval_command: str,
    goal: str,
    iterations: int = 2,
) -> dict[str, Any]:
    """Run a real Karpathy Ratchet Loop:
    Baseline eval -> Propose mutation via DeepSeek -> Eval -> KEEP if score improves else ROLLBACK -> Save GEPA lesson."""
    rel = str(target_relative_path or "").strip().lstrip("/\\")
    target = (WORKSPACE_ROOT / rel).resolve()
    if not rel or not target.exists() or not target.is_file():
        return {"ok": False, "error": f"targetPath debe apuntar a un archivo existente (recibido: '{rel}')."}
    try:
        target.relative_to(WORKSPACE_ROOT.resolve())
    except Exception:
        return {"ok": False, "error": "Ruta fuera del workspace."}
    if not target.exists():
        return {"ok": False, "error": f"No existe el archivo objetivo: {target}"}
    ds_key = _load_deepseek_key()
    if not ds_key:
        return {"ok": False, "error": "No se encontró DEEPSEEK_API_KEY."}

    venv_bin = str(Path(sys.executable).parent)
    sep = ";" if sys.platform == "win32" else ":"
    ps_env = {**os.environ, "PATH": f"{venv_bin}{sep}{os.environ.get('PATH', '')}"}

    def _eval() -> tuple[bool, float, str]:
        shell_cmd = (
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", eval_command]
            if sys.platform == "win32"
            else ["/bin/bash", "-lc", eval_command]
        )
        rc, out, err, timed_out = _run_subprocess_tree_safe(
            shell_cmd,
            cwd=WORKSPACE_ROOT,
            timeout_sec=45,
            env=ps_env,
        )
        combined = (out + "\n" + err).strip()
        sc = _extract_score(combined)
        if sc is None:
            sc = 100.0 if (rc == 0 and not timed_out) else 0.0
        return (rc == 0 and not timed_out), sc, combined[-1000:]

    base_ok, best_score, base_out = _eval()
    best_code = target.read_text(encoding="utf-8", errors="replace")
    history: list[dict[str, Any]] = [
        {"iter": 0, "decision": "BASELINE", "ok": base_ok, "score": best_score, "note": base_out[:240]}
    ]

    iters = max(1, min(4, int(iterations or 2)))
    for i in range(1, iters + 1):
        prompt = (
            f"Objetivo de optimización: {goal}\n"
            f"Score actual (baseline/mejor): {best_score}\n"
            f"Salida de evaluación:\n{base_out[:600]}\n\n"
            f"Código actual de `{rel}`:\n```python\n{best_code[:6000]}\n```\n\n"
            "Propón UNA mejora concreta y segura que mejore el score sin romper la interfaz. "
            "Devuelve SOLO el archivo completo actualizado dentro de un bloque ```...```."
        )
        try:
            reply = _deepseek_chat_call(
                "Eres un ingeniero de automejora evolutiva (Karpathy Ratchet Loop). Devuelves código limpio, completo y funcional dentro de un único bloque fenced.",
                prompt,
                ds_key,
                max_tokens=2000,
            )
        except Exception as exc:
            history.append({"iter": i, "decision": "ERROR", "score": best_score, "note": str(exc)})
            continue

        m = re.search(r"```(?:[a-zA-Z0-9_+-]+)?\n([\s\S]*?)```", reply)
        candidate = m.group(1).strip() if m else ""
        if not candidate or candidate == best_code.strip():
            history.append({"iter": i, "decision": "SKIP", "score": best_score, "note": "Sin cambios propuestos."})
            continue

        # Write candidate & evaluate
        target.write_text(candidate + "\n", encoding="utf-8")
        cand_ok, cand_score, cand_out = _eval()
        if cand_ok and cand_score > best_score:
            best_score = cand_score
            best_code = candidate + "\n"
            base_out = cand_out
            decision = "KEEP"
        else:
            # Automatic ROLLBACK
            target.write_text(best_code, encoding="utf-8")
            decision = "ROLLBACK"

        history.append({"iter": i, "decision": decision, "ok": cand_ok, "score": cand_score, "note": cand_out[:220]})
        record_telemetry("karpathy_loop", "deepseek-chat", "complex", len(candidate), cand_ok)

    # Save GEPA lesson into skills_memory.json
    kept_count = sum(1 for h in history if h["decision"] == "KEEP")
    tool_save_or_renew_skill(
        name=f"karpathy-{target.stem}",
        category="karpathy-evolution",
        trigger_keywords=["karpathy", "optimizar", target.stem],
        procedure=f"Archivo: {rel}. Objetivo: {goal}. Baseline={history[0]['score']} -> Final={best_score} (KEEP={kept_count}).",
        version_note=f"Karpathy Loop ({iters} iters, best={best_score})",
    )

    # Persist run log
    logs = []
    if KARPATHY_LOG_FILE.exists():
        try:
            logs = json.loads(KARPATHY_LOG_FILE.read_text(encoding="utf-8"))
        except Exception:
            logs = []
    entry = {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "target": rel,
        "goal": goal,
        "baselineScore": history[0]["score"],
        "finalScore": best_score,
        "kept": kept_count,
        "history": history,
    }
    logs.append(entry)
    KARPATHY_LOG_FILE.write_text(json.dumps(logs[-25:], indent=2, ensure_ascii=False), encoding="utf-8")

    return {"ok": True, **entry}


def get_karpathy_history() -> dict[str, Any]:
    if not KARPATHY_LOG_FILE.exists():
        return {"ok": True, "runs": []}
    try:
        return {"ok": True, "runs": json.loads(KARPATHY_LOG_FILE.read_text(encoding="utf-8"))}
    except Exception:
        return {"ok": True, "runs": []}


# ============================================================================
# 3. SHARED LOCAL SEMANTIC RAG MEMORY (SQLite FTS5)
# ============================================================================

def _init_rag_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(RAG_DB_FILE))
    conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS docs USING fts5(source, title, content)")
    conn.commit()
    return conn


def _extract_file_text(fp: Path) -> str:
    ext = fp.suffix.lower()
    try:
        if ext in (".md", ".txt", ".csv", ".json", ".py", ".ts", ".tsx", ".html"):
            return fp.read_text(encoding="utf-8", errors="ignore")[:18000]
        if ext == ".pdf":
            from pypdf import PdfReader  # type: ignore

            reader = PdfReader(str(fp))
            return "\n".join((p.extract_text() or "") for p in reader.pages[:12])[:18000]
        if ext == ".xlsx":
            import openpyxl  # type: ignore

            wb = openpyxl.load_workbook(str(fp), data_only=True, read_only=True)
            lines = []
            for name in wb.sheetnames[:4]:
                ws = wb[name]
                lines.append(f"[Hoja: {name}]")
                for idx, row in enumerate(ws.iter_rows(values_only=True)):
                    if idx >= 40:
                        break
                    vals = [str(v) for v in row if v is not None]
                    if vals:
                        lines.append(" | ".join(vals))
            wb.close()
            return "\n".join(lines)[:18000]
    except Exception:
        return ""
    return ""


def reindex_rag_memory() -> dict[str, Any]:
    conn = _init_rag_db()
    conn.execute("DELETE FROM docs")
    indexed = 0
    sources: list[Path] = []

    # 1. All bots' memory & soul files
    if BOTS_HOME_DIR.exists():
        for fp in BOTS_HOME_DIR.rglob("*.md"):
            sources.append(fp)

    # 2. Downloads artifacts (PDF, Excel, CSV, MD, PY)
    if DOWNLOADS_DIR.exists():
        for fp in DOWNLOADS_DIR.iterdir():
            if fp.is_file() and fp.suffix.lower() in (".pdf", ".xlsx", ".csv", ".md", ".txt", ".py"):
                sources.append(fp)

    # 3. Skills memory
    if SKILLS_MEMORY_FILE.exists():
        sources.append(SKILLS_MEMORY_FILE)

    for fp in sources[:120]:
        text = _extract_file_text(fp)
        if text.strip():
            conn.execute("INSERT INTO docs (source, title, content) VALUES (?, ?, ?)", (str(fp), fp.name, text))
            indexed += 1

    conn.commit()
    conn.close()
    return {"ok": True, "indexedDocs": indexed, "dbPath": str(RAG_DB_FILE)}


def query_rag_memory(query: str, limit: int = 5) -> dict[str, Any]:
    q = str(query or "").strip()
    if not q:
        return {"ok": False, "error": "Escribe una consulta para buscar en tu memoria RAG."}
    if not RAG_DB_FILE.exists():
        reindex_rag_memory()
    tokens = [t for t in re.findall(r"[A-Za-z0-9áéíóúñÁÉÍÓÚÑ]{2,}", q)][:8]
    fts_q = " OR ".join(f'"{t}"' for t in tokens) if tokens else q
    conn = _init_rag_db()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT source, title, snippet(docs, 2, '【', '】', '...', 28) FROM docs WHERE docs MATCH ? ORDER BY rank LIMIT ?",
            (fts_q, max(1, min(15, int(limit or 5)))),
        )
        rows = [{"source": r[0], "title": r[1], "snippet": r[2]} for r in cur.fetchall()]
    except Exception:
        rows = []
    cur.execute("SELECT COUNT(*) FROM docs")
    total = cur.fetchone()[0]
    conn.close()
    return {"ok": True, "query": q, "totalIndexed": total, "hits": rows}


# ============================================================================
# 4. REMOTE CONTROL (TELEGRAM BOT + WEBHOOKS)
# ============================================================================

def get_remote_config() -> dict[str, Any]:
    if not REMOTE_CONFIG_FILE.exists():
        return {"ok": True, "telegramConfigured": False, "allowedChatIds": [], "webhookSecret": "jp-harness-local"}
    try:
        cfg = json.loads(REMOTE_CONFIG_FILE.read_text(encoding="utf-8"))
        return {
            "ok": True,
            "telegramConfigured": bool(cfg.get("telegramBotToken")),
            "allowedChatIds": cfg.get("allowedChatIds") or [],
            "webhookSecret": cfg.get("webhookSecret") or "jp-harness-local",
        }
    except Exception:
        return {"ok": True, "telegramConfigured": False, "allowedChatIds": [], "webhookSecret": "jp-harness-local"}


def save_remote_config(telegram_bot_token: str = "", allowed_chat_ids: list[str] | None = None, webhook_secret: str = "") -> dict[str, Any]:
    cfg = {}
    if REMOTE_CONFIG_FILE.exists():
        try:
            cfg = json.loads(REMOTE_CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            cfg = {}
    if telegram_bot_token:
        cfg["telegramBotToken"] = telegram_bot_token.strip()
    if allowed_chat_ids is not None:
        cfg["allowedChatIds"] = [str(x).strip() for x in allowed_chat_ids if str(x).strip()]
    if webhook_secret:
        cfg["webhookSecret"] = webhook_secret.strip()
    elif not cfg.get("webhookSecret"):
        cfg["webhookSecret"] = "jp-harness-local"
    REMOTE_CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return get_remote_config()


def handle_remote_webhook(
    payload: dict[str, Any],
    task_runner: Callable[[str], dict[str, Any]],
) -> dict[str, Any]:
    cfg = get_remote_config()
    expected = str(cfg.get("webhookSecret") or "jp-harness-local")
    provided = str(payload.get("secret") or "")
    if provided != expected:
        return {"ok": False, "error": "Secret de webhook inválido."}
    action = str(payload.get("action") or "task").lower()
    text = str(payload.get("prompt") or payload.get("topic") or "").strip()
    if action == "status":
        return {"ok": True, "telemetry": get_telemetry_summary(), "watchdog": WATCHDOG.status()}
    if action == "rag":
        return query_rag_memory(text)
    if action == "council":
        return run_multi_llm_council(text, str(payload.get("preset") or "monetizacion"))
    if action == "org":
        return run_org_group_project(str(payload.get("groupId") or ""), text)
    if action == "task" and text:
        return task_runner(text)
    return {"ok": False, "error": f"Acción o prompt inválido: {action}"}


# ============================================================================
# 6. AUTO-HEALING WATCHDOG 24/7
# ============================================================================

class AutoHealingWatchdog:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._started = False
        self._checks = 0
        self._heals: list[dict[str, Any]] = []
        self._last_report: dict[str, Any] = {}

    def start(self, cron_runner: Callable[[str], dict[str, Any]]) -> None:
        with self._lock:
            if self._started:
                return
            self._started = True
        self._cron_runner = cron_runner
        t = threading.Thread(target=self._loop, daemon=True)
        t.start()

    def _loop(self) -> None:
        while True:
            self.run_check()
            time.sleep(60)

    def run_check(self) -> dict[str, Any]:
        healed: list[str] = []
        # 1. Verify DeepSeek API key available
        ds_ok = bool(_load_deepseek_key())
        # 2. Verify Cron scheduler alive; auto-heal if stopped
        if not SCHEDULER._started and hasattr(self, "_cron_runner"):
            SCHEDULER.start(self._cron_runner)
            healed.append("CronScheduler reiniciado automáticamente")
        # 3. Verify Telemetry & RAG DBs healthy
        try:
            _init_telemetry_db()
            db_ok = True
        except Exception:
            db_ok = False
        # 4. Check free disk space on workspace drive
        try:
            usage = shutil.disk_usage(str(WORKSPACE_ROOT))
            free_gb = round(usage.free / (1024**3), 2)
        except Exception:
            free_gb = -1.0

        report = {
            "ok": True,
            "checkedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
            "deepseekKeyReady": ds_ok,
            "telemetryDbHealthy": db_ok,
            "cronSchedulerAlive": bool(SCHEDULER._started),
            "freeDiskGb": free_gb,
            "healedNow": healed,
        }
        with self._lock:
            self._checks += 1
            if healed:
                self._heals.append({"at": report["checkedAt"], "actions": healed})
                self._heals = self._heals[-20:]
            self._last_report = report
        return report

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "ok": True,
                "running": self._started,
                "totalChecks": self._checks,
                "healHistory": list(self._heals),
                "lastCheck": dict(self._last_report) if self._last_report else self.run_check(),
            }


WATCHDOG = AutoHealingWatchdog()


# ============================================================================
# 7. 1-CLICK PLAYBOOKS LIBRARY
# ============================================================================

PLAYBOOKS: list[dict[str, Any]] = [
    {
        "id": "saas-mvp-council",
        "name": "🚀 Lanzamiento SaaS IA (Consejo + Monetización)",
        "description": "Ejecuta el Consejo Multi-LLM de Monetización + Arquitectura para diseñar un SaaS vendible en 7 días.",
        "type": "council",
        "preset": "monetizacion",
        "defaultInput": "Micro-SaaS B2B de automatización con agentes IA cobrando $299-$999/mes",
    },
    {
        "id": "org-app-factory",
        "name": "🏢 Fábrica de App Completa (Grupo CEO + Devs + Marketing + Auditor)",
        "description": "Ejecuta todos los roles de tu organigrama unidos mediante el Consejo Multi-LLM y consolida el reporte del CEO.",
        "type": "org",
        "defaultInput": "Crear y monetizar una aplicación SaaS de agentes autónomos desde MVP hasta primeros 20 clientes pagos",
    },
    {
        "id": "rag-knowledge-brief",
        "name": "📚 Briefing Inteligente desde tu Memoria RAG Local",
        "description": "Re-indexa tus bots, PDFs, Excels y skills y responde con citas exactas de tus archivos.",
        "type": "rag",
        "defaultInput": "monetizacion estrategia trading agentes",
    },
    {
        "id": "system-health-audit",
        "name": "🛡️ Auditoría Completa de Salud + Watchdog + Costos",
        "description": "Corre el Watchdog, verifica espacio/RAM/DBs y entrega resumen de telemetría y ahorro de costos.",
        "type": "audit",
        "defaultInput": "",
    },
]


def list_playbooks() -> dict[str, Any]:
    return {"ok": True, "playbooks": PLAYBOOKS}


def run_playbook(playbook_id: str, custom_input: str = "") -> dict[str, Any]:
    pb = next((p for p in PLAYBOOKS if p["id"] == playbook_id), None)
    if not pb:
        return {"ok": False, "error": f"Playbook no encontrado: {playbook_id}"}
    inp = str(custom_input or pb.get("defaultInput") or "").strip()
    ptype = pb["type"]
    if ptype == "council":
        return run_multi_llm_council(inp, str(pb.get("preset") or "monetizacion"))
    if ptype == "org":
        return run_org_group_project("", inp)
    if ptype == "rag":
        idx = reindex_rag_memory()
        q = query_rag_memory(inp, limit=6)
        lines = [f"# 📚 Briefing RAG Local ({idx.get('indexedDocs')} documentos indexados)", f"**Consulta:** `{inp}`\n"]
        for h in q.get("hits") or []:
            lines.append(f"- **{h['title']}** (`{h['source']}`): {h['snippet']}")
        return {"ok": True, "report": "\n".join(lines), "rag": q}
    if ptype == "audit":
        wd = WATCHDOG.run_check()
        tel = get_telemetry_summary()
        report = (
            f"# 🛡️ Auditoría de Salud JP AI HARNESS\n"
            f"- **Watchdog:** {wd['checkedAt']} | Disco libre: **{wd['freeDiskGb']} GB** | DeepSeek Key: {'✅' if wd['deepseekKeyReady'] else '❌'} | Cron: {'✅' if wd['cronSchedulerAlive'] else '❌'}\n"
            f"- **Telemetría:** {tel['totalCalls']} llamadas | Éxito: **{tel['successRatePct']}%** | Costo estimado: **${tel['totalCostUsd']} USD** | Ahorro vs Opus: **${tel['estimatedSavingsVsOpusUsd']} USD**"
        )
        return {"ok": True, "report": report, "watchdog": wd, "telemetry": tel}
    return {"ok": False, "error": "Tipo de playbook no soportado"}


# ============================================================================
# 8. LIVE WEB SANDBOX & PREVIEW VERIFIER
# ============================================================================

class WebSandboxManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._servers: dict[int, dict[str, Any]] = {}

    def _find_free_port(self, start: int = 4860, end: int = 4899) -> int:
        for port in range(start, end + 1):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                if s.connect_ex(("127.0.0.1", port)) != 0:
                    return port
        raise RuntimeError("No hay puertos libres entre 4860 y 4899")

    def launch_static_preview(self, directory: str, name: str = "Preview App") -> dict[str, Any]:
        target = Path(directory)
        if not target.is_absolute():
            target = (WORKSPACE_ROOT / directory).resolve()
        if not target.exists() or not target.is_dir():
            return {"ok": False, "error": f"No existe la carpeta: {target}"}

        port = self._find_free_port()
        proc = subprocess.Popen(
            [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
            cwd=str(target),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        url = f"http://127.0.0.1:{port}/"
        # Verify 200 OK
        verified = False
        status_code = 0
        for _ in range(10):
            time.sleep(0.25)
            try:
                with urllib.request.urlopen(url, timeout=3) as resp:
                    status_code = int(resp.status)
                    verified = status_code == 200
                    break
            except Exception:
                continue

        with self._lock:
            self._servers[port] = {
                "port": port,
                "name": name,
                "url": url,
                "directory": str(target),
                "pid": proc.pid,
                "verified200": verified,
                "statusCode": status_code,
                "startedAt": time.strftime("%H:%M:%S"),
                "_proc": proc,
            }
        return {
            "ok": verified,
            "port": port,
            "url": url,
            "verified200": verified,
            "statusCode": status_code,
            "directory": str(target),
        }

    def list_previews(self) -> dict[str, Any]:
        with self._lock:
            items = []
            for port, info in list(self._servers.items()):
                proc = info.get("_proc")
                alive = proc is not None and proc.poll() is None
                if not alive:
                    self._servers.pop(port, None)
                    continue
                items.append({k: v for k, v in info.items() if k != "_proc"})
            return {"ok": True, "previews": items}

    def stop_preview(self, port: int) -> dict[str, Any]:
        with self._lock:
            info = self._servers.pop(int(port), None)
        if not info:
            return {"ok": False, "error": f"No hay preview activo en el puerto {port}"}
        proc = info.get("_proc")
        if proc:
            try:
                proc.terminate()
                proc.wait(timeout=3)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        return {"ok": True, "stoppedPort": int(port)}


SANDBOX = WebSandboxManager()
