"""JP AI HARNESS — Native MCP Server (stdio) inspired by DeskDive.

Exposes JP AI HARNESS + Freefall Windows directly as native MCP tools for
Claude Code, Codex, Antigravity, OpenCode, and Cursor:
- freefall_run
- windows_uia_inspect
- council_debate
- org_run_project
- rag_query
- karpathy_loop
- sandbox_preview
- list_google_skills
- install_google_skill
- git_sync_brain
- local_llm_status
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Ensure src is importable when invoked via `uv run python -m freefall.jp_harness_mcp`
SRC_DIR = Path(__file__).resolve().parents[1]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from mcp.server.fastmcp import FastMCP  # type: ignore

from freefall.advanced_harness_suite import (
    SANDBOX,
    query_rag_memory,
    run_karpathy_loop,
    run_org_group_project,
)
from freefall.autonomous_executor import run_autonomous_task, tool_windows_uia_inspect
from freefall.harness_ecosystem_v2 import (
    detect_local_llms,
    install_google_skill,
    list_google_skills_catalog,
    query_rag_by_department,
    sync_brain_to_git,
)
from freefall.harness_power_modules import run_multi_llm_council
from freefall.reverse_api_and_clipy import clipy_youtube_timestamp_qa, reverse_api_capture
from freefall.bot_factory import (
    architect_company_from_goal,
    parse_bots_spec,
    save_bot_group_manifest,
    write_bot_files,
)
from freefall.browser_use_runner import run_browser_use_task
from freefall.skill_learner import inject_skill_to_bots, learn_skills_from_sources
from freefall.web_skill_researcher import research_topic_to_skills
from freefall.security_auditor import audit_project_security
from freefall.andromeda_openclaw_dsh import (
    creator_mode_build_plugin,
    gateway_ingest,
    generate_slides_deck,
)
from freefall.super_company_builder import (
    register_company_refresh_schedule,
    start_super_company_job,
)
from freefall.setup_automator import generate_setup_plan
from freefall.andromeda_enterprise import (
    audit_record,
    finance_log_entry,
    kg_add_node,
    kg_query,
    vault_list_secrets,
)
from freefall.andromeda_guide import guide_chat

mcp = FastMCP("andromeda-harness")


@mcp.tool()
def freefall_run(prompt: str, live: bool = True) -> str:
    """Execute a complete autonomous Windows task (YouTube, browser tabs, Excel/PDF, SQLite, UIA, GUI)."""
    res = run_autonomous_task(prompt=prompt, live=live)
    return json.dumps(
        {
            "ok": res.get("ok"),
            "actions": res.get("actions", []),
            "report": res.get("report", ""),
            "error": res.get("error"),
        },
        ensure_ascii=False,
    )


@mcp.tool()
def windows_uia_inspect(window_title_filter: str = "", max_controls: int = 25) -> str:
    """Inspect real Windows desktop windows and interactive UIA controls with exact x,y coordinates."""
    return json.dumps(tool_windows_uia_inspect(window_title_filter, max_controls), ensure_ascii=False)


@mcp.tool()
def council_debate(topic: str, preset: str = "monetizacion") -> str:
    """Run a 3-expert Multi-LLM Council debate. Presets: monetizacion, programacion, investigacion, growth, automatizacion, redteam."""
    return json.dumps(run_multi_llm_council(topic, preset), ensure_ascii=False)


@mcp.tool()
def org_run_project(objective: str, group_id: str = "") -> str:
    """Run an entire Bot Group Org Chart (CEO, Monetization, Programmers, Marketing/Trafficker, Auditor) via the Multi-LLM Council."""
    return json.dumps(run_org_group_project(group_id, objective), ensure_ascii=False)


@mcp.tool()
def rag_query(query: str, department: str = "all", limit: int = 5) -> str:
    """Query the shared local RAG memory across all bots, PDFs, Excels, and skills with optional department RBAC filter."""
    if department and department.lower() != "all":
        return json.dumps(query_rag_by_department(query, department=department, limit=limit), ensure_ascii=False)
    return json.dumps(query_rag_memory(query, limit=limit), ensure_ascii=False)


@mcp.tool()
def karpathy_loop(target_path: str, eval_command: str, goal: str, iterations: int = 2) -> str:
    """Run a Karpathy Ratchet auto-evolution loop (KEEP if metric improves, ROLLBACK if it regresses + GEPA skill)."""
    return json.dumps(run_karpathy_loop(target_path, eval_command, goal, iterations), ensure_ascii=False)


@mcp.tool()
def sandbox_preview(directory: str = "downloads", name: str = "Preview") -> str:
    """Launch a live local web preview server on a free port and verify HTTP 200 OK."""
    return json.dumps(SANDBOX.launch_static_preview(directory, name), ensure_ascii=False)


@mcp.tool()
def list_google_skills(search: str = "") -> str:
    """List official Google Agent Skills cloned from github.com/google/skills."""
    return json.dumps(list_google_skills_catalog(search), ensure_ascii=False)


@mcp.tool()
def install_google_skill_tool(skill_name: str) -> str:
    """Install a skill from google/skills into ~/.agents/skills and JP AI HARNESS skills_memory.json."""
    return json.dumps(install_google_skill(skill_name), ensure_ascii=False)


@mcp.tool()
def git_sync_brain(remote_url: str = "", push: bool = False) -> str:
    """Sync ~/.orca/bots, skills_memory.json, org_groups.json, and schedules.json into a Git-backed brain repo."""
    return json.dumps(sync_brain_to_git(remote_url=remote_url, push=push), ensure_ascii=False)


@mcp.tool()
def local_llm_status() -> str:
    """Detect running local LLM engines (Ollama on 11434, LM Studio on 1234) for $0 cost local fallback."""
    return json.dumps(detect_local_llms(), ensure_ascii=False)


@mcp.tool()
def reverse_api_site(url: str, goal: str = "Extraer endpoints principales y generar cliente Python") -> str:
    """Browse any website with Playwright, capture hidden XHR/Fetch/JSON backend requests, and generate a typed Python API client."""
    return json.dumps(reverse_api_capture(url=url, goal=goal), ensure_ascii=False)


@mcp.tool()
def clipy_youtube_qa(url: str, question: str) -> str:
    """Ask any question about a YouTube video URL and get exact [MM:SS] timestamped answers (Clipy style)."""
    return json.dumps(clipy_youtube_timestamp_qa(url=url, question=question), ensure_ascii=False)


@mcp.tool()
def scaffold_bots_from_prompt(
    text: str,
    group_name: str = "",
    agent: str = "opencode2",
) -> str:
    """Parse a prompt/chat list of bots (names, nicknames, full prompts) and scaffold them in ~/.orca/bots plus optional group manifest."""
    bots = parse_bots_spec(text)
    created = []
    for b in bots:
        created.append(
            write_bot_files(
                folder=b["slug"],
                name=b["name"],
                nickname=b["nickname"],
                prompt=b["prompt"],
                skills=b["skills"],
                avatar=b["avatar"],
                agent=agent,
            )
        )
    group_res = None
    if group_name.strip() and created:
        group_res = save_bot_group_manifest(group_name.strip(), created)
    return json.dumps({"ok": True, "count": len(created), "bots": created, "group": group_res}, ensure_ascii=False)


@mcp.tool()
def browser_use_task(task: str, start_url: str = "", max_steps: int = 12, headless: bool = True) -> str:
    """Run an autonomous web browsing agent task powered by github.com/browser-use."""
    return json.dumps(run_browser_use_task(task=task, start_url=start_url, max_steps=max_steps, headless=headless), ensure_ascii=False)


@mcp.tool()
def learn_skills_tool(raw_text: str = "", urls: list[str] | None = None, file_paths: list[str] | None = None, skill_name_hint: str = "", target_group: str = "") -> str:
    """Learn and synthesize reusable SKILL.md from PDFs, texts, YouTube, or URLs, auto-clean temp files, and optionally inject to a bot group."""
    return json.dumps(learn_skills_from_sources(file_paths=file_paths, urls=urls, raw_text=raw_text, skill_name_hint=skill_name_hint, target_group=target_group), ensure_ascii=False)


@mcp.tool()
def research_topic_skills_tool(topic: str, include_web: bool = True, include_youtube: bool = True, include_pdfs: bool = True, target_group: str = "") -> str:
    """Research any topic across Web, YouTube, and PDFs using jp-rust-engine, synthesize SKILL.md, auto-delete temporary downloads, and optionally inject to a bot group."""
    return json.dumps(research_topic_to_skills(topic=topic, include_web=include_web, include_youtube=include_youtube, include_pdfs=include_pdfs, target_group=target_group), ensure_ascii=False)


@mcp.tool()
def audit_project_security_tool(target_path: str, send_to_group: str = "") -> str:
    """Run a defensive AppSec/SAST audit (OWASP Top 10, hardcoded secrets, IDOR risk patterns) on a project or bot folder and optionally send SECURITY_AUDIT.md to a bot group."""
    return json.dumps(audit_project_security(target_path=target_path, send_to_group=send_to_group), ensure_ascii=False)


@mcp.tool()
def architect_company_tool(goal: str, company_name: str = "", bot_count: int = 10) -> str:
    """Automatically design a complete elite company org chart and deep specialist bot prompts from a single business goal."""
    return json.dumps(architect_company_from_goal(goal=goal, company_name=company_name, bot_count=bot_count), ensure_ascii=False)


@mcp.tool()
def creator_mode_plugin_tool(prompt: str, plugin_name: str = "") -> str:
    """Generate and hot-install an interactive HTML/CSS/JS micro-plugin widget for Andromeda Canvas (DeepSeek Harness Creator Mode)."""
    return json.dumps(creator_mode_build_plugin(prompt=prompt, plugin_name=plugin_name), ensure_ascii=False)


@mcp.tool()
def generate_slides_tool(topic: str, notes: str = "", slides_count: int = 7) -> str:
    """Generate a keyboard-navigable HTML executive slide deck (Andromeda Slides)."""
    return json.dumps(generate_slides_deck(topic=topic, notes=notes, slides_count=slides_count), ensure_ascii=False)


@mcp.tool()
def gateway_send_tool(channel: str, sender: str, text: str, idempotency_key: str = "", target_bot: str = "") -> str:
    """Ingest a message into Andromeda's unified Omnichannel Gateway with strict Idempotency-Key deduplication."""
    return json.dumps(gateway_ingest(channel=channel, sender=sender, text=text, idempotency_key=idempotency_key, target_bot=target_bot), ensure_ascii=False)


@mcp.tool()
def create_super_company_tool(goal: str, company_name: str = "", bot_count: int = 8, refresh_hours: int = 72) -> str:
    """Start an async Super Empresa creation job (Rust parallel Web/YouTube/PDF research + skill synthesis + bot team architecture + auto-cleanup + ETA)."""
    return json.dumps(start_super_company_job(goal=goal, company_name=company_name, bot_count=bot_count, refresh_hours=refresh_hours), ensure_ascii=False)


@mcp.tool()
def schedule_company_skill_refresh_tool(group_name: str, goal: str, interval_hours: int = 72) -> str:
    """Schedule automatic periodic web/YouTube/PDF skill refreshment and temp cleanup for an Andromeda Super Empresa group."""
    return json.dumps(register_company_refresh_schedule(group_name=group_name, goal=goal, interval_hours=interval_hours), ensure_ascii=False)


@mcp.tool()
def generate_company_setup_plan_tool(goal: str, company_name: str = "") -> str:
    """Generate an ordered technical setup plan (accounts, APIs, hosting, social) ready for Andromeda Setup Auto with HITL."""
    return json.dumps(generate_setup_plan(goal=goal, company_name=company_name), ensure_ascii=False)


@mcp.tool()
def vault_list_secrets_tool(workspace: str = "") -> str:
    """List masked encrypted secrets stored in Andromeda Vault (AES-256-GCM) for a project/workspace."""
    return json.dumps(vault_list_secrets(workspace=workspace), ensure_ascii=False)


@mcp.tool()
def finance_log_entry_tool(workspace: str, category: str, amount_usd: float, actor: str = "bot", note: str = "") -> str:
    """Log a financial movement (revenue, marketing, ops, llm_tokens, refund) into Andromeda Mission Control Financial P&L."""
    return json.dumps(finance_log_entry(workspace=workspace, category=category, amount_usd=amount_usd, actor=actor, note=note), ensure_ascii=False)


@mcp.tool()
def kg_publish_memory_tool(workspace: str, author_bot: str, kind: str, title: str, content: str, tags: list[str] | None = None) -> str:
    """Publish a discovery, decision, lesson, error, or SOP to the group's Shared Knowledge Graph so all bots learn from it."""
    return json.dumps(kg_add_node(workspace=workspace, author_bot=author_bot, kind=kind, title=title, content=content, tags=tags), ensure_ascii=False)


@mcp.tool()
def kg_query_memory_tool(query: str = "", workspace: str = "", limit: int = 15) -> str:
    """Query the group's Shared Knowledge Graph for prior lessons, errors, and decisions before acting."""
    return json.dumps(kg_query(query=query, workspace=workspace, limit=limit), ensure_ascii=False)


@mcp.tool()
def audit_trail_record_tool(workspace: str, actor: str, action: str, status: str = "ok", summary: str = "") -> str:
    """Record a critical action into Andromeda's immutable Audit Trail Replay ledger."""
    return json.dumps(audit_record(workspace=workspace, actor=actor, action=action, status=status, summary=summary), ensure_ascii=False)


@mcp.tool()
def andromeda_guide_chat_tool(message: str, model_id: str = "auto") -> str:
    """Talk to the interactive ANDROMEDA Master Guide to interview, plan, and orchestrate all Power Suite modules."""
    return json.dumps(guide_chat(message=message, model_id=model_id), ensure_ascii=False)


@mcp.tool()
def models_catalog_tool() -> str:
    """List all available LLM models in ANDROMEDA OS (FreeLLMAPI, Groq, Cerebras, GitHub Models, DeepSeek, OpenRouter, Ollama)."""
    from freefall.model_router_catalog import get_models_catalog
    return json.dumps(get_models_catalog(), ensure_ascii=False)


@mcp.tool()
def video_youtube_script_tool(topic: str, video_format: str = "16:9", style: str = "explainer", model_id: str = "auto") -> str:
    """Generate a viral YouTube package (CTR titles, narrated script, thumbnail concepts, fal.ai prompts)."""
    from freefall.video_youtube_studio import generate_youtube_package
    return json.dumps(generate_youtube_package(topic=topic, video_format=video_format, style=style, model_id=model_id), ensure_ascii=False)


@mcp.tool()
def video_render_mp4_tool(title: str, script_text: str, aspect_ratio: str = "9:16", voice: str = "es-CO-SalomeNeural") -> str:
    """Render a real 16:9 or 9:16 MP4 video with free neural edge-tts voiceover and FFmpeg."""
    from freefall.video_youtube_studio import render_quick_mp4
    return json.dumps(render_quick_mp4(title=title, script_text=script_text, aspect_ratio=aspect_ratio, voice=voice), ensure_ascii=False)


@mcp.tool()
def voice_transcribe_tool(audio_base64: str, filename: str = "audio.webm", language: str = "es") -> str:
    """Transcribe base64 audio locally at $0 cost using SYSTRAN/faster-whisper."""
    from freefall.voice_engine import transcribe_audio_base64
    return json.dumps(transcribe_audio_base64(audio_b64=audio_base64, filename=filename, language=language), ensure_ascii=False)


if __name__ == "__main__":
    mcp.run(transport="stdio")
