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
SKILLS_MEMORY_FILE = SERVICE_ROOT / "skills_memory.json"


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
        venv_bin = str(Path(sys.executable).parent)
        sep = ";" if sys.platform == "win32" else ":"
        ps_env = {
            **os.environ,
            "PATH": f"{venv_bin}{sep}{os.environ.get('PATH', '')}",
            "VIRTUAL_ENV": str(Path(sys.executable).parents[1]),
            "GIT_TERMINAL_PROMPT": "0",
        }
        shell_cmd = (
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", cmd]
            if sys.platform == "win32"
            else ["/bin/bash", "-lc", cmd]
        )
        rc, out, err, timed_out = _run_subprocess_tree_safe(
            shell_cmd,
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


def _load_skills_db() -> list[dict[str, Any]]:
    if not SKILLS_MEMORY_FILE.exists():
        return []
    try:
        data = json.loads(SKILLS_MEMORY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_skills_db(skills: list[dict[str, Any]]) -> None:
    SKILLS_MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    SKILLS_MEMORY_FILE.write_text(json.dumps(skills, ensure_ascii=False, indent=2), encoding="utf-8")


def tool_save_or_renew_skill(
    name: str,
    category: str,
    trigger_keywords: list[str],
    procedure: str,
    code_snippet: str = "",
    version_note: str = "",
) -> dict[str, Any]:
    clean_name = str(name or "").strip()
    if not clean_name:
        return {"ok": False, "error": "Nombre de skill vacío"}
    skills = _load_skills_db()
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")
    existing = next((s for s in skills if str(s.get("name", "")).lower() == clean_name.lower()), None)
    if existing:
        next_ver = int(existing.get("version", 1)) + 1
        existing["version"] = next_ver
        existing["category"] = str(category or existing.get("category") or "general").strip()
        existing["trigger_keywords"] = list(dict.fromkeys([*(existing.get("trigger_keywords") or []), *(trigger_keywords or [])]))[:20]
        existing["procedure"] = str(procedure or existing.get("procedure") or "").strip()
        if code_snippet:
            existing["code_snippet"] = str(code_snippet)[:4000]
        existing["updated_at"] = now_str
        history = list(existing.get("history") or [])
        history.append({"version": next_ver, "at": now_str, "note": str(version_note or "Skill renovada")})
        existing["history"] = history[-10:]
        _save_skills_db(skills)
        return {"ok": True, "action": "renewed", "name": clean_name, "version": next_ver, "path": str(SKILLS_MEMORY_FILE)}
    entry = {
        "name": clean_name,
        "version": 1,
        "category": str(category or "general").strip(),
        "trigger_keywords": [str(k).strip() for k in (trigger_keywords or []) if str(k).strip()][:20],
        "procedure": str(procedure or "").strip(),
        "code_snippet": str(code_snippet or "")[:4000],
        "created_at": now_str,
        "updated_at": now_str,
        "history": [{"version": 1, "at": now_str, "note": str(version_note or "Creación inicial")}],
    }
    skills.append(entry)
    _save_skills_db(skills)
    return {"ok": True, "action": "created", "name": clean_name, "version": 1, "path": str(SKILLS_MEMORY_FILE)}


def tool_list_learned_skills(query: str = "") -> dict[str, Any]:
    skills = _load_skills_db()
    q = str(query or "").strip().lower()
    if q:
        filtered = [
            s
            for s in skills
            if q in str(s.get("name", "")).lower()
            or q in str(s.get("category", "")).lower()
            or q in str(s.get("procedure", "")).lower()
            or any(q in str(k).lower() for k in (s.get("trigger_keywords") or []))
        ]
    else:
        filtered = skills
    return {"ok": True, "total": len(skills), "matched": len(filtered), "skills": filtered[:20]}


def _select_relevant_skills(prompt: str, limit: int = 4) -> str:
    skills = _load_skills_db()
    if not skills:
        return ""
    words = set(re.findall(r"[a-z0-9áéíóúñ]{3,}", prompt.lower()))
    scored: list[tuple[int, dict[str, Any]]] = []
    for s in skills:
        bag = " ".join(
            [
                str(s.get("name", "")),
                str(s.get("category", "")),
                " ".join(s.get("trigger_keywords") or []),
            ]
        ).lower()
        score = sum(1 for w in words if w in bag)
        if score > 0:
            scored.append((score, s))
    scored.sort(key=lambda x: x[0], reverse=True)
    chosen = [s for _, s in scored[:limit]] if scored else skills[-2:]
    lines = ["SKILLS APRENDIDAS EN MEMORIA (úsalas y renuévalas si mejoras el método):"]
    for s in chosen:
        lines.append(f"- [{s.get('name')} v{s.get('version', 1)} | {s.get('category')}]: {str(s.get('procedure', ''))[:320]}")
    return "\n".join(lines)


def tool_windows_uia_inspect(window_title_filter: str = "", max_controls: int = 25) -> dict[str, Any]:
    """Inspect real Windows desktop windows and UI Automation controls in an isolated subprocess
    so COM/UIA threading can never crash the main HTTP Bridge."""
    if sys.platform != "win32":
        return {"ok": False, "error": "Solo disponible en Windows"}
    flt = str(window_title_filter or "").strip().lower()
    cap = max(5, min(40, int(max_controls or 25)))
    helper = (
        "import json, sys, uiautomation as auto\n"
        f"flt = {flt!r}\n"
        f"cap = {cap}\n"
        "out = []\n"
        "with auto.UIAutomationInitializerInThread():\n"
        "    root = auto.GetRootControl()\n"
        "    for win in root.GetChildren():\n"
        "        try:\n"
        "            name = (win.Name or '').strip()\n"
        "            if not name:\n"
        "                continue\n"
        "            if flt and flt not in name.lower():\n"
        "                continue\n"
        "            r = win.BoundingRectangle\n"
        "            item = {'title': name, 'class': win.ClassName, 'bounds': {'x': r.left, 'y': r.top, 'width': r.right - r.left, 'height': r.bottom - r.top}}\n"
        "            if flt:\n"
        "                ctrls = []\n"
        "                for c, _d in auto.WalkControl(win, maxDepth=4):\n"
        "                    if len(ctrls) >= cap:\n"
        "                        break\n"
        "                    cn = (c.Name or '').strip()\n"
        "                    ct = c.ControlTypeName\n"
        "                    if cn and ct in ('ButtonControl','EditControl','TabItemControl','MenuItemControl','HyperlinkControl','ComboBoxControl'):\n"
        "                        cr = c.BoundingRectangle\n"
        "                        ctrls.append({'name': cn[:80], 'type': ct, 'x': int((cr.left+cr.right)/2), 'y': int((cr.top+cr.bottom)/2)})\n"
        "                item['controls'] = ctrls\n"
        "            out.append(item)\n"
        "            if len(out) >= 15:\n"
        "                break\n"
        "        except Exception:\n"
        "            continue\n"
        "print(json.dumps({'ok': True, 'window_count': len(out), 'windows': out}, ensure_ascii=False))\n"
    )
    rc, stdout, stderr, timed_out = _run_subprocess_tree_safe(
        [sys.executable, "-c", helper],
        cwd=SERVICE_ROOT,
        timeout_sec=15,
    )
    if timed_out:
        return {"ok": False, "error": "Timeout inspeccionando UIA"}
    if rc == 0 and stdout.strip():
        try:
            return json.loads(stdout.strip().splitlines()[-1])
        except Exception:
            pass
    return {"ok": False, "error": (stderr or stdout or f"UIA rc={rc}")[:400]}


def tool_web_fetch_and_parse(url: str, extract_links: bool = True, max_chars: int = 8000) -> dict[str, Any]:
    """Fetch any web URL with httpx + BeautifulSoup and extract clean readable text and links."""
    u = str(url or "").strip()
    if not (u.startswith("http://") or u.startswith("https://")):
        return {"ok": False, "error": "URL inválida"}
    try:
        import httpx  # type: ignore
        from bs4 import BeautifulSoup  # type: ignore

        with httpx.Client(follow_redirects=True, timeout=25.0, headers={"User-Agent": "Mozilla/5.0 JP-AI-HARNESS/2.0"}) as client:
            resp = client.get(u)
            resp.raise_for_status()
            html = resp.text
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        title = (soup.title.string or "").strip() if soup.title and soup.title.string else ""
        text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).strip()
        links: list[dict[str, str]] = []
        if extract_links:
            for a in soup.find_all("a", href=True)[:40]:
                label = re.sub(r"\s+", " ", a.get_text(" ", strip=True)).strip()
                href = str(a["href"]).strip()
                if label and href and not href.startswith("#"):
                    links.append({"text": label[:100], "href": urllib.parse.urljoin(u, href)})
        return {
            "ok": True,
            "url": u,
            "status": resp.status_code,
            "title": title,
            "text_length": len(text),
            "text": text[: max(1000, min(14000, int(max_chars or 8000)))],
            "links": links[:25],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def tool_read_write_file(action: str, relative_path: str, content: str = "") -> dict[str, Any]:
    """Safely read or write UTF-8 files inside the JP AI HARNESS workspace."""
    rel = str(relative_path or "").strip().lstrip("/\\")
    if not rel or ".." in Path(rel).parts:
        return {"ok": False, "error": "Ruta relativa inválida"}
    target = (WORKSPACE_ROOT / rel).resolve()
    try:
        target.relative_to(WORKSPACE_ROOT.resolve())
    except Exception:
        return {"ok": False, "error": "Ruta fuera del workspace"}
    act = str(action or "read").strip().lower()
    if act == "read":
        if not target.exists():
            return {"ok": False, "error": f"No existe: {target}"}
        txt = target.read_text(encoding="utf-8", errors="replace")
        return {"ok": True, "path": str(target), "bytes": target.stat().st_size, "content": txt[:12000]}
    if act == "write":
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(content or ""), encoding="utf-8")
        return {"ok": True, "path": str(target), "bytes": target.stat().st_size}
    return {"ok": False, "error": f"Acción no soportada: {act}"}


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
            "max_tokens": 4096,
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
    {
        "type": "function",
        "function": {
            "name": "windows_uia_inspect",
            "description": "Inspecciona el árbol real de Windows UI Automation (ventanas visibles y controles interactivos con coordenadas x,y exactas).",
            "parameters": {
                "type": "object",
                "properties": {
                    "window_title_filter": {"type": "string", "description": "Filtro opcional de título de ventana (vacío para listar todas)", "default": ""},
                    "max_controls": {"type": "integer", "default": 25},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_fetch_and_parse",
            "description": "Descarga y extrae texto limpio y enlaces de cualquier página web HTTP/HTTPS usando httpx + BeautifulSoup.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "URL https:// a descargar y parsear"},
                    "extract_links": {"type": "boolean", "default": True},
                    "max_chars": {"type": "integer", "default": 8000},
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_write_file",
            "description": "Lee o escribe archivos UTF-8 dentro del workspace JP AI HARNESS (scripts Python, Markdown, JSON, HTML, CSV) sin problemas de escape de PowerShell.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["read", "write"]},
                    "relative_path": {"type": "string", "description": "Ruta relativa al workspace, ej: downloads/script.py"},
                    "content": {"type": "string", "description": "Contenido a escribir cuando action=write"},
                },
                "required": ["action", "relative_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_or_renew_skill",
            "description": "Guarda una skill nueva o renueva/actualiza una skill existente en skills_memory.json para aprender y volverse más inteligente en futuras tareas.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Nombre corto único de la skill"},
                    "category": {"type": "string", "description": "Categoría (computer-use, web-scraping, data, youtube, github, office, devops)"},
                    "trigger_keywords": {"type": "array", "items": {"type": "string"}},
                    "procedure": {"type": "string", "description": "Procedimiento reutilizable paso a paso"},
                    "code_snippet": {"type": "string", "description": "Código o comando clave opcional"},
                    "version_note": {"type": "string", "description": "Qué se aprendió o mejoró en esta versión"},
                },
                "required": ["name", "category", "trigger_keywords", "procedure"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_learned_skills",
            "description": "Consulta las skills aprendidas guardadas en skills_memory.json.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "default": ""},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "request_human_intervention",
            "description": "Pausa la tarea (Human-in-the-Loop) cuando un sitio pide inicio de sesión manual, código 2FA o CAPTCHA, avisa al usuario y espera hasta que haga clic en 'Ya lo completé, continuar'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {"type": "string", "description": "Qué necesita completar el usuario (ej: Iniciar sesión en Gmail / resolver CAPTCHA)"},
                    "context": {"type": "string", "description": "URL o ventana donde debe hacerlo", "default": ""},
                },
                "required": ["reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "reverse_api_capture",
            "description": "Navega cualquier sitio web con Playwright, captura todas las peticiones XHR/Fetch/JSON ocultas de su backend y genera automáticamente un cliente API Python limpio en downloads/reverse-apis/.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "URL https:// del sitio web a convertir en API"},
                    "goal": {"type": "string", "description": "Qué datos o endpoints quieres extraer", "default": "Extraer endpoints principales y generar cliente Python"},
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "clipy_youtube_timestamp_qa",
            "description": "Responde cualquier pregunta sobre un enlace de YouTube citando el minuto exacto [MM:SS] de cada dato (estilo Clipy).",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "URL del video de YouTube"},
                    "question": {"type": "string", "description": "Pregunta específica sobre el video"},
                },
                "required": ["url", "question"],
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
        try:
            from freefall.model_router_catalog import call_llm_with_model

            learned_ctx = _select_relevant_skills(prompt)
            sys_fb = (
                "Eres el Agente Autónomo de ANDROMEDA OS. Cumple la tarea programada o solicitud del usuario "
                "de forma precisa, accionable y en el mismo idioma del prompt."
                + (f"\n{learned_ctx}\n" if learned_ctx else "")
            )
            provider_used, reply_text = call_llm_with_model(
                sys_fb, prompt, model_id=provider_override or "auto", use_cache=False
            )
            if reply_text and not str(reply_text).startswith("[ERROR"):
                return {
                    "ok": True,
                    "returncode": 0,
                    "provider": provider_used,
                    "actions": [f"llm_router({provider_used})"],
                    "downloadedFiles": [],
                    "openedUrls": [],
                    "report": reply_text.strip(),
                    "doneSummary": f"Tarea autónoma completada vía {provider_used} (modo OpenModel/Ollama).",
                }
        except Exception as _fb_exc:
            return {"ok": False, "error": f"No se encontró DEEPSEEK_API_KEY y falló el router OpenModel/Ollama: {_fb_exc}"}
        return {"ok": False, "error": "No se encontró DEEPSEEK_API_KEY ni modelo OpenModel/Ollama activo."}

    learned_context = _select_relevant_skills(prompt)
    system_prompt = (
        "Eres el Agente Autónomo Completo de Freefall Windows dentro de JP AI HARNESS.\n"
        "Tu misión es CUMPLIR AL 100% TODAS las partes de la tarea que pide el usuario, sin dejar nada a medias.\n"
        "REGLAS OBLIGATORIAS:\n"
        "1. Antes de responder, identifica CADA requisito puntual del usuario y verifícalo con evidencia real.\n"
        "2. Usa las herramientas reales:\n"
        "   - Para YouTube (buscar, abrir pestañas, descargar MP4, extraer transcripción): `youtube_research_and_download`.\n"
        "   - Para abrir pestañas web: `open_urls_in_browser`. Para extraer contenido web limpio: `web_fetch_and_parse`.\n"
        "   - Para escribir/leer scripts o archivos sin errores de comillas: `read_write_file` + `run_powershell`.\n"
        "   - Para inspeccionar ventanas/controles reales de Windows: `windows_uia_inspect` y `gui_computer_use`.\n"
        "   - Si te falta alguna librería o repo/tool de GitHub: INSTÁLALO TÚ MISMO con `install_python_package`, `search_github_and_install` o `run_powershell`.\n"
        "   - Para aprender y renovar tus habilidades: usa `save_or_renew_skill` y `list_learned_skills`.\n"
        "3. NUNCA inventes datos. Entrega siempre: (1) Checklist verificado de acciones/archivos/skills creados o renovados, y (2) Resultado completo paso a paso en español.\n"
        + (f"\n{learned_context}\n" if learned_context else "")
    )

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt},
    ]

    executed_actions: list[str] = []
    downloaded_files: list[str] = []
    opened_urls: list[str] = []

    for step in range(12):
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
            elif name == "windows_uia_inspect":
                result = tool_windows_uia_inspect(
                    str(args.get("window_title_filter", "")),
                    int(args.get("max_controls", 25) or 25),
                )
            elif name == "web_fetch_and_parse":
                result = tool_web_fetch_and_parse(
                    str(args.get("url", "")),
                    bool(args.get("extract_links", True)),
                    int(args.get("max_chars", 8000) or 8000),
                )
            elif name == "read_write_file":
                result = tool_read_write_file(
                    str(args.get("action", "read")),
                    str(args.get("relative_path", "")),
                    str(args.get("content", "")),
                )
            elif name == "save_or_renew_skill":
                result = tool_save_or_renew_skill(
                    name=str(args.get("name", "")),
                    category=str(args.get("category", "general")),
                    trigger_keywords=list(args.get("trigger_keywords") or []),
                    procedure=str(args.get("procedure", "")),
                    code_snippet=str(args.get("code_snippet", "")),
                    version_note=str(args.get("version_note", "")),
                )
            elif name == "list_learned_skills":
                result = tool_list_learned_skills(str(args.get("query", "")))
            elif name == "request_human_intervention":
                from freefall.harness_power_modules import HITL

                result = HITL.pause_and_wait(
                    reason=str(args.get("reason", "Se requiere verificación manual.")),
                    context=str(args.get("context", "")),
                    timeout_sec=180 if live else 5,
                )
            elif name == "reverse_api_capture":
                from freefall.reverse_api_and_clipy import reverse_api_capture

                result = reverse_api_capture(
                    url=str(args.get("url", "")),
                    goal=str(args.get("goal", "Extraer endpoints principales")),
                )
            elif name == "clipy_youtube_timestamp_qa":
                from freefall.reverse_api_and_clipy import clipy_youtube_timestamp_qa

                result = clipy_youtube_timestamp_qa(
                    url=str(args.get("url", "")),
                    question=str(args.get("question", "")),
                )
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
