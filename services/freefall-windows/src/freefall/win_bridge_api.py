"""JP AI HARNESS — Freefall Windows Computer Use Bridge.

Provides a resilient, CORS-enabled Win32 + Freefall HTTP/JSON bridge on 127.0.0.1:4849
so Orca's UI and bots can inspect Windows desktop state, capture screenshots, list windows,
click/type, and execute real `freefall run "<task>"` Computer Use tasks on Windows 10/11.
"""

from __future__ import annotations
from urllib.parse import parse_qs, urlparse

import base64
import ctypes
import io
import json
import urllib.parse
import os
import platform
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

if sys.platform == "win32":
    import ctypes.wintypes as wt  # type: ignore
else:
    wt = None  # type: ignore

from freefall._win32 import OUR_TAG, ensure_dpi_aware
from freefall.advanced_harness_suite import (
    SANDBOX,
    WATCHDOG,
    create_org_group,
    get_karpathy_history,
    get_remote_config,
    get_telemetry_summary,
    handle_remote_webhook,
    list_org_groups,
    list_playbooks,
    query_rag_memory,
    reindex_rag_memory,
    run_karpathy_loop,
    run_org_group_project,
    run_playbook,
    save_remote_config,
    smart_route_prompt,
)
from freefall.autonomous_executor import run_autonomous_task, tool_list_learned_skills
from freefall.harness_ecosystem_v2 import (
    TELEGRAM_DAEMON,
    detect_local_llms,
    get_deskdive_and_mcp_status,
    install_google_skill,
    list_google_skills_catalog,
    query_rag_by_department,
    reindex_rag_with_departments,
    get_mobile_icon_svg,
    get_mobile_manifest_json,
    get_mobile_pair_info,
    get_mobile_sw_js,
    render_mobile_dashboard_html,
    sync_brain_to_git,
)
from freefall.harness_power_modules import (
    BOT_WATCHER,
    COUNCIL_PRESETS,
    HITL,
    MACRO_RECORDER,
    SCHEDULER,
    run_multi_llm_council,
)
from freefall.orca_migrator import (
    connect_remote_orca,
    export_bots_bundle,
    import_bots_bundle,
    inspect_orca_sources,
    migrate_local_orca,
)
from freefall.reverse_api_and_clipy import (
    clipy_youtube_timestamp_qa,
    get_clipy_and_reverse_api_status,
    reverse_api_capture,
)
from freefall.bot_factory import (
    architect_company_from_goal,
    list_local_orca_bots,
    parse_bots_spec,
    save_bot_group_manifest,
    write_bot_files,
)
from freefall.browser_use_runner import get_browser_use_status, run_browser_use_task
from freefall.skill_learner import (
    inject_skill_to_bots,
    learn_skills_from_sources,
    list_learned_skills,
)
from freefall.blood_browser_engine import (
    get_blood_proxy_config,
    set_blood_proxy_config,
    ensure_blood_browser_skill,
    get_blood_browser_status,
    run_blood_action,
    start_blood_cdp_server,
    stop_blood_cdp_server,
)
from freefall.research_investigation_lab import (
    deploy_research_lab,
    evolve_research_lab_job,
    get_research_lab_job,
    get_research_lab_presets,
    list_research_labs,
    RESEARCH_REFRESH_DAEMON,
    delete_research_refresh_schedule,
    list_research_refresh_schedules,
    run_research_refresh_now,
    set_research_auto_refresh,
    start_research_lab_job,
)
from freefall.cybersecurity_lab import (
    deploy_cyber_team,
    get_cyber_engine_status,
    get_cyber_job,
    ingest_github_cyber_repo,
    search_github_security_repos,
    start_cyber_team_job,
)
from freefall.web_skill_researcher import (
    get_ecosystem_status,
    research_topic_to_skills,
)
from freefall.security_auditor import audit_project_security
from freefall.andromeda_guide import guide_chat_stream
from freefall.model_router_catalog import stream_llm_with_model
from freefall.persistent_swarm_queue import get_swarm_queue_status
from freefall.semantic_cache import clear_cache, get_cache_stats, prewarm_ollama_model
from freefall.mcp_api_connectors import (
    call_connector_tool,
    create_api_key,
    delete_connector,
    get_connector_logs,
    get_mcp_client_snippets,
    get_openapi_spec,
    handle_mcp_jsonrpc,
    import_claude_mcp_json,
    list_api_keys,
    list_connectors,
    openai_chat_completions,
    openai_chat_completions_stream,
    openai_list_models,
    register_connector,
    revoke_api_key,
    test_and_discover_connector,
    verify_bearer_token,
)
from freefall.openmodel_manager import (
    delete_ollama_model,
    get_install_ollama_info,
    get_openmodels_status,
    get_pull_status,
    select_default_model,
    start_ollama_pull,
    test_openmodel,
)
from freefall.plugins_skills_hub import (
    get_hub_download_payload,
    install_hub_item,
    list_hub_items,
    publish_hub_item,
    resolve_prompt_skills_and_plugins,
    uninstall_hub_item,
)
from freefall.app_factory_engine import (
    build_cross_market_arbitrage,
    delete_scaffolded_app,
    design_app_from_revenue_goal,
    get_scaffolded_app,
    import_external_intel,
    launch_app_super_company,
    list_market_intel_sources,
    list_scaffolded_apps,
    mine_forum_pain_points,
    scaffold_app_project,
    scan_global_app_winners,
    search_open_apis_directory,
)
from freefall.mobile_device_agents import (
    create_mobile_qa_plan,
    generate_motion_ad_package,
    get_mobile_agents_status,
    register_mobile_agent_mcp,
    run_mobile_qa_plan,
)
from freefall.outcome_engine import (
    create_outcome,
    delete_outcome,
    get_outcome,
    list_outcomes,
    plan_next_sprint,
    record_experiment,
)
from freefall.reverse_api_and_clipy import (
    reverse_api_batch_capture,
    synthesize_typed_client,
)
from freefall.marketplace_client import (
    create_marketplace_checkout,
    fetch_catalog as marketplace_fetch_catalog,
    get_asset_detail as marketplace_get_asset_detail,
    install_marketplace_asset,
    list_installed_assets as marketplace_list_installed,
    uninstall_marketplace_asset,
)
from freefall.andromeda_openclaw_dsh import (
    creator_mode_build_plugin,
    gateway_ingest,
    gateway_status,
    generate_slides_deck,
    get_andromeda_hub_catalog,
    list_andromeda_plugins,
)
from freefall.teach_task_engine import (
    TEACH_TASK_DAEMON,
    delete_teach_task,
    get_teach_status,
    get_teach_task,
    list_teach_tasks,
    record_teach_step,
    resume_teach_run,
    run_teach_task,
    schedule_teach_task,
    start_teach_session,
    stop_and_compile_teach_session,
)
from freefall.activity_monitor import get_live_activity
from freefall.super_company_builder import (
    SUPER_REFRESH_DAEMON,
    delete_company_refresh_schedule,
    get_refresh_job,
    get_super_company_job,
    list_company_refresh_schedules,
    list_refresh_jobs,
    list_super_company_jobs,
    register_company_refresh_schedule,
    run_company_refresh_now,
    start_company_refresh_job,
    start_super_company_job,
)
from freefall.setup_automator import (
    generate_setup_plan,
    get_setup_catalog,
    get_setup_session,
    resume_setup_session,
    start_setup_session,
    stop_setup_session,
)
from freefall.model_router_catalog import get_models_catalog
from freefall.video_youtube_studio import (
    VIDEO_OUT_DIR,
    generate_voiceover_mp3,
    generate_youtube_package,
    get_video_studio_status,
    render_quick_mp4,
    run_fal_ai_generation,
)
from freefall.voice_engine import (
    get_voice_status,
    run_voice_command,
    synthesize_speech_base64,
    transcribe_audio_base64,
)
from freefall.andromeda_openclaw_dsh import PLUGINS_DIR
from freefall.andromeda_enterprise import (
    check_app_updates,
    activate_license,
    audit_list,
    audit_record,
    finance_log_entry,
    finance_summary,
    get_license_status,
    get_token_saver_status,
    kg_add_node,
    kg_query,
    vault_delete_secret,
    vault_list_secrets,
    vault_set_secret,
)
from freefall.platform_preferences import get_platform_language_info, set_platform_language
from freefall.episodic_memory_rl import (
    delete_episode,
    export_trajectories,
    list_episodes,
    recall_episodes,
    record_episode,
)
from freefall.git_worktrees_manager import (
    create_agent_worktrees,
    diff_worktree,
    list_worktrees,
    merge_worktree,
    remove_worktree,
)
from freefall.slash_workflows import (
    SLASH_COMMANDS_CATALOG,
    create_autonomous_goal,
    delete_autonomous_goal,
    dispatch_slash_command,
    list_autonomous_goals,
    run_boost_svl,
    run_grill_me,
    run_plan_preview,
    step_autonomous_goal,
    update_goal_status,
)
from freefall.practical_guide_i18n import get_practical_guide
from freefall.andromeda_guide import (
    list_guide_tools,
    guide_chat,
    guide_execute_all_pending,
    guide_execute_step,
    load_guide_state,
    reset_guide_state,
)

SERVICE_ROOT = Path(__file__).resolve().parents[2]


def get_screen_metrics() -> dict:
    if sys.platform != "win32":
        return {"platform": sys.platform, "width": 0, "height": 0}
    ensure_dpi_aware()
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    return {
        "platform": "windows",
        "os": platform.platform(),
        "width": int(user32.GetSystemMetrics(0)),
        "height": int(user32.GetSystemMetrics(1)),
        "virtualWidth": int(user32.GetSystemMetrics(78)),
        "virtualHeight": int(user32.GetSystemMetrics(79)),
        "dpiAware": True,
        "tag": hex(OUR_TAG),
    }


def list_visible_windows(limit: int = 30) -> list[dict]:
    if sys.platform != "win32":
        return []
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    windows: list[dict] = []

    WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def _callback(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value.strip()
        if not title:
            return True
        rect = wt.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        windows.append(
            {
                "hwnd": int(hwnd),
                "title": title,
                "bounds": {
                    "x": rect.left,
                    "y": rect.top,
                    "width": rect.right - rect.left,
                    "height": rect.bottom - rect.top,
                },
            }
        )
        return len(windows) < limit

    user32.EnumWindows(WNDENUMPROC(_callback), 0)
    return windows


def get_active_window_title() -> str:
    if sys.platform != "win32":
        return ""
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return ""
    length = user32.GetWindowTextLengthW(hwnd)
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value.strip()


def win32_click(x: int, y: int, button: str = "left") -> dict:
    if sys.platform != "win32":
        raise RuntimeError("win32_click only runs on Windows")
    ensure_dpi_aware()
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.SetCursorPos(int(x), int(y))
    down, up = (0x0002, 0x0004) if button == "left" else (0x0008, 0x0010)
    user32.mouse_event(down, 0, 0, 0, OUR_TAG)
    user32.mouse_event(up, 0, 0, 0, OUR_TAG)
    return {"ok": True, "action": "click", "x": int(x), "y": int(y), "button": button}


def capture_screenshot(output_path: str) -> dict:
    ensure_dpi_aware()
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        import mss  # type: ignore

        with mss.mss() as sct:
            sct.shot(output=str(out))
        return {"ok": True, "backend": "mss", "path": str(out), "bytes": out.stat().st_size}
    except Exception:
        try:
            from PIL import ImageGrab  # type: ignore

            img = ImageGrab.grab(all_screens=True)
            img.save(str(out))
            return {"ok": True, "backend": "PIL.ImageGrab", "path": str(out), "bytes": out.stat().st_size}
        except Exception as exc:
            return {"ok": False, "error": f"No screenshot backend available: {exc}"}


def _load_synced_deepseek_key() -> str | None:
    if os.environ.get("DEEPSEEK_API_KEY", "").strip():
        return os.environ["DEEPSEEK_API_KEY"].strip()
    auth_path = Path.home() / ".local" / "share" / "opencode" / "auth.json"
    if auth_path.exists():
        try:
            data = json.loads(auth_path.read_text(encoding="utf-8"))
            key = (data.get("deepseek") or {}).get("key")
            if isinstance(key, str) and key.strip():
                return key.strip()
        except Exception:
            pass
    return None


BROWSER_KEYWORDS = ("chrome", "edge", "brave", "firefox", "opera", "vivaldi", "youtube")
WEB_TASK_KEYWORDS = (
    "youtube",
    "http",
    "www.",
    ".com",
    "chrome",
    "edge",
    "brave",
    "firefox",
    "navegador",
    "browser",
    "google",
    "busca",
    "video",
    "página",
    "pagina",
    "web",
)


def _is_browser_title(title: str) -> bool:
    lower = (title or "").lower()
    if any(ide in lower for ide in ("antigravity", "orca", "visual studio code", "powershell", "cmd.exe")):
        return False
    return any(b in lower for b in BROWSER_KEYWORDS)


def _force_foreground_window(hwnd: int) -> bool:
    if sys.platform != "win32" or not hwnd:
        return False
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    fg_hwnd = user32.GetForegroundWindow()
    fg_tid = user32.GetWindowThreadProcessId(fg_hwnd, None) if fg_hwnd else 0
    target_tid = user32.GetWindowThreadProcessId(hwnd, None)
    cur_tid = kernel32.GetCurrentThreadId()
    attached_fg = False
    attached_target = False
    try:
        if fg_tid and fg_tid != cur_tid:
            attached_fg = bool(user32.AttachThreadInput(cur_tid, fg_tid, True))
        if target_tid and target_tid != cur_tid:
            attached_target = bool(user32.AttachThreadInput(cur_tid, target_tid, True))
        # Tap ALT briefly to satisfy Windows foreground lock rules
        user32.keybd_event(0x12, 0, 0, 0)
        user32.keybd_event(0x12, 0, 0x0002, 0)
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        else:
            user32.ShowWindow(hwnd, 5)  # SW_SHOW
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        return True
    except Exception:
        return False
    finally:
        if attached_target:
            user32.AttachThreadInput(cur_tid, target_tid, False)
        if attached_fg:
            user32.AttachThreadInput(cur_tid, fg_tid, False)


def _focus_browser_if_needed(prompt: str) -> str:
    """Ensure a real web browser is focused before running web/YouTube tasks.

    Returns the active window title after focusing so Freefall never leaks keystrokes
    into Orca or Antigravity chat inputs.
    """
    if sys.platform != "win32":
        return ""
    lower = prompt.lower()
    if not any(k in lower for k in WEB_TASK_KEYWORDS):
        return get_active_window_title()
    active = get_active_window_title()
    if _is_browser_title(active):
        return active

    # Find an existing visible browser window (skipping IDEs / Orca / terminals)
    target_hwnd = 0
    for win in list_visible_windows(60):
        if _is_browser_title(win["title"]):
            target_hwnd = int(win["hwnd"])
            break

    if target_hwnd:
        _force_foreground_window(target_hwnd)
    else:
        try:
            os.startfile("https://www.google.com")
        except Exception:
            pass

    # Wait up to 2.5s for the browser to actually take foreground focus
    deadline = time.monotonic() + 2.5
    while time.monotonic() < deadline:
        active = get_active_window_title()
        if _is_browser_title(active):
            time.sleep(0.25)
            return active
        if target_hwnd:
            _force_foreground_window(target_hwnd)
        time.sleep(0.2)
    return get_active_window_title()


def _parse_freefall_actions(stdout: str) -> tuple[list[str], str]:
    actions: list[str] = []
    done_msg = ""
    for line in (stdout or "").splitlines():
        m_cmd = re.search(r"cmd\s+\d+\.\d+\s+(.+)$", line)
        if m_cmd:
            actions.append(m_cmd.group(1).strip())
        m_done = re.search(r"result:\s+done\s+after\s+[^:]+:\s*(.+)$", line)
        if m_done:
            done_msg = m_done.group(1).strip()
    return actions, done_msg


def _encode_screenshot_jpeg_b64(path: Path, max_width: int = 1280) -> str | None:
    if not path.exists():
        return None
    try:
        from PIL import Image  # type: ignore

        with Image.open(path) as img:
            rgb = img.convert("RGB")
            if rgb.width > max_width:
                ratio = max_width / float(rgb.width)
                rgb = rgb.resize((max_width, max(1, int(rgb.height * ratio))))
            buf = io.BytesIO()
            rgb.save(buf, format="JPEG", quality=78)
            return base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        try:
            return base64.b64encode(path.read_bytes()).decode("ascii")
        except Exception:
            return None


def _synthesize_report(
    prompt: str,
    actions: list[str],
    done_msg: str,
    active_window: str,
    screenshot_path: Path | None,
    ds_key: str | None,
) -> str:
    """Use DeepSeek Flash vision on the final screenshot + executed actions to write
    a complete, step-by-step Spanish report for the user's bot chat."""
    actions_text = "\n".join(f"- {a}" for a in actions[:30]) if actions else "- (Sin comandos registrados)"
    fallback_report = (
        f"### Resultado de Freefall Windows\n"
        f"**Instrucción:** {prompt}\n"
        f"**Ventana final:** {active_window or 'Escritorio'}\n\n"
        f"**Acciones ejecutadas ({len(actions)}):**\n{actions_text}\n"
        + (f"\n**Estado reportado por Freefall:** {done_msg}\n" if done_msg else "")
    )
    if not ds_key:
        return fallback_report

    b64_img = _encode_screenshot_jpeg_b64(screenshot_path) if screenshot_path else None
    user_text = (
        f"Instrucción original del usuario:\n{prompt}\n\n"
        f"Ventana activa al terminar:\n{active_window or 'Desconocida'}\n\n"
        f"Acciones ejecutadas por Freefall en Windows:\n{actions_text}\n\n"
        f"Mensaje final de Freefall:\n{done_msg or 'Completado'}\n\n"
        "Con base en la captura final de la pantalla y lo que ejecutó Freefall, escribe una respuesta "
        "CLARA, COMPLETA y en ESPAÑOL para pegar directamente en el chat del usuario:\n"
        "1) **Qué hice en Windows** (resumen breve y real de los pasos ejecutados y qué se ve en pantalla).\n"
        "2) **Resultado completo paso a paso** respondiendo a fondo lo que pidió el usuario "
        "(si pidió investigar o buscar algo en YouTube/web, describe exactamente lo encontrado en pantalla y "
        "explícalo paso a paso de forma práctica y accionable)."
    )
    content: list[dict] | str
    if b64_img:
        content = [
            {"type": "text", "text": user_text},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}},
        ]
    else:
        content = user_text

    payload = json.dumps(
        {
            "model": "deepseek-flash",
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Eres el módulo de reporte de Freefall Windows (Computer Use) dentro de JP AI HARNESS. "
                        "Respondes en español claro, directo y estructurado en Markdown, sin inventar acciones "
                        "que no se ejecutaron, pero dando siempre una explicación completa y paso a paso de la "
                        "información que el usuario pidió traer al chat."
                    ),
                },
                {"role": "user", "content": content},
            ],
            "temperature": 0.3,
            "max_tokens": 1200,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        "https://api.deepseek.com/v1/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {ds_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=35) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            text = (
                (((data.get("choices") or [{}])[0]).get("message") or {}).get("content") or ""
            ).strip()
            if text:
                return text
    except Exception:
        pass
    return fallback_report


def _run_gui_freefall(
    prompt: str,
    live: bool = True,
    provider_override: str | None = None,
    max_turns: int = 15,
) -> dict:
    clean = str(prompt or "").strip()
    if not clean:
        return {"ok": False, "error": "Escribe una instrucción para Freefall."}
    clamped_turns = max(4, min(25, int(max_turns or 15)))
    focused_window = _focus_browser_if_needed(clean) if live else get_active_window_title()
    python_exe = sys.executable
    provider = (
        str(provider_override).strip()
        if provider_override and str(provider_override).strip()
        else os.environ.get("FREEFALL_PROVIDER", "deepseek:deepseek-flash")
    )
    run_env = {**os.environ, "PYTHONPATH": str(SERVICE_ROOT / "src")}
    ds_key = _load_synced_deepseek_key()
    if ds_key:
        run_env["DEEPSEEK_API_KEY"] = ds_key
    enriched_task = (
        f"{clean}\n"
        f"(Contexto Windows: ventana activa actual='{focused_window}'. "
        "REGLAS ESTRICTAS: "
        "1) NUNCA escribas URLs ni presiones Enter dentro de ANDROMEDA OS, Antigravity, VS Code o terminales. "
        "2) NUNCA uses press win+r (puede fallar y escribir en el chat activo). "
        "3) Si ya ves Chrome/Edge/Brave/Firefox en pantalla, haz clic en su barra de direcciones o usa press ctrl+l para navegar. "
        "4) Si todavía ves ANDROMEDA OS o Antigravity en pantalla en vez del navegador, haz clic primero en el ícono de Chrome/Edge/Brave/Firefox en la barra de tareas inferior antes de teclear nada. "
        "5) Completa TODOS los pasos pedidos y en done escribe un resumen detallado en español de lo que encontraste en pantalla.)"
    )
    cmd = [
        python_exe,
        "-m",
        "freefall",
        "run",
        "--text",
        enriched_task,
        "--provider",
        provider,
        "--capture-backend",
        "mss",
        "--decider",
        "local",
        "--no-confirm",
        "--max-turns",
        str(clamped_turns),
    ]
    if live:
        cmd.extend(["--live", "--yes-live"])
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(SERVICE_ROOT),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=150,
            env=run_env,
        )
        stdout = (proc.stdout or "")[-4000:]
        stderr = (proc.stderr or "")[-1500:]
        actions, done_msg = _parse_freefall_actions(stdout)
        final_shot = SERVICE_ROOT / "captures" / "freefall_latest.png"
        shot_res = capture_screenshot(str(final_shot))
        end_window = get_active_window_title()
        report = _synthesize_report(
            prompt=clean,
            actions=actions,
            done_msg=done_msg,
            active_window=end_window,
            screenshot_path=final_shot if shot_res.get("ok") else None,
            ds_key=ds_key,
        )
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "actions": actions,
            "doneSummary": done_msg,
            "activeWindow": end_window,
            "screenshotPath": str(final_shot) if shot_res.get("ok") else None,
            "report": report,
            "stdout": stdout,
            "stderr": stderr,
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "La tarea excedió 150 segundos (timeout)."}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def run_freefall_task(
    prompt: str,
    live: bool = True,
    provider_override: str | None = None,
    max_turns: int = 15,
    mode: str = "autonomous",
) -> dict:
    clean = str(prompt or "").strip()
    if not clean:
        return {"ok": False, "error": "Escribe una instrucción para Freefall."}
    if str(mode or "autonomous").strip().lower() == "gui":
        return _run_gui_freefall(clean, live=live, provider_override=provider_override, max_turns=max_turns)
    res = run_autonomous_task(
        prompt=clean,
        live=live,
        provider_override=provider_override,
        max_turns=max_turns,
        gui_runner=_run_gui_freefall,
    )
    final_shot = SERVICE_ROOT / "captures" / "freefall_latest.png"
    shot_res = capture_screenshot(str(final_shot))
    if shot_res.get("ok"):
        res["screenshotPath"] = str(final_shot)
    res["activeWindow"] = get_active_window_title()
    res["stdout"] = "\n".join(res.get("actions") or [])
    return res


class FreefallWinHandler(BaseHTTPRequestHandler):
    def _cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Andromeda-Token")

    def _check_access_token(self) -> bool:
        expected = os.environ.get("ANDROMEDA_ACCESS_TOKEN", "").strip()
        if not expected:
            return True
        clean_path = self.path.split("?", 1)[0]
        if clean_path in ("/health", "/mobile", "/mobile/manifest.json", "/mobile/sw.js", "/mobile/icon.svg", "/mobile/icon-192.png", "/mobile/icon-512.png"):
            return True
        # Localhost desktop app on the same host is trusted unless tenant strict mode is set
        client_ip = (self.client_address[0] if getattr(self, "client_address", None) else "")
        is_proxied = bool(self.headers.get("CF-Connecting-IP") or self.headers.get("X-Forwarded-For"))
        if client_ip in ("127.0.0.1", "::1") and not is_proxied and not os.environ.get("ANDROMEDA_TENANT_SLUG"):
            return True
        got = (self.headers.get("X-Andromeda-Token") or "").strip()
        if not got:
            auth = (self.headers.get("Authorization") or "").strip()
            if auth.lower().startswith("bearer "):
                got = auth[7:].strip()
        if not got and "?" in self.path:
            qs = urllib.parse.parse_qs(self.path.split("?", 1)[1])
            got = (qs.get("token") or [""])[0].strip()
        if got == expected:
            return True
        if clean_path in ("/v1/models", "/v1/chat/completions", "/mcp"):
            auth_hdr = (self.headers.get("Authorization") or "").strip()
            if auth_hdr.lower().startswith("bearer "):
                if verify_bearer_token(auth_hdr).get("ok"):
                    return True
        self._send_json(401, {"ok": False, "error": "Unauthorized: X-Andromeda-Token required"})
        return False

    def do_HEAD(self):  # noqa: N802
        clean_path = self.path.split("?", 1)[0]
        if clean_path == "/health":
            self.send_response(200)
            self._cors_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            return
        if clean_path == "/mobile":
            raw = render_mobile_dashboard_html().encode("utf-8")
            self.send_response(200)
            self._cors_headers()
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            return
        if clean_path == "/mobile/manifest.json":
            raw = json.dumps(get_mobile_manifest_json()).encode("utf-8")
            self.send_response(200)
            self._cors_headers()
            self.send_header("Content-Type", "application/manifest+json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            return
        if clean_path == "/mobile/sw.js":
            raw = get_mobile_sw_js().encode("utf-8")
            self.send_response(200)
            self._cors_headers()
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            return
        if clean_path == "/mobile/icon.svg":
            raw = get_mobile_icon_svg().encode("utf-8")
            self.send_response(200)
            self._cors_headers()
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            return
        if clean_path in ("/mobile/icon-192.png", "/mobile/icon-512.png"):
            fname = clean_path.rsplit("/", 1)[1]
            p = Path(__file__).resolve().parent / "pwa_assets" / fname
            if p.exists():
                raw = p.read_bytes()
                self.send_response(200)
                self._cors_headers()
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                return
        self.send_response(404)
        self._cors_headers()
        self.end_headers()

    def _send_json(self, code: int, payload: dict) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self._cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        try:
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

    def _begin_sse(self) -> None:
        self.send_response(200)
        self._cors_headers()
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.send_header("X-Accel-Buffering", "no")
        self.close_connection = True
        self.end_headers()

    def _write_sse(self, obj: dict) -> bool:
        try:
            raw = ("data: " + json.dumps(obj, ensure_ascii=False) + "\n\n").encode("utf-8")
            self.wfile.write(raw)
            self.wfile.flush()
            return True
        except Exception:
            return False

    def do_OPTIONS(self):  # noqa: N802
        self.send_response(204)
        self._cors_headers()
        self.end_headers()

    def do_GET(self):  # noqa: N802
        if not self._check_access_token():
            return
        if self.path.split("?", 1)[0] == "/health":
            self._send_json(
                200,
                {
                    "ok": True,
                    "service": "freefall-windows-bridge",
                    "metrics": get_screen_metrics(),
                    "activeWindow": get_active_window_title(),
                },
            )
            return
        if self.path == "/windows":
            self._send_json(200, {"ok": True, "windows": list_visible_windows()})
            return
        if self.path == "/council/presets":
            self._send_json(
                200,
                {
                    "ok": True,
                    "presets": [
                        {"id": k, "label": v["label"], "description": v["description"], "roles": [r[0] for r in v["roles"]]}
                        for k, v in COUNCIL_PRESETS.items()
                    ],
                },
            )
            return
        if self.path == "/hitl/status":
            self._send_json(200, HITL.status())
            return
        if self.path == "/orca/inspect":
            self._send_json(200, inspect_orca_sources())
            return
        if self.path == "/schedules":
            self._send_json(200, SCHEDULER.list_schedules())
            return
        if self.path == "/macro/status":
            self._send_json(200, MACRO_RECORDER.status())
            return
        if self.path == "/teach-task/status":
            self._send_json(200, get_teach_status())
            return
        if self.path == "/teach-task/list":
            self._send_json(200, list_teach_tasks())
            return
        if self.path.startswith("/teach-task/task/"):
            tt_key = urllib.parse.unquote(self.path.split("/teach-task/task/", 1)[1].split("?", 1)[0].strip("/"))
            res_tt = get_teach_task(tt_key)
            self._send_json(200 if res_tt.get("ok") else int(res_tt.get("statusCode") or 404), res_tt)
            return
        if self.path == "/skills":
            self._send_json(200, tool_list_learned_skills(""))
            return
        if self.path == "/org/groups":
            self._send_json(200, list_org_groups())
            return
        if self.path == "/karpathy/history":
            self._send_json(200, get_karpathy_history())
            return
        if self.path == "/telemetry/summary":
            self._send_json(200, get_telemetry_summary())
            return
        if self.path == "/watchdog/status":
            self._send_json(200, WATCHDOG.status())
            return
        if self.path == "/playbooks":
            self._send_json(200, list_playbooks())
            return
        if self.path == "/sandbox/list":
            self._send_json(200, SANDBOX.list_previews())
            return
        if self.path == "/remote/config":
            self._send_json(200, get_remote_config())
            return
        if self.path == "/skills/google" or self.path.startswith("/skills/google?"):
            q = ""
            if "q=" in self.path:
                q = self.path.split("q=", 1)[1].split("&", 1)[0]
            self._send_json(200, list_google_skills_catalog(q))
            return
        if self.path == "/local-llms":
            self._send_json(200, detect_local_llms())
            return
        if self.path == "/deskdive/status":
            self._send_json(200, get_deskdive_and_mcp_status())
            return
        if self.path == "/telegram/status":
            self._send_json(200, TELEGRAM_DAEMON.status())
            return
        if self.path == "/bot-watch/list":
            self._send_json(200, BOT_WATCHER.list_watches())
            return
        if self.path == "/clipy/status":
            self._send_json(200, get_clipy_and_reverse_api_status())
            return
        if self.path == "/bots/list":
            self._send_json(200, {"ok": True, "bots": list_local_orca_bots()})
            return
        if self.path == "/browser-use/status":
            self._send_json(200, get_browser_use_status())
            return
        if self.path == "/ecosystem/status":
            self._send_json(200, get_ecosystem_status())
            return
        if self.path == "/skills/learned":
            self._send_json(200, {"ok": True, "skills": list_learned_skills()})
            return
        if self.path == "/gateway/status":
            self._send_json(200, gateway_status())
            return
        if self.path == "/plugins/list":
            self._send_json(200, {"ok": True, "plugins": list_andromeda_plugins()})
            return
        if self.path == "/hub/catalog":
            self._send_json(200, get_andromeda_hub_catalog())
            return
        if self.path == "/hub/items" or self.path.startswith("/hub/items?"):
            qs = parse_qs(urlparse(self.path).query)
            self._send_json(
                200,
                list_hub_items(
                    kind=(qs.get("kind") or [""])[0],
                    category=(qs.get("category") or [""])[0],
                    installed=(qs.get("installed") or [""])[0],
                    query=(qs.get("q") or [""])[0],
                ),
            )
            return
        if self.path.startswith("/hub/download/"):
            slug = self.path.split("/hub/download/", 1)[1].split("?", 1)[0]
            payload = get_hub_download_payload(slug)
            if not payload:
                self._send_json(404, {"ok": False, "error": f"Item {slug} not found"})
                return
            fname, raw_bytes, ctype = payload
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
            self.send_header("Content-Length", str(len(raw_bytes)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(raw_bytes)
            return
        if self.path.startswith("/super-company/status/"):
            job_id = self.path.split("/super-company/status/", 1)[1].split("?", 1)[0]
            self._send_json(200, get_super_company_job(job_id))
            return
        if self.path == "/super-company/jobs" or self.path.startswith("/super-company/jobs?"):
            jobs = list_super_company_jobs(limit=15)
            active = next((j for j in jobs if j.get("status") == "running"), None)
            self._send_json(200, {"ok": True, "jobs": jobs, "activeJob": active, "latestJob": jobs[0] if jobs else None})
            return
        if self.path.split("?", 1)[0] == "/activity/live":
            self._send_json(200, get_live_activity())
            return
        if self.path.split("?", 1)[0] == "/super-company/refresh-jobs":
            jobs = list_refresh_jobs(limit=12)
            active = next((j for j in jobs if j.get("status") == "running"), None)
            self._send_json(200, {"ok": True, "jobs": jobs, "activeJob": active})
            return
        if self.path.startswith("/super-company/refresh-status"):
            clean_p = self.path.split("?", 1)[0]
            if clean_p.startswith("/super-company/refresh-status/"):
                rf_id = clean_p.split("/super-company/refresh-status/", 1)[1]
            else:
                from urllib.parse import parse_qs, urlparse
                qs = parse_qs(urlparse(self.path).query)
                rf_id = (qs.get("jobId") or [""])[0]
            res = get_refresh_job(rf_id)
            self._send_json(200 if res.get("ok") else 404, res)
            return
        if self.path == "/super-company/schedules":
            self._send_json(200, {"ok": True, "schedules": list_company_refresh_schedules()})
            return
        if self.path == "/setup/catalog":
            self._send_json(200, get_setup_catalog())
            return
        if self.path.startswith("/setup/status/"):
            sid = self.path.split("/setup/status/", 1)[1].split("?", 1)[0]
            self._send_json(200, get_setup_session(sid))
            return
        if self.path == "/vault/list" or self.path.startswith("/vault/list?"):
            ws = urllib.parse.unquote((parse_qs(urlparse(self.path).query).get("workspace") or [""])[0])
            self._send_json(200, vault_list_secrets(ws))
            return
        if self.path == "/finance/summary" or self.path.startswith("/finance/summary?"):
            ws = urllib.parse.unquote((parse_qs(urlparse(self.path).query).get("workspace") or [""])[0])
            self._send_json(200, finance_summary(ws))
            return
        if self.path == "/kg/graph" or self.path.startswith("/kg/graph?"):
            ws = urllib.parse.unquote((parse_qs(urlparse(self.path).query).get("workspace") or [""])[0])
            self._send_json(200, kg_query("", ws, 40))
            return
        if self.path == "/audit/events" or self.path.startswith("/audit/events?"):
            ws = urllib.parse.unquote((parse_qs(urlparse(self.path).query).get("workspace") or [""])[0])
            self._send_json(200, audit_list(ws, 60))
            return
        if self.path == "/license/status":
            self._send_json(200, get_license_status())
            return
        if self.path == "/updates/check":
            self._send_json(200, check_app_updates())
            return
        if self.path == "/token-saver/status" or self.path == "/enterprise/token-saver":
            self._send_json(200, get_token_saver_status())
            return
        if self.path == "/guide/state":
            self._send_json(200, {"ok": True, "state": load_guide_state()})
            return
        if self.path.split("?", 1)[0] == "/models/catalog":
            self._send_json(200, get_models_catalog(force_refresh=("refresh=1" in self.path)))
            return
        if self.path == "/openmodels/status":
            self._send_json(200, get_openmodels_status())
            return
        if self.path == "/openmodels/pull-status":
            self._send_json(200, get_pull_status())
            return
        if self.path == "/openmodels/install-ollama":
            self._send_json(200, get_install_ollama_info())
            return
        if self.path == "/cache/stats":
            self._send_json(200, get_cache_stats())
            return
        if self.path == "/swarm/queue":
            self._send_json(200, get_swarm_queue_status())
            return
        if self.path == "/connectors":
            self._send_json(200, list_connectors())
            return
        if self.path == "/connectors/logs":
            self._send_json(200, get_connector_logs())
            return
        if self.path == "/api-keys":
            self._send_json(200, list_api_keys())
            return
        if self.path == "/mcp/config":
            host_hdr = self.headers.get("Host") or "127.0.0.1:4849"
            self._send_json(200, get_mcp_client_snippets(f"http://{host_hdr}"))
            return
        if self.path == "/api/v1/openapi.json":
            host_hdr = self.headers.get("Host") or "127.0.0.1:4849"
            self._send_json(200, get_openapi_spec(f"http://{host_hdr}"))
            return
        if self.path == "/v1/models":
            auth = verify_bearer_token(self.headers.get("Authorization", ""))
            if not auth.get("ok"):
                self._send_json(401, {"error": {"message": auth.get("error"), "type": "auth_error"}})
                return
            self._send_json(200, openai_list_models())
            return
        if self.path == "/video/status":
            self._send_json(200, get_video_studio_status())
            return
        if self.path.startswith("/video/download/"):
            fname = Path(self.path.split("/video/download/", 1)[1].split("?", 1)[0]).name
            fpath = VIDEO_OUT_DIR / fname
            if fpath.exists() and fpath.is_file():
                raw = fpath.read_bytes()
                ctype = "video/mp4" if fname.endswith(".mp4") else ("audio/mpeg" if fname.endswith(".mp3") else "application/octet-stream")
                self.send_response(200)
                self._cors_headers()
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            self._send_json(404, {"ok": False, "error": f"Archivo no encontrado: {fname}"})
            return
        if self.path.startswith("/plugins/download/"):
            slug = Path(self.path.split("/plugins/download/", 1)[1].split("?", 1)[0]).name
            p_html = PLUGINS_DIR / slug / "index.html"
            if p_html.exists():
                raw = p_html.read_bytes()
                self.send_response(200)
                self._cors_headers()
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Disposition", f'attachment; filename="andromeda-plugin-{slug}.html"')
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            self._send_json(404, {"ok": False, "error": f"Plugin no encontrado: {slug}"})
            return
        if self.path == "/voice/status":
            self._send_json(200, get_voice_status())
            return
        if self.path.startswith("/super-company/jobs/"):
            job_id = self.path.split("/super-company/jobs/", 1)[1].split("?", 1)[0]
            self._send_json(200, get_super_company_job(job_id))
            return
        clean_mob_path = self.path.split("?", 1)[0]
        if clean_mob_path == "/mobile":
            html = render_mobile_dashboard_html().encode("utf-8")
            self.send_response(200)
            self._cors_headers()
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        if clean_mob_path == "/mobile/manifest.json":
            raw = json.dumps(get_mobile_manifest_json(), ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self._cors_headers()
            self.send_header("Content-Type", "application/manifest+json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if clean_mob_path == "/mobile/sw.js":
            raw = get_mobile_sw_js().encode("utf-8")
            self.send_response(200)
            self._cors_headers()
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if clean_mob_path == "/mobile/icon.svg":
            raw = get_mobile_icon_svg().encode("utf-8")
            self.send_response(200)
            self._cors_headers()
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if clean_mob_path in ("/mobile/icon-192.png", "/mobile/icon-512.png"):
            fname = clean_mob_path.rsplit("/", 1)[1]
            p = Path(__file__).resolve().parent / "pwa_assets" / fname
            if p.exists():
                raw = p.read_bytes()
                self.send_response(200)
                self._cors_headers()
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
        if clean_mob_path == "/mobile/pair":
            self._send_json(200, get_mobile_pair_info(self.headers.get("Host") or ""))
            return
        if self.path.startswith("/screenshot-latest"):
            latest = SERVICE_ROOT / "captures" / "freefall_latest.png"
            if not latest.exists():
                latest = SERVICE_ROOT / "captures" / "freefall_screen.png"
            if latest.exists():
                raw = latest.read_bytes()
                self.send_response(200)
                self._cors_headers()
                self.send_header("Content-Type", "image/png")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            self._send_json(404, {"ok": False, "error": "No screenshot yet"})
            return
        if self.path == "/blood-browser/status":
            self._send_json(200, get_blood_browser_status())
            return
        if self.path == "/research-lab/presets":
            self._send_json(200, get_research_lab_presets())
            return
        if self.path == "/research-lab/labs":
            self._send_json(200, list_research_labs())
            return
        if self.path == "/research-lab/schedules":
            self._send_json(200, list_research_refresh_schedules())
            return
        if self.path.startswith("/research-lab/status/"):
            jid = self.path.split("/research-lab/status/", 1)[1].split("?", 1)[0]
            self._send_json(200, get_research_lab_job(jid))
            return
        if self.path == "/cybersecurity-lab/status":
            self._send_json(200, get_cyber_engine_status())
            return
        if self.path.startswith("/cybersecurity-lab/status/"):
            jid = self.path.split("/cybersecurity-lab/status/", 1)[1].split("?", 1)[0]
            self._send_json(200, get_cyber_job(jid))
            return
        if self.path == "/settings/language":
            self._send_json(200, get_platform_language_info())
            return
        if self.path == "/guide/manual" or self.path.startswith("/guide/manual?"):
            qs = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            req_lang = (qs.get("lang") or [""])[0].strip() or None
            inc_md = (qs.get("markdown") or ["1"])[0].strip() not in ("0", "false", "no")
            return self._send_json(200, get_practical_guide(lang=req_lang, include_markdown=inc_md))
        if self.path == "/guide/tools":
            self._send_json(200, list_guide_tools())
            return
        if self.path == "/slash/commands":
            self._send_json(200, {"ok": True, "commands": SLASH_COMMANDS_CATALOG})
            return
        if self.path == "/slash/goals":
            self._send_json(200, list_autonomous_goals())
            return
        if self.path.startswith("/memory/episodes"):
            parsed_m = urlparse(self.path)
            qs_m = parse_qs(parsed_m.query)
            q_val = (qs_m.get("q") or [""])[0]
            mod_val = (qs_m.get("module") or [""])[0]
            try:
                lim_val = int((qs_m.get("limit") or ["50"])[0] or 50)
                min_r = float((qs_m.get("minReward") or ["0"])[0] or 0.0)
            except (ValueError, TypeError):
                self._send_json(400, {"ok": False, "error": "Invalid limit/minReward query parameter"})
                return
            self._send_json(200, list_episodes(limit=lim_val, module=mod_val, min_reward=min_r, query=q_val))
            return
        if self.path.startswith("/worktrees/list"):
            parsed_w = urlparse(self.path)
            qs_w = parse_qs(parsed_w.query)
            rp = (qs_w.get("repoPath") or [""])[0]
            self._send_json(200, list_worktrees(rp))
            return
        if self.path.startswith("/swarm/massive/runs"):
            from freefall.massive_swarm_harness import list_massive_swarms

            self._send_json(200, list_massive_swarms())
            return
        if self.path.startswith("/swarm/massive/status"):
            from freefall.massive_swarm_harness import get_massive_swarm_status

            qs_sw = parse_qs(urlparse(self.path).query)
            rid = (qs_sw.get("runId") or [""])[0]
            res_sw = get_massive_swarm_status(rid)
            self._send_json(200 if res_sw.get("ok") else 404, res_sw)
            return
        if self.path == "/cyber-lab/heretic/status":
            from freefall.cybersecurity_lab import get_heretic_status

            self._send_json(200, get_heretic_status())
            return
        if self.path == "/openmodel/vllm/status":
            from freefall.openmodel_manager import get_vllm_status

            self._send_json(200, get_vllm_status())
            return
        if self.path == "/blood-browser/proxy":
            self._send_json(200, get_blood_proxy_config())
            return
        if self.path == "/app-factory/sources" or self.path.startswith("/app-factory/sources?"):
            qs = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            return self._send_json(200, list_market_intel_sources(tier=(qs.get("tier") or [""])[0]))
        if self.path == "/app-factory/public-apis" or self.path.startswith("/app-factory/public-apis?"):
            qs = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            return self._send_json(200, search_open_apis_directory(query=(qs.get("q") or [""])[0], category=(qs.get("category") or [""])[0]))
        if self.path == "/app-factory/projects":
            return self._send_json(200, list_scaffolded_apps())
        if self.path.startswith("/app-factory/projects/"):
            af_slug = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path.split("/app-factory/projects/", 1)[1].strip("/"))
            res = get_scaffolded_app(af_slug)
            return self._send_json(200 if res.get("ok") else int(res.get("statusCode") or 404), res)
        if self.path == "/mobile-agents/status":
            return self._send_json(200, get_mobile_agents_status())
        if self.path == "/outcome-engine/outcomes" or self.path.startswith("/outcome-engine/outcomes?"):
            qs = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            return self._send_json(200, list_outcomes(app_slug=(qs.get("appSlug") or [""])[0]))
        if self.path == "/marketplace/catalog" or self.path.startswith("/marketplace/catalog?"):
            qs_mp = parse_qs(urlparse(self.path).query)
            mp_res = marketplace_fetch_catalog(
                asset_type=(qs_mp.get("asset_type") or qs_mp.get("type") or [""])[0],
                category=(qs_mp.get("category") or [""])[0],
                pricing=(qs_mp.get("pricing") or [""])[0],
                q=(qs_mp.get("q") or [""])[0],
                sort=(qs_mp.get("sort") or ["featured"])[0],
                buyer_email=(qs_mp.get("buyer_email") or qs_mp.get("email") or [""])[0],
                license_key=(qs_mp.get("license_key") or [""])[0],
            )
            self._send_json(200 if mp_res.get("ok") else int(mp_res.get("statusCode") or 503), mp_res)
            return
        if self.path.startswith("/marketplace/asset/"):
            parsed_mpa = urlparse(self.path)
            qs_mpa = parse_qs(parsed_mpa.query)
            mp_slug = urllib.parse.unquote(parsed_mpa.path.split("/marketplace/asset/", 1)[1].strip("/"))
            mp_det = marketplace_get_asset_detail(
                slug=mp_slug,
                buyer_email=(qs_mpa.get("buyer_email") or qs_mpa.get("email") or [""])[0],
                license_key=(qs_mpa.get("license_key") or [""])[0],
            )
            self._send_json(200 if mp_det.get("ok") else int(mp_det.get("statusCode") or 404), mp_det)
            return
        if self.path == "/marketplace/installed" or self.path.startswith("/marketplace/installed?"):
            self._send_json(200, marketplace_list_installed())
            return
        self._send_json(404, {"ok": False, "error": "Not found"})

    def do_POST(self):  # noqa: N802
        if not self._check_access_token():
            return
        try:
            raw_len = (self.headers.get("Content-Length") or "0").strip()
            length = int(raw_len)
            if length < 0 or length > 26_214_400:
                self._send_json(400, {"ok": False, "error": "Invalid Content-Length"})
                return
            raw_bytes = self.rfile.read(length) if length else b""
            parsed_body = json.loads(raw_bytes.decode("utf-8") or "{}") if raw_bytes else {}
            if not isinstance(parsed_body, dict):
                self._send_json(400, {"ok": False, "error": "JSON request body must be an object"})
                return
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            self._send_json(400, {"ok": False, "error": f"Invalid JSON request body: {exc}"})
            return
        try:
            self._dispatch_post(parsed_body)
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            self._send_json(400, {"ok": False, "error": f"Invalid request parameter: {exc}"})

    def _dispatch_post(self, body: dict) -> None:
        if self.path == "/click":
            res = win32_click(int(body.get("x", 0)), int(body.get("y", 0)), str(body.get("button", "left")))
            self._send_json(200, res)
            return
        if self.path == "/screenshot":
            out = body.get("path") or str(SERVICE_ROOT / "captures" / "freefall_latest.png")
            self._send_json(200, capture_screenshot(out))
            return
        if self.path == "/run-task":
            _res_rt = resolve_prompt_skills_and_plugins(str(body.get("prompt", "")))
            self._send_json(
                200,
                run_freefall_task(
                    _res_rt.get("enrichedPrompt", str(body.get("prompt", ""))),
                    bool(body.get("live", True)),
                    body.get("provider"),
                    int(body.get("maxTurns", 15) or 15),
                    str(body.get("mode", "autonomous") or "autonomous"),
                ),
            )
            return
        if self.path == "/council/run":
            self._send_json(
                200,
                run_multi_llm_council(
                    str(body.get("topic", "")),
                    str(body.get("preset", "monetizacion") or "monetizacion"),
                    models=body.get("models") if isinstance(body.get("models"), list) else None,
                    judge_model=str(body.get("judgeModel", "auto") or "auto"),
                ),
            )
            return
        if self.path == "/hitl/resume":
            self._send_json(200, HITL.resume(str(body.get("note", ""))))
            return
        if self.path == "/orca/migrate-local":
            self._send_json(
                200,
                migrate_local_orca(
                    body.get("sourceDir"),
                    body.get("targetDir"),
                    bool(body.get("dryRun", False)),
                ),
            )
            return
        if self.path == "/orca/export-bundle":
            self._send_json(
                200,
                export_bots_bundle(
                    str(body.get("outputName", "")),
                    bool(body.get("includeSessionsDb", True)),
                ),
            )
            return
        if self.path == "/orca/import-bundle":
            self._send_json(
                200,
                import_bots_bundle(
                    str(body.get("zipPath", "")),
                    str(body.get("remapOldPrefix", "")),
                    str(body.get("remapNewPrefix", "")),
                    bool(body.get("importDbs", False)),
                ),
            )
            return
        if self.path == "/orca/connect-remote":
            self._send_json(200, connect_remote_orca(str(body.get("pairingCode", ""))))
            return
        if self.path == "/schedules":
            self._send_json(
                200,
                SCHEDULER.add_schedule(
                    str(body.get("name", "")),
                    str(body.get("prompt", "")),
                    str(body.get("scheduleType", "interval")),
                    int(body.get("intervalMinutes", 60) or 60),
                    str(body.get("dailyTime", "08:00")),
                ),
            )
            return
        if self.path == "/schedules/delete":
            self._send_json(200, SCHEDULER.delete_schedule(str(body.get("id", ""))))
            return
        if self.path == "/schedules/run-now":
            self._send_json(200, SCHEDULER.run_now(str(body.get("id", ""))))
            return
        if self.path == "/macro/start":
            self._send_json(200, MACRO_RECORDER.start(str(body.get("name", ""))))
            return
        if self.path == "/macro/stop":
            self._send_json(200, MACRO_RECORDER.stop_and_save_skill(str(body.get("description", ""))))
            return
        if self.path == "/teach-task/start":
            res_ts = start_teach_session(
                name=str(body.get("name") or ""),
                goal=str(body.get("goal") or ""),
                target_url=str(body.get("targetUrl") or body.get("target_url") or ""),
                mode=str(body.get("mode") or "hybrid"),
                language=str(body.get("language") or "es"),
            )
            self._send_json(200 if res_ts.get("ok") else int(res_ts.get("statusCode") or 400), res_ts)
            return
        if self.path == "/teach-task/record-step":
            res_rs = record_teach_step(
                action=str(body.get("action") or ""),
                target=str(body.get("target") or ""),
                value=str(body.get("value") or ""),
                selector=str(body.get("selector") or ""),
                x=body.get("x"),
                y=body.get("y"),
                note=str(body.get("note") or ""),
                wait_ms=int(body.get("waitMs") or body.get("wait_ms") or 0),
                hitl_reason=str(body.get("hitlReason") or body.get("hitl_reason") or ""),
                assert_op=str(body.get("assertOp") or body.get("assert_op") or "contains"),
                assert_expected=str(body.get("assertExpected") or body.get("assert_expected") or ""),
            )
            self._send_json(200 if res_rs.get("ok") else int(res_rs.get("statusCode") or 400), res_rs)
            return
        if self.path == "/teach-task/stop-and-compile":
            res_sc = stop_and_compile_teach_session(
                description=str(body.get("description") or ""),
                interval_hours=int(body.get("intervalHours") or body.get("interval_hours") or 0),
                cron_expr=str(body.get("cronExpr") or body.get("cron_expr") or ""),
                auto_schedule=bool(body.get("autoSchedule") or body.get("auto_schedule") or False),
            )
            self._send_json(200 if res_sc.get("ok") else int(res_sc.get("statusCode") or 400), res_sc)
            return
        if self.path == "/teach-task/run":
            res_rt = run_teach_task(
                task_id_or_slug=str(body.get("taskId") or body.get("slug") or ""),
                variables=body.get("variables") if isinstance(body.get("variables"), dict) else None,
                dry_run=bool(body.get("dryRun") or body.get("dry_run") or False),
            )
            self._send_json(200 if res_rt.get("ok") else int(res_rt.get("statusCode") or 400), res_rt)
            return
        if self.path == "/teach-task/resume":
            res_rm = resume_teach_run(
                run_id=str(body.get("runId") or body.get("run_id") or ""),
                approval_note=str(body.get("approvalNote") or body.get("note") or "Approved by user"),
            )
            self._send_json(200 if res_rm.get("ok") else int(res_rm.get("statusCode") or 400), res_rm)
            return
        if self.path == "/teach-task/schedule":
            res_sch = schedule_teach_task(
                task_id_or_slug=str(body.get("taskId") or body.get("slug") or ""),
                interval_hours=int(body.get("intervalHours") or body.get("interval_hours") or 24),
                cron_expr=str(body.get("cronExpr") or body.get("cron_expr") or ""),
                enabled=bool(body.get("enabled", True)),
            )
            self._send_json(200 if res_sch.get("ok") else int(res_sch.get("statusCode") or 404), res_sch)
            return
        if self.path == "/teach-task/cancel":
            from freefall.teach_task_engine import cancel_recording

            self._send_json(200, cancel_recording())
            return
        if self.path == "/teach-task/delete":
            res_dt = delete_teach_task(str(body.get("taskId") or body.get("slug") or ""))
            self._send_json(200 if res_dt.get("ok") else int(res_dt.get("statusCode") or 404), res_dt)
            return
        if self.path == "/org/groups":
            self._send_json(
                200,
                create_org_group(
                    str(body.get("name", "")),
                    str(body.get("projectPath", "")),
                    body.get("roles"),
                ),
            )
            return
        if self.path == "/org/run-project":
            _res_org = resolve_prompt_skills_and_plugins(str(body.get("objective", "")))
            self._send_json(
                200,
                run_org_group_project(
                    str(body.get("groupId", "")),
                    _res_org.get("enrichedPrompt", str(body.get("objective", ""))),
                    body.get("selectedRoles"),
                    use_worktrees=bool(body.get("useWorktrees", False)),
                    project_path_override=str(body.get("projectPath") or ""),
                ),
            )
            return
        if self.path == "/karpathy/run":
            self._send_json(
                200,
                run_karpathy_loop(
                    str(body.get("targetPath", "")),
                    str(body.get("evalCommand", "")),
                    str(body.get("goal", "")),
                    int(body.get("iterations", 2) or 2),
                ),
            )
            return
        if self.path == "/rag/index":
            self._send_json(200, reindex_rag_memory())
            return
        if self.path == "/rag/query":
            self._send_json(
                200,
                query_rag_memory(str(body.get("query", "")), int(body.get("limit", 5) or 5)),
            )
            return
        if self.path == "/router/classify":
            self._send_json(200, smart_route_prompt(str(body.get("prompt", ""))))
            return
        if self.path == "/watchdog/check":
            self._send_json(200, WATCHDOG.run_check())
            return
        if self.path == "/playbooks/run":
            self._send_json(
                200,
                run_playbook(str(body.get("playbookId", "")), str(body.get("input", ""))),
            )
            return
        if self.path == "/sandbox/launch":
            self._send_json(
                200,
                SANDBOX.launch_static_preview(
                    str(body.get("directory", "downloads")),
                    str(body.get("name", "Preview App")),
                ),
            )
            return
        if self.path == "/sandbox/stop":
            self._send_json(200, SANDBOX.stop_preview(int(body.get("port", 0) or 0)))
            return
        if self.path == "/remote/config":
            self._send_json(
                200,
                save_remote_config(
                    str(body.get("telegramBotToken", "")),
                    body.get("allowedChatIds"),
                    str(body.get("webhookSecret", "")),
                ),
            )
            return
        if self.path == "/remote/webhook":
            self._send_json(
                200,
                handle_remote_webhook(
                    body,
                    lambda task_prompt: run_freefall_task(task_prompt, live=True, mode="autonomous"),
                ),
            )
            return
        if self.path == "/skills/install-google":
            self._send_json(200, install_google_skill(str(body.get("name", ""))))
            return
        if self.path == "/rag/index-rbac":
            self._send_json(200, reindex_rag_with_departments())
            return
        if self.path == "/rag/query-rbac":
            self._send_json(
                200,
                query_rag_by_department(
                    str(body.get("query", "")),
                    str(body.get("department", "all") or "all"),
                    str(body.get("role", "ceo") or "ceo"),
                    int(body.get("limit", 5) or 5),
                ),
            )
            return
        if self.path == "/brain/git-sync":
            self._send_json(
                200,
                sync_brain_to_git(
                    str(body.get("remoteUrl", "")),
                    bool(body.get("push", False)),
                ),
            )
            return
        if self.path == "/bot-watch/register":
            self._send_json(
                200,
                BOT_WATCHER.register(
                    str(body.get("watcherBot", "")),
                    str(body.get("targetBot", "")),
                    str(body.get("itemRef", "")),
                    str(body.get("note", "")),
                ),
            )
            return
        if self.path == "/bot-watch/resolve":
            self._send_json(
                200,
                BOT_WATCHER.resolve(
                    str(body.get("id", "")),
                    str(body.get("replySummary", "")),
                ),
            )
            return
        if self.path == "/bot-watch/delete":
            self._send_json(200, BOT_WATCHER.delete(str(body.get("id", ""))))
            return
        if self.path == "/reverse-api/capture":
            self._send_json(
                200,
                reverse_api_capture(
                    str(body.get("url", "")),
                    str(body.get("goal", "Extraer endpoints principales")),
                    int(body.get("waitSeconds", 4) or 4),
                ),
            )
            return
        if self.path == "/clipy/youtube-qa":
            self._send_json(
                200,
                clipy_youtube_timestamp_qa(
                    str(body.get("url", "")),
                    str(body.get("question", "")),
                ),
            )
            return
        if self.path == "/bots/parse-spec":
            bots = parse_bots_spec(str(body.get("text", "")))
            self._send_json(200, {"ok": True, "count": len(bots), "bots": bots})
            return
        if self.path == "/bots/write-files":
            self._send_json(
                200,
                write_bot_files(
                    folder=str(body.get("folder", "")),
                    name=str(body.get("name", "")),
                    nickname=str(body.get("nickname", "")),
                    prompt=str(body.get("prompt", "")),
                    skills=body.get("skills") or [],
                    avatar=str(body.get("avatar", "mascot:M1")),
                    agent=str(body.get("agent", "opencode2")),
                ),
            )
            return
        if self.path == "/bots/save-group-manifest":
            self._send_json(
                200,
                save_bot_group_manifest(
                    group_name=str(body.get("groupName", "TEAM-GROUP")),
                    members=body.get("members") or [],
                    orchestrator_note=str(body.get("orchestratorNote", "")),
                ),
            )
            return
        if self.path == "/browser-use/run":
            self._send_json(
                200,
                run_browser_use_task(
                    task=str(body.get("task", "")),
                    start_url=str(body.get("startUrl", "")),
                    max_steps=int(body.get("maxSteps", 12) or 12),
                    headless=bool(body.get("headless", True)),
                ),
            )
            return
        if self.path == "/skills/learn":
            self._send_json(
                200,
                learn_skills_from_sources(
                    files=body.get("files") or [],
                    file_paths=body.get("filePaths") or [],
                    urls=body.get("urls") or [],
                    raw_text=str(body.get("rawText", "")),
                    skill_name_hint=str(body.get("skillNameHint", "")),
                    target_bots=body.get("targetBots") or [],
                    target_group=str(body.get("targetGroup", "")),
                    target_language=str(body.get("targetLanguage", "es")),
                    search_languages=body.get("searchLanguages"),
                    include_baidu=bool(body.get("includeBaidu", True)),
                    use_browser=bool(body.get("useBrowser", True)),
                    auto_deploy_bots=bool(body.get("autoDeployBots", True)),
                ),
            )
            return
        if self.path == "/skills/inject":
            self._send_json(
                200,
                inject_skill_to_bots(
                    skill_slug=str(body.get("skillSlug", "")),
                    skill_markdown=str(body.get("skillMarkdown", "")),
                    bot_folders=body.get("botFolders") or [],
                    group_slug=str(body.get("groupSlug", "")),
                ),
            )
            return
        if self.path == "/research/to-skills":
            self._send_json(
                200,
                research_topic_to_skills(
                    topic=str(body.get("topic", "")),
                    include_web=bool(body.get("includeWeb", True)),
                    include_youtube=bool(body.get("includeYoutube", True)),
                    include_pdfs=bool(body.get("includePdfs", True)),
                    max_sources=int(body.get("maxSources", 6) or 6),
                    target_bots=body.get("targetBots") or [],
                    target_group=str(body.get("targetGroup", "")),
                    target_language=str(body.get("targetLanguage", "") or ""),
                    search_languages=body.get("searchLanguages"),
                    include_baidu=bool(body.get("includeBaidu", True)),
                    use_browser=bool(body.get("useBrowser", True)),
                ),
            )
            return
        if self.path == "/security/audit":
            self._send_json(
                200,
                audit_project_security(
                    target_path=str(body.get("targetPath", "")),
                    send_to_group=str(body.get("sendToGroup", "")),
                    max_files=int(body.get("maxFiles", 300) or 300),
                ),
            )
            return
        if self.path == "/bots/architect-company":
            self._send_json(
                200,
                architect_company_from_goal(
                    goal=str(body.get("goal", "")),
                    company_name=str(body.get("companyName", "")),
                    bot_count=int(body.get("botCount", 10) or 10),
                    target_language=str(body.get("targetLanguage", "es")),
                ),
            )
            return
        if self.path == "/gateway/inbound":
            idem = str(body.get("idempotencyKey") or self.headers.get("Idempotency-Key") or "")
            _res_gw = resolve_prompt_skills_and_plugins(str(body.get("text", "")))
            self._send_json(
                200,
                gateway_ingest(
                    channel=str(body.get("channel", "webchat")),
                    sender=str(body.get("sender", "user")),
                    text=_res_gw.get("enrichedPrompt", str(body.get("text", ""))),
                    idempotency_key=idem,
                    target_bot=str(body.get("targetBot", "")),
                ),
            )
            return
        if self.path == "/creator/build-plugin":
            self._send_json(
                200,
                creator_mode_build_plugin(
                    prompt=str(body.get("prompt", "")),
                    plugin_name=str(body.get("pluginName", "")),
                    model_id=str(body.get("modelId", "auto") or "auto"),
                    language=str(body.get("language", "") or ""),
                    auto_execute=bool(body.get("autoExecute", False)),
                ),
            )
            return
        if self.path == "/slides/generate":
            self._send_json(
                200,
                generate_slides_deck(
                    topic=str(body.get("topic", "")),
                    notes=str(body.get("notes", "")),
                    slides_count=int(body.get("slidesCount", 7) or 7),
                    model_id=str(body.get("modelId", "auto") or "auto"),
                ),
            )
            return
        if self.path == "/super-company/start":
            self._send_json(
                200,
                start_super_company_job(
                    goal=str(body.get("goal", "")),
                    company_name=str(body.get("companyName", "")),
                    bot_count=int(body.get("botCount", 8) or 8),
                    include_web=bool(body.get("includeWeb", True)),
                    include_youtube=bool(body.get("includeYoutube", True)),
                    include_pdfs=bool(body.get("includePdfs", True)),
                    research_pillars=int(body.get("researchPillars", 3) or 3),
                    refresh_hours=int(body.get("refreshHours", 72) or 0),
                    target_language=str(body.get("targetLanguage", "es")),
                    search_languages=body.get("searchLanguages"),
                    include_baidu=bool(body.get("includeBaidu", True)),
                    use_browser=bool(body.get("useBrowser", True)),
                ),
            )
            return
        if self.path == "/super-company/auto-refresh":
            self._send_json(
                200,
                {
                    "ok": True,
                    "schedule": register_company_refresh_schedule(
                        group_name=str(body.get("groupName", "")),
                        goal=str(body.get("goal", "")),
                        pillars=body.get("pillars"),
                        interval_hours=int(body.get("intervalHours", 72) or 72),
                        target_language=str(body.get("targetLanguage", "es")),
                        search_languages=body.get("searchLanguages"),
                        include_baidu=bool(body.get("includeBaidu", True)),
                        use_browser=bool(body.get("useBrowser", True)),
                        include_web=bool(body.get("includeWeb", True)),
                        include_youtube=bool(body.get("includeYoutube", True)),
                        include_pdfs=bool(body.get("includePdfs", True)),
                    ),
                },
            )
            return
        if self.path == "/super-company/schedules/delete":
            self._send_json(200, delete_company_refresh_schedule(str(body.get("scheduleId", ""))))
            return
        if self.path == "/super-company/refresh-start":
            _rfs = start_company_refresh_job(str(body.get("scheduleId", "")))
            self._send_json(200 if _rfs.get("ok") else int(_rfs.get("statusCode") or 404), _rfs)
            return
        if self.path == "/super-company/refresh-now":
            self._send_json(200, run_company_refresh_now(str(body.get("scheduleId", ""))))
            return
        if self.path == "/setup/plan":
            self._send_json(
                200,
                generate_setup_plan(
                    goal=str(body.get("goal", "")),
                    company_name=str(body.get("companyName", "")),
                    selected_platforms=body.get("selectedPlatforms"),
                ),
            )
            return
        if self.path == "/setup/start":
            self._send_json(
                200,
                start_setup_session(
                    steps=body.get("steps") or [],
                    headless=bool(body.get("headless", False)),
                ),
            )
            return
        if self.path == "/setup/resume":
            self._send_json(
                200,
                resume_setup_session(
                    session_id=str(body.get("sessionId", "")),
                    skip=bool(body.get("skip", False)),
                ),
            )
            return
        if self.path == "/setup/stop":
            self._send_json(200, stop_setup_session(str(body.get("sessionId", ""))))
            return
        if self.path == "/vault/set":
            self._send_json(
                200,
                vault_set_secret(
                    str(body.get("workspace", "default")),
                    str(body.get("service", "custom")),
                    str(body.get("keyName", "API_KEY")),
                    str(body.get("value", "")),
                ),
            )
            return
        if self.path == "/vault/delete":
            try:
                sec_id = int(body.get("id", 0) or 0)
            except (TypeError, ValueError):
                self._send_json(400, {"ok": False, "error": "id must be an integer"})
                return
            self._send_json(200, vault_delete_secret(sec_id))
            return
        if self.path == "/finance/entry":
            self._send_json(
                200,
                finance_log_entry(
                    str(body.get("workspace", "default")),
                    str(body.get("category", "revenue")),
                    float(body.get("amountUsd", 0) or 0),
                    str(body.get("actor", "user")),
                    str(body.get("note", "")),
                ),
            )
            return
        if self.path == "/kg/add":
            self._send_json(
                200,
                kg_add_node(
                    str(body.get("workspace", "default")),
                    str(body.get("authorBot", "user")),
                    str(body.get("kind", "lesson")),
                    str(body.get("title", "")),
                    str(body.get("content", "")),
                    body.get("tags") or [],
                ),
            )
            return
        if self.path == "/kg/query":
            self._send_json(
                200,
                kg_query(
                    str(body.get("query", "")),
                    str(body.get("workspace", "")),
                    int(body.get("limit", 25) or 25),
                ),
            )
            return
        if self.path == "/audit/record":
            self._send_json(
                200,
                audit_record(
                    str(body.get("workspace", "default")),
                    str(body.get("actor", "user")),
                    str(body.get("action", "event")),
                    str(body.get("status", "ok")),
                    str(body.get("summary", "")),
                    str(body.get("evidencePath", "")),
                ),
            )
            return
        if self.path == "/license/activate":
            lres = activate_license(
                str(body.get("licenseKey", "")),
                device_id=body.get("deviceId"),
                device_name=body.get("deviceName"),
            )
            lcode = 403 if (lres.get("seatLimitReached") or lres.get("revoked")) else 200
            self._send_json(lcode, lres)
            return
        if self.path == "/hub/publish":
            self._send_json(
                200,
                publish_hub_item(
                    name=str(body.get("name", "")),
                    kind=str(body.get("kind", "skill")),
                    category=str(body.get("category", "productivity-system")),
                    description=str(body.get("description", "")),
                    content=str(body.get("content", "")),
                    slug=str(body.get("slug", "")),
                    author=str(body.get("author", "Community")),
                    source_repo=str(body.get("sourceRepo", "")),
                    aliases=body.get("aliases") or [],
                    price_usd=float(body.get("priceUsd", 0) or 0),
                    install_now=bool(body.get("installNow", True)),
                ),
            )
            return
        if self.path == "/hub/install":
            self._send_json(200, install_hub_item(str(body.get("slug", ""))))
            return
        if self.path == "/hub/uninstall":
            self._send_json(200, uninstall_hub_item(str(body.get("slug", ""))))
            return
        if self.path == "/hub/resolve-command":
            self._send_json(200, resolve_prompt_skills_and_plugins(str(body.get("text", ""))))
            return
        if self.path == "/guide/chat":
            _res_gc = resolve_prompt_skills_and_plugins(str(body.get("message", "")))
            self._send_json(
                200,
                guide_chat(
                    _res_gc.get("enrichedPrompt", str(body.get("message", ""))),
                    model_id=str(body.get("modelId", "auto") or "auto"),
                    language=str(body.get("language", "") or ""),
                    auto_execute=bool(body.get("autoExecute", False)),
                ),
            )
            return
        if self.path == "/guide/execute-step":
            self._send_json(
                200,
                guide_execute_step(
                    step_id=str(body.get("stepId", "")),
                    tool=str(body.get("tool", "")),
                    params=body.get("params") or {},
                ),
            )
            return
        if self.path == "/guide/execute-plan" or self.path == "/guide/execute-all":
            self._send_json(200, guide_execute_all_pending())
            return
        if self.path == "/guide/reset":
            self._send_json(200, reset_guide_state(lang=str(body.get("language", "") or "") or None))
            return
        if self.path == "/video/youtube-script":
            self._send_json(
                200,
                generate_youtube_package(
                    topic=str(body.get("topic", "")),
                    video_format=str(body.get("format", "16:9") or "16:9"),
                    style=str(body.get("style", "explainer") or "explainer"),
                    model_id=str(body.get("modelId", "auto") or "auto"),
                ),
            )
            return
        if self.path == "/video/voiceover":
            self._send_json(
                200,
                generate_voiceover_mp3(
                    text=str(body.get("text", "")),
                    voice=str(body.get("voice", "es-CO-SalomeNeural") or "es-CO-SalomeNeural"),
                ),
            )
            return
        if self.path == "/video/render-quick":
            self._send_json(
                200,
                render_quick_mp4(
                    title=str(body.get("title", "Andromeda Video")),
                    script_text=str(body.get("scriptText", "")),
                    aspect_ratio=str(body.get("aspectRatio", "16:9") or "16:9"),
                    voice=str(body.get("voice", "es-CO-SalomeNeural") or "es-CO-SalomeNeural"),
                    bg_color=str(body.get("bgColor", "#0b1120") or "#0b1120"),
                ),
            )
            return
        if self.path == "/video/fal-generate":
            self._send_json(
                200,
                run_fal_ai_generation(
                    model_alias=str(body.get("modelAlias") or body.get("modelEndpoint") or "fal-ai/flux/schnell"),
                    prompt=str(body.get("prompt", "")),
                    extra_params=(body.get("extraParams") or body.get("extraInput")) if isinstance(body.get("extraParams") or body.get("extraInput"), dict) else None,
                ),
            )
            return
        if self.path == "/voice/transcribe":
            self._send_json(
                200,
                transcribe_audio_base64(
                    audio_b64=str(body.get("audioBase64", "")),
                    filename=str(body.get("filename", "audio.webm")),
                    language=str(body.get("language", "es") or "es"),
                ),
            )
            return
        if self.path == "/voice/speak":
            self._send_json(
                200,
                synthesize_speech_base64(
                    text=str(body.get("text", "")),
                    voice=str(body.get("voice", "es-CO-SalomeNeural") or "es-CO-SalomeNeural"),
                ),
            )
            return
        if self.path == "/voice/command":
            self._send_json(
                200,
                run_voice_command(
                    audio_b64=str(body.get("audioBase64", "")),
                    filename=str(body.get("filename", "audio.webm")),
                    language=str(body.get("language", "es") or "es"),
                    model_id=str(body.get("modelId", "auto") or "auto"),
                    speak_reply=bool(body.get("speakReply", True)),
                    voice=str(body.get("voice", "es-CO-SalomeNeural") or "es-CO-SalomeNeural"),
                ),
            )
            return
        if self.path == "/openmodels/pull":
            self._send_json(200, start_ollama_pull(str(body.get("model", body.get("modelId", "")))))
            return
        if self.path == "/openmodels/delete":
            self._send_json(200, delete_ollama_model(str(body.get("model", body.get("modelId", "")))))
            return
        if self.path == "/openmodels/test":
            self._send_json(200, test_openmodel(str(body.get("model", body.get("modelId", "freellmapi/auto-free")))))
            return
        if self.path == "/openmodels/select":
            _om_res = select_default_model(str(body.get("modelId", body.get("model", ""))))
            self._send_json(200 if _om_res.get("ok") else int(_om_res.get("statusCode") or 400), _om_res)
            return
        if self.path == "/openmodels/install-ollama":
            self._send_json(200, get_install_ollama_info())
            return
        if self.path == "/guide/chat-stream":
            _res_gcs = resolve_prompt_skills_and_plugins(str(body.get("message", "")))
            self._begin_sse()
            for ev in guide_chat_stream(_res_gcs.get("enrichedPrompt", str(body.get("message", ""))), model_id=str(body.get("modelId", "auto") or "auto"), language=str(body.get("language", "") or "")):
                if not self._write_sse(ev):
                    break
            return
        if self.path == "/openmodels/chat-stream":
            self._begin_sse()
            prompt = str(body.get("prompt", body.get("message", "")) or "").strip()
            mid = str(body.get("modelId", body.get("model", "freellmapi/auto-free")) or "freellmapi/auto-free")
            sys_p = str(body.get("system", "Responde en español de forma clara y concisa.") or "Responde en español de forma clara y concisa.")
            use_cache = bool(body.get("useCache", True))
            for ev in stream_llm_with_model(sys_p, prompt, model_id=mid, max_tokens=int(body.get("maxTokens", 400) or 400), use_cache=use_cache):
                if not self._write_sse(ev):
                    break
            return
        if self.path == "/openmodels/prewarm":
            self._send_json(200, prewarm_ollama_model(str(body.get("model", body.get("modelId", "")) or ""), keep_alive=str(body.get("keepAlive", "30m") or "30m")))
            return
        if self.path == "/cache/clear":
            self._send_json(200, clear_cache())
            return
        if self.path == "/connectors/register":
            _reg_res = register_connector(body)
            self._send_json(200 if _reg_res.get("ok") else int(_reg_res.get("statusCode") or 400), _reg_res)
            return
        if self.path == "/connectors/import-claude":
            self._send_json(200, import_claude_mcp_json(body.get("json", body)))
            return
        if self.path == "/connectors/delete":
            self._send_json(200, delete_connector(str(body.get("slug", ""))))
            return
        if self.path == "/connectors/test":
            self._send_json(200, test_and_discover_connector(str(body.get("slug", ""))))
            return
        if self.path == "/connectors/call":
            self._send_json(200, call_connector_tool(str(body.get("slug", "")), str(body.get("tool", body.get("endpoint", ""))), body.get("arguments") if isinstance(body.get("arguments"), dict) else {}))
            return
        if self.path == "/api-keys/create":
            self._send_json(200, create_api_key(str(body.get("label", "External Client")), body.get("scopes") if isinstance(body.get("scopes"), list) else None))
            return
        if self.path == "/api-keys/revoke":
            self._send_json(200, revoke_api_key(str(body.get("keyId", ""))))
            return
        if self.path == "/api-keys/delete":
            from freefall.mcp_api_connectors import delete_api_key

            self._send_json(200, delete_api_key(str(body.get("keyId", ""))))
            return
        if self.path == "/mcp":
            auth = verify_bearer_token(self.headers.get("Authorization", ""))
            if not auth.get("ok"):
                self._send_json(401, {"jsonrpc": "2.0", "id": body.get("id"), "error": {"code": -32001, "message": auth.get("error")}})
                return
            self._send_json(200, handle_mcp_jsonrpc(body))
            return
        if self.path == "/v1/chat/completions":
            auth = verify_bearer_token(self.headers.get("Authorization", ""))
            if not auth.get("ok"):
                self._send_json(401, {"error": {"message": auth.get("error"), "type": "auth_error"}})
                return
            if body.get("stream") is True:
                self._begin_sse()
                for chunk in openai_chat_completions_stream(body):
                    if not self._write_sse(chunk):
                        break
                try:
                    self.wfile.write(b"data: [DONE]\n\n")
                    self.wfile.flush()
                except Exception:
                    pass
                return
            self._send_json(200, openai_chat_completions(body))
            return
        if self.path in ("/blood-browser/run", "/blood-browser/action"):
            bb_res = run_blood_action(
                action=str(body.get("action", "markdown")),
                url=str(body.get("url", "")),
                spec=str(body.get("spec", "")),
                script=str(body.get("script", "")),
                full_page=bool(body.get("fullPage", False)),
                main_only=bool(body.get("mainOnly", True)),
                timeout=int(body.get("timeout", 25) or 25),
                proxy_url=body.get("proxyUrl") if "proxyUrl" in body else None,
                no_proxy=str(body.get("noProxy", "")),
            )
            self._send_json(int(bb_res.get("statusCode") or 200), bb_res)
            return
        if self.path == "/blood-browser/proxy":
            pr_res = set_blood_proxy_config(str(body.get("proxyUrl", "")), str(body.get("noProxy", "")))
            self._send_json(int(pr_res.get("statusCode") or 200), pr_res)
            return
        if self.path == "/blood-browser/daemon":
            act = str(body.get("action", "start")).lower()
            if act == "stop":
                self._send_json(200, stop_blood_cdp_server())
            else:
                self._send_json(200, start_blood_cdp_server(port=int(body.get("port", 9222) or 9222), mode=str(body.get("mode", "cdp"))))
            return
        if self.path == "/blood-browser/register-mcp":
            from freefall.mcp_api_connectors import ensure_blood_browser_connector

            self._send_json(200, ensure_blood_browser_connector())
            return
        if self.path == "/research-lab/start":
            self._send_json(
                200,
                start_research_lab_job(
                    topic=str(body.get("topic", "")),
                    domain_id=str(body.get("domainId", "oncology-medicine")),
                    lab_name=str(body.get("labName", "")),
                    team_size=int(body.get("teamSize", 6) or 6),
                    target_language=str(body.get("targetLanguage", "es")),
                    regions=body.get("regions"),
                    sources=body.get("sources"),
                    search_languages=body.get("searchLanguages"),
                    include_baidu=bool(body.get("includeBaidu", True)),
                    use_browser=bool(body.get("useBrowser", True)),
                ),
            )
            return
        if self.path == "/research-lab/evolve":
            self._send_json(
                200,
                evolve_research_lab_job(
                    lab_id=str(body.get("labId", "")),
                    focus_prompt=str(body.get("focusPrompt", "")),
                    target_language=str(body.get("targetLanguage", "")),
                    include_baidu=bool(body.get("includeBaidu", True)),
                    use_browser=bool(body.get("useBrowser", True)),
                ),
            )
            return
        if self.path == "/research-lab/deploy":
            self._send_json(200, deploy_research_lab(str(body.get("labId") or body.get("jobId") or "")))
            return
        if self.path == "/research-lab/auto-refresh":
            self._send_json(200, set_research_auto_refresh(str(body.get("labId", "")), int(body.get("intervalHours", 24) or 0)))
            return
        if self.path == "/research-lab/refresh-now":
            self._send_json(200, run_research_refresh_now(str(body.get("labId", "")), str(body.get("focusPrompt", ""))))
            return
        if self.path == "/research-lab/schedules/delete":
            self._send_json(200, delete_research_refresh_schedule(str(body.get("labId", ""))))
            return
        if self.path == "/research-lab/cancel":
            from freefall.research_investigation_lab import cancel_research_job

            _rc = cancel_research_job(str(body.get("jobId", "")))
            self._send_json(200 if _rc.get("ok") else int(_rc.get("statusCode") or 404), _rc)
            return
        if self.path == "/research-lab/delete":
            from freefall.research_investigation_lab import delete_research_lab

            _rd = delete_research_lab(str(body.get("labId") or body.get("jobId") or ""))
            self._send_json(200 if _rd.get("ok") else int(_rd.get("statusCode") or 400), _rd)
            return
        if self.path == "/cybersecurity-lab/search-repos":
            self._send_json(200, search_github_security_repos(str(body.get("query", "")), int(body.get("limit", 10) or 10)))
            return
        if self.path == "/cybersecurity-lab/ingest-repo":
            res = ingest_github_cyber_repo(
                repo_url_or_slug=str(body.get("repo", "")),
                target_language=str(body.get("targetLanguage", "es")),
                uncensored_model=str(body.get("uncensoredModel", "")),
                authorized_scope=bool(body.get("authorizedScope", False)),
                max_files=int(body.get("maxFiles", 14) or 14),
            )
            code = int(res.get("statusCode") or 400) if (not res.get("ok") and not res.get("needsUncensoredModel")) else 200
            self._send_json(code, res)
            return
        if self.path == "/cybersecurity-lab/start":
            res = start_cyber_team_job(
                goal=str(body.get("goal", "")),
                preset_id=str(body.get("presetId", "appsec-audit")),
                team_name=str(body.get("teamName", "")),
                team_size=int(body.get("teamSize", 6) or 6),
                repos=body.get("repos"),
                target_language=str(body.get("targetLanguage", "es")),
                uncensored_model=str(body.get("uncensoredModel", "")),
                include_web_research=bool(body.get("includeWebResearch", False)),
                authorized_scope=bool(body.get("authorizedScope", False)),
            )
            code = int(res.get("statusCode") or 400) if not res.get("ok") else 200
            self._send_json(code, res)
            return
        if self.path == "/cybersecurity-lab/deploy":
            self._send_json(200, deploy_cyber_team(str(body.get("teamId") or body.get("jobId") or "")))
            return
        if self.path == "/cybersecurity-lab/cancel":
            from freefall.cybersecurity_lab import cancel_cyber_job

            _cc = cancel_cyber_job(str(body.get("jobId", "")))
            self._send_json(200 if _cc.get("ok") else int(_cc.get("statusCode") or 404), _cc)
            return
        if self.path == "/cybersecurity-lab/delete":
            from freefall.cybersecurity_lab import delete_cyber_team

            _cd = delete_cyber_team(str(body.get("teamId") or body.get("jobId") or ""))
            self._send_json(200 if _cd.get("ok") else int(_cd.get("statusCode") or 400), _cd)
            return
        if self.path == "/settings/language":
            res_lang = set_platform_language(str(body.get("language") or "es"))
            if body.get("resetWelcome"):
                reset_guide_state(lang=res_lang["language"])
            self._send_json(200, res_lang)
            return
        if self.path == "/slash/grill-me":
            self._send_json(
                200,
                run_grill_me(
                    topic=str(body.get("topic") or body.get("goal") or ""),
                    context_module=str(body.get("contextModule") or "guide"),
                    language=str(body.get("language") or get_platform_language_info().get("language", "es")),
                    answers=body.get("answers") if isinstance(body.get("answers"), dict) else None,
                    model_id=str(body.get("modelId") or "auto"),
                ),
            )
            return
        if self.path == "/slash/plan":
            self._send_json(
                200,
                run_plan_preview(
                    topic=str(body.get("topic") or body.get("goal") or ""),
                    context_module=str(body.get("contextModule") or "guide"),
                    language=str(body.get("language") or get_platform_language_info().get("language", "es")),
                    grilled_brief=str(body.get("grilledBrief") or ""),
                    model_id=str(body.get("modelId") or "auto"),
                ),
            )
            return
        if self.path == "/slash/boost":
            self._send_json(
                200,
                run_boost_svl(
                    task=str(body.get("task") or body.get("topic") or ""),
                    verify_command=str(body.get("verifyCommand") or ""),
                    max_rounds=int(body.get("maxRounds", 3) or 3),
                    language=str(body.get("language") or get_platform_language_info().get("language", "es")),
                    workdir=str(body.get("workdir") or ""),
                    model_id=str(body.get("modelId") or "auto"),
                ),
            )
            return
        if self.path == "/slash/goal":
            self._send_json(
                200,
                create_autonomous_goal(
                    goal_text=str(body.get("goal") or body.get("topic") or ""),
                    criteria=body.get("criteria") if isinstance(body.get("criteria"), list) else None,
                    max_iterations=int(body.get("maxIterations", 5) or 5),
                    language=str(body.get("language") or get_platform_language_info().get("language", "es")),
                ),
            )
            return
        if self.path == "/slash/goal/step":
            self._send_json(200, step_autonomous_goal(str(body.get("goalId") or ""), model_id=str(body.get("modelId") or "auto")))
            return
        if self.path == "/slash/goal/status":
            self._send_json(200, update_goal_status(str(body.get("goalId") or ""), str(body.get("status") or "paused")))
            return
        if self.path == "/slash/goal/delete":
            self._send_json(200, delete_autonomous_goal(str(body.get("goalId") or "")))
            return
        if self.path == "/slash/run":
            s_out = dispatch_slash_command(
                str(body.get("message") or ""),
                language=str(body.get("language") or get_platform_language_info().get("language", "es")),
                model_id=str(body.get("modelId") or "auto"),
                session_history=body.get("history") if isinstance(body.get("history"), list) else None,
            )
            self._send_json(200 if s_out is not None else 400, s_out or {"ok": False, "error": "Unknown slash command"})
            return
        if self.path == "/memory/episodes/record":
            self._send_json(
                200,
                record_episode(
                    module=str(body.get("module") or "guide"),
                    goal=str(body.get("goal") or ""),
                    outcome=str(body.get("outcome") or ""),
                    actions=body.get("actions") if isinstance(body.get("actions"), list) else None,
                    lessons=str(body.get("lessons") or ""),
                    reward=float(body.get("reward", 1.0) if body.get("reward") is not None else 1.0),
                    verified=bool(body.get("verified", True)),
                    session_id=str(body.get("sessionId") or ""),
                    plan_summary=str(body.get("planSummary") or ""),
                    language=str(body.get("language") or "es"),
                    tags=body.get("tags") if isinstance(body.get("tags"), list) else None,
                ),
            )
            return
        if self.path == "/memory/episodes/recall":
            recalled = recall_episodes(
                str(body.get("query") or ""),
                limit=int(body.get("limit", 3) or 3),
                min_reward=float(body.get("minReward", 0.0) or 0.0),
                module=str(body.get("module") or ""),
            )
            self._send_json(200, {"ok": True, "count": len(recalled), "items": recalled})
            return
        if self.path == "/memory/episodes/export":
            self._send_json(
                200,
                export_trajectories(
                    fmt=str(body.get("format") or "atropos"),
                    min_reward=float(body.get("minReward", 0.0) or 0.0),
                    module=str(body.get("module") or ""),
                    limit=int(body.get("limit", 500) or 500),
                    save_to_disk=bool(body.get("saveToDisk", False)),
                ),
            )
            return
        if self.path == "/memory/episodes/delete":
            self._send_json(200, delete_episode(str(body.get("episodeId") or "")))
            return
        if self.path == "/worktrees/create":
            self._send_json(
                200,
                create_agent_worktrees(
                    repo_path=str(body.get("repoPath") or ""),
                    roles=body.get("roles") or ["agent-1"],
                    base_branch=str(body.get("baseBranch") or ""),
                    task_slug=str(body.get("taskSlug") or ""),
                ),
            )
            return
        if self.path == "/worktrees/diff":
            self._send_json(200, diff_worktree(str(body.get("worktreePath") or ""), base_branch=str(body.get("baseBranch") or "")))
            return
        if self.path == "/worktrees/merge":
            self._send_json(
                200,
                merge_worktree(
                    repo_path=str(body.get("repoPath") or ""),
                    branch=str(body.get("branch") or ""),
                    commit_message=str(body.get("commitMessage") or ""),
                    auto_commit_dirty=bool(body.get("autoCommitDirty", True)),
                    remove_after=bool(body.get("removeAfter", False)),
                ),
            )
            return
        if self.path == "/worktrees/remove":
            self._send_json(
                200,
                remove_worktree(
                    repo_path=str(body.get("repoPath") or ""),
                    worktree_path=str(body.get("worktreePath") or ""),
                    branch=str(body.get("branch") or ""),
                    delete_branch=bool(body.get("deleteBranch", True)),
                ),
            )
            return
        if self.path == "/swarm/massive/start":
            from freefall.massive_swarm_harness import start_massive_swarm

            res_ms = start_massive_swarm(
                goal=str(body.get("goal") or ""),
                lead_model=str(body.get("leadModel") or "auto"),
                helper_model=str(body.get("helperModel") or "auto"),
                crews_count=int(body.get("crewsCount", 2) or 2),
                helpers_per_crew=int(body.get("helpersPerCrew", 2) or 2),
                max_workers=int(body.get("maxWorkers", 4) or 4),
                repo_path=str(body.get("repoPath") or ""),
                verify_command=str(body.get("verifyCommand") or ""),
                lease_sec=int(body.get("leaseSec", 120) or 120),
                language=str(body.get("language") or "es"),
                statements_override=body.get("statementsOverride") if isinstance(body.get("statementsOverride"), list) else None,
                async_run=bool(body.get("asyncRun", True)),
            )
            self._send_json(200 if res_ms.get("ok") else 400, res_ms)
            return
        if self.path == "/swarm/massive/stop":
            from freefall.massive_swarm_harness import stop_massive_swarm

            self._send_json(200, stop_massive_swarm(str(body.get("runId") or "")))
            return
        if self.path == "/swarm/massive/delete":
            from freefall.massive_swarm_harness import delete_massive_swarm

            self._send_json(200, delete_massive_swarm(str(body.get("runId") or "")))
            return
        if self.path == "/swarm/massive/requeue":
            from freefall.massive_swarm_harness import requeue_expired_claims

            self._send_json(200, requeue_expired_claims(str(body.get("runId") or "")))
            return
        if self.path == "/cyber-lab/heretic/plan":
            from freefall.cybersecurity_lab import build_heretic_plan

            hp_res = build_heretic_plan(
                hf_model_id=str(body.get("hfModelId") or ""),
                preset=str(body.get("preset") or "default"),
                output_dir=str(body.get("outputDir") or ""),
            )
            self._send_json(int(hp_res.get("statusCode") or 200), hp_res)
            return
        if self.path == "/openmodel/vllm/connect":
            from freefall.openmodel_manager import connect_vllm_server

            vc_res = connect_vllm_server(
                base_url=str(body.get("baseUrl") or ""),
                api_key=str(body.get("apiKey") or ""),
                api_protocol=str(body.get("apiProtocol") or "auto"),
            )
            self._send_json(int(vc_res.get("statusCode") or 200), vc_res)
            return
        if self.path == "/openmodel/vllm/disconnect":
            from freefall.openmodel_manager import disconnect_vllm_server

            self._send_json(200, disconnect_vllm_server())
            return
        if self.path == "/app-factory/radar":
            res = scan_global_app_winners(
                regions=body.get("regions") if isinstance(body.get("regions"), list) else None,
                chart_type=str(body.get("chartType") or "top-free"),
                exclude_giants=bool(body.get("excludeGiants", True)),
                limit_per_country=int(body.get("limitPerCountry") or body.get("limit") or 10),
                category_filter=str(body.get("category") or ""),
                target_language=body.get("language") or None,
                translate_non_latin=bool(body.get("translate", True)),
                include_trustmrr=bool(body.get("includeTrustMrr", True)),
            )
            return self._send_json(200 if res.get("ok") else 400, res)
        if self.path == "/app-factory/arbitrage":
            res = build_cross_market_arbitrage(
                app_name=str(body.get("appName") or body.get("name") or ""),
                source_region=str(body.get("sourceRegion") or "CN"),
                target_region=str(body.get("targetRegion") or "LATAM"),
                category=str(body.get("category") or "Productivity"),
                source_notes=str(body.get("notes") or ""),
                target_language=body.get("language") or None,
            )
            return self._send_json(200 if res.get("ok") else 400, res)
        if self.path == "/app-factory/import-intel":
            res = import_external_intel(
                source_name=str(body.get("sourceName") or "Custom Import"),
                raw_text=str(body.get("rawText") or ""),
                fmt=str(body.get("format") or "auto"),
            )
            return self._send_json(200 if res.get("ok") else 400, res)
        if self.path == "/app-factory/forum-pain-points":
            res = mine_forum_pain_points(
                niche=str(body.get("niche") or ""),
                platforms=body.get("platforms") if isinstance(body.get("platforms"), list) else None,
                limit=int(body.get("limit") or 12),
                target_language=body.get("language") or None,
            )
            return self._send_json(200 if res.get("ok") else 400, res)
        if self.path == "/app-factory/revenue-plan":
            res = design_app_from_revenue_goal(
                monthly_goal_usd=float(body.get("monthlyGoalUsd") or 0),
                annual_goal_usd=float(body["annualGoalUsd"]) if body.get("annualGoalUsd") else None,
                budget_usd=float(body.get("budgetUsd") or 500),
                hours_per_week=float(body.get("hoursPerWeek") or 10),
                target_market=str(body.get("targetMarket") or "US & LATAM"),
                platform=str(body.get("stack") or body.get("platform") or "expo_rn"),
                preferred_niche=str(body.get("niche") or ""),
                target_language=body.get("language") or None,
            )
            return self._send_json(200 if res.get("ok") else 400, res)
        if self.path == "/app-factory/scaffold":
            res = scaffold_app_project(
                name=str(body.get("name") or ""),
                stack=str(body.get("stack") or "expo_rn"),
                description=str(body.get("description") or ""),
                target_market=str(body.get("targetMarket") or "US & LATAM"),
                monetization=str(body.get("monetization") or "Freemium + 7-day trial ($9.99/mo)"),
                open_apis=body.get("openApis") if isinstance(body.get("openApis"), list) else None,
                features=body.get("features") if isinstance(body.get("features"), list) else None,
                arbitrage_source=str(body.get("arbitrageSource") or ""),
                monthly_goal_usd=float(body.get("monthlyGoalUsd") or 5000),
            )
            return self._send_json(200 if res.get("ok") else 400, res)
        if self.path == "/app-factory/projects/delete":
            res = delete_scaffolded_app(str(body.get("slug") or ""))
            return self._send_json(200 if res.get("ok") else int(res.get("statusCode") or 404), res)
        if self.path == "/app-factory/launch-super-company":
            res = launch_app_super_company(
                slug=str(body.get("slug") or ""),
                auto_refresh_hours=int(body.get("refreshHours") or 168),
                bot_count=int(body.get("botCount") or 6),
                target_language=body.get("language") or None,
            )
            return self._send_json(200 if res.get("ok") else int(res.get("statusCode") or 400), res)
        if self.path == "/mobile-agents/register-mcp":
            res = register_mobile_agent_mcp(str(body.get("endpointUrl") or ""), str(body.get("apiKey") or ""))
            return self._send_json(200 if res.get("ok") else int(res.get("statusCode") or 400), res)
        if self.path == "/mobile-agents/plan":
            res = create_mobile_qa_plan(
                app_slug=str(body.get("appSlug") or body.get("slug") or ""),
                platform=str(body.get("platform") or "android"),
                goal=str(body.get("goal") or ""),
                record_video=bool(body.get("recordVideo", True)),
            )
            return self._send_json(200 if res.get("ok") else int(res.get("statusCode") or 400), res)
        if self.path == "/mobile-agents/run":
            res = run_mobile_qa_plan(
                app_slug=str(body.get("appSlug") or body.get("slug") or ""),
                mode=str(body.get("mode") or "auto"),
            )
            return self._send_json(200 if res.get("ok") else 400, res)
        if self.path == "/mobile-agents/motion-ad":
            res = generate_motion_ad_package(
                app_slug=str(body.get("appSlug") or body.get("slug") or ""),
                hook=str(body.get("hook") or ""),
                language=body.get("language") or None,
                render_mp4=bool(body.get("renderMp4") or body.get("renderVideo") or False),
            )
            return self._send_json(200 if res.get("ok") else 400, res)
        if self.path == "/outcome-engine/outcomes":
            res = create_outcome(
                title=str(body.get("title") or ""),
                metric_name=str(body.get("metricName") or "MRR (USD)"),
                target_value=float(body.get("targetValue") or 0),
                current_value=float(body.get("currentValue") or 0),
                unit=str(body.get("unit") or "USD"),
                app_slug=str(body.get("appSlug") or ""),
                company_slug=str(body.get("companySlug") or ""),
                horizon_days=int(body.get("horizonDays") or 90),
            )
            return self._send_json(200 if res.get("ok") else int(res.get("statusCode") or 400), res)
        if self.path == "/outcome-engine/experiment":
            res = record_experiment(
                outcome_id=str(body.get("outcomeId") or ""),
                channel=str(body.get("channel") or ""),
                hypothesis=str(body.get("hypothesis") or ""),
                action_taken=str(body.get("actionTaken") or ""),
                metric_delta=float(body.get("metricDelta") or 0),
                verdict=str(body.get("verdict") or "inconclusive"),
                lesson=str(body.get("lesson") or ""),
                week_num=int(body.get("weekNum") or 1),
            )
            return self._send_json(200 if res.get("ok") else int(res.get("statusCode") or 400), res)
        if self.path == "/outcome-engine/next-sprint":
            res = plan_next_sprint(str(body.get("outcomeId") or ""))
            return self._send_json(200 if res.get("ok") else int(res.get("statusCode") or 404), res)
        if self.path == "/outcome-engine/delete":
            res = delete_outcome(str(body.get("outcomeId") or ""))
            return self._send_json(200 if res.get("ok") else int(res.get("statusCode") or 404), res)
        if self.path == "/reverse-api/batch":
            res = reverse_api_batch_capture(
                urls=body.get("urls") if isinstance(body.get("urls"), list) else [],
                max_budget=int(body.get("maxBudget") or 5),
                goal=str(body.get("goal") or "Extract safe JSON endpoints for app integration"),
                redact_secrets=bool(body.get("redactSecrets", True)),
            )
            return self._send_json(200 if res.get("ok") else int(res.get("statusCode") or 400), res)
        if self.path == "/reverse-api/synthesize":
            res = synthesize_typed_client(
                endpoints=body.get("endpoints") if isinstance(body.get("endpoints"), list) else [],
                language=str(body.get("language") or "typescript"),
                server_name=str(body.get("serverName") or "andromeda_api"),
            )
            return self._send_json(200 if res.get("ok") else int(res.get("statusCode") or 400), res)
        if self.path == "/marketplace/install":
            mi_res = install_marketplace_asset(
                slug=str(body.get("slug") or ""),
                download_token=str(body.get("downloadToken") or body.get("download_token") or body.get("token") or ""),
                buyer_email=str(body.get("buyerEmail") or body.get("buyer_email") or body.get("email") or ""),
                license_key=str(body.get("licenseKey") or body.get("license_key") or ""),
            )
            mi_code = int(mi_res.get("statusCode") or (200 if mi_res.get("ok") else 400))
            self._send_json(mi_code, mi_res)
            return
        if self.path == "/marketplace/uninstall":
            mu_res = uninstall_marketplace_asset(str(body.get("slug") or ""))
            mu_code = int(mu_res.get("statusCode") or (200 if mu_res.get("ok") else 400))
            self._send_json(mu_code, mu_res)
            return
        if self.path == "/marketplace/checkout":
            mc_res = create_marketplace_checkout(
                slug=str(body.get("slug") or ""),
                buyer_email=str(body.get("buyerEmail") or body.get("buyer_email") or body.get("email") or ""),
                buyer_name=str(body.get("buyerName") or body.get("buyer_name") or body.get("name") or ""),
                license_key=str(body.get("licenseKey") or body.get("license_key") or ""),
            )
            mc_code = int(mc_res.get("statusCode") or (200 if mc_res.get("ok") else 400))
            self._send_json(mc_code, mc_res)
            return
        self._send_json(404, {"ok": False, "error": "Not found"})

    def log_message(self, _format, *_args):
        return


def main() -> None:
    if "--selftest" in sys.argv:
        print(
            json.dumps(
                {
                    "ok": True,
                    "metrics": get_screen_metrics(),
                    "activeWindow": get_active_window_title(),
                    "visibleWindowCount": len(list_visible_windows(10)),
                },
                indent=2,
            )
        )
        return
    cron_runner = lambda task_prompt: run_freefall_task(task_prompt, live=True, mode="autonomous")
    SCHEDULER.start(cron_runner)
    WATCHDOG.start(cron_runner)
    TELEGRAM_DAEMON.start(cron_runner)
    SUPER_REFRESH_DAEMON.start()
    RESEARCH_REFRESH_DAEMON.start()
    TEACH_TASK_DAEMON.start()
    import threading as _th
    _th.Thread(target=prewarm_ollama_model, kwargs={"keep_alive": "30m"}, daemon=True).start()
    host = os.environ.get("FREEFALL_WIN_HOST", "127.0.0.1")
    port = int(os.environ.get("FREEFALL_WIN_PORT", "4849"))
    server = ThreadingHTTPServer((host, port), FreefallWinHandler)
    print(f"JP AI HARNESS Bridge listening on http://{host}:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
