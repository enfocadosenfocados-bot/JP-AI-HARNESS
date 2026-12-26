"""ANDROMEDA OS — Local Semantic Cache (SQLite WAL) & Ollama Pre-Warm.

Provides:
- SQLite WAL persistent cache (~/.andromeda/semantic_cache.db)
- Exact normalized match + token-set Jaccard similarity >= 0.86 (TTL 24h)
- Hit/miss/savedMs telemetry counters
- Ollama model pre-warm (`keep_alive: "30m"`) so weights stay resident in RAM/VRAM
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any

import httpx

ANDROMEDA_DIR = Path.home() / ".andromeda"
CACHE_DB_PATH = ANDROMEDA_DIR / "semantic_cache.db"
OLLAMA_BASE = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
CACHE_TTL_SECONDS = 86400  # 24h
SIMILARITY_THRESHOLD = 0.86
MAX_ENTRIES = 500
_DB_LOCK = threading.Lock()
_STOPWORDS = {"el", "la", "los", "las", "un", "una", "de", "del", "en", "y", "o", "a", "que", "es", "the", "an", "of", "in", "to", "is", "for"}


def _conn() -> sqlite3.Connection:
    ANDROMEDA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(CACHE_DB_PATH), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS cache_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            model_key TEXT NOT NULL,
            sys_hash TEXT NOT NULL,
            prompt_hash TEXT NOT NULL,
            prompt_norm TEXT NOT NULL,
            tokens_json TEXT NOT NULL,
            reply TEXT NOT NULL,
            provider_used TEXT NOT NULL,
            hits INTEGER NOT NULL DEFAULT 0,
            created_at REAL NOT NULL,
            expires_at REAL NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_cache_lookup ON cache_entries(model_key, sys_hash, prompt_hash)")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS cache_metrics (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            total_hits INTEGER NOT NULL DEFAULT 0,
            total_misses INTEGER NOT NULL DEFAULT 0,
            saved_ms INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.execute("INSERT OR IGNORE INTO cache_metrics (id, total_hits, total_misses, saved_ms) VALUES (1, 0, 0, 0)")
    return conn


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9áéíóúñü]+", _normalize(text))
    filtered = [w for w in words if w not in _STOPWORDS and len(w) > 1]
    return set(filtered or words)


def _sys_hash(system_prompt: str) -> str:
    return hashlib.sha256(_normalize(system_prompt).encode("utf-8")).hexdigest()[:16]


def _prompt_hash(prompt_norm: str) -> str:
    return hashlib.sha256(prompt_norm.encode("utf-8")).hexdigest()[:24]


def _model_key(model_id: str) -> str:
    return (model_id or "auto").strip().lower()


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if inter == 0:
        return 0.0
    return inter / float(len(a | b))


def cache_lookup(model_id: str, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
    p_norm = _normalize(user_prompt)
    if not p_norm or len(p_norm) > 8000:
        return None
    mkey = _model_key(model_id)
    sh = _sys_hash(system_prompt)
    ph = _prompt_hash(p_norm)
    q_tokens = _tokenize(p_norm)
    now = time.time()

    with _DB_LOCK:
        try:
            with _conn() as conn:
                conn.execute("DELETE FROM cache_entries WHERE expires_at < ?", (now,))
                row = conn.execute(
                    "SELECT id, reply, provider_used FROM cache_entries WHERE model_key=? AND sys_hash=? AND prompt_hash=? ORDER BY id DESC LIMIT 1",
                    (mkey, sh, ph),
                ).fetchone()
                match_type = "exact"
                similarity = 1.0

                if not row and len(q_tokens) >= 3:
                    candidates = conn.execute(
                        "SELECT id, tokens_json, reply, provider_used FROM cache_entries WHERE model_key=? AND sys_hash=? ORDER BY id DESC LIMIT 120",
                        (mkey, sh),
                    ).fetchall()
                    best_score = 0.0
                    best_row = None
                    for c in candidates:
                        try:
                            c_tokens = set(json.loads(c["tokens_json"]))
                        except Exception:
                            continue
                        score = _jaccard(q_tokens, c_tokens)
                        if score > best_score:
                            best_score = score
                            best_row = c
                    if best_row is not None and best_score >= SIMILARITY_THRESHOLD:
                        row = best_row
                        match_type = "semantic"
                        similarity = round(best_score, 3)

                if row:
                    conn.execute("UPDATE cache_entries SET hits = hits + 1 WHERE id=?", (row["id"],))
                    conn.execute(
                        "UPDATE cache_metrics SET total_hits = total_hits + 1, saved_ms = saved_ms + 850 WHERE id=1"
                    )
                    conn.commit()
                    return {
                        "reply": str(row["reply"]),
                        "providerUsed": str(row["provider_used"]),
                        "cached": True,
                        "matchType": match_type,
                        "similarity": similarity,
                    }
                conn.execute("UPDATE cache_metrics SET total_misses = total_misses + 1 WHERE id=1")
                conn.commit()
        except Exception:
            return None
    return None


def cache_store(
    model_id: str,
    system_prompt: str,
    user_prompt: str,
    reply: str,
    provider_used: str,
    latency_ms: int = 0,
) -> None:
    p_norm = _normalize(user_prompt)
    clean_reply = (reply or "").strip()
    if not p_norm or not clean_reply or len(p_norm) > 8000 or len(clean_reply) > 16000:
        return
    mkey = _model_key(model_id)
    sh = _sys_hash(system_prompt)
    ph = _prompt_hash(p_norm)
    tokens_json = json.dumps(sorted(_tokenize(p_norm)), ensure_ascii=False)
    now = time.time()
    expires = now + CACHE_TTL_SECONDS

    with _DB_LOCK:
        try:
            with _conn() as conn:
                conn.execute(
                    "DELETE FROM cache_entries WHERE model_key=? AND sys_hash=? AND prompt_hash=?",
                    (mkey, sh, ph),
                )
                conn.execute(
                    """
                    INSERT INTO cache_entries
                    (model_key, sys_hash, prompt_hash, prompt_norm, tokens_json, reply, provider_used, hits, created_at, expires_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                    """,
                    (mkey, sh, ph, p_norm[:1000], tokens_json, clean_reply, provider_used or mkey, now, expires),
                )
                conn.execute(
                    "DELETE FROM cache_entries WHERE id NOT IN (SELECT id FROM cache_entries ORDER BY id DESC LIMIT ?)",
                    (MAX_ENTRIES,),
                )
                conn.commit()
        except Exception:
            pass


def get_cache_stats() -> dict[str, Any]:
    with _DB_LOCK:
        try:
            with _conn() as conn:
                now = time.time()
                conn.execute("DELETE FROM cache_entries WHERE expires_at < ?", (now,))
                entries = int(conn.execute("SELECT COUNT(*) FROM cache_entries").fetchone()[0])
                m = conn.execute("SELECT total_hits, total_misses, saved_ms FROM cache_metrics WHERE id=1").fetchone()
                hits = int(m["total_hits"]) if m else 0
                misses = int(m["total_misses"]) if m else 0
                saved_ms = int(m["saved_ms"]) if m else 0
                total = hits + misses
                hit_rate = round((hits / total) * 100.0, 1) if total > 0 else 0.0
                return {
                    "ok": True,
                    "entries": entries,
                    "totalHits": hits,
                    "totalMisses": misses,
                    "hitRatePct": hit_rate,
                    "savedMs": saved_ms,
                    "ttlHours": int(CACHE_TTL_SECONDS // 3600),
                    "similarityThreshold": SIMILARITY_THRESHOLD,
                    "dbPath": str(CACHE_DB_PATH),
                }
        except Exception as exc:
            return {"ok": False, "error": str(exc)}


def clear_cache() -> dict[str, Any]:
    with _DB_LOCK:
        try:
            with _conn() as conn:
                conn.execute("DELETE FROM cache_entries")
                conn.execute("UPDATE cache_metrics SET total_hits=0, total_misses=0, saved_ms=0 WHERE id=1")
                conn.commit()
            return {"ok": True, "cleared": True}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}


def prewarm_ollama_model(model_name: str = "", keep_alive: str = "30m") -> dict[str, Any]:
    t0 = time.monotonic()
    clean = (model_name or "").strip()
    if clean.startswith("ollama/"):
        clean = clean.split("/", 1)[1]
    if not clean or "/" in clean and not clean.startswith("huihui_ai/"):
        # Pick active model or first installed Ollama model
        try:
            with httpx.Client(timeout=2.5) as client:
                r = client.get(f"{OLLAMA_BASE}/api/tags")
                if r.status_code == 200:
                    models = [str(m.get("name")) for m in (r.json().get("models") or []) if m.get("name")]
                    if models:
                        preferred = "huihui_ai/qwen2.5-abliterate:3b"
                        clean = preferred if preferred in models else models[0]
        except Exception:
            pass
    if not clean:
        return {"ok": False, "error": "No se encontró ningún modelo Ollama instalado para pre-calentar."}

    try:
        with httpx.Client(timeout=60.0) as client:
            r = client.post(
                f"{OLLAMA_BASE}/api/generate",
                json={"model": clean, "prompt": "", "keep_alive": keep_alive, "stream": False},
            )
        ms = int((time.monotonic() - t0) * 1000)
        if r.status_code == 200:
            return {
                "ok": True,
                "model": f"ollama/{clean}",
                "keepAlive": keep_alive,
                "latencyMs": ms,
                "status": "warm",
            }
        return {"ok": False, "model": clean, "error": f"Ollama HTTP {r.status_code}", "latencyMs": ms}
    except Exception as exc:
        return {"ok": False, "model": clean, "error": str(exc), "latencyMs": int((time.monotonic() - t0) * 1000)}
