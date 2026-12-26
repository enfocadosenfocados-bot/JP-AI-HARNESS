"""ANDROMEDA OS — Persistent Global Platform Language Preferences."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ANDROMEDA_HOME = Path.home() / ".andromeda"
PREFS_FILE = ANDROMEDA_HOME / "preferences.json"
_LOCK = threading.RLock()

SUPPORTED_UI_LANGS: dict[str, dict[str, str]] = {
    "es": {"code": "es", "name": "Español", "native": "Español", "flag": "ES"},
    "en": {"code": "en", "name": "English", "native": "English", "flag": "EN"},
    "pt": {"code": "pt", "name": "Portuguese", "native": "Português", "flag": "PT"},
    "fr": {"code": "fr", "name": "French", "native": "Français", "flag": "FR"},
    "de": {"code": "de", "name": "German", "native": "Deutsch", "flag": "DE"},
    "zh": {"code": "zh", "name": "Chinese", "native": "中文", "flag": "ZH"},
    "ja": {"code": "ja", "name": "Japanese", "native": "日本語", "flag": "JA"},
}


def normalize_platform_lang(code: str | None, fallback: str = "es") -> str:
    raw = (code or fallback).strip().lower().replace("_", "-")
    base = raw.split("-", 1)[0]
    if base in SUPPORTED_UI_LANGS:
        return base
    return fallback


def _read_prefs() -> dict[str, Any]:
    with _LOCK:
        if PREFS_FILE.exists():
            try:
                d = json.loads(PREFS_FILE.read_text(encoding="utf-8"))
                if isinstance(d, dict):
                    return d
            except Exception:
                pass
        return {"language": "es"}


def get_platform_language() -> str:
    prefs = _read_prefs()
    return normalize_platform_lang(str(prefs.get("language") or "es"), "es")


def get_platform_language_info() -> dict[str, Any]:
    code = get_platform_language()
    meta = SUPPORTED_UI_LANGS[code]
    return {
        "ok": True,
        "language": code,
        "languageName": meta["native"],
        "supported": list(SUPPORTED_UI_LANGS.values()),
    }


def set_platform_language(lang: str) -> dict[str, Any]:
    code = normalize_platform_lang(lang, "es")
    with _LOCK:
        ANDROMEDA_HOME.mkdir(parents=True, exist_ok=True)
        prefs = _read_prefs()
        prefs["language"] = code
        prefs["updatedAt"] = datetime.now(timezone.utc).isoformat()
        PREFS_FILE.write_text(json.dumps(prefs, indent=2, ensure_ascii=False), encoding="utf-8")
    meta = SUPPORTED_UI_LANGS[code]
    return {
        "ok": True,
        "language": code,
        "languageName": meta["native"],
        "supported": list(SUPPORTED_UI_LANGS.values()),
    }


def language_prompt_instruction(lang: str | None = None) -> str:
    code = normalize_platform_lang(lang or get_platform_language(), "es")
    meta = SUPPORTED_UI_LANGS[code]
    return f"IMPORTANT: Respond strictly, naturally, and completely in {meta['native']} ({meta['name']}, ISO '{code}')."
