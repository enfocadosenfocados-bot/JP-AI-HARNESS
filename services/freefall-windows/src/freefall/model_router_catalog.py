"""ANDROMEDA OS — Unified Multi-LLM Model Catalog & Router.

Supports:
- FreeLLMAPI (github.com/tashfeenahmed/freellmapi on http://127.0.0.1:3001/v1)
- Direct Free-Tier Providers (Groq, Cerebras, Google AI Studio, GitHub Models, Mistral) via Vault or ENV
- DeepSeek API (deepseek-chat, deepseek-reasoner)
- OpenRouter API (Claude, GPT-4o, Gemini, DeepSeek R1)
- Local Ollama ($0 cost — auto-detected live from http://127.0.0.1:11434)
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import httpx


FREELMMAPI_BASE = os.environ.get("FREELMMAPI_BASE_URL", "http://127.0.0.1:3001/v1").rstrip("/")
OLLAMA_BASE = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")


def _get_vault_key(service_hint: str) -> str:
    """Safely look up an encrypted API key from Andromeda Vault if available."""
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


def get_models_catalog() -> dict[str, Any]:
    """Return all available models for Global Suite Selector and 3-Model Multi-LLM Council."""
    models: list[dict[str, str]] = [
        {"id": "auto", "label": "⚡ Auto (Mejor disponible)", "provider": "auto", "cost": "auto"},
    ]

    # 1. FreeLLMAPI (tashfeenahmed/freellmapi)
    free_online, free_ids = _detect_freellmapi_models()
    models.append({
        "id": "freellmapi/auto",
        "label": f"🆓 FreeLLMAPI Auto ({'ONLINE' if free_online else 'via :3001'})",
        "provider": "freellmapi",
        "cost": "$0",
        "available": True,
    })
    for fid in free_ids[:10]:
        models.append({"id": f"freellmapi/{fid}", "label": f"🆓 FreeLLMAPI · {fid}", "provider": "freellmapi", "cost": "$0", "available": True})

    # 2. Direct Free-Tier Cloud Providers (supported by freellmapi ecosystem)
    models.extend([
        {"id": "groq/llama-3.3-70b-versatile", "label": "🆓 Groq · Llama 3.3 70B (Ultra-rápido)", "provider": "groq", "cost": "$0 tier", "available": bool(_resolve_key("GROQ_API_KEY", "groq"))},
        {"id": "cerebras/llama-3.3-70b", "label": "🆓 Cerebras · Llama 3.3 70B", "provider": "cerebras", "cost": "$0 tier", "available": bool(_resolve_key("CEREBRAS_API_KEY", "cerebras"))},
        {"id": "github/gpt-4o-mini", "label": "🆓 GitHub Models · GPT-4o mini", "provider": "github", "cost": "$0 tier", "available": bool(_resolve_key("GITHUB_TOKEN", "github"))},
        {"id": "mistral/mistral-small-latest", "label": "🆓 Mistral · Mistral Small", "provider": "mistral", "cost": "$0 tier", "available": bool(_resolve_key("MISTRAL_API_KEY", "mistral"))},
    ])

    # 3. DeepSeek
    ds_ok = bool(_resolve_key("DEEPSEEK_API_KEY", "deepseek"))
    models.extend([
        {"id": "deepseek/deepseek-chat", "label": "💎 DeepSeek · DeepSeek Chat (V3/V4)", "provider": "deepseek", "cost": "low", "available": ds_ok},
        {"id": "deepseek/deepseek-reasoner", "label": "🧠 DeepSeek · Reasoner (R1)", "provider": "deepseek", "cost": "low", "available": ds_ok},
    ])

    # 4. OpenRouter Frontier
    or_ok = bool(_resolve_key("OPENROUTER_API_KEY", "openrouter"))
    models.extend([
        {"id": "openrouter/anthropic/claude-3.7-sonnet", "label": "🔥 OpenRouter · Claude 3.7 Sonnet", "provider": "openrouter", "cost": "pro", "available": or_ok},
        {"id": "openrouter/openai/gpt-4o", "label": "🔥 OpenRouter · OpenAI GPT-4o", "provider": "openrouter", "cost": "pro", "available": or_ok},
        {"id": "openrouter/google/gemini-2.5-pro", "label": "🔥 OpenRouter · Gemini 2.5 Pro", "provider": "openrouter", "cost": "pro", "available": or_ok},
        {"id": "openrouter/deepseek/deepseek-r1:free", "label": "🆓 OpenRouter · DeepSeek R1 Free", "provider": "openrouter", "cost": "$0", "available": or_ok},
    ])

    # 5. Local Ollama ($0)
    ollama_models = _detect_ollama_models()
    for om in ollama_models:
        models.append({"id": f"ollama/{om}", "label": f"🦙 Ollama Local ($0) · {om}", "provider": "ollama", "cost": "$0", "available": True})

    # Ensure auto has available=True
    if models and "available" not in models[0]:
        models[0]["available"] = True

    return {
        "ok": True,
        "freellmapiOnline": free_online,
        "freellmapiBaseUrl": FREELMMAPI_BASE,
        "ollamaCount": len(ollama_models),
        "ollamaModels": ollama_models,
        "models": models,
    }


def _endpoint_for_model(model_id: str) -> tuple[str, str, str, str] | None:
    """Resolve (provider, url, api_key, model_name) for an explicit model_id."""
    mid = (model_id or "").strip()
    if not mid or mid == "auto":
        return None
    if mid.startswith("ollama/"):
        return ("ollama", f"{OLLAMA_BASE}/v1/chat/completions", "ollama", mid.split("/", 1)[1])
    if mid.startswith("freellmapi/"):
        m = mid.split("/", 1)[1]
        return ("freellmapi", f"{FREELMMAPI_BASE}/chat/completions", os.getenv("FREELMMAPI_API_KEY", "free"), m)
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


def call_llm_with_model(
    system_prompt: str,
    user_prompt: str,
    model_id: str = "auto",
    temperature: float = 0.35,
    timeout: float = 75.0,
    max_tokens: int | None = None,
) -> tuple[str, str]:
    """Call an explicit selected model with automatic resilient fallback across FreeLLMAPI, DeepSeek, OpenRouter & Ollama."""
    endpoints: list[tuple[str, str, str, str]] = []
    chosen = _endpoint_for_model(model_id)
    if chosen:
        endpoints.append(chosen)

    # Resilient fallback chain
    ds_key = _resolve_key("DEEPSEEK_API_KEY", "deepseek")
    or_key = _resolve_key("OPENROUTER_API_KEY", "openrouter")
    if ds_key:
        endpoints.append(("deepseek", "https://api.deepseek.com/v1/chat/completions", ds_key, "deepseek-chat"))
    if or_key:
        endpoints.append(("openrouter", "https://openrouter.ai/api/v1/chat/completions", or_key, "deepseek/deepseek-chat"))
    endpoints.append(("freellmapi", f"{FREELMMAPI_BASE}/chat/completions", "free", "auto"))
    endpoints.append(("ollama", f"{OLLAMA_BASE}/v1/chat/completions", "ollama", os.getenv("OLLAMA_DEFAULT_MODEL", "huihui_ai/qwen2.5-abliterate:7b")))

    for provider, url, key, model in endpoints:
        try:
            body: dict[str, Any] = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": temperature,
            }
            if max_tokens is not None and int(max_tokens) > 0:
                body["max_tokens"] = int(max_tokens)
            with httpx.Client(timeout=timeout) as client:
                r = client.post(
                    url,
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json=body,
                )
                if r.status_code == 200:
                    content = r.json()["choices"][0]["message"]["content"].strip()
                    if content:
                        return f"{provider}/{model}", content
        except Exception:
            continue
    return "fallback", ""
