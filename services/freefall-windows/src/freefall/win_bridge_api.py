"""JP AI HARNESS — Freefall Windows Computer Use Bridge.

Provides a resilient, CORS-enabled Win32 + Freefall HTTP/JSON bridge on 127.0.0.1:4849
so Orca's UI and bots can inspect Windows desktop state, capture screenshots, list windows,
click/type, and execute real `freefall run "<task>"` Computer Use tasks on Windows 10/11.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import os
import platform
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from freefall._win32 import OUR_TAG, ensure_dpi_aware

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


def _focus_browser_if_needed(prompt: str) -> None:
    if sys.platform != "win32":
        return
    lower = prompt.lower()
    if not any(k in lower for k in ("youtube", "http", "www.", "chrome", "edge", "brave", "navegador", "browser", "google", "busca")):
        return
    active = get_active_window_title().lower()
    if "orca" not in active:
        return
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    for win in list_visible_windows(40):
        t = win["title"].lower()
        if any(b in t for b in ("chrome", "edge", "brave", "firefox", "youtube")):
            hwnd = win["hwnd"]
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            user32.SetForegroundWindow(hwnd)
            return
    # If no browser window is open, launch the default browser cleanly
    try:
        os.startfile("https://www.google.com")
    except Exception:
        pass


def run_freefall_task(prompt: str, live: bool = True, provider_override: str | None = None) -> dict:
    clean = str(prompt or "").strip()
    if not clean:
        return {"ok": False, "error": "Escribe una instrucción para Freefall."}
    if live:
        _focus_browser_if_needed(clean)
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
        "(Contexto Windows: actualmente Orca puede estar enfocado; NO presiones ctrl+t dentro de Orca "
        "porque abre una terminal. Para abrir un sitio web o navegador, haz clic primero en el ícono de "
        "Chrome/Edge/Brave en la barra de tareas inferior o usa press win+r y escribe la URL.)"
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
        "8",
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
            timeout=90,
            env=run_env,
        )
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": (proc.stdout or "")[-2500:],
            "stderr": (proc.stderr or "")[-1500:],
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "La tarea excedió 90 segundos (timeout)."}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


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
        self._send_json(404, {"ok": False, "error": "Not found"})

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", "0") or 0)
        body = json.loads(self.rfile.read(length).decode("utf-8") or "{}") if length else {}
        if self.path == "/click":
            res = win32_click(int(body.get("x", 0)), int(body.get("y", 0)), str(body.get("button", "left")))
            self._send_json(200, res)
            return
        if self.path == "/screenshot":
            out = body.get("path") or str(SERVICE_ROOT / "captures" / "freefall_screen.png")
            self._send_json(200, capture_screenshot(out))
            return
        if self.path == "/run-task":
            self._send_json(
                200,
                run_freefall_task(
                    str(body.get("prompt", "")),
                    bool(body.get("live", True)),
                    body.get("provider"),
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
