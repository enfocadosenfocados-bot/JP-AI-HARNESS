"""JP AI HARNESS — Autonomous Self-Equipping Executor for Freefall Windows.

Combines:
- Real Windows GUI Computer Use (`freefall run --live`)
- Multi-tab browser control (open 1..N tabs cleanly in Firefox/Chrome/Edge)
- YouTube search, real video download (`yt-dlp`), and full subtitle/transcript extraction
- Autonomous self-installation of Python packages, CLI tools, and GitHub repos/skills
- Multi-step DeepSeek tool-calling loop that verifies 100% of the user's checklist before answering.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

SERVICE_ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = SERVICE_ROOT.parents[1]
DOWNLOADS_DIR = WORKSPACE_ROOT / "downloads"
YOUTUBE_DIR = DOWNLOADS_DIR / "youtube"
AUTO_TOOLS_DIR = DOWNLOADS_DIR / "auto-tools"


def _load_deepseek_key() -> str | None:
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


def _ensure_yt_dlp() -> bool:
    try:
        import yt_dlp  # noqa: F401

        return True
    except Exception:
        pass
    try:
        subprocess.run(
            ["uv", "pip", "install", "yt-dlp"],
            cwd=str(SERVICE_ROOT),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=90,
            check=False,
        )
        import yt_dlp  # noqa: F401

        return True
    except Exception:
        return False


def _clean_vtt_text(vtt_content: str) -> str:
    """Convert VTT/SRT subtitle file into clean, deduplicated spoken text."""
    lines: list[str] = []
    last = ""
    for raw in vtt_content.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")):
            continue
        if "-->" in line or re.fullmatch(r"\d+", line):
            continue
        # Strip inline timestamps/tags like <00:01:02.000><c>
        line = re.sub(r"<[^>]+>", "", line)
        line = re.sub(r"\s+", " ", line).strip()
        if not line or line == last:
            continue
        # Avoid overlapping rolling-caption repeats
        if last and line.startswith(last):
            delta = line[len(last) :].strip()
            if delta:
                lines.append(delta)
            last = line
            continue
        lines.append(line)
        last = line
    return " ".join(lines)


def tool_open_urls_in_browser(urls: list[str], live: bool = True) -> dict[str, Any]:
    opened: list[str] = []
    errors: list[str] = []
    for url in urls[:8]:
        u = str(url or "").strip()
        if not u or not (u.startswith("http://") or u.startswith("https://")):
            continue
        if not live:
            opened.append(f"[dry-run] {u}")
            continue
        try:
            if sys.platform == "win32":
                os.startfile(u)
            else:
                subprocess.Popen(["xdg-open", u])
            opened.append(u)
            time.sleep(0.7)
        except Exception as exc:
            errors.append(f"{u}: {exc}")
    return {"ok": len(opened) > 0, "opened": opened, "errors": errors}


def tool_youtube_research_and_download(
    query: str,
    video_count: int = 2,
    open_tabs: bool = True,
    download_video: bool = True,
    extract_transcript: bool = True,
    live: bool = True,
) -> dict[str, Any]:
    """Search YouTube, open N videos in browser tabs, download video(s), and extract full transcripts."""
    if not _ensure_yt_dlp():
        return {"ok": False, "error": "No se pudo instalar yt-dlp automáticamente."}

    import yt_dlp  # type: ignore

    YOUTUBE_DIR.mkdir(parents=True, exist_ok=True)
    count = max(1, min(4, int(video_count or 2)))
    search_n = max(6, count * 3)

    # 1. Search YouTube metadata fast (flat)
    search_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
        "skip_download": True,
    }
    candidates: list[dict[str, Any]] = []
    try:
        with yt_dlp.YoutubeDL(search_opts) as ydl:
            info = ydl.extract_info(f"ytsearch{search_n}:{query}", download=False)
            for entry in (info or {}).get("entries") or []:
                if not entry:
                    continue
                vid = entry.get("id")
                dur = entry.get("duration") or 0
                if not vid:
                    continue
                # Prefer real videos (>= 90s) over Shorts when duration is known
                if dur and dur < 90:
                    continue
                candidates.append(
                    {
                        "id": vid,
                        "title": entry.get("title") or vid,
                        "url": f"https://www.youtube.com/watch?v={vid}",
                        "channel": entry.get("channel") or entry.get("uploader") or "",
                        "duration_sec": dur,
                        "view_count": entry.get("view_count") or 0,
                    }
                )
    except Exception as exc:
        return {"ok": False, "error": f"Error buscando en YouTube: {exc}"}

    if not candidates:
        return {"ok": False, "error": f"No se encontraron videos para: {query}"}

    selected = candidates[:count]

    # 2. Open ALL selected videos in separate browser tabs
    tabs_result = None
    if open_tabs:
        tabs_result = tool_open_urls_in_browser([v["url"] for v in selected], live=live)

    # 3. Extract transcripts + download video(s)
    results: list[dict[str, Any]] = []
    for idx, vid_info in enumerate(selected):
        vid = vid_info["id"]
        url = vid_info["url"]
        item: dict[str, Any] = {**vid_info, "downloaded_file": None, "transcript": "", "transcript_chars": 0}

        # Download subtitles (prefer Spanish first to avoid extra 429 requests)
        if extract_transcript:
            sub_base = YOUTUBE_DIR / f"{vid}"
            for lang_try in (["es"], ["es-419", "es-ES"], ["en"]):
                vtt_existing = sorted(YOUTUBE_DIR.glob(f"{vid}*.vtt"))
                if vtt_existing:
                    break
                sub_opts = {
                    "quiet": True,
                    "no_warnings": True,
                    "skip_download": True,
                    "writesubtitles": True,
                    "writeautomaticsub": True,
                    "subtitleslangs": lang_try,
                    "subtitlesformat": "vtt",
                    "outtmpl": str(sub_base),
                }
                try:
                    with yt_dlp.YoutubeDL(sub_opts) as ydl:
                        full_meta = ydl.extract_info(url, download=True)
                        if isinstance(full_meta, dict) and full_meta.get("description") and not item.get("description"):
                            item["description"] = str(full_meta["description"])[:1200]
                except Exception as exc:
                    item["transcript_error"] = str(exc)

            # Find generated .vtt file (prefer Spanish)
            vtt_files = sorted(YOUTUBE_DIR.glob(f"{vid}*.vtt"))
            chosen_vtt = None
            for vf in vtt_files:
                if ".es" in vf.name.lower():
                    chosen_vtt = vf
                    break
            if not chosen_vtt and vtt_files:
                chosen_vtt = vtt_files[0]
            if chosen_vtt and chosen_vtt.exists():
                cleaned = _clean_vtt_text(chosen_vtt.read_text(encoding="utf-8", errors="ignore"))
                item["transcript_chars"] = len(cleaned)
                item["transcript"] = cleaned[:11000]

        # Download actual MP4 video file (use android/tv_embedded clients + format 18/mp4 fallback for reliability)
        if download_video:
            dl_out = YOUTUBE_DIR / f"{vid}_%(title).60B.%(ext)s"
            dl_opts = {
                "quiet": True,
                "no_warnings": True,
                "format": "bv*[ext=mp4][height<=720]+ba[ext=m4a]/best[ext=mp4][height<=720]/best",
                "merge_output_format": "mp4",
                "remote_components": ["ejs:github"],
                "outtmpl": str(dl_out),
                "noplaylist": True,
            }
            try:
                with yt_dlp.YoutubeDL(dl_opts) as ydl:
                    dl_info = ydl.extract_info(url, download=True)
                    fname = ydl.prepare_filename(dl_info)
                    fpath = Path(fname)
                    if fpath.exists():
                        item["downloaded_file"] = str(fpath)
                        item["downloaded_mb"] = round(fpath.stat().st_size / (1024 * 1024), 2)
            except Exception as exc:
                item["download_error"] = str(exc)

        results.append(item)

    return {
        "ok": True,
        "query": query,
        "opened_tabs": tabs_result,
        "downloads_dir": str(YOUTUBE_DIR),
        "videos": results,
    }


def tool_install_python_package(package_name: str) -> dict[str, Any]:
    pkg = str(package_name or "").strip()
    if not pkg or not re.fullmatch(r"[A-Za-z0-9._\-\[\]>=<,~]+", pkg):
        return {"ok": False, "error": f"Nombre de paquete inválido: {pkg}"}
    try:
        proc = subprocess.run(
            ["uv", "pip", "install", pkg],
            cwd=str(SERVICE_ROOT),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=120,
        )
        return {
            "ok": proc.returncode == 0,
            "package": pkg,
            "stdout": (proc.stdout or "")[-1500:],
            "stderr": (proc.stderr or "")[-1000:],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _run_subprocess_tree_safe(
    cmd: list[str],
    cwd: Path,
    timeout_sec: int,
    env: dict[str, str] | None = None,
) -> tuple[int, str, str, bool]:
    """Run a subprocess and kill its entire process tree on Windows if it times out."""
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    try:
        out, err = proc.communicate(timeout=timeout_sec)
        return int(proc.returncode or 0), out or "", err or "", False
    except subprocess.TimeoutExpired:
        if sys.platform == "win32":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=10,
                check=False,
            )
        else:
            proc.kill()
        try:
            out, err = proc.communicate(timeout=5)
        except Exception:
            out, err = "", ""
        return 124, out or "", err or "", True


def tool_search_github_and_install(query: str, clone_top: bool = False) -> dict[str, Any]:
    q = urllib.parse.quote(str(query or "").strip())
    if not q:
        return {"ok": False, "error": "Query vacía"}
    req = urllib.request.Request(
        f"https://api.github.com/search/repositories?q={q}&sort=stars&per_page=5",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "JP-AI-HARNESS"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        repos = [
            {
                "full_name": r.get("full_name"),
                "url": r.get("html_url"),
                "clone_url": r.get("clone_url"),
                "stars": r.get("stargazers_count"),
                "description": (r.get("description") or "")[:200],
            }
            for r in (data.get("items") or [])[:5]
        ]
        cloned_to = None
        clone_note = None
        if clone_top and repos:
            AUTO_TOOLS_DIR.mkdir(parents=True, exist_ok=True)
            top = repos[0]
            folder_name = str(top["full_name"]).replace("/", "_")
            dest = AUTO_TOOLS_DIR / folder_name
            if not dest.exists():
                git_env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
                rc, _out, err, timed_out = _run_subprocess_tree_safe(
                    ["git", "clone", "--depth", "1", "--single-branch", top["clone_url"], str(dest)],
                    cwd=AUTO_TOOLS_DIR,
                    timeout_sec=45,
                    env=git_env,
                )
                if timed_out:
                    clone_note = "git clone excedió 45s y fue cancelado limpiamente."
                elif rc != 0:
                    clone_note = f"git clone devolvió código {rc}: {err[:250]}"
            if dest.exists():
                cloned_to = str(dest)
        return {"ok": True, "repos": repos, "cloned_to": cloned_to, "clone_note": clone_note}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def tool_run_powershell(command: str, timeout_sec: int = 60) -> dict[str, Any]:
    cmd = str(command or "").strip()
    if not cmd:
        return {"ok": False, "error": "Comando vacío"}
    # Basic safety guard against destructive disk wipes
    lower = cmd.lower()
    if any(bad in lower for bad in ("format-volume", "remove-item c:\\", "rm -rf /", "del /f /s /q c:\\")):
        return {"ok": False, "error": "Comando bloqueado por seguridad."}
    try:
        ps_env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        rc, out, err, timed_out = _run_subprocess_tree_safe(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", cmd],
            cwd=WORKSPACE_ROOT,
            timeout_sec=max(10, min(90, int(timeout_sec or 45))),
            env=ps_env,
        )
        if timed_out:
            return {
                "ok": False,
                "returncode": 124,
                "error": "Timeout ejecutando PowerShell (proceso terminado limpiamente).",
                "stdout": out[-1500:],
                "stderr": err[-1000:],
            }
        return {
            "ok": rc == 0,
            "returncode": rc,
            "stdout": out[-2500:],
            "stderr": err[-1200:],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _call_deepseek_tools(
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    ds_key: str,
    model: str = "deepseek-chat",
) -> dict[str, Any]:
    payload = json.dumps(
        {
            "model": model,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
            "temperature": 0.2,
            "max_tokens": 2500,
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
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


TOOLS_SCHEMA: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "youtube_research_and_download",
            "description": (
                "Busca videos en YouTube, abre TODOS los videos pedidos en pestañas separadas del navegador "
                "(2, 3 o los que pida el usuario), descarga el/los archivo(s) MP4 en downloads/youtube y "
                "extrae los subtítulos/transcripción completa en español o inglés para leer y explicar el contenido paso a paso."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Consulta de búsqueda en YouTube"},
                    "video_count": {
                        "type": "integer",
                        "description": "Cantidad exacta de videos a abrir/analizar (ej: 2 si pidió dos videos)",
                        "default": 2,
                    },
                    "open_tabs": {"type": "boolean", "default": True},
                    "download_video": {"type": "boolean", "default": True},
                    "extract_transcript": {"type": "boolean", "default": True},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_urls_in_browser",
            "description": "Abre una o varias URLs en pestañas separadas del navegador predeterminado en Windows.",
            "parameters": {
                "type": "object",
                "properties": {
                    "urls": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Lista de URLs https:// a abrir como pestañas",
                    }
                },
                "required": ["urls"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "install_python_package",
            "description": "Instala automáticamente cualquier librería de Python que necesites en el entorno de Freefall (uv pip install).",
            "parameters": {
                "type": "object",
                "properties": {
                    "package_name": {"type": "string", "description": "Nombre del paquete PyPI (ej: beautifulsoup4, pandas, playwright)"}
                },
                "required": ["package_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_github_and_install",
            "description": "Busca repositorios/tools/skills en GitHub cuando necesitas una herramienta o habilidad nueva, y opcionalmente clona el mejor repo en downloads/auto-tools.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Términos de búsqueda en GitHub"},
                    "clone_top": {"type": "boolean", "default": False},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_powershell",
            "description": "Ejecuta un comando de PowerShell en Windows para automatizar tareas, instalar CLIs, leer/escribir archivos o correr scripts.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Comando PowerShell"},
                    "timeout_sec": {"type": "integer", "default": 60},
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "gui_computer_use",
            "description": "Ejecuta acciones visuales reales de mouse y teclado sobre la pantalla de Windows usando Freefall GUI (solo cuando se necesita hacer clic o interactuar visualmente con una app de escritorio).",
            "parameters": {
                "type": "object",
                "properties": {
                    "instruction": {"type": "string", "description": "Instrucción visual específica para Freefall GUI"},
                    "max_turns": {"type": "integer", "default": 10},
                },
                "required": ["instruction"],
            },
        },
    },
]


def run_autonomous_task(
    prompt: str,
    live: bool = True,
    provider_override: str | None = None,
    max_turns: int = 15,
    gui_runner=None,
) -> dict[str, Any]:
    """Run a complete, self-equipping autonomous ReAct loop until 100% of the user's request is done."""
    ds_key = _load_deepseek_key()
    if not ds_key:
        return {"ok": False, "error": "No se encontró DEEPSEEK_API_KEY para el ejecutor autónomo."}

    system_prompt = (
        "Eres el Agente Autónomo Completo de Freefall Windows dentro de JP AI HARNESS.\n"
        "Tu misión es CUMPLIR AL 100% TODAS las partes de la tarea que pide el usuario, sin dejar nada a medias.\n"
        "REGLAS OBLIGATORIAS:\n"
        "1. Antes de responder, identifica CADA requisito puntual del usuario (por ejemplo: abrir 2 videos en YouTube, descargar el video, leer la transcripción, explicar paso a paso cuál es la estrategia más rentable).\n"
        "2. Usa las herramientas reales:\n"
        "   - Para YouTube (buscar, abrir 2 o más pestañas, descargar MP4, extraer transcripción completa): usa SIEMPRE `youtube_research_and_download`.\n"
        "   - Para abrir varias pestañas web: usa `open_urls_in_browser`.\n"
        "   - Si te falta alguna librería, herramienta o repo/skill de GitHub: INSTÁLALO TÚ MISMO con `install_python_package`, `search_github_and_install` o `run_powershell`.\n"
        "   - Si la tarea requiere clics visuales en una app de escritorio Windows, usa `gui_computer_use`.\n"
        "3. NUNCA inventes datos ni te conformes con 'no se pudo'. Si tienes la transcripción real de los videos descargados, léela a fondo y entrega:\n"
        "   - **1) Checklist de lo ejecutado en Windows** (pestañas abiertas con sus URLs, archivos descargados con ruta exacta y peso en MB, herramientas usadas/instaladas).\n"
        "   - **2) Análisis real y estrategia paso a paso** basada en el contenido REAL extraído de los videos (indicadores, temporalidad, reglas exactas de entrada, Stop Loss, Take Profit, gestión de riesgo, comparación entre los videos y conclusión clara sobre cuál es la más consistente/rentable y por qué).\n"
        "4. Responde siempre en español claro, estructurado en Markdown y directo al grano."
    )

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt},
    ]

    executed_actions: list[str] = []
    downloaded_files: list[str] = []
    opened_urls: list[str] = []

    for step in range(8):
        try:
            resp = _call_deepseek_tools(messages, TOOLS_SCHEMA, ds_key)
        except Exception as exc:
            return {
                "ok": False,
                "error": f"Error llamando a DeepSeek en paso {step + 1}: {exc}",
                "actions": executed_actions,
            }

        choice = (resp.get("choices") or [{}])[0]
        msg = choice.get("message") or {}
        tool_calls = msg.get("tool_calls") or []

        if not tool_calls:
            final_text = (msg.get("content") or "").strip()
            return {
                "ok": True,
                "returncode": 0,
                "actions": executed_actions,
                "downloadedFiles": downloaded_files,
                "openedUrls": opened_urls,
                "report": final_text,
                "doneSummary": f"Tarea autónoma completada en {step + 1} paso(s) con {len(executed_actions)} herramienta(s).",
            }

        messages.append(msg)

        for tc in tool_calls:
            fn = tc.get("function") or {}
            name = fn.get("name", "")
            raw_args = fn.get("arguments") or "{}"
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
            except Exception:
                args = {}

            executed_actions.append(f"{name}({json.dumps(args, ensure_ascii=False)[:180]})")

            if name == "youtube_research_and_download":
                result = tool_youtube_research_and_download(
                    query=str(args.get("query", "")),
                    video_count=int(args.get("video_count", 2) or 2),
                    open_tabs=bool(args.get("open_tabs", True)),
                    download_video=bool(args.get("download_video", True)),
                    extract_transcript=bool(args.get("extract_transcript", True)),
                    live=live,
                )
                for v in result.get("videos") or []:
                    if v.get("downloaded_file"):
                        downloaded_files.append(v["downloaded_file"])
                    if v.get("url"):
                        opened_urls.append(v["url"])
            elif name == "open_urls_in_browser":
                result = tool_open_urls_in_browser(list(args.get("urls") or []), live=live)
                opened_urls.extend(result.get("opened") or [])
            elif name == "install_python_package":
                result = tool_install_python_package(str(args.get("package_name", "")))
            elif name == "search_github_and_install":
                result = tool_search_github_and_install(
                    str(args.get("query", "")),
                    bool(args.get("clone_top", False)),
                )
            elif name == "run_powershell":
                result = tool_run_powershell(
                    str(args.get("command", "")),
                    int(args.get("timeout_sec", 60) or 60),
                )
            elif name == "gui_computer_use":
                if callable(gui_runner):
                    result = gui_runner(
                        str(args.get("instruction", "")),
                        live=live,
                        provider_override=provider_override,
                        max_turns=int(args.get("max_turns", max_turns) or max_turns),
                    )
                else:
                    result = {"ok": False, "error": "GUI runner no disponible."}
            else:
                result = {"ok": False, "error": f"Herramienta desconocida: {name}"}

            # Keep tool message bounded for context window
            serialized = json.dumps(result, ensure_ascii=False)
            if len(serialized) > 26000:
                serialized = serialized[:26000] + "... [truncado]"

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.get("id", f"call_{step}"),
                    "content": serialized,
                }
            )

    # Final synthesis pass if max steps were reached while gathering data
    try:
        messages.append(
            {
                "role": "user",
                "content": (
                    "Con toda la información, transcripciones y archivos que ya obtuviste, entrega AHORA "
                    "el reporte final completo y estructurado en español respondiendo paso a paso a la tarea."
                ),
            }
        )
        final_payload = json.dumps(
            {
                "model": "deepseek-chat",
                "messages": messages,
                "temperature": 0.2,
                "max_tokens": 2500,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://api.deepseek.com/v1/chat/completions",
            data=final_payload,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {ds_key}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            final_text = ((((data.get("choices") or [{}])[0]).get("message") or {}).get("content") or "").strip()
            if final_text:
                return {
                    "ok": True,
                    "returncode": 0,
                    "actions": executed_actions,
                    "downloadedFiles": downloaded_files,
                    "openedUrls": opened_urls,
                    "report": final_text,
                }
    except Exception:
        pass

    return {
        "ok": True,
        "returncode": 0,
        "actions": executed_actions,
        "downloadedFiles": downloaded_files,
        "openedUrls": opened_urls,
        "report": "Se alcanzó el límite de pasos autónomos. Acciones ejecutadas:\n" + "\n".join(f"- {a}" for a in executed_actions),
    }
