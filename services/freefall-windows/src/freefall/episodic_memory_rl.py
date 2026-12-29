"""ANDROMEDA OS — Advanced Episodic Memory (SQLite WAL + FTS5) & RL Trajectory Exporter.

Provides:
- Cross-session episodic recall (`recall_episodes`) injected automatically into Guide/Boost/Goals
- Full-text search (FTS5 with safe LIKE fallback) + reward-weighted ranking
- Standard trajectory export (`.jsonl`) for:
  - `atropos`: RL reward-annotated trajectories (compatible with Atropos / GRPO / PPO pipelines)
  - `sharegpt`: ShareGPT conversations format (Unsloth / Axolotl / LLaMA-Factory)
  - `openai`: OpenAI fine-tuning `messages` format
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_DB_LOCK = threading.Lock()
_DEFAULT_DB_PATH = Path.home() / ".andromeda" / "episodic_memory.db"
_SAFE_TOKEN_RE = re.compile(r"[a-zA-Z0-9\u00c0-\u024f\u4e00-\u9fff]{2,}")


def _db_path() -> Path:
    p = Path.home() / ".andromeda" / "episodic_memory.db"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(_db_path()), timeout=20.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS episodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            episode_id TEXT UNIQUE NOT NULL,
            session_id TEXT NOT NULL DEFAULT '',
            module TEXT NOT NULL DEFAULT 'guide',
            goal TEXT NOT NULL DEFAULT '',
            plan_summary TEXT NOT NULL DEFAULT '',
            actions_json TEXT NOT NULL DEFAULT '[]',
            outcome TEXT NOT NULL DEFAULT '',
            lessons TEXT NOT NULL DEFAULT '',
            reward REAL NOT NULL DEFAULT 1.0,
            verified INTEGER NOT NULL DEFAULT 0,
            language TEXT NOT NULL DEFAULT 'es',
            tags_json TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL
        )
        """
    )
    try:
        conn.execute(
            """
            CREATE VIRTUAL TABLE IF NOT EXISTS episodes_fts
            USING fts5(episode_id UNINDEXED, module, goal, outcome, lessons, tags)
            """
        )
    except Exception:
        pass
    conn.commit()
    return conn


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    try:
        actions = json.loads(row["actions_json"] or "[]")
    except Exception:
        actions = []
    try:
        tags = json.loads(row["tags_json"] or "[]")
    except Exception:
        tags = []
    return {
        "episodeId": row["episode_id"],
        "sessionId": row["session_id"],
        "module": row["module"],
        "goal": row["goal"],
        "planSummary": row["plan_summary"],
        "actions": actions if isinstance(actions, list) else [],
        "outcome": row["outcome"],
        "lessons": row["lessons"],
        "reward": round(float(row["reward"] or 0.0), 3),
        "verified": bool(row["verified"]),
        "language": row["language"],
        "tags": tags if isinstance(tags, list) else [],
        "createdAt": row["created_at"],
    }


def record_episode(
    *,
    module: str,
    goal: str,
    outcome: str,
    actions: list[Any] | None = None,
    lessons: str = "",
    reward: float = 1.0,
    verified: bool = True,
    session_id: str = "",
    plan_summary: str = "",
    language: str = "es",
    tags: list[str] | None = None,
    episode_id: str = "",
) -> dict[str, Any]:
    clean_goal = str(goal or "").strip()
    clean_outcome = str(outcome or "").strip()
    if not clean_goal and not clean_outcome:
        return {"ok": False, "error": "goal or outcome is required"}
    ep_id = (episode_id or f"ep-{uuid.uuid4().hex[:12]}").strip()
    clamped_reward = max(0.0, min(1.0, float(reward)))
    act_list = actions if isinstance(actions, list) else []
    tag_list = [str(t).strip() for t in (tags or []) if str(t).strip()][:12]
    mod = str(module or "guide").strip().lower()[:40]
    lang = str(language or "es").strip().lower()[:10]
    now = _now_iso()

    with _DB_LOCK:
        with _connect() as conn:
            conn.execute(
                """
                INSERT INTO episodes
                (episode_id, session_id, module, goal, plan_summary, actions_json, outcome, lessons, reward, verified, language, tags_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(episode_id) DO UPDATE SET
                    module=excluded.module, goal=excluded.goal, plan_summary=excluded.plan_summary,
                    actions_json=excluded.actions_json, outcome=excluded.outcome, lessons=excluded.lessons,
                    reward=excluded.reward, verified=excluded.verified, language=excluded.language,
                    tags_json=excluded.tags_json
                """,
                (
                    ep_id,
                    str(session_id or "")[:80],
                    mod,
                    clean_goal[:2000],
                    str(plan_summary or "")[:2000],
                    json.dumps(act_list, ensure_ascii=False)[:8000],
                    clean_outcome[:6000],
                    str(lessons or "")[:2000],
                    clamped_reward,
                    1 if verified else 0,
                    lang,
                    json.dumps(tag_list, ensure_ascii=False),
                    now,
                ),
            )
            try:
                conn.execute("DELETE FROM episodes_fts WHERE episode_id = ?", (ep_id,))
                conn.execute(
                    "INSERT INTO episodes_fts (episode_id, module, goal, outcome, lessons, tags) VALUES (?, ?, ?, ?, ?, ?)",
                    (ep_id, mod, clean_goal[:2000], clean_outcome[:6000], str(lessons or "")[:2000], " ".join(tag_list)),
                )
            except Exception:
                pass
            conn.commit()
    return {
        "ok": True,
        "episodeId": ep_id,
        "module": mod,
        "reward": round(clamped_reward, 3),
        "verified": bool(verified),
        "createdAt": now,
    }


def recall_episodes(
    query: str,
    limit: int = 3,
    min_reward: float = 0.0,
    module: str = "",
) -> list[dict[str, Any]]:
    lim = max(1, min(25, int(limit or 3)))
    tokens = _SAFE_TOKEN_RE.findall(str(query or "").lower())[:8]
    min_r = max(0.0, min(1.0, float(min_reward or 0.0)))
    mod = str(module or "").strip().lower()

    with _DB_LOCK:
        with _connect() as conn:
            rows: list[sqlite3.Row] = []
            if tokens:
                # 1. Try FTS5 query first (safe quoted tokens OR'd)
                fts_q = " OR ".join(f'"{t}"' for t in tokens)
                try:
                    if mod:
                        rows = conn.execute(
                            """
                            SELECT e.* FROM episodes_fts f
                            JOIN episodes e ON e.episode_id = f.episode_id
                            WHERE episodes_fts MATCH ? AND e.reward >= ? AND e.module = ?
                            ORDER BY bm25(episodes_fts) ASC, e.reward DESC, e.id DESC
                            LIMIT ?
                            """,
                            (fts_q, min_r, mod, lim),
                        ).fetchall()
                    else:
                        rows = conn.execute(
                            """
                            SELECT e.* FROM episodes_fts f
                            JOIN episodes e ON e.episode_id = f.episode_id
                            WHERE episodes_fts MATCH ? AND e.reward >= ?
                            ORDER BY bm25(episodes_fts) ASC, e.reward DESC, e.id DESC
                            LIMIT ?
                            """,
                            (fts_q, min_r, lim),
                        ).fetchall()
                except Exception:
                    rows = []

            if not rows and tokens:
                like_clauses = []
                params: list[Any] = []
                for t in tokens[:5]:
                    like_clauses.append("(LOWER(goal) LIKE ? OR LOWER(outcome) LIKE ? OR LOWER(lessons) LIKE ? OR LOWER(tags_json) LIKE ?)")
                    p_val = f"%{t}%"
                    params.extend([p_val, p_val, p_val, p_val])
                where_sql = f"({' OR '.join(like_clauses)}) AND reward >= ?"
                params.append(min_r)
                if mod:
                    where_sql += " AND module = ?"
                    params.append(mod)
                params.append(lim)
                rows = conn.execute(
                    f"SELECT * FROM episodes WHERE {where_sql} ORDER BY reward DESC, verified DESC, id DESC LIMIT ?",
                    params,
                ).fetchall()

            if not rows and not tokens:
                if mod:
                    rows = conn.execute(
                        "SELECT * FROM episodes WHERE reward >= ? AND module = ? ORDER BY reward DESC, id DESC LIMIT ?",
                        (min_r, mod, lim),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM episodes WHERE reward >= ? ORDER BY reward DESC, id DESC LIMIT ?",
                        (min_r, lim),
                    ).fetchall()

    return [_row_to_dict(r) for r in rows]


def list_episodes(limit: int = 50, module: str = "", min_reward: float = 0.0, query: str = "") -> dict[str, Any]:
    lim = max(1, min(200, int(limit or 50)))
    clean_q = str(query or "").strip()
    if clean_q:
        items = recall_episodes(clean_q, limit=lim, min_reward=min_reward, module=module)
    else:
        items = recall_episodes("", limit=lim, min_reward=min_reward, module=module)

    with _DB_LOCK:
        with _connect() as conn:
            stats = conn.execute(
                "SELECT COUNT(*) AS total, COALESCE(SUM(verified), 0) AS ver_n, COALESCE(AVG(reward), 0.0) AS avg_r FROM episodes"
            ).fetchone()
            mods = [r[0] for r in conn.execute("SELECT DISTINCT module FROM episodes ORDER BY module").fetchall()]
    return {
        "ok": True,
        "total": int(stats["total"] or 0),
        "verifiedCount": int(stats["ver_n"] or 0),
        "avgReward": round(float(stats["avg_r"] or 0.0), 3),
        "modules": mods,
        "items": items,
    }


def delete_episode(episode_id: str) -> dict[str, Any]:
    eid = str(episode_id or "").strip()
    if not eid:
        return {"ok": False, "error": "episodeId is required"}
    with _DB_LOCK:
        with _connect() as conn:
            cur = conn.execute("DELETE FROM episodes WHERE episode_id = ?", (eid,))
            try:
                conn.execute("DELETE FROM episodes_fts WHERE episode_id = ?", (eid,))
            except Exception:
                pass
            conn.commit()
            deleted = cur.rowcount
    return {"ok": True, "episodeId": eid, "deleted": deleted}


def format_recalled_context(query: str, limit: int = 3, language: str = "es") -> str:
    eps = recall_episodes(query, limit=limit, min_reward=0.45)
    if not eps:
        return ""
    hdr = (
        "\n\n[MEMORIA EPISÓDICA — Lecciones relevantes de ejecuciones previas:]\n"
        if language == "es"
        else "\n\n[EPISODIC MEMORY — Relevant lessons from previous runs:]\n"
    )
    lines = []
    for e in eps:
        lesson = e["lessons"] or e["outcome"][:220]
        lines.append(f"- ({e['module']} · reward={e['reward']}) {e['goal'][:140]} → {lesson[:240]}")
    return hdr + "\n".join(lines)


def export_trajectories(
    *,
    fmt: str = "atropos",
    min_reward: float = 0.0,
    module: str = "",
    limit: int = 500,
    save_to_disk: bool = False,
) -> dict[str, Any]:
    clean_fmt = str(fmt or "atropos").strip().lower()
    if clean_fmt not in ("atropos", "sharegpt", "openai"):
        return {"ok": False, "error": f"Unsupported format: {clean_fmt}. Use atropos, sharegpt, or openai."}

    items = recall_episodes("", limit=max(1, min(5000, int(limit or 500))), min_reward=min_reward, module=module)
    lines: list[str] = []
    sys_msg = "You are ANDROMEDA OS, an autonomous multi-agent operating system."

    for ep in items:
        if clean_fmt == "atropos":
            obj = {
                "id": ep["episodeId"],
                "prompt": ep["goal"],
                "module": ep["module"],
                "trajectory": ep["actions"],
                "tool_calls": ep["actions"],
                "plan": ep["planSummary"],
                "response": ep["outcome"],
                "lessons": ep["lessons"],
                "reward": ep["reward"],
                "verified": ep["verified"],
                "language": ep["language"],
                "tags": ep["tags"],
                "timestamp": ep["createdAt"],
            }
        elif clean_fmt == "sharegpt":
            gpt_turn = ep["outcome"]
            if ep["lessons"]:
                gpt_turn += f"\n\n[Lesson Learned]: {ep['lessons']}"
            obj = {
                "id": ep["episodeId"],
                "conversations": [
                    {"from": "system", "value": sys_msg},
                    {"from": "human", "value": ep["goal"]},
                    {"from": "gpt", "value": gpt_turn},
                ],
                "metadata": {
                    "module": ep["module"],
                    "reward": ep["reward"],
                    "verified": ep["verified"],
                    "language": ep["language"],
                    "actions": ep["actions"],
                },
            }
        else:  # openai
            asst = ep["outcome"]
            if ep["lessons"]:
                asst += f"\n\nLesson: {ep['lessons']}"
            obj = {
                "messages": [
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": ep["goal"]},
                    {"role": "assistant", "content": asst},
                ]
            }
        lines.append(json.dumps(obj, ensure_ascii=False))

    content = "\n".join(lines) + ("\n" if lines else "")
    filename = f"andromeda_{clean_fmt}_trajectories.jsonl"
    saved_path = ""
    if save_to_disk:
        out_dir = Path.home() / ".andromeda" / "exports"
        out_dir.mkdir(parents=True, exist_ok=True)
        fp = out_dir / filename
        fp.write_text(content, encoding="utf-8")
        saved_path = str(fp)

    return {
        "ok": True,
        "format": clean_fmt,
        "count": len(lines),
        "filename": filename,
        "jsonl": content,
        "savedPath": saved_path,
    }
