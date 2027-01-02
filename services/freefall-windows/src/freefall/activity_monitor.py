from __future__ import annotations

import json
import os
import shutil
import socket
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_BRIDGE_STARTED_AT = time.time()


def _parse_iso_epoch(raw: Any) -> float | None:
    s = str(raw or "").strip()
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except Exception:
        return None


def _norm_status(raw: Any) -> str:
    s = str(raw or "").strip().lower()
    if s in ("running", "in_progress", "active", "pulling", "downloading", "pending"):
        return "running"
    if s in ("recording",):
        return "recording"
    if s in ("paused_hitl", "waiting_hitl", "hitl", "paused"):
        return "waiting_hitl"
    if s in ("queued",):
        return "queued"
    if s in ("completed", "done", "ok", "success", "passed"):
        return "completed"
    if s in ("cancelled", "canceled", "stopped"):
        return "cancelled"
    if s in ("error", "failed", "fail"):
        return "error"
    return s or "completed"


def _is_active(status: str) -> bool:
    return status in ("running", "recording", "waiting_hitl", "queued")


def _read_system_telemetry() -> dict[str, Any]:
    load_1m = 0.0
    load_5m = 0.0
    mem_used_gb = 0.0
    mem_total_gb = 0.0
    mem_pct = 0.0
    try:
        if hasattr(os, "getloadavg"):
            l1, l5, _ = os.getloadavg()
            load_1m = round(float(l1), 2)
            load_5m = round(float(l5), 2)
    except Exception:
        pass
    try:
        meminfo = Path("/proc/meminfo")
        if meminfo.exists():
            vals: dict[str, int] = {}
            for line in meminfo.read_text(encoding="utf-8", errors="ignore").splitlines():
                parts = line.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    vals[parts[0].rstrip(":")] = int(parts[1])
            total_kb = vals.get("MemTotal", 0)
            avail_kb = vals.get("MemAvailable", vals.get("MemFree", 0))
            if total_kb > 0:
                used_kb = max(0, total_kb - avail_kb)
                mem_total_gb = round(total_kb / (1024 * 1024), 1)
                mem_used_gb = round(used_kb / (1024 * 1024), 1)
                mem_pct = round((used_kb / total_kb) * 100.0, 1)
    except Exception:
        pass

    active_model = ""
    try:
        from freefall.openmodel_manager import get_selected_model
        active_model = str(get_selected_model() or "")
    except Exception:
        pass

    lean_ctx = False
    try:
        lean_ctx = bool(shutil.which("lean-ctx")) or (Path.home() / ".local" / "bin" / "lean-ctx").exists()
    except Exception:
        pass

    return {
        "hostname": socket.gethostname(),
        "cpuCount": os.cpu_count() or 1,
        "load1m": load_1m,
        "load5m": load_5m,
        "memUsedGb": mem_used_gb,
        "memTotalGb": mem_total_gb,
        "memPercent": mem_pct,
        "uptimeSeconds": int(max(0, time.time() - _BRIDGE_STARTED_AT)),
        "activeModel": active_model,
        "leanCtxEnabled": lean_ctx,
        "tenantSlug": os.environ.get("ANDROMEDA_TENANT_SLUG", ""),
    }


def _collect_skill_refreshes(tasks: list[dict[str, Any]]) -> None:
    try:
        from freefall.super_company_builder import list_refresh_jobs
        for j in list_refresh_jobs(10):
            st = _norm_status(j.get("status"))
            skills = j.get("refreshedSkills") or []
            tasks.append({
                "id": str(j.get("jobId") or ""),
                "module": "skill-refresh",
                "moduleLabel": "Auto-Mejora Skills",
                "title": str(j.get("groupName") or j.get("scheduleId") or "Super Empresa"),
                "status": st,
                "progress": int(j.get("progress") or (100 if not _is_active(st) else 5)),
                "phase": str(j.get("phase") or ""),
                "elapsedSeconds": int(j.get("elapsedSeconds") or 0),
                "etaSeconds": int(j.get("etaSeconds") or 0),
                "logs": list(j.get("logs") or [])[-5:],
                "summary": f"{len(skills)} skill(s) actualizadas" if skills else ("; ".join((j.get("errors") or [])[:1]) or str(j.get("phase") or "")),
                "createdAt": str(j.get("createdAt") or ""),
                "finishedAt": str(j.get("finishedAt") or ""),
                "tabTarget": "super-company",
                "meta": {
                    "scheduleId": j.get("scheduleId"),
                    "currentPillar": j.get("currentPillar"),
                    "totalPillars": j.get("totalPillars"),
                    "refreshedSkills": skills,
                },
            })
    except Exception:
        pass


def _collect_super_companies(tasks: list[dict[str, Any]]) -> None:
    try:
        from freefall.super_company_builder import list_super_company_jobs
        for j in list_super_company_jobs(6):
            st = _norm_status(j.get("status"))
            res = j.get("result") or {}
            title = str(res.get("groupName") or j.get("companyName") or j.get("goal") or "Super Empresa")[:64]
            bc = int(res.get("botCount") or 0)
            sc = len(res.get("skills") or [])
            summary = f"{bc} bots · {sc} skills" if (bc or sc) else str(j.get("phase") or "")
            tasks.append({
                "id": str(j.get("jobId") or ""),
                "module": "super-company",
                "moduleLabel": "Super Empresa",
                "title": title,
                "status": st,
                "progress": int(j.get("progress") or (100 if not _is_active(st) else 5)),
                "phase": str(j.get("phase") or ("Completada" if st == "completed" else "")),
                "elapsedSeconds": int(j.get("elapsedSeconds") or 0),
                "etaSeconds": int(j.get("etaSeconds") or 0),
                "logs": list(j.get("logs") or [])[-4:],
                "summary": summary,
                "createdAt": str(j.get("createdAt") or ""),
                "finishedAt": str(j.get("finishedAt") or j.get("createdAt") or ""),
                "tabTarget": "super-company",
            })
    except Exception:
        pass


def _collect_research_lab(tasks: list[dict[str, Any]]) -> None:
    seen: set[str] = set()
    try:
        from freefall import research_investigation_lab as rl
        lock = getattr(rl, "_JOBS_LOCK", None)
        if lock:
            with lock:
                raw_jobs = [dict(v) for v in list(getattr(rl, "_JOBS", {}).values())]
        else:
            raw_jobs = [dict(v) for v in list(getattr(rl, "_JOBS", {}).values())]
        for j in raw_jobs:
            jid = str(j.get("jobId") or "")
            if jid:
                seen.add(jid)
            st = _norm_status(j.get("status"))
            elapsed = int(j.get("elapsedSeconds") or 0)
            if st == "running" and j.get("_startedMono"):
                elapsed = int(round(max(0.1, time.monotonic() - float(j["_startedMono"]))))
            tasks.append({
                "id": jid,
                "module": "research-lab",
                "moduleLabel": "Research Lab",
                "title": str(j.get("labName") or j.get("topic") or "Investigación")[:64],
                "status": st,
                "progress": int(j.get("progress") or (100 if not _is_active(st) else 10)),
                "phase": str(j.get("phase") or ""),
                "elapsedSeconds": elapsed,
                "etaSeconds": int(j.get("etaSeconds") or 0),
                "logs": list(j.get("logs") or [])[-4:],
                "summary": str(j.get("phase") or f"{len((j.get('result') or {}).get('skills') or [])} skills"),
                "createdAt": str(j.get("createdAt") or ""),
                "finishedAt": str(j.get("finishedAt") or ""),
                "tabTarget": "research-lab",
            })
    except Exception:
        pass

    try:
        from freefall.research_investigation_lab import list_research_labs
        for lab in (list_research_labs().get("labs") or [])[:4]:
            lid = str(lab.get("labId") or "")
            if not lid or lid in seen:
                continue
            tasks.append({
                "id": lid,
                "module": "research-lab",
                "moduleLabel": "Research Lab",
                "title": str(lab.get("labName") or lab.get("topic") or lid)[:64],
                "status": "completed",
                "progress": 100,
                "phase": "Investigación lista",
                "elapsedSeconds": 0,
                "etaSeconds": 0,
                "logs": [],
                "summary": f"{lab.get('papersCount', 0)} papers · {lab.get('skillsCount', 0)} skills",
                "createdAt": str(lab.get("updatedAt") or ""),
                "finishedAt": str(lab.get("updatedAt") or ""),
                "tabTarget": "research-lab",
            })
    except Exception:
        pass


def _collect_cyber_lab(tasks: list[dict[str, Any]]) -> None:
    try:
        from freefall import cybersecurity_lab as cl
        lock = getattr(cl, "_JOBS_LOCK", None)
        if lock:
            with lock:
                raw_jobs = [dict(v) for v in list(getattr(cl, "_JOBS", {}).values())]
        else:
            raw_jobs = [dict(v) for v in list(getattr(cl, "_JOBS", {}).values())]
        for j in raw_jobs:
            st = _norm_status(j.get("status"))
            tasks.append({
                "id": str(j.get("jobId") or ""),
                "module": "cyber-lab",
                "moduleLabel": "Cyber Lab",
                "title": str(j.get("teamName") or j.get("goal") or "Equipo Seguridad")[:64],
                "status": st,
                "progress": int(j.get("progress") or (100 if not _is_active(st) else 10)),
                "phase": str(j.get("phase") or ""),
                "elapsedSeconds": int(j.get("elapsedSeconds") or 0),
                "etaSeconds": int(j.get("etaSeconds") or 0),
                "logs": list(j.get("logs") or [])[-4:],
                "summary": str(j.get("phase") or ""),
                "createdAt": str(j.get("createdAt") or ""),
                "finishedAt": str(j.get("finishedAt") or ""),
                "tabTarget": "cybersecurity-lab",
            })
    except Exception:
        pass


def _collect_massive_swarms(tasks: list[dict[str, Any]]) -> None:
    try:
        from freefall.massive_swarm_harness import list_massive_swarms
        for r in (list_massive_swarms(limit=6).get("runs") or []):
            st = _norm_status(r.get("status"))
            total = max(1, int(r.get("total_subtasks") or 1))
            done = int(r.get("landed_subtasks") or r.get("completed_subtasks") or 0)
            pct = 100 if st == "completed" else min(98, int(round((done / total) * 100)))
            tasks.append({
                "id": str(r.get("run_id") or r.get("id") or ""),
                "module": "massive-swarm",
                "moduleLabel": "Swarm 6-Etapas",
                "title": str(r.get("title") or r.get("goal") or "Swarm")[:64],
                "status": st,
                "progress": pct,
                "phase": str(r.get("stage") or r.get("status") or ""),
                "elapsedSeconds": 0,
                "etaSeconds": 0,
                "logs": [],
                "summary": f"{done}/{total} subtareas landed",
                "createdAt": str(r.get("created_at") or ""),
                "finishedAt": str(r.get("updated_at") or ""),
                "tabTarget": "org-swarm",
            })
    except Exception:
        pass


def _collect_teach_tasks(tasks: list[dict[str, Any]]) -> None:
    try:
        from freefall.teach_task_engine import RUNS_FILE, get_teach_status
        st_info = get_teach_status()
        if st_info.get("recording") and st_info.get("session"):
            sess = st_info["session"]
            steps = sess.get("steps") or []
            tasks.append({
                "id": str(sess.get("sessionId") or "teach-live"),
                "module": "teach-task",
                "moduleLabel": "Grabar y Enseñar",
                "title": str(sess.get("name") or "Grabación activa"),
                "status": "recording",
                "progress": min(95, max(15, len(steps) * 15)),
                "phase": f"Grabando en vivo · {len(steps)} paso(s) capturado(s)",
                "elapsedSeconds": int(sess.get("elapsedSeconds") or 0),
                "etaSeconds": 0,
                "logs": [f"Paso {i+1}: {s.get('type', 'step')} {s.get('label', '')}" for i, s in enumerate(steps[-4:])],
                "summary": f"{len(steps)} paso(s) grabados",
                "createdAt": str(sess.get("startedAt") or ""),
                "finishedAt": "",
                "tabTarget": "setup-auto",
            })
        for pr in (st_info.get("pausedRuns") or [])[:4]:
            tasks.append({
                "id": str(pr.get("runId") or ""),
                "module": "teach-task",
                "moduleLabel": "Teach-a-Task HITL",
                "title": str(pr.get("taskSlug") or "Tarea pausada"),
                "status": "waiting_hitl",
                "progress": 50,
                "phase": f"Requiere aprobación humana: {pr.get('hitlReason') or 'revisión'}",
                "elapsedSeconds": 0,
                "etaSeconds": 0,
                "logs": [],
                "summary": str(pr.get("hitlReason") or "Esperando confirmación"),
                "createdAt": "",
                "finishedAt": "",
                "tabTarget": "setup-auto",
            })
        if Path(RUNS_FILE).exists():
            raw = json.loads(Path(RUNS_FILE).read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                recent_runs = sorted(raw.values(), key=lambda x: str(x.get("finishedAt") or x.get("startedAt") or ""), reverse=True)[:4]
                for rr in recent_runs:
                    rst = _norm_status(rr.get("status"))
                    if rst == "waiting_hitl":
                        continue
                    tasks.append({
                        "id": str(rr.get("runId") or ""),
                        "module": "teach-task",
                        "moduleLabel": "Teach-a-Task",
                        "title": str(rr.get("taskSlug") or "Automatización"),
                        "status": rst,
                        "progress": 100 if not _is_active(rst) else 50,
                        "phase": f"{rr.get('passedSteps', 0)}/{rr.get('totalSteps', 0)} pasos ok",
                        "elapsedSeconds": 0,
                        "etaSeconds": 0,
                        "logs": [],
                        "summary": str(rr.get("error") or f"{rr.get('passedSteps', 0)}/{rr.get('totalSteps', 0)} pasos OK"),
                        "createdAt": str(rr.get("startedAt") or ""),
                        "finishedAt": str(rr.get("finishedAt") or ""),
                        "tabTarget": "setup-auto",
                    })
    except Exception:
        pass


def _collect_ollama_pulls(tasks: list[dict[str, Any]]) -> None:
    try:
        from freefall.openmodel_manager import get_pull_status
        downloads = (get_pull_status().get("downloads") or {})
        for model_name, d in downloads.items():
            st = _norm_status(d.get("status"))
            pct = int(d.get("progress") or d.get("percent") or (100 if st == "completed" else 5))
            tasks.append({
                "id": f"pull-{model_name}",
                "module": "ollama-pull",
                "moduleLabel": "Descarga Modelo",
                "title": str(model_name),
                "status": st,
                "progress": pct,
                "phase": str(d.get("phase") or d.get("detail") or f"{pct}%"),
                "elapsedSeconds": int(d.get("elapsedSeconds") or 0),
                "etaSeconds": int(d.get("etaSeconds") or 0),
                "logs": [],
                "summary": str(d.get("error") or d.get("detail") or f"{pct}%"),
                "createdAt": str(d.get("startedAt") or ""),
                "finishedAt": str(d.get("finishedAt") or ""),
                "tabTarget": "openmodel-ollama",
            })
    except Exception:
        pass


def _collect_setup_sessions(tasks: list[dict[str, Any]]) -> None:
    try:
        from freefall import setup_automator as sa
        lock = getattr(sa, "_SESSIONS_LOCK", None)
        if lock:
            with lock:
                sessions = [dict(v) for v in list(getattr(sa, "_SESSIONS", {}).values())]
        else:
            sessions = [dict(v) for v in list(getattr(sa, "_SESSIONS", {}).values())]
        for s in sessions[-4:]:
            st = _norm_status(s.get("status"))
            tasks.append({
                "id": str(s.get("sessionId") or s.get("id") or ""),
                "module": "setup-auto",
                "moduleLabel": "Setup Navegador",
                "title": str(s.get("companyName") or s.get("goal") or "Setup Guiado")[:64],
                "status": st,
                "progress": int(s.get("progress") or (100 if not _is_active(st) else 30)),
                "phase": str(s.get("currentStep") or s.get("status") or ""),
                "elapsedSeconds": 0,
                "etaSeconds": 0,
                "logs": list(s.get("logs") or [])[-3:],
                "summary": str(s.get("status") or ""),
                "createdAt": str(s.get("createdAt") or ""),
                "finishedAt": str(s.get("finishedAt") or ""),
                "tabTarget": "setup-auto",
            })
    except Exception:
        pass


def _collect_schedules() -> list[dict[str, Any]]:
    now = time.time()
    out: list[dict[str, Any]] = []
    try:
        from freefall.super_company_builder import list_company_refresh_schedules
        for s in list_company_refresh_schedules():
            next_ep = s.get("nextRunEpoch")
            if next_ep is None:
                next_ep = _parse_iso_epoch(s.get("nextRunAt"))
            eta = int(max(0, float(next_ep) - now)) if next_ep is not None else 0
            last_skills = list(s.get("lastRefreshedSkills") or [])
            out.append({
                "id": f"sc-{s.get('id')}",
                "scheduleId": str(s.get("id") or ""),
                "kind": "skill-refresh",
                "kindLabel": "Auto-Mejora Skills",
                "name": str(s.get("groupName") or s.get("id") or ""),
                "intervalHours": int(s.get("intervalHours") or 72),
                "runsCount": int(s.get("runsCount") or 0),
                "lastRunAt": str(s.get("lastRunAt") or ""),
                "nextRunAt": str(s.get("nextRunAt") or ""),
                "etaUntilRunSeconds": eta,
                "lastStatus": str(s.get("lastStatus") or "scheduled"),
                "lastSkillsCount": len(last_skills),
                "lastRefreshedSkills": last_skills,
                "tabTarget": "super-company",
            })
    except Exception:
        pass

    try:
        from freefall.teach_task_engine import list_teach_tasks
        for t in (list_teach_tasks().get("tasks") or []):
            if not t.get("scheduleEnabled"):
                continue
            out.append({
                "id": f"tt-{t.get('id')}",
                "scheduleId": str(t.get("id") or ""),
                "kind": "teach-task",
                "kindLabel": "Teach-a-Task 24/7",
                "name": str(t.get("name") or t.get("slug") or ""),
                "intervalHours": round(float(t.get("scheduleMinutes") or 60) / 60.0, 1),
                "runsCount": int(t.get("runsCount") or 0),
                "lastRunAt": str(t.get("lastRunAt") or ""),
                "nextRunAt": str(t.get("nextRunAt") or ""),
                "etaUntilRunSeconds": int(max(0, (_parse_iso_epoch(t.get("nextRunAt")) or now) - now)),
                "lastStatus": "scheduled",
                "lastSkillsCount": 0,
                "lastRefreshedSkills": [],
                "tabTarget": "setup-auto",
            })
    except Exception:
        pass

    try:
        from freefall.harness_power_modules import SCHEDULER
        for c_item in (SCHEDULER.list_schedules().get("schedules") or []):
            out.append({
                "id": f"cron-{c_item.get('id')}",
                "scheduleId": str(c_item.get("id") or ""),
                "kind": "cron",
                "kindLabel": "Cron 24/7",
                "name": str(c_item.get("name") or c_item.get("prompt") or "Cron")[:48],
                "intervalHours": round(float(c_item.get("intervalMinutes") or 60) / 60.0, 1),
                "runsCount": int(c_item.get("runsCount") or 0),
                "lastRunAt": str(c_item.get("lastRunAt") or ""),
                "nextRunAt": str(c_item.get("nextRunAt") or ""),
                "etaUntilRunSeconds": 0,
                "lastStatus": "scheduled" if c_item.get("enabled", True) else "paused",
                "lastSkillsCount": 0,
                "lastRefreshedSkills": [],
                "tabTarget": "cron",
            })
    except Exception:
        pass

    out.sort(key=lambda x: int(x.get("etaUntilRunSeconds") or 999999999))
    return out


def get_live_activity() -> dict[str, Any]:
    all_tasks: list[dict[str, Any]] = []
    _collect_skill_refreshes(all_tasks)
    _collect_super_companies(all_tasks)
    _collect_research_lab(all_tasks)
    _collect_cyber_lab(all_tasks)
    _collect_massive_swarms(all_tasks)
    _collect_teach_tasks(all_tasks)
    _collect_ollama_pulls(all_tasks)
    _collect_setup_sessions(all_tasks)

    active_tasks = [t for t in all_tasks if _is_active(str(t.get("status") or ""))]
    recent_tasks = [t for t in all_tasks if not _is_active(str(t.get("status") or ""))]

    active_tasks.sort(key=lambda x: (str(x.get("createdAt") or ""), int(x.get("progress") or 0)), reverse=True)
    recent_tasks.sort(key=lambda x: str(x.get("finishedAt") or x.get("createdAt") or ""), reverse=True)
    recent_tasks = recent_tasks[:12]

    schedules = _collect_schedules()
    system = _read_system_telemetry()

    active_count = len(active_tasks)
    overall_progress = int(round(sum(int(t.get("progress") or 0) for t in active_tasks) / active_count)) if active_count else 0
    max_eta = max((int(t.get("etaSeconds") or 0) for t in active_tasks), default=0)

    if active_count > 0:
        first = active_tasks[0]
        headline = f"{first.get('moduleLabel')}: {first.get('title')} ({first.get('progress', 0)}%)"
    else:
        headline = f"Sistema listo · {len(schedules)} tarea(s) programada(s) 24/7"

    return {
        "ok": True,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "activeCount": active_count,
        "overallProgress": overall_progress,
        "maxEtaSeconds": max_eta,
        "headline": headline,
        "activeTasks": active_tasks,
        "recentTasks": recent_tasks,
        "upcomingSchedules": schedules,
        "system": system,
    }
