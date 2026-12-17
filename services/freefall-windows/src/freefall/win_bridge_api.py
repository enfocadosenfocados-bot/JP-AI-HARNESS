"""JP AI HARNESS — Freefall Windows Computer Use Bridge.

Provides a resilient, pure-Win32 (ctypes + stdlib) HTTP/JSON bridge so every bot
in JP AI HARNESS can inspect Windows desktop state, list windows, capture screens,
and perform tagged mouse/keyboard actions reliably on Windows 10/11.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import os
import platform
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from freefall._win32 import OUR_TAG, ensure_dpi_aware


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
        return {"ok": True, "backend": "mss", "path": str(out)}
    except Exception:
        try:
            from PIL import ImageGrab  # type: ignore

            img = ImageGrab.grab(all_screens=True)
            img.save(str(out))
            return {"ok": True, "backend": "PIL.ImageGrab", "path": str(out)}
        except Exception as exc:
            return {"ok": False, "error": f"No screenshot backend available: {exc}"}


class FreefallWinHandler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, payload: dict) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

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
            out = body.get("path") or str(Path.cwd() / "freefall_screen.png")
            self._send_json(200, capture_screenshot(out))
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
