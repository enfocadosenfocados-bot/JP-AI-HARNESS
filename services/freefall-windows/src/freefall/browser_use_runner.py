from __future__ import annotations

import asyncio
import os
from typing import Any


def get_browser_use_status() -> dict[str, Any]:
    """Return installation status of browser-use."""
    try:
        import browser_use  # type: ignore

        ver = getattr(browser_use, "__version__", "installed")
        return {
            "ok": True,
            "installed": True,
            "version": ver,
            "hasDeepSeekKey": bool(os.getenv("DEEPSEEK_API_KEY")),
            "hasOpenRouterKey": bool(os.getenv("OPENROUTER_API_KEY")),
        }
    except Exception as exc:
        return {"ok": False, "installed": False, "error": str(exc)}


async def _run_browser_use_async(
    task: str,
    start_url: str = "",
    max_steps: int = 12,
    headless: bool = True,
) -> dict[str, Any]:
    from browser_use import Agent, Browser  # type: ignore

    deepseek_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    openrouter_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()

    llm: Any = None
    model_used = ""
    # Prefer DeepSeek -> OpenRouter -> OpenAI -> Ollama
    try:
        from browser_use.llm import ChatOpenAI as BuChatOpenAI  # type: ignore

        if deepseek_key:
            llm = BuChatOpenAI(
                model="deepseek-chat",
                api_key=deepseek_key,
                base_url="https://api.deepseek.com/v1",
            )
            model_used = "deepseek/deepseek-chat"
        elif openrouter_key:
            llm = BuChatOpenAI(
                model="deepseek/deepseek-chat",
                api_key=openrouter_key,
                base_url="https://openrouter.ai/api/v1",
            )
            model_used = "openrouter/deepseek-chat"
        elif openai_key:
            llm = BuChatOpenAI(model="gpt-4o-mini", api_key=openai_key)
            model_used = "openai/gpt-4o-mini"
    except Exception:
        llm = None

    if llm is None:
        from langchain_openai import ChatOpenAI  # type: ignore

        if deepseek_key:
            llm = ChatOpenAI(
                model="deepseek-chat",
                api_key=deepseek_key,
                base_url="https://api.deepseek.com/v1",
            )
            model_used = "deepseek/deepseek-chat"
        elif openrouter_key:
            llm = ChatOpenAI(
                model="deepseek/deepseek-chat",
                api_key=openrouter_key,
                base_url="https://openrouter.ai/api/v1",
            )
            model_used = "openrouter/deepseek-chat"
        else:
            llm = ChatOpenAI(
                model=os.getenv("OLLAMA_DEFAULT_MODEL", "qwen2.5-coder:7b"),
                api_key="ollama",
                base_url="http://127.0.0.1:11434/v1",
            )
            model_used = "ollama/local"

    full_task = f"First go to {start_url}. Then: {task}" if start_url.strip() else task
    browser = Browser(headless=headless)
    try:
        agent = Agent(task=full_task, llm=llm, browser=browser)
        history = await agent.run(max_steps=max_steps)
        final_result = ""
        try:
            final_result = str(history.final_result() or "")
        except Exception:
            final_result = str(history)
        return {
            "ok": True,
            "model": model_used,
            "task": task,
            "startUrl": start_url,
            "result": final_result or "✅ Tarea completada con browser-use.",
        }
    finally:
        try:
            await browser.close()
        except Exception:
            pass


def run_browser_use_task(
    task: str,
    start_url: str = "",
    max_steps: int = 12,
    headless: bool = True,
) -> dict[str, Any]:
    """Run an autonomous browser-use task synchronously."""
    if not task.strip():
        return {"ok": False, "error": "Falta la instrucción de navegación."}
    try:
        return asyncio.run(
            _run_browser_use_async(
                task=task.strip(),
                start_url=start_url.strip(),
                max_steps=max_steps,
                headless=headless,
            )
        )
    except Exception as exc:
        if start_url.strip():
            try:
                from freefall.blood_browser_engine import run_blood_action

                bb = run_blood_action("markdown", start_url.strip(), main_only=True)
                if bb.get("ok"):
                    return {
                        "ok": True,
                        "engine": "blood-browser-fallback",
                        "fallbackReason": str(exc)[:200],
                        "url": bb.get("url"),
                        "result": bb.get("output", "")[:8000],
                    }
            except Exception:
                pass
        return {"ok": False, "error": str(exc)}
