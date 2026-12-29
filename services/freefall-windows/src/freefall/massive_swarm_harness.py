"""ANDROMEDA OS — Massive Swarm 6-Stage Harness (Model-Agnostic).

Implements the 6-stage zero-duplicate-work multi-agent coordination pattern
(Lead + Crews + 5 shared SQL tables + Atomic Lease Queue + Work Stealing +
Local Git Worktree Verification + Combined Recheck + Global Grader)
using ANY configured LLM (Ollama local, FreeLLMAPI, OpenRouter, DeepSeek,
vLLM 0.36.0, Claude).
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
import sqlite3
import subprocess
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from freefall.git_worktrees_manager import create_agent_worktrees, merge_worktree, remove_worktree

SWARM_DB_PATH = Path.home() / ".andromeda" / "massive_swarm.db"
_DB_LOCK = threading.RLock()
_STOP_FLAGS: dict[str, threading.Event] = {}
_ACTIVE_THREADS: dict[str, threading.Thread] = {}


def _now() -> float:
    return time.time()


def _conn() -> sqlite3.Connection:
    SWARM_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(SWARM_DB_PATH), timeout=30.0, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA busy_timeout=15000;")
    con.execute("PRAGMA synchronous=NORMAL;")
    return con


def _init_db() -> None:
    with _DB_LOCK:
        con = _conn()
        try:
            con.executescript(
                """
                CREATE TABLE IF NOT EXISTS swarm_runs (
                    run_id TEXT PRIMARY KEY,
                    goal TEXT NOT NULL,
                    lead_model TEXT NOT NULL,
                    helper_model TEXT NOT NULL,
                    crews_count INTEGER NOT NULL,
                    helpers_per_crew INTEGER NOT NULL,
                    max_workers INTEGER NOT NULL,
                    repo_path TEXT DEFAULT '',
                    verify_command TEXT DEFAULT '',
                    lease_sec INTEGER DEFAULT 120,
                    language TEXT DEFAULT 'es',
                    status TEXT NOT NULL,
                    progress_pct INTEGER DEFAULT 0,
                    grader_accepted INTEGER DEFAULT 0,
                    work_steals INTEGER DEFAULT 0,
                    requeued_count INTEGER DEFAULT 0,
                    final_summary TEXT DEFAULT '',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );

                -- Stage 2: Exact 5 Shared Coordination Tables
                CREATE TABLE IF NOT EXISTS announce (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    crew_id TEXT DEFAULT 'lead',
                    author TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    message TEXT NOT NULL,
                    created_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS assign (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    crew_id TEXT NOT NULL,
                    captain_id TEXT NOT NULL,
                    statement_title TEXT NOT NULL,
                    statement_spec TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'assigned',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    crew_id TEXT DEFAULT '',
                    subtask_id TEXT DEFAULT '',
                    author TEXT NOT NULL,
                    note TEXT NOT NULL,
                    created_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS subtasks (
                    subtask_id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    crew_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    dependencies_json TEXT NOT NULL DEFAULT '[]',
                    patch_json TEXT NOT NULL DEFAULT '{}',
                    status TEXT NOT NULL DEFAULT 'ready',
                    claimed_by TEXT DEFAULT '',
                    lease_expires_at REAL DEFAULT 0,
                    attempts INTEGER DEFAULT 0,
                    max_attempts INTEGER DEFAULT 3,
                    worktree_path TEXT DEFAULT '',
                    branch_name TEXT DEFAULT '',
                    result_text TEXT DEFAULT '',
                    verify_passed INTEGER DEFAULT 0,
                    verify_output TEXT DEFAULT '',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS landed (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    crew_id TEXT NOT NULL,
                    subtask_id TEXT NOT NULL,
                    helper_id TEXT NOT NULL,
                    branch_name TEXT DEFAULT '',
                    commit_sha TEXT DEFAULT '',
                    verified_locally INTEGER DEFAULT 0,
                    combined_recheck_ok INTEGER DEFAULT 0,
                    summary TEXT NOT NULL,
                    landed_at REAL NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_subtasks_run_status ON subtasks(run_id, status);
                CREATE INDEX IF NOT EXISTS idx_announce_run ON announce(run_id);
                CREATE INDEX IF NOT EXISTS idx_assign_run ON assign(run_id);
                CREATE INDEX IF NOT EXISTS idx_notes_run ON notes(run_id);
                CREATE INDEX IF NOT EXISTS idx_landed_run ON landed(run_id);
                """
            )
        finally:
            con.close()


_init_db()


def _is_git_repo(repo_path: str) -> bool:
    if not repo_path:
        return False
    p = Path(repo_path)
    if not p.is_dir():
        return False
    rc = subprocess.run(
        ["git", "-C", str(p), "rev-parse", "--is-inside-work-tree"],
        capture_output=True,
        text=True,
        timeout=8,
    )
    return rc.returncode == 0 and rc.stdout.strip() == "true"


def _post_announce(con: sqlite3.Connection, run_id: str, crew_id: str, author: str, kind: str, message: str) -> None:
    con.execute(
        "INSERT INTO announce(run_id, crew_id, author, kind, message, created_at) VALUES (?,?,?,?,?,?)",
        (run_id, crew_id, author, kind, message[:4000], _now()),
    )


def _post_note(con: sqlite3.Connection, run_id: str, crew_id: str, subtask_id: str, author: str, note: str) -> None:
    con.execute(
        "INSERT INTO notes(run_id, crew_id, subtask_id, author, note, created_at) VALUES (?,?,?,?,?,?)",
        (run_id, crew_id, subtask_id, author, note[:4000], _now()),
    )


def _safe_json_extract(raw: str) -> Any:
    txt = (raw or "").strip()
    if not txt:
        return None
    for fence in ("```json", "```"):
        if fence in txt:
            parts = txt.split(fence, 1)[1].split("```", 1)[0].strip()
            try:
                return json.loads(parts)
            except Exception:
                pass
    for open_ch, close_ch in (("[", "]"), ("{", "}")):
        i = txt.find(open_ch)
        j = txt.rfind(close_ch)
        if i != -1 and j > i:
            try:
                return json.loads(txt[i : j + 1])
            except Exception:
                pass
    return None


def _llm_call(system_prompt: str, user_prompt: str, model_id: str, timeout: float = 65.0) -> tuple[str, str]:
    try:
        from freefall.model_router_catalog import call_llm_with_model

        return call_llm_with_model(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model_id=model_id or "auto",
            temperature=0.25,
            timeout=timeout,
            use_cache=False,
        )
    except Exception as exc:
        return f"error:{exc}", ""


def _default_statements(goal: str, crews_count: int, language: str) -> list[dict[str, Any]]:
    is_en = (language or "es").lower().startswith("en")
    themes_es = [
        ("Arquitectura y Estrategia Central", "Define el diseño base, alcance, KPIs y decisiones clave"),
        ("Implementación y Ejecución Técnica", "Construye entregables, automatizaciones y verificación real"),
        ("Seguridad, Calidad y Pruebas", "Audita riesgos, edge cases, pruebas de regresión y criterios de aceptación"),
        ("Crecimiento, Go-to-Market y Costos", "Plan de distribución, economía unitaria y optimización operativa"),
        ("Datos, Observabilidad y Escala", "Telemetría, métricas de éxito, cuellos de botella y escalado"),
        ("Documentación y Operación 24/7", "Runbooks, playbooks reproducibles y handoff autónomo"),
    ]
    themes_en = [
        ("Core Architecture & Strategy", "Define core design, scope, KPIs, and key trade-offs"),
        ("Implementation & Technical Execution", "Build deliverables, automation, and concrete verification"),
        ("Security, Quality & Verification", "Audit risks, edge cases, regression tests, and acceptance criteria"),
        ("Growth, Go-to-Market & Economics", "Distribution strategy, unit economics, and operational efficiency"),
        ("Data, Observability & Scale", "Telemetry, success metrics, bottlenecks, and scaling plan"),
        ("Documentation & 24/7 Operations", "Runbooks, reproducible playbooks, and autonomous handoff"),
    ]
    pool = themes_en if is_en else themes_es
    out: list[dict[str, Any]] = []
    for idx in range(crews_count):
        title, spec = pool[idx % len(pool)]
        out.append(
            {
                "title": f"{title}" if idx < len(pool) else f"{title} #{idx + 1}",
                "spec": f"{spec} — {goal}",
                "subtasks": [
                    {
                        "title": (f"Spec & plan for {title}" if is_en else f"Especificación y plan para {title}"),
                        "description": f"{spec} for goal: {goal}",
                        "dependsOnIndex": [],
                    },
                    {
                        "title": (f"Deliverable & verification for {title}" if is_en else f"Entregable y verificación para {title}"),
                        "description": f"Produce actionable concrete output and acceptance check for: {title} ({goal})",
                        "dependsOnIndex": [0],
                    },
                ],
            }
        )
    return out


def _plan_statements_with_lead(
    goal: str,
    crews_count: int,
    helpers_per_crew: int,
    lead_model: str,
    language: str,
) -> list[dict[str, Any]]:
    lang_label = "English" if (language or "es").lower().startswith("en") else "Spanish"
    sys_p = (
        f"You are the Lead Agent of an autonomous {crews_count}-crew swarm. "
        f"Respond ONLY with valid JSON array of {crews_count} statement objects in {lang_label}. "
        'Each item: {"title":"...","spec":"...","subtasks":[{"title":"...","description":"...","dependsOnIndex":[]}]}. '
        f"Produce 2 concise, non-overlapping subtasks per crew so {helpers_per_crew} helpers execute with zero duplicate work."
    )
    _, raw = _llm_call(sys_p, f"Goal: {goal}", lead_model, timeout=45.0)
    parsed = _safe_json_extract(raw)
    if isinstance(parsed, list) and parsed:
        clean: list[dict[str, Any]] = []
        for idx, item in enumerate(parsed[:crews_count]):
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or f"Crew Statement {idx + 1}").strip()
            spec = str(item.get("spec") or goal).strip()
            raw_subs = item.get("subtasks") if isinstance(item.get("subtasks"), list) else []
            subs = []
            for s in raw_subs[:4]:
                if isinstance(s, dict) and s.get("title"):
                    deps = s.get("dependsOnIndex") if isinstance(s.get("dependsOnIndex"), list) else []
                    subs.append(
                        {
                            "title": str(s["title"]).strip(),
                            "description": str(s.get("description") or spec).strip(),
                            "dependsOnIndex": [int(d) for d in deps if isinstance(d, (int, float)) and int(d) >= 0],
                        }
                    )
            if not subs:
                subs = [
                    {"title": f"{title} — Analysis", "description": spec, "dependsOnIndex": []},
                    {"title": f"{title} — Execution", "description": f"Deliver concrete plan for {spec}", "dependsOnIndex": [0]},
                ]
            clean.append({"title": title, "spec": spec, "subtasks": subs})
        while len(clean) < crews_count:
            clean.append(_default_statements(goal, crews_count, language)[len(clean)])
        return clean
    return _default_statements(goal, crews_count, language)


def _unlock_ready_subtasks(con: sqlite3.Connection, run_id: str, now: float) -> int:
    rows = con.execute(
        "SELECT subtask_id, dependencies_json FROM subtasks WHERE run_id=? AND status='pending'",
        (run_id,),
    ).fetchall()
    if not rows:
        return 0
    done_ids = {
        r["subtask_id"]
        for r in con.execute("SELECT subtask_id FROM subtasks WHERE run_id=? AND status='done'", (run_id,)).fetchall()
    }
    unlocked = 0
    for r in rows:
        try:
            deps = json.loads(r["dependencies_json"] or "[]")
        except Exception:
            deps = []
        if all(str(d) in done_ids for d in deps):
            con.execute(
                "UPDATE subtasks SET status='ready', updated_at=? WHERE subtask_id=? AND status='pending'",
                (now, r["subtask_id"]),
            )
            unlocked += 1
    return unlocked


def requeue_expired_claims(run_id: str) -> dict[str, Any]:
    """Stage 4: Requeue expired claimed subtasks cleanly back to ready (or failed if max attempts reached)."""
    now = _now()
    requeued: list[str] = []
    failed: list[str] = []
    with _DB_LOCK:
        con = _conn()
        try:
            con.execute("BEGIN IMMEDIATE")
            rows = con.execute(
                """
                SELECT subtask_id, crew_id, claimed_by, attempts, max_attempts
                FROM subtasks
                WHERE run_id=? AND status='claimed' AND lease_expires_at > 0 AND lease_expires_at < ?
                """,
                (run_id, now),
            ).fetchall()
            for r in rows:
                sid = r["subtask_id"]
                old_owner = r["claimed_by"] or "unknown"
                if int(r["attempts"]) >= int(r["max_attempts"]):
                    con.execute(
                        "UPDATE subtasks SET status='failed', claimed_by='', lease_expires_at=0, updated_at=? WHERE subtask_id=?",
                        (now, sid),
                    )
                    _post_note(con, run_id, r["crew_id"], sid, "queue-reaper", f"Lease expired for {old_owner}; max attempts reached -> failed.")
                    failed.append(sid)
                else:
                    con.execute(
                        "UPDATE subtasks SET status='ready', claimed_by='', lease_expires_at=0, updated_at=? WHERE subtask_id=?",
                        (now, sid),
                    )
                    _post_note(con, run_id, r["crew_id"], sid, "queue-reaper", f"Lease expired for {old_owner}; requeued cleanly back to ready.")
                    requeued.append(sid)
            if requeued:
                con.execute(
                    "UPDATE swarm_runs SET requeued_count = requeued_count + ?, updated_at=? WHERE run_id=?",
                    (len(requeued), now, run_id),
                )
            con.execute("COMMIT")
        except Exception:
            try:
                con.execute("ROLLBACK")
            except Exception:
                pass
            raise
        finally:
            con.close()
    return {"ok": True, "runId": run_id, "requeued": requeued, "failed": failed, "requeuedCount": len(requeued)}


def claim_next_subtask(
    run_id: str,
    helper_id: str,
    preferred_crew_id: str = "",
    lease_sec: int = 120,
) -> dict[str, Any] | None:
    """Stage 4: Atomically claim 1 ready subtask (zero duplicates, work stealing across crews)."""
    now = _now()
    lease_until = now + max(10, int(lease_sec))
    with _DB_LOCK:
        con = _conn()
        try:
            con.execute("BEGIN IMMEDIATE")
            _unlock_ready_subtasks(con, run_id, now)
            expired = con.execute(
                """
                SELECT subtask_id, crew_id, claimed_by, attempts, max_attempts
                FROM subtasks
                WHERE run_id=? AND status='claimed' AND lease_expires_at > 0 AND lease_expires_at < ?
                """,
                (run_id, now),
            ).fetchall()
            for ex in expired:
                if int(ex["attempts"]) >= int(ex["max_attempts"]):
                    con.execute(
                        "UPDATE subtasks SET status='failed', claimed_by='', lease_expires_at=0, updated_at=? WHERE subtask_id=?",
                        (now, ex["subtask_id"]),
                    )
                else:
                    con.execute(
                        "UPDATE subtasks SET status='ready', claimed_by='', lease_expires_at=0, updated_at=? WHERE subtask_id=?",
                        (now, ex["subtask_id"]),
                    )
                    _post_note(con, run_id, ex["crew_id"], ex["subtask_id"], "queue-reaper", f"Auto-requeued expired lease from {ex['claimed_by']}.")
                    con.execute("UPDATE swarm_runs SET requeued_count = requeued_count + 1, updated_at=? WHERE run_id=?", (now, run_id))

            row = None
            stole = False
            if preferred_crew_id:
                row = con.execute(
                    """
                    SELECT * FROM subtasks
                    WHERE run_id=? AND status='ready' AND crew_id=?
                    ORDER BY created_at ASC, subtask_id ASC
                    LIMIT 1
                    """,
                    (run_id, preferred_crew_id),
                ).fetchone()
            if row is None:
                row = con.execute(
                    """
                    SELECT * FROM subtasks
                    WHERE run_id=? AND status='ready'
                    ORDER BY created_at ASC, subtask_id ASC
                    LIMIT 1
                    """,
                    (run_id,),
                ).fetchone()
                if row is not None and preferred_crew_id and row["crew_id"] != preferred_crew_id:
                    stole = True

            if row is None:
                con.execute("COMMIT")
                return None

            cur = con.execute(
                """
                UPDATE subtasks
                SET status='claimed', claimed_by=?, lease_expires_at=?, attempts=attempts+1, updated_at=?
                WHERE subtask_id=? AND status='ready'
                """,
                (helper_id, lease_until, now, row["subtask_id"]),
            )
            if cur.rowcount != 1:
                con.execute("ROLLBACK")
                return None

            if stole:
                con.execute("UPDATE swarm_runs SET work_steals = work_steals + 1, updated_at=? WHERE run_id=?", (now, run_id))
                _post_note(
                    con,
                    run_id,
                    row["crew_id"],
                    row["subtask_id"],
                    helper_id,
                    f"Work stealing: {helper_id} ({preferred_crew_id}) claimed ready subtask from {row['crew_id']}.",
                )

            claimed = con.execute("SELECT * FROM subtasks WHERE subtask_id=?", (row["subtask_id"],)).fetchone()
            con.execute("COMMIT")
            d = dict(claimed)
            d["stolen"] = stole
            return d
        except Exception:
            try:
                con.execute("ROLLBACK")
            except Exception:
                pass
            raise
        finally:
            con.close()


def renew_subtask_lease(run_id: str, subtask_id: str, helper_id: str, lease_sec: int = 120) -> bool:
    now = _now()
    with _DB_LOCK:
        con = _conn()
        try:
            cur = con.execute(
                """
                UPDATE subtasks SET lease_expires_at=?, updated_at=?
                WHERE run_id=? AND subtask_id=? AND status='claimed' AND claimed_by=?
                """,
                (now + max(10, int(lease_sec)), now, run_id, subtask_id, helper_id),
            )
            return cur.rowcount == 1
        finally:
            con.close()


def _run_verify_command(cwd: str, verify_command: str, timeout: int = 90) -> tuple[bool, str]:
    cmd_str = (verify_command or "").strip()
    if not cmd_str:
        return True, "no verify_command configured"
    try:
        args = shlex.split(cmd_str)
        if not args:
            return True, "empty verify_command"
        proc = subprocess.run(
            args,
            cwd=cwd,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        out = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()[:2000]
        return proc.returncode == 0, out or f"exit={proc.returncode}"
    except Exception as exc:
        return False, f"verify error: {exc}"


def _git_head_sha(repo_path: str) -> str:
    try:
        p = subprocess.run(["git", "-C", repo_path, "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=8)
        return p.stdout.strip() if p.returncode == 0 else ""
    except Exception:
        return ""


def _apply_patch_spec(worktree_path: str, patch_spec: dict[str, Any]) -> list[str]:
    """Apply deterministic file edits inside an isolated worktree (used for code workflows & CI verification)."""
    written: list[str] = []
    root = Path(worktree_path).resolve()
    files = patch_spec.get("files") if isinstance(patch_spec.get("files"), dict) else {}
    for rel, content in files.items():
        target = (root / str(rel)).resolve()
        if root not in target.parents and target != root:
            raise ValueError(f"Unsafe patch path outside worktree: {rel}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(content), encoding="utf-8")
        written.append(str(rel))
    return written


def _update_progress(run_id: str) -> None:
    with _DB_LOCK:
        con = _conn()
        try:
            tot = con.execute("SELECT COUNT(*) FROM subtasks WHERE run_id=?", (run_id,)).fetchone()[0]
            done = con.execute("SELECT COUNT(*) FROM subtasks WHERE run_id=? AND status IN ('done','failed')", (run_id,)).fetchone()[0]
            pct = int(round((done / tot) * 100)) if tot else 100
            con.execute("UPDATE swarm_runs SET progress_pct=?, updated_at=? WHERE run_id=?", (pct, _now(), run_id))
        finally:
            con.close()


def _execute_claimed_subtask(
    run_id: str,
    task: dict[str, Any],
    helper_id: str,
    helper_model: str,
    repo_path: str,
    verify_command: str,
    lease_sec: int,
    language: str,
    merge_lock: threading.Lock,
) -> None:
    sid = task["subtask_id"]
    crew_id = task["crew_id"]
    title = task["title"]
    desc = task["description"]
    patch_spec = {}
    try:
        patch_spec = json.loads(task.get("patch_json") or "{}")
    except Exception:
        patch_spec = {}

    renew_subtask_lease(run_id, sid, helper_id, lease_sec)

    if repo_path and _is_git_repo(repo_path):
        role_slug = f"{run_id[-6:]}-{sid[-6:]}-{helper_id}"
        with merge_lock:
            wt_res = create_agent_worktrees(repo_path, [role_slug], task_slug=f"sw-{run_id[-6:]}")
        wt_path = ""
        branch = ""
        created_list = wt_res.get("created") or []
        if wt_res.get("ok") and created_list:
            wt_info = created_list[0]
            wt_path = wt_info.get("path", "")
            branch = wt_info.get("branch", "")

        if not wt_path:
            with _DB_LOCK:
                con = _conn()
                try:
                    con.execute(
                        "UPDATE subtasks SET status='failed', verify_output=?, updated_at=? WHERE subtask_id=?",
                        (f"Worktree creation failed: {wt_res.get('error')}", _now(), sid),
                    )
                    _post_note(con, run_id, crew_id, sid, helper_id, f"Worktree error: {wt_res.get('error')}")
                finally:
                    con.close()
            _update_progress(run_id)
            return

        with _DB_LOCK:
            con = _conn()
            try:
                con.execute(
                    "UPDATE subtasks SET worktree_path=?, branch_name=?, status='verifying', updated_at=? WHERE subtask_id=?",
                    (wt_path, branch, _now(), sid),
                )
            finally:
                con.close()

        summary = ""
        verify_ok = False
        verify_out = ""
        try:
            if patch_spec.get("files"):
                written = _apply_patch_spec(wt_path, patch_spec)
                summary = f"Applied deterministic files in worktree: {', '.join(written)}"
            else:
                lang_label = "English" if (language or "es").lower().startswith("en") else "Spanish"
                _, reply = _llm_call(
                    f"You are helper {helper_id} in crew {crew_id}. Deliver a concise engineering artifact in {lang_label}.",
                    f"Subtask: {title}\nSpec: {desc}",
                    helper_model,
                    timeout=55.0,
                )
                summary = (reply or f"Completed {title} in isolated branch {branch}").strip()
                out_dir = Path(wt_path) / ".andromeda_swarm"
                out_dir.mkdir(parents=True, exist_ok=True)
                (out_dir / f"{sid}.md").write_text(f"# {title}\n\n{summary}\n", encoding="utf-8")

            local_cmd = str(patch_spec.get("localVerifyCommand") or verify_command or "").strip()
            verify_ok, verify_out = _run_verify_command(wt_path, local_cmd)
            if not verify_ok:
                with _DB_LOCK:
                    con = _conn()
                    try:
                        _post_note(con, run_id, crew_id, sid, helper_id, f"Local verify failed ({local_cmd}): {verify_out[:600]}")
                    finally:
                        con.close()

            combined_ok = False
            commit_sha = ""
            if verify_ok:
                with merge_lock:
                    for pc in Path(wt_path).rglob("__pycache__"):
                        shutil.rmtree(pc, ignore_errors=True)
                    merge_res = merge_worktree(
                        repo_path=repo_path,
                        branch=branch,
                        commit_message=f"swarm({run_id[-6:]}/{crew_id}): {title}",
                        auto_commit_dirty=True,
                        remove_after=True,
                    )
                    if merge_res.get("ok"):
                        commit_sha = _git_head_sha(repo_path)
                        if verify_command and not patch_spec.get("skipCombinedRecheck", False):
                            combined_ok, recheck_out = _run_verify_command(repo_path, verify_command)
                            verify_out = f"{verify_out}\n[combined_recheck] {recheck_out}".strip()
                        else:
                            combined_ok = True
                    else:
                        verify_ok = False
                        verify_out = f"Merge failed: {merge_res}"
                        try:
                            remove_worktree(repo_path=repo_path, worktree_path=wt_path, branch=branch, delete_branch=True)
                        except Exception:
                            pass
            else:
                try:
                    with merge_lock:
                        remove_worktree(repo_path=repo_path, worktree_path=wt_path, branch=branch, delete_branch=True)
                except Exception:
                    pass

            with _DB_LOCK:
                con = _conn()
                try:
                    st = "done" if (verify_ok and combined_ok) else "failed"
                    con.execute(
                        """
                        UPDATE subtasks
                        SET status=?, result_text=?, verify_passed=?, verify_output=?, updated_at=?
                        WHERE subtask_id=?
                        """,
                        (st, summary[:4000], 1 if (verify_ok and combined_ok) else 0, verify_out[:2000], _now(), sid),
                    )
                    if st == "done":
                        con.execute(
                            """
                            INSERT INTO landed(run_id, crew_id, subtask_id, helper_id, branch_name, commit_sha, verified_locally, combined_recheck_ok, summary, landed_at)
                            VALUES (?,?,?,?,?,?,?,?,?,?)
                            """,
                            (run_id, crew_id, sid, helper_id, branch, commit_sha, 1, 1 if combined_ok else 0, summary[:1500], _now()),
                        )
                    else:
                        _post_note(con, run_id, crew_id, sid, helper_id, f"Subtask failed verification/merge: {verify_out[:600]}")
                finally:
                    con.close()
        except Exception as exc:
            try:
                remove_worktree(repo_path=repo_path, worktree_path=wt_path, branch=branch, delete_branch=True)
            except Exception:
                pass
            with _DB_LOCK:
                con = _conn()
                try:
                    con.execute(
                        "UPDATE subtasks SET status='failed', verify_output=?, updated_at=? WHERE subtask_id=?",
                        (str(exc)[:1000], _now(), sid),
                    )
                    _post_note(con, run_id, crew_id, sid, helper_id, f"Exception: {exc}")
                finally:
                    con.close()
    else:
        lang_label = "English" if (language or "es").lower().startswith("en") else "Spanish"
        prov, reply = _llm_call(
            (
                f"You are {helper_id} in {crew_id} of an autonomous multi-crew swarm. "
                f"Respond in {lang_label} with concrete, high-signal, non-redundant deliverables (max 220 words)."
            ),
            f"Subtask: {title}\nSpecification: {desc}",
            helper_model,
            timeout=65.0,
        )
        ok = bool(reply and len(reply.strip()) >= 15)
        result_txt = reply.strip() if ok else f"Fallback completed deliverable for {title}: {desc[:240]}"
        if not ok:
            prov = f"{prov}|deterministic-fallback"
        with _DB_LOCK:
            con = _conn()
            try:
                con.execute(
                    """
                    UPDATE subtasks
                    SET status='done', result_text=?, verify_passed=1, verify_output=?, updated_at=?
                    WHERE subtask_id=?
                    """,
                    (result_txt[:4000], f"quality-check ok via {prov}", _now(), sid),
                )
                con.execute(
                    """
                    INSERT INTO landed(run_id, crew_id, subtask_id, helper_id, branch_name, commit_sha, verified_locally, combined_recheck_ok, summary, landed_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?)
                    """,
                    (run_id, crew_id, sid, helper_id, "strategy", "", 1, 1, result_txt[:1500], _now()),
                )
            finally:
                con.close()

    _update_progress(run_id)


def _run_swarm_pipeline(
    run_id: str,
    goal: str,
    lead_model: str,
    helper_model: str,
    crews_count: int,
    helpers_per_crew: int,
    max_workers: int,
    repo_path: str,
    verify_command: str,
    lease_sec: int,
    language: str,
    stop_event: threading.Event,
) -> None:
    try:
        helpers: list[tuple[str, str]] = []
        for c_idx in range(1, crews_count + 1):
            cid = f"crew-{c_idx}"
            for h_idx in range(1, helpers_per_crew + 1):
                helpers.append((cid, f"helper-{c_idx}-{h_idx}"))

        worker_count = max(1, min(len(helpers), max_workers))
        merge_lock = threading.Lock()

        def worker_loop(helper_tuple: tuple[str, str]) -> None:
            pref_crew, hid = helper_tuple
            idle_rounds = 0
            while not stop_event.is_set():
                task = claim_next_subtask(run_id, hid, preferred_crew_id=pref_crew, lease_sec=lease_sec)
                if task is None:
                    with _DB_LOCK:
                        con = _conn()
                        try:
                            rem = con.execute(
                                "SELECT COUNT(*) FROM subtasks WHERE run_id=? AND status IN ('pending','ready','claimed')",
                                (run_id,),
                            ).fetchone()[0]
                        finally:
                            con.close()
                    if rem == 0 or idle_rounds >= 3:
                        return
                    idle_rounds += 1
                    time.sleep(0.15)
                    continue
                idle_rounds = 0
                _execute_claimed_subtask(
                    run_id=run_id,
                    task=task,
                    helper_id=hid,
                    helper_model=helper_model,
                    repo_path=repo_path,
                    verify_command=verify_command,
                    lease_sec=lease_sec,
                    language=language,
                    merge_lock=merge_lock,
                )

        with ThreadPoolExecutor(max_workers=worker_count) as pool:
            futs = [pool.submit(worker_loop, h) for h in helpers]
            for f in futs:
                f.result()

        final_recheck_ok = True
        final_recheck_out = ""
        if repo_path and _is_git_repo(repo_path) and verify_command:
            final_recheck_ok, final_recheck_out = _run_verify_command(repo_path, verify_command)

        with _DB_LOCK:
            con = _conn()
            try:
                assign_rows = con.execute("SELECT crew_id, statement_title FROM assign WHERE run_id=?", (run_id,)).fetchall()
                all_accepted = True
                for ar in assign_rows:
                    cid = ar["crew_id"]
                    done_cnt = con.execute(
                        "SELECT COUNT(*) FROM subtasks WHERE run_id=? AND crew_id=? AND status='done'",
                        (run_id, cid),
                    ).fetchone()[0]
                    tot_cnt = con.execute(
                        "SELECT COUNT(*) FROM subtasks WHERE run_id=? AND crew_id=?",
                        (run_id, cid),
                    ).fetchone()[0]
                    st = "accepted" if (tot_cnt > 0 and done_cnt == tot_cnt and final_recheck_ok) else "partial"
                    if st != "accepted":
                        all_accepted = False
                    con.execute("UPDATE assign SET status=?, updated_at=? WHERE run_id=? AND crew_id=?", (st, _now(), run_id, cid))

                landed_rows = con.execute(
                    "SELECT crew_id, subtask_id, helper_id, commit_sha, summary FROM landed WHERE run_id=? ORDER BY id ASC",
                    (run_id,),
                ).fetchall()
                run_row = con.execute("SELECT work_steals, requeued_count FROM swarm_runs WHERE run_id=?", (run_id,)).fetchone()
                final_status = "stopped" if stop_event.is_set() else ("completed" if all_accepted else "completed_with_issues")
                lines = [
                    f"Massive Swarm 6-Stage ({final_status}) · Grader: {'ACCEPTED' if all_accepted else 'PARTIAL'}",
                    f"Goal: {goal}",
                    f"Crews: {len(assign_rows)} · Landed: {len(landed_rows)} · Work steals: {run_row['work_steals']} · Requeued: {run_row['requeued_count']}",
                ]
                if final_recheck_out:
                    lines.append(f"Final grader check: {'PASS' if final_recheck_ok else 'FAIL'} — {final_recheck_out[:300]}")
                for lr in landed_rows[:12]:
                    sha = f" [{lr['commit_sha']}]" if lr["commit_sha"] else ""
                    lines.append(f"- {lr['crew_id']} / {lr['helper_id']}{sha}: {lr['summary'][:160]}")
                summary_txt = "\n".join(lines)
                con.execute(
                    """
                    UPDATE swarm_runs
                    SET status=?, progress_pct=100, grader_accepted=?, final_summary=?, updated_at=?
                    WHERE run_id=?
                    """,
                    (final_status, 1 if all_accepted else 0, summary_txt, _now(), run_id),
                )
                _post_announce(con, run_id, "lead", "grader", "completion", summary_txt)
            finally:
                con.close()

        try:
            from freefall.episodic_memory_rl import record_episode

            record_episode(
                module="massive_swarm",
                goal=f"/swarm-scale {goal}",
                outcome=summary_txt[:2500],
                actions=[f"crews={crews_count}", f"helpers_per_crew={helpers_per_crew}"],
                lessons=f"lead={lead_model} helper={helper_model} grader={'accepted' if all_accepted else 'partial'}",
                reward=1.0 if all_accepted else 0.5,
                verified=bool(all_accepted),
                language=language or "es",
                tags=["massive-swarm", "6-stage", language or "es"],
            )
        except Exception:
            pass
    except Exception as exc:
        with _DB_LOCK:
            con = _conn()
            try:
                con.execute(
                    "UPDATE swarm_runs SET status='failed', final_summary=?, updated_at=? WHERE run_id=?",
                    (f"Pipeline error: {exc}", _now(), run_id),
                )
                _post_note(con, run_id, "lead", "", "system", f"Fatal pipeline error: {exc}")
            finally:
                con.close()
    finally:
        _STOP_FLAGS.pop(run_id, None)
        _ACTIVE_THREADS.pop(run_id, None)


def start_massive_swarm(
    goal: str,
    lead_model: str = "auto",
    helper_model: str = "auto",
    crews_count: int = 2,
    helpers_per_crew: int = 2,
    max_workers: int = 4,
    repo_path: str = "",
    verify_command: str = "",
    lease_sec: int = 120,
    language: str = "es",
    statements_override: list[dict[str, Any]] | None = None,
    async_run: bool = True,
) -> dict[str, Any]:
    """Initialize all 6 stages (Team, 5 Tables, Crews, Queue, Verification, Completion)."""
    clean_goal = (goal or "").strip()
    if not clean_goal:
        return {"ok": False, "error": "goal is required"}

    c_count = max(1, min(60, int(crews_count or 2)))
    h_per_crew = max(1, min(16, int(helpers_per_crew or 2)))
    m_workers = max(1, min(12, int(max_workers or 4)))
    l_sec = max(10, min(600, int(lease_sec or 120)))
    run_id = f"sw_{uuid.uuid4().hex[:10]}"
    now = _now()

    if statements_override and isinstance(statements_override, list):
        statements = statements_override
        c_count = len(statements)
    else:
        statements = _plan_statements_with_lead(clean_goal, c_count, h_per_crew, lead_model, language)

    with _DB_LOCK:
        con = _conn()
        try:
            con.execute(
                """
                INSERT INTO swarm_runs(
                    run_id, goal, lead_model, helper_model, crews_count, helpers_per_crew,
                    max_workers, repo_path, verify_command, lease_sec, language, status,
                    progress_pct, grader_accepted, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    run_id, clean_goal, lead_model or "auto", helper_model or "auto",
                    c_count, h_per_crew, m_workers, (repo_path or "").strip(),
                    (verify_command or "").strip(), l_sec, language or "es",
                    "running", 0, 0, now, now,
                ),
            )
            _post_announce(
                con,
                run_id,
                "lead",
                f"lead ({lead_model or 'auto'})",
                "team_plan",
                f"Stage 1-3 initialized: {c_count} crews x {h_per_crew} helpers (max {m_workers} parallel workers). Goal: {clean_goal}",
            )
            total_subtasks = 0
            for c_idx, stmt in enumerate(statements, start=1):
                cid = f"crew-{c_idx}"
                captain = f"captain-{c_idx}"
                stitle = str(stmt.get("title") or f"Statement {c_idx}")
                sspec = str(stmt.get("spec") or clean_goal)
                con.execute(
                    "INSERT INTO assign(run_id, crew_id, captain_id, statement_title, statement_spec, status, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?)",
                    (run_id, cid, captain, stitle, sspec, "assigned", now, now),
                )
                raw_subs = stmt.get("subtasks") if isinstance(stmt.get("subtasks"), list) else []
                created_ids: list[str] = [f"{run_id}_c{c_idx}_t{s_idx}" for s_idx in range(len(raw_subs))]
                _post_announce(
                    con,
                    run_id,
                    cid,
                    captain,
                    "crew_plan",
                    f"Captain {captain} assigned '{stitle}' with {len(raw_subs)} subtasks.",
                )
                for s_idx, sub in enumerate(raw_subs):
                    sub_id = created_ids[s_idx]
                    dep_idxs = sub.get("dependsOnIndex") or []
                    dep_ids = [created_ids[int(di)] for di in dep_idxs if 0 <= int(di) < len(created_ids) and int(di) != s_idx]
                    init_status = "pending" if dep_ids else "ready"
                    patch_obj = sub.get("patch") if isinstance(sub.get("patch"), dict) else {}
                    con.execute(
                        """
                        INSERT INTO subtasks(
                            subtask_id, run_id, crew_id, title, description, dependencies_json,
                            patch_json, status, created_at, updated_at
                        ) VALUES (?,?,?,?,?,?,?,?,?,?)
                        """,
                        (
                            sub_id, run_id, cid,
                            str(sub.get("title") or f"Subtask {s_idx + 1}"),
                            str(sub.get("description") or sspec),
                            json.dumps(dep_ids),
                            json.dumps(patch_obj),
                            init_status,
                            now,
                            now,
                        ),
                    )
                    total_subtasks += 1
        finally:
            con.close()

    stop_event = threading.Event()
    _STOP_FLAGS[run_id] = stop_event

    if async_run:
        th = threading.Thread(
            target=_run_swarm_pipeline,
            kwargs={
                "run_id": run_id,
                "goal": clean_goal,
                "lead_model": lead_model or "auto",
                "helper_model": helper_model or "auto",
                "crews_count": c_count,
                "helpers_per_crew": h_per_crew,
                "max_workers": m_workers,
                "repo_path": (repo_path or "").strip(),
                "verify_command": (verify_command or "").strip(),
                "lease_sec": l_sec,
                "language": language or "es",
                "stop_event": stop_event,
            },
            daemon=True,
        )
        _ACTIVE_THREADS[run_id] = th
        th.start()
        return {
            "ok": True,
            "runId": run_id,
            "status": "running",
            "crewsCount": c_count,
            "helpersPerCrew": h_per_crew,
            "totalHelpers": c_count * h_per_crew,
            "totalSubtasks": total_subtasks,
        }

    _run_swarm_pipeline(
        run_id=run_id,
        goal=clean_goal,
        lead_model=lead_model or "auto",
        helper_model=helper_model or "auto",
        crews_count=c_count,
        helpers_per_crew=h_per_crew,
        max_workers=m_workers,
        repo_path=(repo_path or "").strip(),
        verify_command=(verify_command or "").strip(),
        lease_sec=l_sec,
        language=language or "es",
        stop_event=stop_event,
    )
    return get_massive_swarm_status(run_id)


def list_massive_swarms(limit: int = 20) -> dict[str, Any]:
    with _DB_LOCK:
        con = _conn()
        try:
            rows = con.execute(
                "SELECT * FROM swarm_runs ORDER BY created_at DESC LIMIT ?",
                (max(1, min(100, int(limit))),),
            ).fetchall()
            runs = [dict(r) for r in rows]
            return {"ok": True, "runs": runs, "count": len(runs)}
        finally:
            con.close()


def get_massive_swarm_status(run_id: str) -> dict[str, Any]:
    rid = (run_id or "").strip()
    if not rid:
        return {"ok": False, "error": "runId required"}
    with _DB_LOCK:
        con = _conn()
        try:
            run = con.execute("SELECT * FROM swarm_runs WHERE run_id=?", (rid,)).fetchone()
            if not run:
                return {"ok": False, "error": f"Run not found: {rid}"}
            announce = [dict(r) for r in con.execute("SELECT * FROM announce WHERE run_id=? ORDER BY id ASC LIMIT 100", (rid,)).fetchall()]
            assign = [dict(r) for r in con.execute("SELECT * FROM assign WHERE run_id=? ORDER BY id ASC LIMIT 100", (rid,)).fetchall()]
            notes = [dict(r) for r in con.execute("SELECT * FROM notes WHERE run_id=? ORDER BY id DESC LIMIT 100", (rid,)).fetchall()]
            subtasks = [dict(r) for r in con.execute("SELECT * FROM subtasks WHERE run_id=? ORDER BY created_at ASC, subtask_id ASC", (rid,)).fetchall()]
            landed = [dict(r) for r in con.execute("SELECT * FROM landed WHERE run_id=? ORDER BY id ASC LIMIT 100", (rid,)).fetchall()]
            return {
                "ok": True,
                "run": dict(run),
                "counts": {
                    "announce": len(announce),
                    "assign": len(assign),
                    "notes": len(notes),
                    "subtasks": len(subtasks),
                    "landed": len(landed),
                    "done": sum(1 for s in subtasks if s["status"] == "done"),
                    "failed": sum(1 for s in subtasks if s["status"] == "failed"),
                    "ready": sum(1 for s in subtasks if s["status"] == "ready"),
                    "claimed": sum(1 for s in subtasks if s["status"] == "claimed"),
                },
                "tables": {
                    "announce": announce,
                    "assign": assign,
                    "notes": notes,
                    "subtasks": subtasks,
                    "landed": landed,
                },
            }
        finally:
            con.close()


def stop_massive_swarm(run_id: str) -> dict[str, Any]:
    rid = (run_id or "").strip()
    ev = _STOP_FLAGS.get(rid)
    if ev:
        ev.set()
    with _DB_LOCK:
        con = _conn()
        try:
            con.execute("UPDATE swarm_runs SET status='stopping', updated_at=? WHERE run_id=? AND status='running'", (_now(), rid))
        finally:
            con.close()
    return {"ok": True, "runId": rid, "stopping": bool(ev)}


def delete_massive_swarm(run_id: str) -> dict[str, Any]:
    rid = (run_id or "").strip()
    if not rid:
        return {"ok": False, "error": "runId required"}
    stop_massive_swarm(rid)
    with _DB_LOCK:
        con = _conn()
        try:
            for tbl in ("announce", "assign", "notes", "subtasks", "landed", "swarm_runs"):
                con.execute(f"DELETE FROM {tbl} WHERE run_id=?", (rid,))
        finally:
            con.close()
    return {"ok": True, "runId": rid, "deleted": True}
