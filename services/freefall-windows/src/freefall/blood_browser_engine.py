"""ANDROMEDA OS — Blood Browser Engine (context-dot-dev/blood-browser v0.1.2).

Ultra-lightweight (~26 MB, ~29 MB RAM, 34x lighter than Chromium) standalone headless browser
with JS execution, Markdown/HTML/Links/Tables/Extract/Eval/Screenshot/PDF, CDP/HTTP server,
and native MCP stdio support for all ANDROMEDA OS agents, bots, and labs.
"""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any
import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import httpx

REPO_ROOT = Path(__file__).resolve().parents[4]
ANDROMEDA_TMP = REPO_ROOT / "downloads" / "andromeda_research_tmp"
BLOOD_OUT_DIR = ANDROMEDA_TMP / "blood_out"
AGENTS_SKILLS_DIR = REPO_ROOT / ".agents" / "skills"

_CDP_LOCK = threading.RLock()
_CDP_PROC: subprocess.Popen[bytes] | None = None
_CDP_PORT: int = 9222

ALLOWED_ACTIONS = {"markdown", "html", "text", "links", "metadata", "tables", "extract", "eval", "screenshot", "pdf"}

BLOOD_PROXY_FILE = Path.home() / ".andromeda" / "blood_proxy.json"


def validate_proxy_url(raw_proxy: str) -> str:
    """Strictly validate optional BYO HTTP(S)/SOCKS5 proxy URL (blocks injection/bad schemes)."""
    p = (raw_proxy or "").strip()
    if not p:
        return ""
    if any(ch in p for ch in (" ", "\n", "\r", "\t", ";", "|", "`", "$", "&", "<", ">", '"', "'")):
        raise ValueError("Proxy URL contiene caracteres inválidos.")
    parsed = urlparse(p)
    if parsed.scheme not in ("http", "https", "socks5", "socks5h"):
        raise ValueError("Esquema de proxy no soportado. Usa http://, https://, socks5:// o socks5h://.")
    if not parsed.hostname:
        raise ValueError("Proxy URL sin hostname válido.")
    return p


def get_blood_proxy_config() -> dict[str, Any]:
    if not BLOOD_PROXY_FILE.exists():
        return {"ok": True, "proxyUrl": "", "noProxy": "", "enabled": False}
    try:
        data = json.loads(BLOOD_PROXY_FILE.read_text(encoding="utf-8"))
        pu = str((data or {}).get("proxyUrl") or "")
        np = str((data or {}).get("noProxy") or "")
        return {"ok": True, "proxyUrl": pu, "noProxy": np, "enabled": bool(pu)}
    except Exception:
        return {"ok": True, "proxyUrl": "", "noProxy": "", "enabled": False}


def set_blood_proxy_config(proxy_url: str, no_proxy: str = "") -> dict[str, Any]:
    try:
        clean_proxy = validate_proxy_url(proxy_url)
    except ValueError as exc:
        return {"ok": False, "statusCode": 400, "error": str(exc)}
    clean_np = re.sub(r"[^a-zA-Z0-9.,:*_-]", "", (no_proxy or "").strip())
    BLOOD_PROXY_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not clean_proxy:
        BLOOD_PROXY_FILE.unlink(missing_ok=True)
        return {"ok": True, "proxyUrl": "", "noProxy": "", "enabled": False}
    BLOOD_PROXY_FILE.write_text(json.dumps({"proxyUrl": clean_proxy, "noProxy": clean_np}, indent=2), encoding="utf-8")
    try:
        os.chmod(BLOOD_PROXY_FILE, 0o600)
    except Exception:
        pass
    return {"ok": True, "proxyUrl": clean_proxy, "noProxy": clean_np, "enabled": True}



def _is_windows() -> bool:
    return os.name == "nt"


def find_blood_browser() -> str | None:
    """Locate the bundled or system blood-browser binary."""
    env_bin = os.environ.get("BLOOD_BROWSER_BIN", "").strip()
    if env_bin and Path(env_bin).exists():
        return env_bin

    bin_name = "blood-browser.exe" if _is_windows() else "blood-browser"
    candidates = [
        REPO_ROOT / "resources" / "bin" / bin_name,
        Path.home() / ".local" / "bin" / bin_name,
        Path("/usr/local/bin") / bin_name,
        Path("/usr/bin") / bin_name,
    ]
    # Also check Electron packaged resources/bin if running inside desktop app
    exe_dir = Path(os.environ.get("ANDROMEDA_RESOURCES_PATH", ""))
    if str(exe_dir) and exe_dir != Path("."):
        candidates.insert(0, exe_dir / "bin" / bin_name)

    for c in candidates:
        if c.is_file():
            return str(c)

    found = shutil.which("blood-browser")
    if found:
        return found
    return None


def _is_blocked_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
        ip_obj = ip_obj.ipv4_mapped
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def _normalize_url(raw_url: str) -> str:
    u = (raw_url or "").strip()
    if not u:
        raise ValueError("URL vacía")
    if not re.match(r"^https?://", u, flags=re.IGNORECASE):
        if re.match(r"^[a-zA-Z]+://", u) or u.lower().startswith(("javascript:", "data:", "file:")):
            raise ValueError(f"Esquema URL no permitido: {u[:32]}")
        u = "https://" + u
    parsed = urlparse(u)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError(f"URL inválida: {u[:64]}")
    if parsed.username or parsed.password:
        raise ValueError("Credenciales embebidas en URL no permitidas.")
    host = parsed.hostname.strip().lower().rstrip(".")
    if (
        host in ("localhost", "0.0.0.0", "::1", "metadata.google.internal", "169.254.169.254")
        or host.endswith((".local", ".internal", ".localhost"))
    ):
        raise ValueError(f"URL bloqueada por protección SSRF: {host}")
    try:
        ip_lit = ipaddress.ip_address(host)
        if _is_blocked_ip(ip_lit):
            raise ValueError(f"IP privada/interna bloqueada (SSRF): {host}")
    except ValueError as exc:
        if "SSRF" in str(exc):
            raise
        try:
            infos = socket.getaddrinfo(
                host,
                parsed.port or (443 if parsed.scheme == "https" else 80),
                type=socket.SOCK_STREAM,
            )
        except socket.gaierror as gexc:
            raise ValueError(f"No se pudo resolver el host '{host}': {gexc}") from gexc
        if not infos:
            raise ValueError(f"DNS vacío para host '{host}'")
        for info in infos:
            raw_ip = info[4][0]
            try:
                resolved = ipaddress.ip_address(raw_ip)
            except ValueError:
                continue
            if _is_blocked_ip(resolved):
                raise ValueError(f"Host '{host}' resuelve a IP privada/interna bloqueada (SSRF): {raw_ip}")
    return u


def get_blood_browser_version(binary: str | None = None) -> str:
    b = binary or find_blood_browser()
    if not b:
        return ""
    try:
        proc = subprocess.run([b, "version"], capture_output=True, text=True, timeout=6)
        out = (proc.stdout or proc.stderr or "").strip()
        if out:
            return out.splitlines()[0][:64]
    except Exception:
        pass
    return "0.1.2"


def is_cdp_running() -> tuple[bool, int]:
    global _CDP_PROC
    with _CDP_LOCK:
        if _CDP_PROC is not None and _CDP_PROC.poll() is None:
            return True, _CDP_PORT
        _CDP_PROC = None
    try:
        with httpx.Client(timeout=1.5) as client:
            r = client.get(f"http://127.0.0.1:{_CDP_PORT}/")
            if r.status_code < 500:
                return True, _CDP_PORT
    except Exception:
        pass
    return False, _CDP_PORT


def start_blood_cdp_server(port: int = 9222, mode: str = "cdp") -> dict[str, Any]:
    """Start persistent Blood Browser HTTP/CDP/WebDriver/MCP server on localhost."""
    global _CDP_PROC, _CDP_PORT
    b = find_blood_browser()
    if not b:
        return {"ok": False, "error": "blood-browser no está instalado en este equipo."}
    safe_port = max(1024, min(65535, int(port or 9222)))
    with _CDP_LOCK:
        if _CDP_PROC is not None and _CDP_PROC.poll() is None:
            return {
                "ok": True,
                "alreadyRunning": True,
                "port": _CDP_PORT,
                "url": f"http://127.0.0.1:{_CDP_PORT}",
                "pid": _CDP_PROC.pid,
                "mode": mode,
            }
        cmd = [b, "serve", "--host", "127.0.0.1", "--port", str(safe_port)]
        if mode == "cdp":
            cmd.append("--cdp")
        elif mode == "webdriver":
            cmd.append("--webdriver")
        elif mode == "mcp":
            cmd.append("--mcp")
        try:
            _CDP_PROC = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
            )
            _CDP_PORT = safe_port
        except Exception as exc:
            return {"ok": False, "error": f"No se pudo iniciar Blood Browser server: {exc}"}

    # Wait briefly for listener
    ready = False
    for _ in range(15):
        time.sleep(0.2)
        if _CDP_PROC and _CDP_PROC.poll() is not None:
            break
        try:
            with httpx.Client(timeout=1.0) as client:
                r = client.get(f"http://127.0.0.1:{safe_port}/")
                if r.status_code < 500:
                    ready = True
                    break
        except Exception:
            pass
    return {
        "ok": True,
        "running": ready or (_CDP_PROC is not None and _CDP_PROC.poll() is None),
        "port": safe_port,
        "url": f"http://127.0.0.1:{safe_port}",
        "cdpUrl": f"http://127.0.0.1:{safe_port}",
        "pid": _CDP_PROC.pid if _CDP_PROC else None,
        "mode": mode,
    }


def stop_blood_cdp_server() -> dict[str, Any]:
    global _CDP_PROC
    with _CDP_LOCK:
        if _CDP_PROC is None:
            return {"ok": True, "stopped": False, "message": "No había servidor activo."}
        try:
            _CDP_PROC.terminate()
            _CDP_PROC.wait(timeout=5)
        except Exception:
            try:
                _CDP_PROC.kill()
            except Exception:
                pass
        _CDP_PROC = None
        return {"ok": True, "stopped": True, "message": "Servidor Blood Browser detenido."}


def _cleanup_old_outputs(max_age_sec: int = 300) -> None:
    if not BLOOD_OUT_DIR.exists():
        return
    now = time.time()
    for p in BLOOD_OUT_DIR.glob("*"):
        try:
            if p.is_file() and now - p.stat().st_mtime > max_age_sec:
                p.unlink(missing_ok=True)
        except Exception:
            pass


def _httpx_fallback(action: str, url: str, timeout: int = 18, proxy_url: str = "") -> dict[str, Any]:
    """Graceful fallback if blood-browser binary is missing."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"
        }
        client_kw: dict[str, Any] = {"timeout": float(timeout), "follow_redirects": False, "headers": headers}
        if proxy_url:
            client_kw["proxy"] = proxy_url
        cur_url = _normalize_url(url)
        with httpx.Client(**client_kw) as c:
            r = None
            for _ in range(6):
                r = c.get(cur_url)
                if r.status_code in (301, 302, 303, 307, 308):
                    loc = (r.headers.get("location") or "").strip()
                    if not loc:
                        break
                    cur_url = _normalize_url(urljoin(cur_url, loc))
                    continue
                break
            assert r is not None
            if r.status_code in (301, 302, 303, 307, 308):
                raise ValueError("Demasiadas redirecciones HTTP.")
            r.raise_for_status()
            html = r.text
            url = cur_url
        if action == "html":
            return {"ok": True, "engine": "httpx-fallback", "action": action, "url": url, "output": html[:40000]}
        from bs4 import BeautifulSoup  # type: ignore

        soup = BeautifulSoup(html, "html.parser")
        if action == "links":
            links = [{"text": a.get_text(" ", strip=True)[:120], "href": a.get("href", "")} for a in soup.find_all("a", href=True)]
            return {"ok": True, "engine": "httpx-fallback", "action": action, "url": url, "output": json.dumps(links[:100], ensure_ascii=False, indent=2)}
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.decompose()
        txt = re.sub(r"\n{3,}", "\n\n", soup.get_text("\n", strip=True))
        return {"ok": True, "engine": "httpx-fallback", "action": action, "url": url, "output": txt[:28000]}
    except Exception as exc:
        return {"ok": False, "engine": "httpx-fallback", "action": action, "url": url, "error": str(exc)}


def run_blood_action(
    action: str,
    url: str,
    spec: str = "",
    script: str = "",
    full_page: bool = False,
    main_only: bool = True,
    timeout: int = 25,
    proxy_url: str | None = None,
    no_proxy: str = "",
) -> dict[str, Any]:
    """Execute a safe Blood Browser CLI command against an http(s) URL."""
    act = (action or "markdown").strip().lower()
    if act not in ALLOWED_ACTIONS:
        return {"ok": False, "error": f"Acción no soportada: {act}. Permitidas: {sorted(ALLOWED_ACTIONS)}"}
    try:
        safe_url = _normalize_url(url)
    except ValueError as exc:
        return {"ok": False, "statusCode": 400, "error": str(exc)}

    raw_proxy = proxy_url if proxy_url is not None else get_blood_proxy_config().get("proxyUrl", "")
    try:
        safe_proxy = validate_proxy_url(str(raw_proxy or ""))
    except ValueError as exc:
        return {"ok": False, "statusCode": 400, "error": str(exc)}
    clean_np = re.sub(r"[^a-zA-Z0-9.,:*_-]", "", (no_proxy or get_blood_proxy_config().get("noProxy", "")).strip())

    b = find_blood_browser()
    if not b:
        if act in ("screenshot", "pdf", "eval"):
            return {"ok": False, "error": "blood-browser no está instalado en este equipo."}
        return _httpx_fallback(act, safe_url, timeout=timeout, proxy_url=safe_proxy)

    t0 = time.monotonic()
    _cleanup_old_outputs()
    if act in ("screenshot", "pdf"):
        BLOOD_OUT_DIR.mkdir(parents=True, exist_ok=True)
        ext = "png" if act == "screenshot" else "pdf"
        out_file = BLOOD_OUT_DIR / f"bb_{int(time.time()*1000)}.{ext}"
        cmd = [b, act]
        if safe_proxy:
            cmd.extend(["--proxy", safe_proxy])
        if clean_np:
            cmd.extend(["--no-proxy", clean_np])
        if act == "screenshot" and full_page:
            cmd.append("--full-page")
        cmd.extend(["-o", str(out_file), safe_url])
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            if proc.returncode != 0 or not out_file.exists():
                return {
                    "ok": False,
                    "engine": "blood-browser",
                    "action": act,
                    "url": safe_url,
                    "error": (proc.stderr or proc.stdout or f"exit {proc.returncode}")[:800],
                }
            raw_bytes = out_file.read_bytes()
            b64 = base64.b64encode(raw_bytes).decode("ascii") if len(raw_bytes) <= 4 * 1024 * 1024 else ""
            size_kb = round(len(raw_bytes) / 1024.0, 1)
            # Clean up temporary artifact and empty container directory immediately
            out_file.unlink(missing_ok=True)
            try:
                if BLOOD_OUT_DIR.exists() and not any(BLOOD_OUT_DIR.iterdir()):
                    BLOOD_OUT_DIR.rmdir()
            except Exception:
                pass
            return {
                "ok": True,
                "engine": "blood-browser",
                "action": act,
                "url": safe_url,
                "sizeKb": size_kb,
                "mimeType": "image/png" if act == "screenshot" else "application/pdf",
                "dataBase64": b64,
                "latencyMs": int((time.monotonic() - t0) * 1000),
                "tempCleaned": True,
            }
        except Exception as exc:
            out_file.unlink(missing_ok=True)
            return {"ok": False, "engine": "blood-browser", "action": act, "url": safe_url, "error": str(exc)}

    cmd = [b, act]
    if safe_proxy:
        cmd.extend(["--proxy", safe_proxy])
    if clean_np:
        cmd.extend(["--no-proxy", clean_np])
    if act == "markdown" and main_only:
        cmd.append("--main-only")
    elif act == "extract":
        if not spec.strip():
            return {"ok": False, "error": "La acción 'extract' requiere --spec JSON."}
        cmd.extend(["--spec", spec.strip()])
    elif act == "eval":
        if not script.strip():
            return {"ok": False, "error": "La acción 'eval' requiere --script JavaScript."}
        cmd.extend(["--script", script.strip()])
    elif act == "tables":
        cmd.extend(["--format", "json"])
    cmd.append(safe_url)

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, errors="replace")
        out_txt = (proc.stdout or "").strip()
        if proc.returncode != 0 and not out_txt:
            return {
                "ok": False,
                "engine": "blood-browser",
                "action": act,
                "url": safe_url,
                "error": (proc.stderr or f"exit {proc.returncode}")[:800],
            }
        return {
            "ok": True,
            "engine": "blood-browser",
            "action": act,
            "url": safe_url,
            "output": out_txt[:45000],
            "truncated": len(out_txt) > 45000,
            "latencyMs": int((time.monotonic() - t0) * 1000),
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "engine": "blood-browser", "action": act, "url": safe_url, "error": f"Timeout ({timeout}s)"}
    except Exception as exc:
        return {"ok": False, "engine": "blood-browser", "action": act, "url": safe_url, "error": str(exc)}


def blood_markdown(url: str, max_chars: int = 16000, main_only: bool = True, timeout: int = 20) -> str:
    """Fast helper returning clean JS-rendered Markdown using Blood Browser."""
    res = run_blood_action("markdown", url, main_only=main_only, timeout=timeout)
    if res.get("ok") and res.get("output"):
        return str(res["output"])[:max_chars]
    # Retry without --main-only if main extraction returned empty
    if main_only:
        res2 = run_blood_action("markdown", url, main_only=False, timeout=timeout)
        if res2.get("ok") and res2.get("output"):
            return str(res2["output"])[:max_chars]
    return ""


def ensure_blood_browser_skill() -> dict[str, Any]:
    """Ensure the global /blood-browser skill is installed for all bots & companies."""
    AGENTS_SKILLS_DIR.mkdir(parents=True, exist_ok=True)
    sk_dir = AGENTS_SKILLS_DIR / "skill-blood-browser"
    sk_dir.mkdir(parents=True, exist_ok=True)
    sk_file = sk_dir / "SKILL.md"
    binary = find_blood_browser() or "blood-browser"
    content = f"""---
name: blood-browser
description: Navegador headless ultra-ligero (Blood Browser v0.1.2, ~29 MB RAM, 34x menos memoria que Chromium) con ejecución JavaScript, Markdown, HTML, links, extract, screenshots, PDF, servidor CDP/WebDriver y MCP nativo para todos los agentes y empresas de ANDROMEDA OS.
category: browser-automation
---

# Blood Browser — Navegador Ultra-Ligero de ANDROMEDA OS

Úsalo invocando `/blood-browser` o `@blood-browser` (o vía herramienta MCP `andromeda_blood_browse` / conector `blood-browser`).

## Por qué usarlo
- **Sin Chromium**: un solo binario de ~26 MB (`{binary}`).
- **34x menos RAM** (~29 MB en crawls de cientos de páginas vs >1 GB en Chromium).
- Ejecuta JavaScript y devuelve **Markdown limpio**, **HTML**, **Links JSON**, **Tablas JSON/CSV**, **Extract con selector JSON**, **Eval JS**, **Screenshot PNG** y **PDF**.
- Compatible con **Playwright**, **Puppeteer** y **Selenium** vía `http://127.0.0.1:9222` (daemon CDP/HTTP).

## Endpoints del Bridge Local (`http://127.0.0.1:4849`)
- `GET /blood-browser/status` — Estado del binario, versión y daemon CDP.
- `POST /blood-browser/run` — `{{"action": "markdown|html|links|tables|extract|eval|screenshot|pdf", "url": "https://...", "mainOnly": true}}`.
- `POST /blood-browser/daemon` — `{{"action": "start|stop", "mode": "cdp|webdriver|mcp", "port": 9222}}`.

## Uso directo por CLI
```bash
{binary} markdown https://example.com --main-only
{binary} links https://example.com
{binary} extract https://example.com --spec '{{"title":"h1","body":"p"}}'
{binary} screenshot https://example.com --full-page -o page.png
{binary} pdf https://example.com -o page.pdf
{binary} serve --cdp --port 9222
```

## Conexión desde Playwright / Puppeteer / Selenium
- **Playwright**: `chromium.connectOverCDP('http://127.0.0.1:9222')`
- **Puppeteer**: `puppeteer.connect({{ browserURL: 'http://127.0.0.1:9222' }})`
- **MCP**: herramienta nativa `andromeda_blood_browse` o stdio `{binary} mcp`.
"""
    sk_file.write_text(content, encoding="utf-8")
    return {"ok": True, "skillSlug": "skill-blood-browser", "skillPath": str(sk_file)}


def get_blood_browser_status() -> dict[str, Any]:
    binary = find_blood_browser()
    running, port = is_cdp_running()
    skill_path = AGENTS_SKILLS_DIR / "skill-blood-browser" / "SKILL.md"
    mcp_registered = False
    try:
        from freefall.mcp_api_connectors import list_connectors

        conns = list_connectors().get("connectors") or []
        mcp_registered = any(c.get("slug") == "blood-browser" for c in conns)
    except Exception:
        pass
    return {
        "ok": True,
        "installed": bool(binary),
        "binaryPath": binary or "",
        "version": get_blood_browser_version(binary) if binary else "",
        "memoryFootprint": "~29 MB (34x menos RAM que Chromium)",
        "binarySize": "~26 MB (sin Chromium)",
        "cdpDaemonRunning": running,
        "cdpPort": port,
        "cdpUrl": f"http://127.0.0.1:{port}",
        "mcpRegistered": mcp_registered,
        "skillInstalled": skill_path.exists(),
        "supportedActions": sorted(ALLOWED_ACTIONS),
    }
