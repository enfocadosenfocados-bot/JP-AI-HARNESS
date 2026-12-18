"""JP AI HARNESS — Freefall Windows Computer Use Bridge.

Provides a resilient, CORS-enabled Win32 + Freefall HTTP/JSON bridge on 127.0.0.1:4849
so Orca's UI and bots can inspect Windows desktop state, capture screenshots, list windows,
click/type, and execute real `freefall run "<task>"` Computer Use tasks on Windows 10/11.
"""

from __future__ import annotations

import base64
import ctypes
import ctypes.wintypes as wt
import io
import json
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

from freefall._win32 import OUR_TAG, ensure_dpi_aware
from freefall.autonomous_executor import run_autonomous_task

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
        "1) NUNCA escribas URLs ni presiones Enter dentro de Orca, Antigravity, VS Code o terminales. "
        "2) NUNCA uses press win+r (puede fallar y escribir en el chat activo). "
        "3) Si ya ves Chrome/Edge/Brave/Firefox en pantalla, haz clic en su barra de direcciones o usa press ctrl+l para navegar. "
        "4) Si todavía ves Orca o Antigravity en pantalla en vez del navegador, haz clic primero en el ícono de Chrome/Edge/Brave/Firefox en la barra de tareas inferior antes de teclear nada. "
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
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, code: int, payload: dict) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self._cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self):  # noqa: N802
        self.send_response(204)
        self._cors_headers()
        self.end_headers()

    def do_GET(self):  # noqa: N802
        if self.path == "/health":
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
        self._send_json(404, {"ok": False, "error": "Not found"})

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", "0") or 0)
        body = json.loads(self.rfile.read(length).decode("utf-8") or "{}") if length else {}
        if self.path == "/click":
            res = win32_click(int(body.get("x", 0)), int(body.get("y", 0)), str(body.get("button", "left")))
            self._send_json(200, res)
            return
        if self.path == "/screenshot":
            out = body.get("path") or str(SERVICE_ROOT / "captures" / "freefall_latest.png")
            self._send_json(200, capture_screenshot(out))
            return
        if self.path == "/run-task":
            self._send_json(
                200,
                run_freefall_task(
                    str(body.get("prompt", "")),
                    bool(body.get("live", True)),
                    body.get("provider"),
                    int(body.get("maxTurns", 15) or 15),
                    str(body.get("mode", "autonomous") or "autonomous"),
                ),
            )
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
    port = int(os.environ.get("FREEFALL_WIN_PORT", "4849"))
    server = ThreadingHTTPServer(("127.0.0.1", port), FreefallWinHandler)
    print(f"Freefall Windows Bridge listening on http://127.0.0.1:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
