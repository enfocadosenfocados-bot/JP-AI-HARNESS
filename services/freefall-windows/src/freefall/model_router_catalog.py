"""ANDROMEDA OS — Unified Multi-LLM Model Catalog, Router, SSE Streaming & Semantic Cache.

Supports:
- FreeLLMAPI (github.com/tashfeenahmed/freellmapi on http://127.0.0.1:3001/v1)
- Direct Free-Tier Providers (Groq, Cerebras, Google AI Studio, GitHub Models, Mistral) via Vault or ENV
- DeepSeek API (deepseek-chat, deepseek-reasoner)
- OpenRouter API (Claude, GPT-4o, Gemini, DeepSeek R1)
- Local Ollama ($0 cost — auto-detected live from http://127.0.0.1:11434 with keep_alive="30m")
- Local SQLite WAL Semantic Cache (exact + Jaccard >= 0.86)
- Real-time SSE token streaming generator (`stream_llm_with_model`)
"""

from __future__ import annotations

import json
import os
import time
from collections.abc import Generator
from pathlib import Path
from typing import Any

import httpx

FREELMMAPI_BASE = os.environ.get("FREELMMAPI_BASE_URL", "http://127.0.0.1:3001/v1").rstrip("/")
OLLAMA_BASE = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_KEEP_ALIVE = os.environ.get("OLLAMA_KEEP_ALIVE", "30m")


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
    models: list[dict[str, Any]] = [
        {"id": "auto", "label": "⚡ Auto (Mejor disponible)", "provider": "auto", "cost": "auto", "available": True},
    ]

    free_online, free_ids = _detect_freellmapi_models()
    models.append({
        "id": "freellmapi/auto-free",
        "label": f"🆓 FreeLLMAPI Auto-Free Router ($0 · 0 MB{' · ONLINE' if free_online else ''})",
        "provider": "freellmapi",
        "cost": "$0 · 0 MB",
        "available": True,
        "installed": True,
    })
    for fid in free_ids[:10]:
        models.append({"id": f"freellmapi/{fid}", "label": f"🆓 FreeLLMAPI · {fid}", "provider": "freellmapi", "cost": "$0", "available": True, "installed": True})

    ollama_models = _detect_ollama_models()
    for om in ollama_models:
        models.append({"id": f"ollama/{om}", "label": f"🦙 Ollama Local ($0) · {om}", "provider": "ollama", "cost": "$0", "available": True, "installed": True})

    models.extend([
        {"id": "groq/llama-3.3-70b-versatile", "label": "🆓 Groq · Llama 3.3 70B (Ultra-rápido)", "provider": "groq", "cost": "$0 tier", "available": bool(_resolve_key("GROQ_API_KEY", "groq"))},
        {"id": "cerebras/llama-3.3-70b", "label": "🆓 Cerebras · Llama 3.3 70B", "provider": "cerebras", "cost": "$0 tier", "available": bool(_resolve_key("CEREBRAS_API_KEY", "cerebras"))},
        {"id": "github/gpt-4o-mini", "label": "🆓 GitHub Models · GPT-4o mini", "provider": "github", "cost": "$0 tier", "available": bool(_resolve_key("GITHUB_TOKEN", "github"))},
        {"id": "mistral/mistral-small-latest", "label": "🆓 Mistral · Mistral Small", "provider": "mistral", "cost": "$0 tier", "available": bool(_resolve_key("MISTRAL_API_KEY", "mistral"))},
    ])

    ds_ok = bool(_resolve_key("DEEPSEEK_API_KEY", "deepseek"))
    models.extend([
        {"id": "deepseek/deepseek-chat", "label": "💎 DeepSeek · DeepSeek Chat (V3/V4)", "provider": "deepseek", "cost": "low", "available": ds_ok},
        {"id": "deepseek/deepseek-reasoner", "label": "💎 DeepSeek · DeepSeek Reasoner (R1)", "provider": "deepseek", "cost": "low", "available": ds_ok},
    ])

    or_ok = bool(_resolve_key("OPENROUTER_API_KEY", "openrouter"))
    models.extend([
        {"id": "openrouter/anthropic/claude-3.5-sonnet", "label": "🌐 OpenRouter · Claude 3.5 Sonnet", "provider": "openrouter", "cost": "api", "available": or_ok},
        {"id": "openrouter/openai/gpt-4o-mini", "label": "🌐 OpenRouter · GPT-4o mini", "provider": "openrouter", "cost": "api", "available": or_ok},
        {"id": "openrouter/google/gemini-2.0-flash-001", "label": "🌐 OpenRouter · Gemini 2.0 Flash", "provider": "openrouter", "cost": "api", "available": or_ok},
        {"id": "openrouter/deepseek/deepseek-r1:free", "label": "🆓 OpenRouter · DeepSeek R1 Free", "provider": "openrouter", "cost": "$0", "available": or_ok},
        {"id": "openrouter/inclusionai/ling-3.3-flash", "label": "🌐 OpenRouter · Ling-3.3-flash (560B MoE · 1M · MIT)", "provider": "openrouter", "cost": "api", "available": or_ok},
    ])

    for oid, olabel in [
        ("opencode/iceman-free", "OpenCode · Iceman Free"),
        ("opencode/mimo-v2.6-flash-free", "OpenCode · MiMo V2.6 Flash Free"),
        ("opencode/muse-ember-1.1-free", "OpenCode · Muse Ember 1.1 Free"),
        ("opencode/nemotron-3.5-lightning-free", "OpenCode · Nemotron 3.5 Lightning Free"),
        ("opencode/nemotron-3.5-super-vl-free", "OpenCode · Nemotron 3.5 Super VL Free"),
        ("opencode/deepseek-v4.1-flash-free", "OpenCode · DeepSeek V4.1 Flash Free"),
    ]:
        models.append({"id": oid, "label": f"🆓 {olabel}", "provider": "opencode", "cost": "$0 · 0 MB", "available": True, "installed": True})

    selected_model = "freellmapi/auto-free"
    try:
        from freefall.openmodel_manager import get_selected_model

        selected_model = get_selected_model()
    except Exception:
        pass

    return {
        "ok": True,
        "freellmapiOnline": free_online,
        "freellmapiBaseUrl": FREELMMAPI_BASE,
        "ollamaCount": len(ollama_models),
        "ollamaModels": ollama_models,
        "selectedModel": selected_model,
        "models": models,
    }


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
    """Call LLM with semantic cache (SQLite WAL), Ollama keep_alive='30m' & automatic fallback."""
    t0 = time.monotonic()
    if use_cache:
        try:
            from freefall.semantic_cache import cache_lookup

            hit = cache_lookup(model_id, system_prompt, user_prompt)
            if hit:
                return f"{hit['providerUsed']} [cache:{hit['matchType']}]", hit["reply"]
        except Exception:
            pass

    for provider, url, key, model in _build_endpoints(model_id):
        try:
            if provider == "vllm-anthropic":
                a_body: dict[str, Any] = {
                    "model": model,
                    "max_tokens": int(max_tokens) if (max_tokens is not None and int(max_tokens) > 0) else 1024,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                    "temperature": temperature,
                }
                with httpx.Client(timeout=timeout) as client:
                    r = client.post(
                        url,
                        headers={
                            "x-api-key": key or "EMPTY",
                            "Authorization": f"Bearer {key or 'EMPTY'}",
                            "anthropic-version": "2023-06-01",
                            "Content-Type": "application/json",
                        },
                        json=a_body,
                    )
                    if r.status_code == 200:
                        data = r.json()
                        blocks = data.get("content") or []
                        content = "".join(str(b.get("text") or "") for b in blocks if isinstance(b, dict)).strip()
                        if content:
                            provider_used = f"vllm-anthropic/{model}"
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

    for provider, url, key, model in _build_endpoints(model_id):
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
                        if not raw_line:
                            continue
                        line = raw_line.strip()
                        if not line.startswith("data:"):
                            continue
                        payload = line[5:].strip()
                        if payload == "[DONE]":
                            break
                        try:
                            ev = json.loads(payload)
                            delta = ev["choices"][0].get("delta", {}).get("content", "")
                        except Exception:
                            delta = ""
                        if delta:
                            if not ttft_ms:
                                ttft_ms = int((time.monotonic() - t0) * 1000)
                            chunks.append(delta)
                            yield {"type": "token", "delta": delta}
            full_reply = "".join(chunks).strip()
            if full_reply:
                total_ms = int((time.monotonic() - t0) * 1000)
                if use_cache:
                    try:
                        from freefall.semantic_cache import cache_store

                        cache_store(model_id, system_prompt, user_prompt, full_reply, provider_used, total_ms)
                    except Exception:
                        pass
                yield {
                    "type": "done",
                    "reply": full_reply,
                    "providerUsed": provider_used,
                    "cached": False,
                    "ttftMs": ttft_ms or total_ms,
                    "latencyMs": total_ms,
                }
                return
        except Exception:
            if chunks:
                full_reply = "".join(chunks).strip()
                total_ms = int((time.monotonic() - t0) * 1000)
                yield {
                    "type": "done",
                    "reply": full_reply,
                    "providerUsed": provider_used,
                    "cached": False,
                    "ttftMs": ttft_ms or total_ms,
                    "latencyMs": total_ms,
                }
                return
            continue

    yield {
        "type": "error",
        "error": "No se pudo obtener stream de ningún proveedor (revisa Ollama, FreeLLMAPI o API keys).",
        "latencyMs": int((time.monotonic() - t0) * 1000),
    }
