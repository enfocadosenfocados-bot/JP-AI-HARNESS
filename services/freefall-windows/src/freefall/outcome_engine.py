"""ANDROMEDA OS — Outcome Engine (Outcomes over Activities + Long-Term Memory).

Tracks measurable business outcomes (e.g., $5,000/mo MRR, 500 paying users) for
every app and Super Company, records weekly experiments (what worked vs what failed),
syncs every lesson automatically into Episodic Memory FTS5, and plans the next sprint
from verified experience rather than guesswork.
"""

from __future__ import annotations

import os
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any

DB_PATH = Path(os.path.expanduser("~/.andromeda/outcome_engine.db"))
_LOCK = threading.Lock()


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS business_outcomes (
            id TEXT PRIMARY KEY,
            app_slug TEXT DEFAULT '',
            company_slug TEXT DEFAULT '',
            title TEXT NOT NULL,
            metric_name TEXT NOT NULL,
            target_value REAL NOT NULL,
            current_value REAL NOT NULL DEFAULT 0,
            unit TEXT DEFAULT 'USD',
            horizon_days INTEGER DEFAULT 90,
            status TEXT DEFAULT 'active',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS outcome_experiments (
            id TEXT PRIMARY KEY,
            outcome_id TEXT NOT NULL,
            week_num INTEGER DEFAULT 1,
            channel TEXT NOT NULL,
            hypothesis TEXT NOT NULL,
            action_taken TEXT NOT NULL,
            metric_delta REAL DEFAULT 0,
            verdict TEXT NOT NULL,
            lesson TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY (outcome_id) REFERENCES business_outcomes(id)
        )
        """
    )
    conn.commit()
    return conn


def _outcome_dict(row: sqlite3.Row, experiments: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    target = float(row["target_value"] or 0)
    curr = float(row["current_value"] or 0)
    pct = round(min(100.0, max(0.0, (curr / target) * 100.0)), 1) if target > 0 else 0.0
    d = {
        "id": row["id"],
        "appSlug": row["app_slug"],
        "companySlug": row["company_slug"],
        "title": row["title"],
        "metricName": row["metric_name"],
        "targetValue": target,
        "currentValue": curr,
        "unit": row["unit"],
        "progressPct": pct,
        "horizonDays": int(row["horizon_days"] or 90),
        "status": row["status"],
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }
    if experiments is not None:
        d["experiments"] = experiments
        d["workedCount"] = sum(1 for e in experiments if e["verdict"] == "worked")
        d["failedCount"] = sum(1 for e in experiments if e["verdict"] == "failed")
    return d


def _exp_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "outcomeId": row["outcome_id"],
        "weekNum": int(row["week_num"] or 1),
        "channel": row["channel"],
        "hypothesis": row["hypothesis"],
        "actionTaken": row["action_taken"],
        "metricDelta": float(row["metric_delta"] or 0),
        "verdict": row["verdict"],
        "lesson": row["lesson"],
        "createdAt": row["created_at"],
    }


def create_outcome(
    title: str,
    metric_name: str = "MRR (USD)",
    target_value: float = 5000.0,
    current_value: float = 0.0,
    unit: str = "USD",
    app_slug: str = "",
    company_slug: str = "",
    horizon_days: int = 90,
) -> dict[str, Any]:
    clean_title = (title or "").strip()
    if len(clean_title) < 2:
        return {"ok": False, "statusCode": 400, "error": "title is required."}
    try:
        tval = float(target_value)
        cval = float(current_value or 0)
    except Exception:
        return {"ok": False, "statusCode": 400, "error": "targetValue must be numeric."}
    if tval <= 0:
        return {"ok": False, "statusCode": 400, "error": "targetValue must be > 0."}

    oid = f"out-{uuid.uuid4().hex[:10]}"
    now = _now_iso()
    with _LOCK:
        conn = _connect()
        try:
            conn.execute(
                """
                INSERT INTO business_outcomes
                (id, app_slug, company_slug, title, metric_name, target_value, current_value, unit, horizon_days, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
                """,
                (oid, app_slug.strip(), company_slug.strip(), clean_title, metric_name.strip(), tval, cval, unit.strip(), max(7, int(horizon_days or 90)), now, now),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM business_outcomes WHERE id=?", (oid,)).fetchone()
            return {"ok": True, "outcome": _outcome_dict(row, [])}
        finally:
            conn.close()


def list_outcomes(app_slug: str = "") -> dict[str, Any]:
    with _LOCK:
        conn = _connect()
        try:
            if app_slug:
                rows = conn.execute(
                    "SELECT * FROM business_outcomes WHERE app_slug=? ORDER BY updated_at DESC",
                    (app_slug.strip(),),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM business_outcomes ORDER BY updated_at DESC").fetchall()
            items = []
            for r in rows:
                exps = conn.execute(
                    "SELECT * FROM outcome_experiments WHERE outcome_id=? ORDER BY week_num DESC, created_at DESC",
                    (r["id"],),
                ).fetchall()
                items.append(_outcome_dict(r, [_exp_dict(e) for e in exps]))
            return {"ok": True, "engine": "Andromeda Outcome Engine", "total": len(items), "outcomes": items}
        finally:
            conn.close()


def get_outcome(outcome_id: str) -> dict[str, Any]:
    oid = (outcome_id or "").strip()
    with _LOCK:
        conn = _connect()
        try:
            row = conn.execute("SELECT * FROM business_outcomes WHERE id=?", (oid,)).fetchone()
            if not row:
                return {"ok": False, "statusCode": 404, "error": f"Outcome '{oid}' not found."}
            exps = conn.execute(
                "SELECT * FROM outcome_experiments WHERE outcome_id=? ORDER BY week_num DESC, created_at DESC",
                (oid,),
            ).fetchall()
            return {"ok": True, "outcome": _outcome_dict(row, [_exp_dict(e) for e in exps])}
        finally:
            conn.close()


def record_experiment(
    outcome_id: str,
    channel: str,
    hypothesis: str,
    action_taken: str,
    metric_delta: float = 0.0,
    verdict: str = "inconclusive",
    lesson: str = "",
    week_num: int = 1,
) -> dict[str, Any]:
    oid = (outcome_id or "").strip()
    v = (verdict or "inconclusive").strip().lower()
    if v not in ("worked", "failed", "inconclusive"):
        return {"ok": False, "statusCode": 400, "error": "verdict must be worked, failed, or inconclusive."}
    if not (channel or "").strip() or not (hypothesis or "").strip():
        return {"ok": False, "statusCode": 400, "error": "channel and hypothesis are required."}

    eid = f"exp-{uuid.uuid4().hex[:10]}"
    now = _now_iso()
    delta = float(metric_delta or 0)
    clean_lesson = (lesson or f"{channel}: {v} ({delta:+.1f}) — {hypothesis}").strip()

    with _LOCK:
        conn = _connect()
        try:
            row = conn.execute("SELECT * FROM business_outcomes WHERE id=?", (oid,)).fetchone()
            if not row:
                return {"ok": False, "statusCode": 404, "error": f"Outcome '{oid}' not found."}
            conn.execute(
                """
                INSERT INTO outcome_experiments
                (id, outcome_id, week_num, channel, hypothesis, action_taken, metric_delta, verdict, lesson, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (eid, oid, max(1, int(week_num or 1)), channel.strip(), hypothesis.strip(), action_taken.strip(), delta, v, clean_lesson, now),
            )
            new_curr = max(0.0, float(row["current_value"] or 0) + delta)
            new_status = "achieved" if new_curr >= float(row["target_value"] or 0) else "active"
            conn.execute(
                "UPDATE business_outcomes SET current_value=?, status=?, updated_at=? WHERE id=?",
                (new_curr, new_status, now, oid),
            )
            conn.commit()
            exp_row = conn.execute("SELECT * FROM outcome_experiments WHERE id=?", (eid,)).fetchone()
            out_row = conn.execute("SELECT * FROM business_outcomes WHERE id=?", (oid,)).fetchone()
            exps = conn.execute(
                "SELECT * FROM outcome_experiments WHERE outcome_id=? ORDER BY week_num DESC, created_at DESC",
                (oid,),
            ).fetchall()
            outcome_payload = _outcome_dict(out_row, [_exp_dict(e) for e in exps])
            exp_payload = _exp_dict(exp_row)
        finally:
            conn.close()

    # Sync lesson automatically into long-term Episodic Memory FTS5
    memory_synced = False
    try:
        from freefall.episodic_memory_rl import record_episode

        reward = 1.0 if v == "worked" else (0.15 if v == "failed" else 0.5)
        ep = record_episode(
            module="outcome_engine",
            goal=f"{outcome_payload['title']} | {channel}: {hypothesis}",
            outcome=f"{v.upper()} (delta={delta:+.1f} {outcome_payload['unit']})",
            actions=[{"channel": channel, "action": action_taken, "verdict": v, "delta": delta}],
            lessons=clean_lesson,
            reward=reward,
            verified=True,
            tags=["outcome-engine", v, outcome_payload["appSlug"] or "general"],
        )
        memory_synced = bool(ep.get("ok"))
    except Exception:
        pass

    return {"ok": True, "experiment": exp_payload, "outcome": outcome_payload, "memorySynced": memory_synced}


def plan_next_sprint(outcome_id: str) -> dict[str, Any]:
    """Use verified Outcome Memory (worked vs failed experiments) to plan next week's sprint."""
    res = get_outcome(outcome_id)
    if not res.get("ok"):
        return res
    out = res["outcome"]
    exps = out.get("experiments") or []
    worked = [e for e in exps if e["verdict"] == "worked"]
    failed = [e for e in exps if e["verdict"] == "failed"]

    worked_sorted = sorted(worked, key=lambda x: x["metricDelta"], reverse=True)
    next_week = (max((e["weekNum"] for e in exps), default=0)) + 1
    remaining = max(0.0, out["targetValue"] - out["currentValue"])

    double_down = [f"Scale '{e['channel']}' (+{e['metricDelta']:g} {out['unit']}): {e['lesson']}" for e in worked_sorted[:3]]
    stop_doing = [f"Pause/pivot '{e['channel']}' ({e['metricDelta']:+g} {out['unit']}): {e['lesson']}" for e in failed[:3]]
    proposed = [
        f"Week {next_week} — Double down on winning channel '{worked_sorted[0]['channel']}' with 2 new creative hooks."
        if worked_sorted
        else f"Week {next_week} — Test 2 high-intent channels (ASO long-tail keywords + short-form demo video).",
        f"Week {next_week} — Improve onboarding → 7-day trial conversion to close remaining {remaining:,.1f} {out['unit']} gap.",
        f"Week {next_week} — Mine 5 recent 1-star competitor complaints and turn top gap into a feature + promo clip.",
    ]

    return {
        "ok": True,
        "engine": "Andromeda Outcome Engine",
        "outcomeId": out["id"],
        "title": out["title"],
        "progressPct": out["progressPct"],
        "remainingToTarget": remaining,
        "nextWeek": next_week,
        "doubleDown": double_down,
        "stopDoing": stop_doing,
        "proposedExperiments": proposed,
        "plannedAt": _now_iso(),
    }


def delete_outcome(outcome_id: str) -> dict[str, Any]:
    oid = (outcome_id or "").strip()
    with _LOCK:
        conn = _connect()
        try:
            conn.execute("DELETE FROM outcome_experiments WHERE outcome_id=?", (oid,))
            cur = conn.execute("DELETE FROM business_outcomes WHERE id=?", (oid,))
            conn.commit()
            if cur.rowcount == 0:
                return {"ok": False, "statusCode": 404, "error": f"Outcome '{oid}' not found."}
            return {"ok": True, "deleted": oid}
        finally:
            conn.close()
