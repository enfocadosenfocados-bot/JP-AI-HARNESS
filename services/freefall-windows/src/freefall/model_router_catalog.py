"""ANDROMEDA OS — Unified Multi-LLM Model Catalog, Router, CLI Dispatcher, SSE Streaming & Semantic Cache.

Supports ALL connected models across the harness:
- Auto (smart fallback router)
- Codex CLI (reads ~/.codex/models_cache.json + auth.json)
- Claude Code CLI (checks claude binary + ~/.claude/.credentials.json or ANTHROPIC_API_KEY)
- Ollama Local & Uncensored ($0 cost — auto-detected live from http://127.0.0.1:11434 with keep_alive="30m")
- OpenCode CLI (auto-discovers all live `opencode models`, deduplicating Ollama)
- Antigravity CLI (`agy`, checks binary + auth state under ~/.gemini or ~/.config/antigravity)
- Remote vLLM (OpenAI or Anthropic /v1/messages protocol)
- FreeLLMAPI (http://127.0.0.1:3001/v1)
- Direct Cloud APIs (OpenAI, Anthropic, Gemini, DeepSeek, Groq, Cerebras, GitHub Models, Mistral, OpenRouter incl. Ling-3.3-flash)
- Downloadable Uncensored / OpenModel catalog entries from openmodel_manager.CURATED_OPEN_MODELS
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from collections.abc import Generator
from pathlib import Path
from typing import Any

import httpx

FREELMMAPI_BASE = os.environ.get("FREELMMAPI_BASE_URL", "http://127.0.0.1:3001/v1").rstrip("/")
OLLAMA_BASE = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_KEEP_ALIVE = os.environ.get("OLLAMA_KEEP_ALIVE", "30m")

_UNCENSORED_RE = re.compile(
    r"(abliterat|dolphin|uncensored|heretic|wizard-vicuna|nous-hermes|mythomax|lorablated)",
    re.IGNORECASE,
)
_ANSI_RE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")

_CACHE_LOCK = threading.RLock()
_CATALOG_CACHE: dict[str, Any] = {"ts": 0.0, "data": None}
_OPENCODE_CACHE: dict[str, Any] = {"ts": 0.0, "models": [], "online": False}
_CACHE_TTL_SEC = 60.0

_FALLBACK_CODEX_MODELS = [
    ("gpt-6.3-astra", "GPT-6.3-Astra"),
    ("gpt-6.2-astra", "GPT-6.2-Astra"),
    ("gpt-6.2-sol", "GPT-6.2-Sol"),
    ("gpt-6.1-terra", "GPT-6.1 Terra"),
    ("gpt-6.1-sol", "GPT-6.1-Sol"),
    ("gpt-6-astra", "GPT-6-Astra"),
    ("gpt-6-sol", "GPT-6-Sol"),
    ("gpt-6-luna", "GPT-6-Luna"),
    ("gpt-5.6-luna", "GPT-5.6-Luna"),
]

_CLAUDE_CLI_MODELS = [
    ("claude-opus-4-6", "Claude Opus 4.6"),
    ("claude-sonnet-4-6", "Claude Sonnet 4.6"),
    ("claude-haiku-4-5", "Claude Haiku 4.5"),
    ("sonnet", "Claude Sonnet (latest)"),
    ("opus", "Claude Opus (latest)"),
]


def _cli_env() -> dict[str, str]:
    env = dict(os.environ)
    extra = ["/root/.opencode/bin", "/root/.local/bin", str(Path.home() / ".opencode" / "bin"), str(Path.home() / ".local" / "bin"), "/usr/local/bin", "/usr/bin", "/bin"]
    cur = env.get("PATH", "")
    parts = [p for p in extra if p and p not in cur.split(os.pathsep)]
    env["PATH"] = os.pathsep.join(parts + ([cur] if cur else []))
    env.setdefault("HOME", str(Path.home()))
    return env


def _find_bin(name: str, extra_paths: tuple[str, ...] = ()) -> str:
    found = shutil.which(name, path=_cli_env().get("PATH"))
    if found:
        return found
    for ep in extra_paths:
        p = Path(ep)
        if p.exists() and os.access(p, os.X_OK):
            return str(p)
    return ""


def _strip_ansi(txt: str) -> str:
    return _ANSI_RE.sub("", txt or "").strip()


def _is_uncensored(name: str) -> bool:
    return bool(_UNCENSORED_RE.search(name or ""))


def _get_vault_key(service_hint: str) -> str:
    try:
        from freefall.andromeda_enterprise import _db, _decrypt_secret

        with _db() as conn:
            row = conn.execute(
                "SELECT nonce_b64, cipher_b64, algo FROM vault_secrets WHERE lower(service) LIKE ? OR lower(key_name) LIKE ? ORDER BY updated_at DESC LIMIT 1",
                (f"%{service_hint.lower()}%", f"%{service_hint.lower()}%"),
            ).fetchone()
            if row:
                return _decrypt_secret(row["nonce_b64"], row["cipher_b64"], row["algo"]).strip()
    except Exception:
        pass
    return ""


def _resolve_key(env_name: str, vault_hint: str = "") -> str:
    val = os.getenv(env_name, "").strip()
    if val:
        return val
    if env_name == "GEMINI_API_KEY":
        alt = os.getenv("GOOGLE_API_KEY", "").strip()
        if alt:
            return alt
    if env_name == "DEEPSEEK_API_KEY":
        oc_auth = Path.home() / ".local" / "share" / "opencode" / "auth.json"
        if oc_auth.exists():
            try:
                val = str(json.loads(oc_auth.read_text(encoding="utf-8")).get("deepseek", {}).get("key", "")).strip()
                if val:
                    return val
            except Exception:
                pass
    if vault_hint:
        return _get_vault_key(vault_hint)
    return ""


def _detect_ollama_models() -> list[str]:
    try:
        with httpx.Client(timeout=2.5) as client:
            r = client.get(f"{OLLAMA_BASE}/api/tags")
            if r.status_code == 200:
                return [str(m.get("name")) for m in (r.json().get("models") or []) if m.get("name")]
    except Exception:
        pass
    return []


def _detect_freellmapi_models() -> tuple[bool, list[str]]:
    try:
        with httpx.Client(timeout=2.0) as client:
            r = client.get(f"{FREELMMAPI_BASE}/models")
            if r.status_code == 200:
                data = r.json().get("data") or []
                ids = [str(m.get("id")) for m in data if m.get("id")]
                return True, ids[:25]
    except Exception:
        pass
    return False, []


def _detect_codex_models() -> tuple[bool, list[dict[str, Any]]]:
    bin_path = _find_bin("codex", ("/usr/bin/codex", "/usr/local/bin/codex"))
    auth_ok = (Path.home() / ".codex" / "auth.json").exists() or bool(os.getenv("OPENAI_API_KEY", "").strip())
    connected = bool(bin_path and auth_ok)
    rows: list[tuple[str, str]] = []
    cache_path = Path.home() / ".codex" / "models_cache.json"
    if cache_path.exists():
        try:
            d = json.loads(cache_path.read_text(encoding="utf-8", errors="ignore"))
            for m in (d.get("models") or []):
                if not isinstance(m, dict):
                    continue
                if str(m.get("visibility") or "list") != "list":
                    continue
                slug = str(m.get("slug") or m.get("id") or "").strip()
                name = str(m.get("display_name") or slug).strip()
                if slug:
                    rows.append((slug, name))
        except Exception:
            pass
    if not rows:
        rows = list(_FALLBACK_CODEX_MODELS)

    out: list[dict[str, Any]] = []
    for slug, name in rows:
        out.append({
            "id": f"codex/{slug}",
            "label": f"Codex · {name}",
            "shortLabel": name,
            "provider": "codex",
            "group": "codex",
            "category": "CLI Conectado",
            "cost": "Suscripción Codex",
            "available": connected,
            "installed": bool(bin_path),
            "connected": connected,
            "uncensored": False,
            "downloadable": False,
        })
    return connected, out


def _detect_claude_cli_models() -> tuple[bool, list[dict[str, Any]]]:
    bin_path = _find_bin("claude", ("/usr/bin/claude", "/usr/local/bin/claude"))
    cred_path = Path.home() / ".claude" / ".credentials.json"
    auth_ok = cred_path.exists() or bool(_resolve_key("ANTHROPIC_API_KEY", "anthropic"))
    connected = bool(bin_path and auth_ok)
    out: list[dict[str, Any]] = []
    for slug, name in _CLAUDE_CLI_MODELS:
        out.append({
            "id": f"claude/{slug}",
            "label": f"Claude Code · {name}",
            "shortLabel": name,
            "provider": "claude",
            "group": "claude",
            "category": "CLI Conectado",
            "cost": "Suscripción Claude",
            "available": connected,
            "installed": bool(bin_path),
            "connected": connected,
            "uncensored": False,
            "downloadable": False,
        })
    return connected, out


def _detect_opencode_models(force_refresh: bool = False) -> tuple[bool, list[str]]:
    now = time.monotonic()
    with _CACHE_LOCK:
        if not force_refresh and _OPENCODE_CACHE["models"] and (now - _OPENCODE_CACHE["ts"]) < _CACHE_TTL_SEC:
            return bool(_OPENCODE_CACHE["online"]), list(_OPENCODE_CACHE["models"])

    bin_path = _find_bin("opencode", ("/root/.opencode/bin/opencode", str(Path.home() / ".opencode" / "bin" / "opencode")))
    if not bin_path:
        return False, []
    found: list[str] = []
    try:
        res = subprocess.run(
            [bin_path, "models"],
            env=_cli_env(),
            capture_output=True,
            text=True,
            timeout=8,
        )
        if res.returncode == 0:
            for line in (_strip_ansi(res.stdout) or "").splitlines():
                tok = line.strip()
                if not tok or "/" not in tok or " " in tok:
                    continue
                if tok.startswith("ollama/"):
                    continue
                if tok not in found:
                    found.append(tok)
    except Exception:
        pass
    online = bool(bin_path and found)
    with _CACHE_LOCK:
        _OPENCODE_CACHE["ts"] = now
        _OPENCODE_CACHE["online"] = online
        _OPENCODE_CACHE["models"] = list(found)
    return online, found


def _detect_antigravity_models() -> tuple[bool, list[dict[str, Any]]]:
    bin_path = _find_bin("agy", ("/root/.local/bin/agy", str(Path.home() / ".local" / "bin" / "agy")))
    auth_ok = False
    for p in (
        Path.home() / ".gemini" / "oauth_creds.json",
        Path.home() / ".gemini" / "antigravity" / "credentials.json",
        Path.home() / ".config" / "antigravity" / "auth.json",
        Path.home() / ".config" / "antigravity" / "credentials.json",
    ):
        if p.exists():
            auth_ok = True
            break
    if not auth_ok and os.getenv("GEMINI_API_KEY", "").strip():
        auth_ok = True
    connected = bool(bin_path and auth_ok)
    items = []
    for slug, name in [
        ("auto", "Antigravity Auto"),
        ("gemini-2.5-pro", "Gemini 2.5 Pro"),
        ("gemini-2.5-flash", "Gemini 2.5 Flash"),
    ]:
        items.append({
            "id": f"antigravity/{slug}",
            "label": f"Antigravity · {name}",
            "shortLabel": name,
            "provider": "antigravity",
            "group": "antigravity",
            "category": "CLI Google",
            "cost": "Suscripción Antigravity",
            "available": connected,
            "installed": bool(bin_path),
            "connected": connected,
            "uncensored": False,
            "downloadable": False,
        })
    return connected, items


def _detect_vllm_models() -> tuple[bool, list[dict[str, Any]]]:
    try:
        from freefall.openmodel_manager import get_vllm_status

        st = get_vllm_status()
        if st.get("configured") and st.get("online"):
            out = []
            for vm in (st.get("models") or []):
                vm_s = str(vm).strip()
                if not vm_s:
                    continue
                out.append({
                    "id": f"vllm/{vm_s}",
                    "label": f"vLLM Remoto · {vm_s}",
                    "shortLabel": vm_s,
                    "provider": "vllm",
                    "group": "vllm",
                    "category": "Servidor Remoto",
                    "cost": "Self-hosted",
                    "available": True,
                    "installed": True,
                    "connected": True,
                    "uncensored": _is_uncensored(vm_s),
                    "downloadable": False,
                })
            return bool(out), out
    except Exception:
        pass
    return False, []


def get_models_catalog(force_refresh: bool = False) -> dict[str, Any]:
    now = time.monotonic()
    with _CACHE_LOCK:
        cached = _CATALOG_CACHE.get("data")
        if not force_refresh and cached is not None and (now - float(_CATALOG_CACHE.get("ts") or 0.0)) < _CACHE_TTL_SEC:
            out_copy = dict(cached)
            try:
                from freefall.openmodel_manager import get_selected_model

                out_copy["selectedModel"] = get_selected_model()
            except Exception:
                pass
            return out_copy

    models: list[dict[str, Any]] = [
        {
            "id": "auto",
            "label": "Auto (Mejor disponible)",
            "shortLabel": "Auto",
            "provider": "auto",
            "group": "auto",
            "category": "Smart Router",
            "cost": "auto",
            "available": True,
            "installed": True,
            "connected": True,
            "uncensored": False,
            "downloadable": False,
        }
    ]
    seen_ids: set[str] = {"auto"}

    def _add(item: dict[str, Any]) -> None:
        mid = str(item.get("id") or "").strip()
        if not mid or mid in seen_ids:
            return
        seen_ids.add(mid)
        models.append(item)

    # 1. FreeLLMAPI Auto-Free Router
    free_online, free_ids = _detect_freellmapi_models()
    _add({
        "id": "freellmapi/auto-free",
        "label": f"FreeLLMAPI Auto-Free Router ($0 · 0 MB{' · ONLINE' if free_online else ''})",
        "shortLabel": "FreeLLMAPI Auto-Free",
        "provider": "freellmapi",
        "group": "freellmapi",
        "category": "Gratis ($0)",
        "cost": "$0 · 0 MB",
        "available": True,
        "installed": True,
        "connected": free_online,
        "uncensored": False,
        "downloadable": False,
    })
    for fid in free_ids[:12]:
        _add({
            "id": f"freellmapi/{fid}",
            "label": f"FreeLLMAPI · {fid}",
            "shortLabel": fid,
            "provider": "freellmapi",
            "group": "freellmapi",
            "category": "Gratis ($0)",
            "cost": "$0",
            "available": True,
            "installed": True,
            "connected": free_online,
            "uncensored": _is_uncensored(fid),
            "downloadable": False,
        })

    # 2. Ollama Local Installed (Uncensored first, then standard)
    ollama_models = _detect_ollama_models()
    installed_ollama_set = set(ollama_models)
    for om in ollama_models:
        unc = _is_uncensored(om)
        _add({
            "id": f"ollama/{om}",
            "label": f"Ollama Local ($0){' · Uncensored' if unc else ''} · {om}",
            "shortLabel": om,
            "provider": "ollama",
            "group": "ollama-uncensored" if unc else "ollama",
            "category": "Uncensored ($0)" if unc else "Ollama ($0)",
            "cost": "$0 · Local",
            "available": True,
            "installed": True,
            "connected": True,
            "uncensored": unc,
            "downloadable": False,
        })

    # 3. Codex CLI Connected Models
    codex_connected, codex_items = _detect_codex_models()
    for it in codex_items:
        _add(it)

    # 4. Claude Code CLI Connected Models
    claude_connected, claude_items = _detect_claude_cli_models()
    for it in claude_items:
        _add(it)

    # 5. OpenCode Live Models (Free + Connected Providers)
    oc_online, oc_models = _detect_opencode_models(force_refresh=force_refresh)
    ds_key_ok = bool(_resolve_key("DEEPSEEK_API_KEY", "deepseek"))
    if oc_models:
        for om_id in oc_models:
            prov, _, rest = om_id.partition("/")
            is_free = om_id.endswith("-free") or om_id == "opencode/big-pickle"
            nice_name = rest.replace("-", " ").title() if prov == "opencode" else rest
            _add({
                "id": om_id,
                "label": f"{prov.title()} · {nice_name}{' (Free)' if is_free else ''}",
                "shortLabel": nice_name,
                "provider": "opencode" if prov == "opencode" else prov,
                "group": "opencode",
                "category": "Gratis ($0)" if is_free else "OpenCode Conectado",
                "cost": "$0 · 0 MB" if is_free else "API / OpenCode",
                "available": True,
                "installed": True,
                "connected": True,
                "uncensored": _is_uncensored(om_id),
                "downloadable": False,
            })
    else:
        for oid, olabel in [
            ("opencode/iceman-free", "Iceman Free"),
            ("opencode/mimo-v2.6-flash-free", "MiMo V2.6 Flash Free"),
            ("opencode/muse-ember-1.1-free", "Muse Ember 1.1 Free"),
            ("opencode/nemotron-3.5-lightning-free", "Nemotron 3.5 Lightning Free"),
            ("opencode/nemotron-3.5-super-vl-free", "Nemotron 3.5 Super VL Free"),
            ("opencode/deepseek-v4.1-flash-free", "DeepSeek V4.1 Flash Free"),
        ]:
            _add({
                "id": oid,
                "label": f"OpenCode · {olabel}",
                "shortLabel": olabel,
                "provider": "opencode",
                "group": "opencode",
                "category": "Gratis ($0)",
                "cost": "$0 · 0 MB",
                "available": True,
                "installed": oc_online,
                "connected": oc_online,
                "uncensored": False,
                "downloadable": False,
            })

    # 6. Antigravity CLI
    agy_connected, agy_items = _detect_antigravity_models()
    for it in agy_items:
        _add(it)

    # 7. Remote vLLM
    vllm_connected, vllm_items = _detect_vllm_models()
    for it in vllm_items:
        _add(it)

    # 8. Direct Cloud API Providers
    oai_ok = bool(_resolve_key("OPENAI_API_KEY", "openai"))
    ant_ok = bool(_resolve_key("ANTHROPIC_API_KEY", "anthropic"))
    gem_ok = bool(_resolve_key("GEMINI_API_KEY", "gemini"))
    groq_ok = bool(_resolve_key("GROQ_API_KEY", "groq"))
    cer_ok = bool(_resolve_key("CEREBRAS_API_KEY", "cerebras"))
    gh_ok = bool(_resolve_key("GITHUB_TOKEN", "github"))
    mis_ok = bool(_resolve_key("MISTRAL_API_KEY", "mistral"))
    or_ok = bool(_resolve_key("OPENROUTER_API_KEY", "openrouter"))

    cloud_defs = [
        ("openai/gpt-4o", "OpenAI API · GPT-4o", "GPT-4o", "openai", "api", oai_ok),
        ("openai/gpt-4o-mini", "OpenAI API · GPT-4o mini", "GPT-4o mini", "openai", "api", oai_ok),
        ("anthropic/claude-sonnet-4-5", "Anthropic API · Claude Sonnet 4.5", "Claude Sonnet 4.5", "anthropic", "api", ant_ok),
        ("gemini/gemini-2.5-flash", "Google Gemini API · Gemini 2.5 Flash", "Gemini 2.5 Flash", "gemini", "$0 tier", gem_ok),
        ("deepseek/deepseek-chat", "DeepSeek · DeepSeek Chat (V3/V4)", "DeepSeek Chat", "deepseek", "low", ds_key_ok),
        ("deepseek/deepseek-reasoner", "DeepSeek · DeepSeek Reasoner (R1)", "DeepSeek R1", "deepseek", "low", ds_key_ok),
        ("groq/llama-3.3-70b-versatile", "Groq · Llama 3.3 70B (Ultra-rápido)", "Groq Llama 70B", "groq", "$0 tier", groq_ok),
        ("cerebras/llama-3.3-70b", "Cerebras · Llama 3.3 70B", "Cerebras Llama 70B", "cerebras", "$0 tier", cer_ok),
        ("github/gpt-4o-mini", "GitHub Models · GPT-4o mini", "GH GPT-4o mini", "github", "$0 tier", gh_ok),
        ("mistral/mistral-small-latest", "Mistral · Mistral Small", "Mistral Small", "mistral", "$0 tier", mis_ok),
        ("openrouter/anthropic/claude-3.5-sonnet", "OpenRouter · Claude 3.5 Sonnet", "OR Claude 3.5", "openrouter", "api", or_ok),
        ("openrouter/openai/gpt-4o-mini", "OpenRouter · GPT-4o mini", "OR GPT-4o mini", "openrouter", "api", or_ok),
        ("openrouter/google/gemini-2.0-flash-001", "OpenRouter · Gemini 2.0 Flash", "OR Gemini 2.0", "openrouter", "api", or_ok),
        ("openrouter/deepseek/deepseek-r1:free", "OpenRouter · DeepSeek R1 Free", "OR DeepSeek R1 Free", "openrouter", "$0", or_ok),
        ("openrouter/inclusionai/ling-3.3-flash", "OpenRouter · Ling-3.3-flash (560B MoE · 1M · MIT)", "Ling-3.3-flash", "openrouter", "api", or_ok),
    ]
    for cid, clabel, cshort, cprov, ccost, cavail in cloud_defs:
        _add({
            "id": cid,
            "label": clabel,
            "shortLabel": cshort,
            "provider": cprov,
            "group": "cloud-api",
            "category": "Cloud API",
            "cost": ccost,
            "available": cavail,
            "installed": cavail,
            "connected": cavail,
            "uncensored": False,
            "downloadable": False,
        })

    # 9. Downloadable Uncensored & OpenModel curated entries not yet installed locally
    try:
        from freefall.openmodel_manager import CURATED_OPEN_MODELS

        for cm in CURATED_OPEN_MODELS:
            oname = str(cm.get("ollamaName") or "").strip()
            if not oname or oname in installed_ollama_set:
                continue
            mid = f"ollama/{oname}"
            unc = bool(cm.get("uncensored")) or _is_uncensored(oname)
            size_lbl = str(cm.get("sizeLabel") or "")
            disp = str(cm.get("name") or oname)
            _add({
                "id": mid,
                "label": f"Instalar · {disp} ({size_lbl})",
                "shortLabel": oname,
                "provider": "ollama",
                "group": "downloadable",
                "category": "Uncensored (Instalar)" if unc else "Ollama (Instalar)",
                "cost": f"$0 · {size_lbl}",
                "available": False,
                "installed": False,
                "connected": False,
                "uncensored": unc,
                "downloadable": True,
            })
    except Exception:
        pass

    selected_model = "freellmapi/auto-free"
    try:
        from freefall.openmodel_manager import get_selected_model

        selected_model = get_selected_model()
    except Exception:
        pass

    connected_count = sum(1 for m in models if m.get("connected") and m.get("id") != "auto")
    uncensored_count = sum(1 for m in models if m.get("uncensored"))

    payload = {
        "ok": True,
        "freellmapiOnline": free_online,
        "freellmapiBaseUrl": FREELMMAPI_BASE,
        "ollamaCount": len(ollama_models),
        "ollamaModels": ollama_models,
        "selectedModel": selected_model,
        "totalCount": len(models),
        "connectedCount": connected_count,
        "uncensoredCount": uncensored_count,
        "providersSummary": {
            "codex": codex_connected,
            "claude": claude_connected,
            "opencode": oc_online,
            "ollama": len(ollama_models) > 0,
            "antigravity": agy_connected,
            "vllm": vllm_connected,
            "freellmapi": free_online,
            "deepseek": ds_key_ok,
            "openrouter": or_ok,
            "openai": oai_ok,
            "anthropic": ant_ok,
            "gemini": gem_ok,
        },
        "models": models,
    }
    with _CACHE_LOCK:
        _CATALOG_CACHE["ts"] = now
        _CATALOG_CACHE["data"] = payload
    return payload


get_model_catalog = get_models_catalog


def _endpoint_for_model(model_id: str) -> tuple[str, str, str, str] | None:
    mid = (model_id or "").strip()
    if not mid or mid == "auto":
        return None
    if mid.startswith("vllm/"):
        vm = mid.split("/", 1)[1]
        v_url = os.getenv("VLLM_BASE_URL", "").strip().rstrip("/")
        v_key = os.getenv("VLLM_API_KEY", "").strip()
        v_proto = "auto"
        try:
            from freefall.openmodel_manager import _load_vllm_config

            vcfg = _load_vllm_config()
            if vcfg.get("baseUrl"):
                v_url = str(vcfg["baseUrl"]).rstrip("/")
                v_key = str(vcfg.get("apiKey") or v_key)
                v_proto = str(vcfg.get("apiProtocol") or "auto").lower()
        except Exception:
            pass
        if v_url:
            base_v1 = v_url if v_url.endswith("/v1") else f"{v_url}/v1"
            if v_proto == "anthropic":
                return ("vllm-anthropic", f"{base_v1}/messages", v_key or "EMPTY", vm)
            return ("vllm", f"{base_v1}/chat/completions", v_key or "EMPTY", vm)
    if mid.startswith("ollama/"):
        return ("ollama", f"{OLLAMA_BASE}/v1/chat/completions", "ollama", mid.split("/", 1)[1])
    if mid.startswith("freellmapi/"):
        m = mid.split("/", 1)[1]
        if m == "auto-free":
            m = "auto"
        return ("freellmapi", f"{FREELMMAPI_BASE}/chat/completions", os.getenv("FREELMMAPI_API_KEY", "free"), m)
    if mid.startswith("openai/"):
        key = _resolve_key("OPENAI_API_KEY", "openai")
        if key:
            return ("openai", "https://api.openai.com/v1/chat/completions", key, mid.split("/", 1)[1])
    if mid.startswith("anthropic/"):
        key = _resolve_key("ANTHROPIC_API_KEY", "anthropic")
        if key:
            return ("anthropic", "https://api.anthropic.com/v1/messages", key, mid.split("/", 1)[1])
    if mid.startswith("gemini/"):
        key = _resolve_key("GEMINI_API_KEY", "gemini")
        if key:
            return ("gemini", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", key, mid.split("/", 1)[1])
    if mid.startswith("deepseek/"):
        key = _resolve_key("DEEPSEEK_API_KEY", "deepseek")
        if key:
            return ("deepseek", "https://api.deepseek.com/v1/chat/completions", key, mid.split("/", 1)[1])
    if mid.startswith("openrouter/"):
        key = _resolve_key("OPENROUTER_API_KEY", "openrouter")
        if key:
            return ("openrouter", "https://openrouter.ai/api/v1/chat/completions", key, mid.split("/", 1)[1])
    if mid.startswith("groq/"):
        key = _resolve_key("GROQ_API_KEY", "groq")
        if key:
            return ("groq", "https://api.groq.com/openai/v1/chat/completions", key, mid.split("/", 1)[1])
    if mid.startswith("cerebras/"):
        key = _resolve_key("CEREBRAS_API_KEY", "cerebras")
        if key:
            return ("cerebras", "https://api.cerebras.ai/v1/chat/completions", key, mid.split("/", 1)[1])
    if mid.startswith("github/"):
        key = _resolve_key("GITHUB_TOKEN", "github")
        if key:
            return ("github", "https://models.inference.ai.azure.com/chat/completions", key, mid.split("/", 1)[1])
    if mid.startswith("mistral/"):
        key = _resolve_key("MISTRAL_API_KEY", "mistral")
        if key:
            return ("mistral", "https://api.mistral.ai/v1/chat/completions", key, mid.split("/", 1)[1])
    return None


def _is_cli_model(model_id: str) -> bool:
    mid = (model_id or "").strip()
    if mid.startswith(("codex/", "claude/", "opencode/", "antigravity/")):
        return True
    if mid in ("deepseek/deepseek-flash", "deepseek/deepseek-v4-pro"):
        return not bool(_resolve_key("DEEPSEEK_API_KEY", "deepseek"))
    return False


def _call_cli_model(
    model_id: str,
    system_prompt: str,
    user_prompt: str,
    timeout: float = 90.0,
) -> tuple[str, str] | None:
    mid = (model_id or "").strip()
    combined = f"{system_prompt.strip()}\n\n{user_prompt.strip()}" if system_prompt.strip() else user_prompt.strip()
    env = _cli_env()

    if mid.startswith("codex/"):
        bin_path = _find_bin("codex", ("/usr/bin/codex", "/usr/local/bin/codex"))
        if not bin_path:
            return None
        slug = mid.split("/", 1)[1]
        tmp_path = ""
        try:
            with tempfile.NamedTemporaryFile(prefix="andromeda_codex_", suffix=".txt", delete=False) as tf:
                tmp_path = tf.name
            res = subprocess.run(
                [bin_path, "exec", "--skip-git-repo-check", "-m", slug, "-o", tmp_path, combined],
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            txt = ""
            if tmp_path and Path(tmp_path).exists():
                txt = Path(tmp_path).read_text(encoding="utf-8", errors="ignore").strip()
            if not txt:
                txt = _strip_ansi(res.stdout)
            if txt and res.returncode == 0:
                return f"codex/{slug}", txt
        except Exception:
            return None
        finally:
            if tmp_path:
                try:
                    Path(tmp_path).unlink(missing_ok=True)
                except Exception:
                    pass
        return None

    if mid.startswith("claude/"):
        bin_path = _find_bin("claude", ("/usr/bin/claude", "/usr/local/bin/claude"))
        if not bin_path:
            return None
        slug = mid.split("/", 1)[1]
        try:
            res = subprocess.run(
                [bin_path, "-p", "--model", slug, "--output-format", "text", "--no-session-persistence"],
                input=combined,
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            txt = _strip_ansi(res.stdout)
            if res.returncode == 0 and txt and "limit" not in txt.lower()[:80]:
                return f"claude/{slug}", txt
            if res.returncode == 0 and txt:
                return f"claude/{slug}", txt
        except Exception:
            return None
        return None

    if mid.startswith("opencode/") or mid in ("deepseek/deepseek-flash", "deepseek/deepseek-v4-pro"):
        bin_path = _find_bin("opencode", ("/root/.opencode/bin/opencode", str(Path.home() / ".opencode" / "bin" / "opencode")))
        if not bin_path:
            return None
        try:
            res = subprocess.run(
                [bin_path, "run", "-m", mid, "--format", "default", combined],
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            txt = _strip_ansi(res.stdout)
            # Remove opencode banner line if present (starts with "> build ·")
            cleaned_lines = [ln for ln in txt.splitlines() if not ln.strip().startswith("> build")]
            out_txt = "\n".join(cleaned_lines).strip()
            if res.returncode == 0 and out_txt:
                return mid, out_txt
        except Exception:
            return None
        return None

    if mid.startswith("antigravity/"):
        bin_path = _find_bin("agy", ("/root/.local/bin/agy", str(Path.home() / ".local" / "bin" / "agy")))
        if not bin_path:
            return None
        slug = mid.split("/", 1)[1]
        cmd = [bin_path, "-p", "--print-timeout", f"{int(min(90, max(15, timeout)))}s", "--disable-slash-commands"]
        if slug and slug != "auto":
            cmd.extend(["--model", slug])
        cmd.append(combined)
        try:
            res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout)
            txt = _strip_ansi(res.stdout)
            if res.returncode == 0 and txt:
                return f"antigravity/{slug}", txt
        except Exception:
            return None
        return None

    return None


def _build_endpoints(model_id: str) -> list[tuple[str, str, str, str]]:
    endpoints: list[tuple[str, str, str, str]] = []
    chosen = _endpoint_for_model(model_id)
    if chosen:
        endpoints.append(chosen)

    ds_key = _resolve_key("DEEPSEEK_API_KEY", "deepseek")
    or_key = _resolve_key("OPENROUTER_API_KEY", "openrouter")
    if ds_key:
        endpoints.append(("deepseek", "https://api.deepseek.com/v1/chat/completions", ds_key, "deepseek-chat"))
    if or_key:
        endpoints.append(("openrouter", "https://openrouter.ai/api/v1/chat/completions", or_key, "deepseek/deepseek-chat"))
    endpoints.append(("freellmapi", f"{FREELMMAPI_BASE}/chat/completions", "free", "auto"))

    local_default = os.getenv("OLLAMA_DEFAULT_MODEL", "huihui_ai/qwen2.5-abliterate:3b")
    installed_ollama = _detect_ollama_models()
    if installed_ollama and local_default not in installed_ollama:
        local_default = installed_ollama[0]
    endpoints.append(("ollama", f"{OLLAMA_BASE}/v1/chat/completions", "ollama", local_default))
    return endpoints


def call_llm_with_model(
    system_prompt: str,
    user_prompt: str,
    model_id: str = "auto",
    temperature: float = 0.35,
    timeout: float = 75.0,
    max_tokens: int | None = None,
    use_cache: bool = True,
) -> tuple[str, str]:
    """Call ANY connected LLM (CLI or API) with semantic cache, Ollama keep_alive='30m' & automatic fallback."""
    t0 = time.monotonic()
    if use_cache:
        try:
            from freefall.semantic_cache import cache_lookup

            hit = cache_lookup(model_id, system_prompt, user_prompt)
            if hit:
                return f"{hit['providerUsed']} [cache:{hit['matchType']}]", hit["reply"]
        except Exception:
            pass

    if _is_cli_model(model_id):
        cli_res = _call_cli_model(model_id, system_prompt, user_prompt, timeout=timeout)
        if cli_res and cli_res[1]:
            provider_used, content = cli_res
            if use_cache:
                try:
                    from freefall.semantic_cache import cache_store

                    cache_store(model_id, system_prompt, user_prompt, content, provider_used, int((time.monotonic() - t0) * 1000))
                except Exception:
                    pass
            return provider_used, content

    for provider, url, key, model in _build_endpoints(model_id):
        try:
            if provider in ("vllm-anthropic", "anthropic"):
                a_body: dict[str, Any] = {
                    "model": model,
                    "max_tokens": int(max_tokens) if (max_tokens is not None and int(max_tokens) > 0) else 1024,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                    "temperature": temperature,
                }
                headers = {
                    "x-api-key": key or "EMPTY",
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                }
                if provider == "vllm-anthropic":
                    headers["Authorization"] = f"Bearer {key or 'EMPTY'}"
                with httpx.Client(timeout=timeout) as client:
                    r = client.post(url, headers=headers, json=a_body)
                    if r.status_code == 200:
                        blocks = r.json().get("content") or []
                        content = "".join(str(b.get("text") or "") for b in blocks if isinstance(b, dict)).strip()
                        if content:
                            provider_used = f"{provider}/{model}"
                            if use_cache:
                                try:
                                    from freefall.semantic_cache import cache_store

                                    cache_store(model_id, system_prompt, user_prompt, content, provider_used, int((time.monotonic() - t0) * 1000))
                                except Exception:
                                    pass
                            return provider_used, content
                continue

            body: dict[str, Any] = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": temperature,
            }
            if provider == "ollama":
                body["keep_alive"] = OLLAMA_KEEP_ALIVE
            if max_tokens is not None and int(max_tokens) > 0:
                body["max_tokens"] = int(max_tokens)
            req_timeout = 2.0 if provider == "freellmapi" else timeout
            with httpx.Client(timeout=req_timeout) as client:
                r = client.post(
                    url,
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json=body,
                )
                if r.status_code == 200:
                    content = r.json()["choices"][0]["message"]["content"].strip()
                    if content:
                        provider_used = f"{provider}/{model}"
                        if use_cache:
                            try:
                                from freefall.semantic_cache import cache_store

                                cache_store(
                                    model_id,
                                    system_prompt,
                                    user_prompt,
                                    content,
                                    provider_used,
                                    int((time.monotonic() - t0) * 1000),
                                )
                            except Exception:
                                pass
                        return provider_used, content
        except Exception:
            continue
    return "fallback", ""


def stream_llm_with_model(
    system_prompt: str,
    user_prompt: str,
    model_id: str = "auto",
    temperature: float = 0.35,
    timeout: float = 75.0,
    max_tokens: int | None = None,
    use_cache: bool = True,
) -> Generator[dict[str, Any], None, None]:
    """Yield SSE event dicts: meta, token (delta), done (full reply + metrics), or error."""
    t0 = time.monotonic()
    if use_cache:
        try:
            from freefall.semantic_cache import cache_lookup

            hit = cache_lookup(model_id, system_prompt, user_prompt)
            if hit:
                ms = max(1, int((time.monotonic() - t0) * 1000))
                yield {
                    "type": "meta",
                    "providerUsed": hit["providerUsed"],
                    "cached": True,
                    "matchType": hit["matchType"],
                    "similarity": hit["similarity"],
                }
                yield {"type": "token", "delta": hit["reply"]}
                yield {
                    "type": "done",
                    "reply": hit["reply"],
                    "providerUsed": hit["providerUsed"],
                    "cached": True,
                    "matchType": hit["matchType"],
                    "ttftMs": ms,
                    "latencyMs": ms,
                }
                return
        except Exception:
            pass

    if _is_cli_model(model_id):
        cli_res = _call_cli_model(model_id, system_prompt, user_prompt, timeout=timeout)
        if cli_res and cli_res[1]:
            provider_used, reply = cli_res
            ms = max(1, int((time.monotonic() - t0) * 1000))
            yield {"type": "meta", "providerUsed": provider_used, "cached": False}
            # Stream in smooth chunks
            step = 32
            for i in range(0, len(reply), step):
                yield {"type": "token", "delta": reply[i : i + step]}
            if use_cache:
                try:
                    from freefall.semantic_cache import cache_store

                    cache_store(model_id, system_prompt, user_prompt, reply, provider_used, ms)
                except Exception:
                    pass
            yield {
                "type": "done",
                "reply": reply,
                "providerUsed": provider_used,
                "cached": False,
                "ttftMs": ms,
                "latencyMs": ms,
            }
            return

    for provider, url, key, model in _build_endpoints(model_id):
        if provider in ("vllm-anthropic", "anthropic"):
            continue
        body: dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "stream": True,
        }
        if provider == "ollama":
            body["keep_alive"] = OLLAMA_KEEP_ALIVE
        if max_tokens is not None and int(max_tokens) > 0:
            body["max_tokens"] = int(max_tokens)
        req_timeout = 2.0 if provider == "freellmapi" else timeout
        provider_used = f"{provider}/{model}"
        chunks: list[str] = []
        ttft_ms = 0
        try:
            with httpx.Client(timeout=req_timeout) as client:
                with client.stream(
                    "POST",
                    url,
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json=body,
                ) as r:
                    if r.status_code != 200:
                        continue
                    yield {"type": "meta", "providerUsed": provider_used, "cached": False}
                    for raw_line in r.iter_lines():
                        if not raw_line or not raw_line.startswith("data:"):
                            continue
                        data_str = raw_line[5:].strip()
                        if data_str == "[DONE]":
                            break
                        try:
                            obj = json.loads(data_str)
                            delta = obj.get("choices", [{}])[0].get("delta", {}).get("content") or ""
                            if delta:
                                if not ttft_ms:
                                    ttft_ms = int((time.monotonic() - t0) * 1000)
                                chunks.append(delta)
                                yield {"type": "token", "delta": delta}
                        except Exception:
                            continue
            reply = "".join(chunks).strip()
            if reply:
                total_ms = int((time.monotonic() - t0) * 1000)
                if use_cache:
                    try:
                        from freefall.semantic_cache import cache_store

                        cache_store(model_id, system_prompt, user_prompt, reply, provider_used, total_ms)
                    except Exception:
                        pass
                yield {
                    "type": "done",
                    "reply": reply,
                    "providerUsed": provider_used,
                    "cached": False,
                    "ttftMs": ttft_ms or total_ms,
                    "latencyMs": total_ms,
                }
                return
        except Exception:
            continue

    yield {
        "type": "error",
        "error": "No se pudo obtener stream de ningún proveedor (revisa Codex, Claude, Ollama, OpenCode, FreeLLMAPI o API keys).",
        "latencyMs": int((time.monotonic() - t0) * 1000),
    }
