"""ANDROMEDA OS — Persistent Multi-Agent Parallel Swarm Queue (SQLite WAL).

Provides:
- SQLite WAL persistence at ~/.andromeda/swarm_queue.db
- Safe parallel ThreadPoolExecutor scaled to available RAM
- Per-worker RAM safety guard (waits briefly if free RAM < 512 MB)
- Automatic retries with exponential backoff (max_retries=2 by default)
- Startup recovery of stale `running` tasks -> `retrying`
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable

ANDROMEDA_DIR = Path.home() / ".andromeda"
QUEUE_DB_PATH = ANDROMEDA_DIR / "swarm_queue.db"
_Q_LOCK = threading.Lock()
_RECOVERED = False


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _avail_ram_mb() -> int:
    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        try:
            for line in meminfo.read_text(encoding="utf-8", errors="ignore").splitlines():
                if line.startswith("MemAvailable:"):
                    parts = line.split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        return int(parts[1]) // 1024
        except Exception:
            pass
    try:
        import psutil  # type: ignore

        return int(psutil.virtual_memory().available // (1024 * 1024))
    except Exception:
        return 4096


def _conn() -> sqlite3.Connection:
    ANDROMEDA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(QUEUE_DB_PATH), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS swarm_jobs (
            job_id TEXT PRIMARY KEY,
            kind TEXT NOT NULL,
            title TEXT NOT NULL,
            status TEXT NOT NULL,
            max_workers INTEGER NOT NULL,
            ram_limit_mb INTEGER NOT NULL,
            summary_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS swarm_tasks (
            task_id TEXT PRIMARY KEY,
            job_id TEXT NOT NULL,
            role_name TEXT NOT NULL,
            status TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,
            max_retries INTEGER NOT NULL DEFAULT 2,
            worker_id TEXT NOT NULL DEFAULT '',
            ram_mb_at_start INTEGER NOT NULL DEFAULT 0,
            latency_ms INTEGER NOT NULL DEFAULT 0,
            payload_json TEXT NOT NULL DEFAULT '{}',
            result_json TEXT NOT NULL DEFAULT '{}',
            error TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL
        )
        """
    )
    return conn


def _recover_stale() -> None:
    global _RECOVERED
    if _RECOVERED:
        return
    with _Q_LOCK:
        if _RECOVERED:
            return
        try:
            with _conn() as conn:
                now = _now_iso()
                conn.execute(
                    "UPDATE swarm_tasks SET status='retrying', updated_at=? WHERE status='running'",
                    (now,),
                )
                conn.execute(
                    "UPDATE swarm_jobs SET status='interrupted', updated_at=? WHERE status='running'",
                    (now,),
                )
                conn.commit()
        except Exception:
            pass
        _RECOVERED = True


def _update_task(task_id: str, **fields: Any) -> None:
    fields["updated_at"] = _now_iso()
    cols = ", ".join(f"{k}=?" for k in fields)
    vals = list(fields.values()) + [task_id]
    with _Q_LOCK:
        try:
            with _conn() as conn:
                conn.execute(f"UPDATE swarm_tasks SET {cols} WHERE task_id=?", vals)
                conn.commit()
        except Exception:
            pass


def run_parallel_tasks(
    kind: str,
    title: str,
    tasks: list[dict[str, Any]],
    worker_fn: Callable[[dict[str, Any]], Any],
    job_id: str = "",
    max_workers: int = 4,
    max_retries: int = 2,
    ram_limit_mb: int = 1536,
    min_free_ram_mb: int = 512,
) -> dict[str, Any]:
    """Run independent agent tasks in parallel with SQLite queue persistence, RAM guard & retries."""
    _recover_stale()
    jid = job_id or f"sw_{uuid.uuid4().hex[:10]}"
    avail_mb = _avail_ram_mb()
    safe_workers = max(1, min(int(max_workers or 4), len(tasks) or 1, max(2, avail_mb // 2048)))
    now = _now_iso()

    task_records: list[tuple[str, str, dict[str, Any]]] = []
    with _Q_LOCK:
        with _conn() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO swarm_jobs
                (job_id, kind, title, status, max_workers, ram_limit_mb, summary_json, created_at, updated_at)
                VALUES (?, ?, ?, 'running', ?, ?, '{}', ?, ?)
                """,
                (jid, kind, title[:200], safe_workers, int(ram_limit_mb), now, now),
            )
            for idx, t in enumerate(tasks, start=1):
                tid = f"{jid}_t{idx}"
                rname = str(t.get("role") or t.get("name") or t.get("pillar") or f"task-{idx}")[:120]
                task_records.append((tid, rname, t))
                conn.execute(
                    """
                    INSERT OR REPLACE INTO swarm_tasks
                    (task_id, job_id, role_name, status, attempts, max_retries, payload_json, updated_at)
                    VALUES (?, ?, ?, 'queued', 0, ?, ?, ?)
                    """,
                    (tid, jid, rname, int(max_retries), json.dumps(t, ensure_ascii=False, default=str)[:8000], now),
                )
            conn.commit()

    results_by_role: dict[str, Any] = {}
    task_summaries: list[dict[str, Any]] = []
    t_job_start = time.monotonic()

    def _run_one(tid: str, rname: str, payload: dict[str, Any]) -> dict[str, Any]:
        worker_id = f"w-{threading.get_ident() % 10000}"
        last_err = ""
        for attempt in range(1, max_retries + 2):
            # RAM safety guard: wait briefly if available RAM dips below safety floor
            waited = 0
            while _avail_ram_mb() < min_free_ram_mb and waited < 10:
                time.sleep(0.5)
                waited += 1
            ram_now = _avail_ram_mb()
            _update_task(
                tid,
                status="running" if attempt == 1 else "retrying",
                attempts=attempt,
                worker_id=worker_id,
                ram_mb_at_start=ram_now,
            )
            t0 = time.monotonic()
            try:
                out = worker_fn(payload)
                ms = int((time.monotonic() - t0) * 1000)
                if isinstance(out, dict) and out.get("ok") is False and attempt <= max_retries:
                    last_err = str(out.get("error") or "task returned ok=False")
                    time.sleep(0.6 * attempt)
                    continue
                _update_task(
                    tid,
                    status="completed",
                    latency_ms=ms,
                    result_json=json.dumps(out, ensure_ascii=False, default=str)[:12000],
                    error="",
                )
                return {
                    "taskId": tid,
                    "role": rname,
                    "status": "completed",
                    "attempts": attempt,
                    "latencyMs": ms,
                    "ramMbAtStart": ram_now,
                    "output": out,
                }
            except Exception as exc:
                last_err = str(exc)
                ms = int((time.monotonic() - t0) * 1000)
                _update_task(tid, status="retrying" if attempt <= max_retries else "failed", latency_ms=ms, error=last_err[:500])
                if attempt <= max_retries:
                    time.sleep(0.6 * attempt)
                    continue
                return {
                    "taskId": tid,
                    "role": rname,
                    "status": "failed",
                    "attempts": attempt,
                    "latencyMs": ms,
                    "ramMbAtStart": ram_now,
                    "error": last_err,
                }
        return {"taskId": tid, "role": rname, "status": "failed", "attempts": max_retries + 1, "error": last_err}

    with ThreadPoolExecutor(max_workers=safe_workers) as pool:
        futs = {pool.submit(_run_one, tid, rname, payload): (tid, rname) for tid, rname, payload in task_records}
        for fut in as_completed(futs):
            rec = fut.result()
            task_summaries.append(rec)
            if rec["status"] == "completed":
                results_by_role[rec["role"]] = rec.get("output")

    total_ms = int((time.monotonic() - t_job_start) * 1000)
    completed = sum(1 for x in task_summaries if x["status"] == "completed")
    failed = sum(1 for x in task_summaries if x["status"] == "failed")
    total_retries = sum(max(0, int(x.get("attempts", 1)) - 1) for x in task_summaries)
    job_status = "completed" if failed == 0 else ("partial" if completed > 0 else "failed")

    summary = {
        "jobId": jid,
        "kind": kind,
        "status": job_status,
        "workers": safe_workers,
        "ramLimitMb": int(ram_limit_mb),
        "totalTasks": len(task_records),
        "completed": completed,
        "failed": failed,
        "retries": total_retries,
        "totalLatencyMs": total_ms,
    }
    with _Q_LOCK:
        try:
            with _conn() as conn:
                conn.execute(
                    "UPDATE swarm_jobs SET status=?, summary_json=?, updated_at=? WHERE job_id=?",
                    (job_status, json.dumps(summary, ensure_ascii=False), _now_iso(), jid),
                )
                conn.commit()
        except Exception:
            pass

    return {
        "ok": failed == 0 or completed > 0,
        "jobId": jid,
        "summary": summary,
        "tasks": task_summaries,
        "resultsByRole": results_by_role,
    }


def get_swarm_queue_status(limit: int = 20) -> dict[str, Any]:
    _recover_stale()
    with _Q_LOCK:
        try:
            with _conn() as conn:
                jobs_rows = conn.execute(
                    "SELECT * FROM swarm_jobs ORDER BY created_at DESC LIMIT ?",
                    (max(1, min(100, int(limit))),),
                ).fetchall()
                jobs = []
                for jr in jobs_rows:
                    trows = conn.execute(
                        "SELECT task_id, role_name, status, attempts, max_retries, worker_id, ram_mb_at_start, latency_ms, error, updated_at FROM swarm_tasks WHERE job_id=? ORDER BY task_id",
                        (jr["job_id"],),
                    ).fetchall()
                    try:
                        summary = json.loads(jr["summary_json"] or "{}")
                    except Exception:
                        summary = {}
                    jobs.append({
                        "jobId": jr["job_id"],
                        "kind": jr["kind"],
                        "title": jr["title"],
                        "status": jr["status"],
                        "maxWorkers": jr["max_workers"],
                        "ramLimitMb": jr["ram_limit_mb"],
                        "summary": summary,
                        "createdAt": jr["created_at"],
                        "updatedAt": jr["updated_at"],
                        "tasks": [dict(tr) for tr in trows],
                    })
                return {
                    "ok": True,
                    "dbPath": str(QUEUE_DB_PATH),
                    "availableRamMb": _avail_ram_mb(),
                    "jobsCount": len(jobs),
                    "jobs": jobs,
                }
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
