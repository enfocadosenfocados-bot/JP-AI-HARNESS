"""ANDROMEDA OS — MCP & REST API Connectors Hub + Native HTTP MCP Server + OpenAI-Compatible API Gateway.

Provides:
- SQLite WAL storage at ~/.andromeda/connectors.db (connectors, api_keys, connector_logs)
- Full MCP Client supporting both `mcp-stdio` (JSON-RPC 2.0 over subprocess pipes) and `mcp-http`
- REST API Connector engine with path interpolation (`{owner}`, `{repo}`), auth modes (`none|bearer|api-key|basic`)
- Claude Desktop / Cursor `{ "mcpServers": { ... } }` one-click JSON importer
- Prompt command resolver (`/mcp <slug>.<tool>` and `@<slug>`)
- Native HTTP MCP Server (`POST /mcp`, JSON-RPC 2.0, protocolVersion 2024-11-05) exposing 8 real Andromeda tools
- SHA-256 hashed API Keys (`ANDR-API-...`), OpenAI `/v1/models` & `/v1/chat/completions` (JSON + SSE), OpenAPI 3.0.3 spec
"""

from __future__ import annotations

import base64
import hashlib
import ipaddress
import socket
from urllib.parse import urljoin, urlparse
import json
import os
import re
import secrets
import sqlite3
import subprocess
import threading
import time
from collections.abc import Generator
from pathlib import Path
from typing import Any

import httpx

ANDROMEDA_DIR = Path.home() / ".andromeda"
DB_PATH = ANDROMEDA_DIR / "connectors.db"
APP_VERSION = "2.1.6"
_LOCK = threading.Lock()
_SEEDED = False


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _slugify(val: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (val or "").strip().lower()).strip("-")
    return s[:64] or "connector"


def _hash_key(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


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


def _validate_outbound_url(raw_url: str, *, allow_self_mcp: bool = False) -> str:
    u = (raw_url or "").strip()
    if not u:
        raise ValueError("URL vacía.")
    parsed = urlparse(u)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Solo se permiten URLs http:// o https:// válidas.")
    if parsed.username or parsed.password:
        raise ValueError("Credenciales embebidas en URL no permitidas.")
    host = parsed.hostname.strip().lower().rstrip(".")
    if allow_self_mcp and host in ("127.0.0.1", "localhost") and (parsed.port or 80) == 4849 and parsed.path == "/mcp":
        return u
    if (
        host in ("localhost", "0.0.0.0", "::1", "metadata.google.internal", "169.254.169.254")
        or host.endswith((".local", ".internal", ".localhost"))
    ):
        raise ValueError(f"Host bloqueado por protección SSRF: {host}")
    try:
        ip_lit = ipaddress.ip_address(host)
        if _is_blocked_ip(ip_lit):
            raise ValueError(f"IP privada/interna bloqueada por SSRF: {host}")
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
            raise ValueError(f"No se pudo resolver host '{host}': {gexc}") from gexc
        for info in infos:
            try:
                resolved = ipaddress.ip_address(info[4][0])
            except ValueError:
                continue
            if _is_blocked_ip(resolved):
                raise ValueError(f"Host '{host}' resuelve a IP privada/interna bloqueada (SSRF): {info[4][0]}")
    return u


def _safe_httpx_request(
    method: str,
    url: str,
    *,
    allow_self_mcp: bool = False,
    timeout: float = 15.0,
    **kwargs: Any,
) -> httpx.Response:
    cur = _validate_outbound_url(url, allow_self_mcp=allow_self_mcp)
    with httpx.Client(timeout=timeout, follow_redirects=False) as client:
        for _ in range(6):
            r = client.request(method, cur, **kwargs)
            if r.status_code in (301, 302, 303, 307, 308):
                loc = (r.headers.get("location") or "").strip()
                if not loc:
                    return r
                cur = _validate_outbound_url(urljoin(cur, loc), allow_self_mcp=False)
                if r.status_code == 303 and method.upper() not in ("GET", "HEAD"):
                    method = "GET"
                    kwargs.pop("json", None)
                    kwargs.pop("data", None)
                continue
            return r
    raise ValueError("Demasiadas redirecciones HTTP.")


def _conn() -> sqlite3.Connection:
    ANDROMEDA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS connectors (
            slug TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            kind TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            config_json TEXT NOT NULL DEFAULT '{}',
            tools_json TEXT NOT NULL DEFAULT '[]',
            enabled INTEGER NOT NULL DEFAULT 1,
            last_status TEXT NOT NULL DEFAULT 'untested',
            last_error TEXT NOT NULL DEFAULT '',
            last_checked_at TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS api_keys (
            key_id TEXT PRIMARY KEY,
            label TEXT NOT NULL,
            key_prefix TEXT NOT NULL,
            key_hash TEXT NOT NULL UNIQUE,
            scopes_json TEXT NOT NULL DEFAULT '["all"]',
            revoked INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            last_used_at TEXT NOT NULL DEFAULT ''
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS connector_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL,
            tool_name TEXT NOT NULL,
            ok INTEGER NOT NULL,
            latency_ms INTEGER NOT NULL,
            summary TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        )
        """
    )
    return conn


def _ensure_seeded() -> None:
    global _SEEDED
    if _SEEDED:
        return
    with _LOCK:
        if _SEEDED:
            return
        with _conn() as conn:
            cnt = int(conn.execute("SELECT COUNT(*) FROM connectors").fetchone()[0])
            if cnt == 0:
                now = _now_iso()
                seeds = [
                    (
                        "andromeda-self-mcp",
                        "ANDROMEDA OS Native MCP Server",
                        "mcp-http",
                        "Conector HTTP MCP nativo de ANDROMEDA OS (8 herramientas: bots, skills, modelos, chat, guía, conectores, swarm).",
                        json.dumps({"url": "http://127.0.0.1:4849/mcp", "headers": {}}),
                        "[]",
                        1,
                        "ready",
                        "",
                        "",
                        now,
                        now,
                    ),
                    (
                        "github-public-api",
                        "GitHub REST API Pública",
                        "rest-api",
                        "Consulta repositorios y releases reales de GitHub vía REST API.",
                        json.dumps({
                            "baseUrl": "https://api.github.com",
                            "authType": "none",
                            "headers": {"Accept": "application/vnd.github+json", "User-Agent": "andromeda-os"},
                            "endpoints": [
                                {"name": "get_repo", "method": "GET", "path": "/repos/{owner}/{repo}", "description": "Información de un repositorio"},
                                {"name": "list_releases", "method": "GET", "path": "/repos/{owner}/{repo}/releases", "description": "Listar releases publicados"},
                            ],
                        }),
                        json.dumps([
                            {"name": "get_repo", "description": "GET /repos/{owner}/{repo}"},
                            {"name": "list_releases", "description": "GET /repos/{owner}/{repo}/releases"},
                        ]),
                        1,
                        "ready",
                        "",
                        "",
                        now,
                        now,
                    ),
                ]
                conn.executemany(
                    """
                    INSERT OR IGNORE INTO connectors
                    (slug, name, kind, description, config_json, tools_json, enabled, last_status, last_error, last_checked_at, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    seeds,
                )
                conn.commit()
        _SEEDED = True




def ensure_blood_browser_connector() -> dict[str, Any]:
    """Ensure the ultra-light Blood Browser MCP stdio connector exists in SQLite (idempotent)."""
    from freefall.blood_browser_engine import ensure_blood_browser_skill, find_blood_browser

    binary = find_blood_browser() or "blood-browser"
    now = _now_iso()
    with _LOCK:
        with _conn() as conn:
            conn.execute(
                """
                INSERT INTO connectors
                (slug, name, kind, description, config_json, tools_json, enabled, last_status, last_error, last_checked_at, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(slug) DO UPDATE SET
                    config_json=excluded.config_json,
                    enabled=1,
                    last_status='ready',
                    updated_at=excluded.updated_at
                """,
                (
                    "blood-browser",
                    "Blood Browser (Agent Headless Browser)",
                    "mcp-stdio",
                    "Navegador headless ultra-ligero (~26 MB sin Chromium, 34x menos RAM): Markdown, HTML, links, extract, eval, screenshot, PDF y MCP nativo para todos los bots.",
                    json.dumps({"command": binary, "args": ["mcp"], "env": {}}),
                    json.dumps([
                        {"name": "goto", "description": "Open an absolute HTTP(S) URL in the current tab"},
                        {"name": "search", "description": "Navigate to web search results"},
                        {"name": "markdown", "description": "Read the rendered page or CSS subtree as Markdown"},
                        {"name": "html", "description": "Read serialized live HTML"},
                        {"name": "extract", "description": "Apply a field schema and return structured JSON data"},
                        {"name": "evaluate", "description": "Evaluate page JavaScript and return JSON"},
                    ]),
                    1,
                    "ready",
                    "",
                    now,
                    now,
                    now,
                ),
            )
            conn.commit()
    sk = ensure_blood_browser_skill()
    return {"ok": True, "slug": "blood-browser", "command": binary, "skill": sk}


def _log_call(slug: str, tool_name: str, ok: bool, latency_ms: int, summary: str) -> None:
    with _LOCK:
        try:
            with _conn() as conn:
                conn.execute(
                    "INSERT INTO connector_logs (slug, tool_name, ok, latency_ms, summary, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (slug, tool_name, 1 if ok else 0, int(latency_ms), (summary or "")[:400], _now_iso()),
                )
                conn.execute("DELETE FROM connector_logs WHERE id NOT IN (SELECT id FROM connector_logs ORDER BY id DESC LIMIT 200)")
                conn.commit()
        except Exception:
            pass


def _row_to_connector(row: sqlite3.Row) -> dict[str, Any]:
    try:
        cfg = json.loads(row["config_json"] or "{}")
    except Exception:
        cfg = {}
    try:
        tools = json.loads(row["tools_json"] or "[]")
    except Exception:
        tools = []
    # Redact secrets when returning config to UI
    safe_cfg = dict(cfg)
    if safe_cfg.get("authToken"):
        safe_cfg["authTokenSet"] = True
        safe_cfg["authToken"] = "***"
    if safe_cfg.get("apiKeyValue"):
        safe_cfg["apiKeySet"] = True
        safe_cfg["apiKeyValue"] = "***"
    if safe_cfg.get("password"):
        safe_cfg["password"] = "***"
    return {
        "slug": row["slug"],
        "name": row["name"],
        "kind": row["kind"],
        "description": row["description"],
        "config": safe_cfg,
        "tools": tools,
        "toolsCount": len(tools),
        "enabled": bool(row["enabled"]),
        "lastStatus": row["last_status"],
        "lastError": row["last_error"],
        "lastCheckedAt": row["last_checked_at"],
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
        "mentionTag": f"@{row['slug']}",
    }


def _get_raw_connector(slug: str) -> dict[str, Any] | None:
    _ensure_seeded()
    with _LOCK:
        with _conn() as conn:
            row = conn.execute("SELECT * FROM connectors WHERE slug=?", (slug,)).fetchone()
            if not row:
                return None
            return {
                "slug": row["slug"],
                "name": row["name"],
                "kind": row["kind"],
                "description": row["description"],
                "config": json.loads(row["config_json"] or "{}"),
                "tools": json.loads(row["tools_json"] or "[]"),
                "enabled": bool(row["enabled"]),
            }


def list_connectors() -> dict[str, Any]:
    _ensure_seeded()
    with _LOCK:
        with _conn() as conn:
            rows = conn.execute("SELECT * FROM connectors ORDER BY kind, name").fetchall()
            items = [_row_to_connector(r) for r in rows]
    return {
        "ok": True,
        "count": len(items),
        "mcpCount": sum(1 for x in items if x["kind"].startswith("mcp")),
        "apiCount": sum(1 for x in items if x["kind"] == "rest-api"),
        "connectors": items,
    }


def register_connector(payload: dict[str, Any]) -> dict[str, Any]:
    _ensure_seeded()
    name = str(payload.get("name") or payload.get("slug") or "").strip()
    if not name:
        return {"ok": False, "error": "El nombre del conector es obligatorio."}
    slug = _slugify(str(payload.get("slug") or name))
    kind = str(payload.get("kind") or "mcp-http").strip().lower()
    if kind not in ("mcp-stdio", "mcp-http", "rest-api"):
        return {"ok": False, "error": f"Tipo inválido: {kind} (usa mcp-stdio, mcp-http o rest-api)."}
    desc = str(payload.get("description") or "").strip()
    cfg = payload.get("config") if isinstance(payload.get("config"), dict) else {}
    # Allow flat payload fields for ease of API use
    if kind == "mcp-stdio" and not cfg.get("command") and payload.get("command"):
        cfg = {
            "command": str(payload.get("command")),
            "args": payload.get("args") if isinstance(payload.get("args"), list) else [],
            "env": payload.get("env") if isinstance(payload.get("env"), dict) else {},
        }
    elif kind == "mcp-http" and not cfg.get("url") and payload.get("url"):
        cfg = {
            "url": str(payload.get("url")).strip(),
            "headers": payload.get("headers") if isinstance(payload.get("headers"), dict) else {},
        }
    elif kind == "rest-api" and not cfg.get("baseUrl") and payload.get("baseUrl"):
        cfg = {
            "baseUrl": str(payload.get("baseUrl")).strip().rstrip("/"),
            "authType": str(payload.get("authType") or "none"),
            "authToken": str(payload.get("authToken") or ""),
            "apiKeyHeader": str(payload.get("apiKeyHeader") or "X-API-Key"),
            "apiKeyValue": str(payload.get("apiKeyValue") or ""),
            "headers": payload.get("headers") if isinstance(payload.get("headers"), dict) else {},
            "endpoints": payload.get("endpoints") if isinstance(payload.get("endpoints"), list) else [],
        }

    if kind == "mcp-http":
        raw_u = str(cfg.get("url") or "").strip()
        if raw_u:
            try:
                cfg["url"] = _validate_outbound_url(raw_u, allow_self_mcp=(slug == "andromeda-self-mcp"))
            except ValueError as exc:
                return {"ok": False, "statusCode": 400, "error": str(exc)}
    elif kind == "rest-api":
        raw_b = str(cfg.get("baseUrl") or "").strip()
        if raw_b:
            try:
                cfg["baseUrl"] = _validate_outbound_url(raw_b).rstrip("/")
            except ValueError as exc:
                return {"ok": False, "statusCode": 400, "error": str(exc)}

    tools = []
    if kind == "rest-api" and isinstance(cfg.get("endpoints"), list):
        tools = [
            {"name": str(ep.get("name")), "description": f"{ep.get('method', 'GET')} {ep.get('path', '/')}"}
            for ep in cfg["endpoints"]
            if isinstance(ep, dict) and ep.get("name")
        ]

    now = _now_iso()
    with _LOCK:
        with _conn() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO connectors
                (slug, name, kind, description, config_json, tools_json, enabled, last_status, last_error, last_checked_at, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'untested', '', '', COALESCE((SELECT created_at FROM connectors WHERE slug=?), ?), ?)
                """,
                (
                    slug,
                    name,
                    kind,
                    desc,
                    json.dumps(cfg, ensure_ascii=False),
                    json.dumps(tools, ensure_ascii=False),
                    1 if payload.get("enabled", True) else 0,
                    slug,
                    now,
                    now,
                ),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM connectors WHERE slug=?", (slug,)).fetchone()
    return {"ok": True, "connector": _row_to_connector(row)}


def delete_connector(slug: str) -> dict[str, Any]:
    _ensure_seeded()
    clean = _slugify(slug)
    with _LOCK:
        with _conn() as conn:
            cur = conn.execute("DELETE FROM connectors WHERE slug=?", (clean,))
            conn.commit()
    return {"ok": True, "slug": clean, "deleted": cur.rowcount > 0}


def import_claude_mcp_json(raw_json: str | dict[str, Any]) -> dict[str, Any]:
    """Import standard Claude Desktop / Cursor `{ "mcpServers": { ... } }` configuration."""
    try:
        parsed = raw_json if isinstance(raw_json, dict) else json.loads(str(raw_json))
    except Exception as exc:
        return {"ok": False, "error": f"JSON inválido: {exc}"}

    servers = parsed.get("mcpServers") if isinstance(parsed, dict) and isinstance(parsed.get("mcpServers"), dict) else parsed
    if not isinstance(servers, dict) or not servers:
        return {"ok": False, "error": "El JSON debe contener un objeto 'mcpServers' con al menos un servidor."}

    imported = []
    for key, spec in servers.items():
        if not isinstance(spec, dict):
            continue
        slug = _slugify(str(key))
        if spec.get("url"):
            res = register_connector({
                "slug": slug,
                "name": str(key),
                "kind": "mcp-http",
                "description": f"Importado de configuración MCP ({spec.get('url')})",
                "config": {"url": str(spec["url"]), "headers": spec.get("headers") if isinstance(spec.get("headers"), dict) else {}},
            })
        elif spec.get("command"):
            res = register_connector({
                "slug": slug,
                "name": str(key),
                "kind": "mcp-stdio",
                "description": f"Importado de configuración MCP ({spec.get('command')})",
                "config": {
                    "command": str(spec["command"]),
                    "args": spec.get("args") if isinstance(spec.get("args"), list) else [],
                    "env": spec.get("env") if isinstance(spec.get("env"), dict) else {},
                },
            })
        else:
            continue
        if res.get("ok"):
            imported.append(res["connector"])
    return {"ok": True, "importedCount": len(imported), "imported": imported}


def get_connector_logs(limit: int = 40) -> dict[str, Any]:
    _ensure_seeded()
    with _LOCK:
        with _conn() as conn:
            rows = conn.execute(
                "SELECT id, slug, tool_name, ok, latency_ms, summary, created_at FROM connector_logs ORDER BY id DESC LIMIT ?",
                (max(1, min(200, int(limit or 40))),),
            ).fetchall()
    return {"ok": True, "logs": [dict(r) for r in rows]}


# ---------------------------------------------------------------------------
# MCP Client Transports (stdio JSON-RPC 2.0 & HTTP JSON-RPC 2.0)
# ---------------------------------------------------------------------------
def _stdio_rpc_session(cfg: dict[str, Any], requests_list: list[dict[str, Any]], timeout: float = 15.0) -> list[dict[str, Any]]:
    cmd = str(cfg.get("command") or "").strip()
    if not cmd:
        raise ValueError("Falta 'command' en conector mcp-stdio.")
    args = [str(a) for a in (cfg.get("args") or [])]
    env = dict(os.environ)
    for k, v in (cfg.get("env") or {}).items():
        env[str(k)] = str(v)

    proc = subprocess.Popen(
        [cmd] + args,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        env=env,
        bufsize=1,
    )
    responses: list[dict[str, Any]] = []
    try:
        assert proc.stdin is not None and proc.stdout is not None
        for msg in requests_list:
            proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
            proc.stdin.flush()
            if "id" not in msg:
                continue
            want_id = msg["id"]
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                line = proc.stdout.readline()
                if not line:
                    err_txt = (proc.stderr.read() if proc.stderr else "")[:400]
                    raise RuntimeError(f"Servidor MCP stdio cerró stdout. {err_txt}")
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                if obj.get("id") == want_id:
                    responses.append(obj)
                    break
            else:
                raise TimeoutError(f"Timeout esperando respuesta MCP id={want_id}")
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=2)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
    return responses


def _http_rpc_call(
    cfg: dict[str, Any],
    payload: dict[str, Any],
    timeout: float = 20.0,
    *,
    allow_self_mcp: bool = False,
) -> dict[str, Any]:
    url = str(cfg.get("url") or "").strip()
    if not url:
        raise ValueError("Falta 'url' en conector mcp-http.")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    for k, v in (cfg.get("headers") or {}).items():
        headers[str(k)] = str(v)
    if allow_self_mcp and not headers.get("Authorization"):
        p = urlparse(url)
        if (p.hostname or "").lower() in ("127.0.0.1", "localhost") and (p.port or 80) == 4849 and p.path == "/mcp":
            return handle_mcp_jsonrpc(payload)
    r = _safe_httpx_request("POST", url, allow_self_mcp=allow_self_mcp, timeout=timeout, headers=headers, json=payload)
    r.raise_for_status()
    return r.json() if r.content else {}


def _build_rest_headers(cfg: dict[str, Any]) -> dict[str, str]:
    headers: dict[str, str] = {"Accept": "application/json"}
    for k, v in (cfg.get("headers") or {}).items():
        headers[str(k)] = str(v)
    auth_type = str(cfg.get("authType") or "none").lower()
    if auth_type == "bearer" and cfg.get("authToken"):
        headers["Authorization"] = f"Bearer {cfg['authToken']}"
    elif auth_type == "api-key" and cfg.get("apiKeyValue"):
        headers[str(cfg.get("apiKeyHeader") or "X-API-Key")] = str(cfg["apiKeyValue"])
    elif auth_type == "basic" and cfg.get("username"):
        raw = f"{cfg.get('username')}:{cfg.get('password', '')}".encode("utf-8")
        headers["Authorization"] = "Basic " + base64.b64encode(raw).decode("ascii")
    return headers


def test_and_discover_connector(slug: str) -> dict[str, Any]:
    raw = _get_raw_connector(_slugify(slug))
    if not raw:
        return {"ok": False, "error": f"Conector '{slug}' no encontrado."}
    kind = raw["kind"]
    cfg = raw["config"]
    t0 = time.monotonic()
    tools: list[dict[str, Any]] = []
    server_info: dict[str, Any] = {}
    status_str = "online"
    err_str = ""

    try:
        if kind == "mcp-stdio":
            resps = _stdio_rpc_session(
                cfg,
                [
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "initialize",
                        "params": {
                            "protocolVersion": "2024-11-05",
                            "capabilities": {},
                            "clientInfo": {"name": "andromeda-os", "version": APP_VERSION},
                        },
                    },
                    {"jsonrpc": "2.0", "method": "notifications/initialized"},
                    {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                ],
                timeout=15.0,
            )
            init_r = next((x for x in resps if x.get("id") == 1), {})
            list_r = next((x for x in resps if x.get("id") == 2), {})
            server_info = (init_r.get("result") or {}).get("serverInfo") or {}
            tools = list((list_r.get("result") or {}).get("tools") or [])
        elif kind == "mcp-http":
            is_self = raw["slug"] == "andromeda-self-mcp"
            init_r = _http_rpc_call(
                cfg,
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "andromeda-os", "version": APP_VERSION},
                    },
                },
                allow_self_mcp=is_self,
            )
            list_r = _http_rpc_call(
                cfg,
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                allow_self_mcp=is_self,
            )
            server_info = (init_r.get("result") or {}).get("serverInfo") or {}
            tools = list((list_r.get("result") or {}).get("tools") or [])
        else:
            base_url = str(cfg.get("baseUrl") or "").strip()
            if not base_url:
                raise ValueError("Falta 'baseUrl' en conector rest-api.")
            headers = _build_rest_headers(cfg)
            r = _safe_httpx_request("GET", base_url, timeout=12.0, headers=headers)
            server_info = {"httpStatus": r.status_code, "baseUrl": base_url}
            tools = [
                {"name": str(ep.get("name")), "description": f"{ep.get('method', 'GET')} {ep.get('path', '/')}"}
                for ep in (cfg.get("endpoints") or [])
                if isinstance(ep, dict) and ep.get("name")
            ]
            if r.status_code >= 500:
                status_str = "error"
                err_str = f"HTTP {r.status_code}"
    except Exception as exc:
        status_str = "error"
        err_str = str(exc)

    ms = int((time.monotonic() - t0) * 1000)
    now = _now_iso()
    with _LOCK:
        with _conn() as conn:
            conn.execute(
                "UPDATE connectors SET tools_json=?, last_status=?, last_error=?, last_checked_at=?, updated_at=? WHERE slug=?",
                (json.dumps(tools, ensure_ascii=False), status_str, err_str[:400], now, now, raw["slug"]),
            )
            conn.commit()
    ok = status_str == "online"
    _log_call(raw["slug"], "_discover", ok, ms, f"{len(tools)} tools" if ok else err_str)
    return {
        "ok": ok,
        "slug": raw["slug"],
        "kind": kind,
        "status": status_str,
        "serverInfo": server_info,
        "tools": tools,
        "toolsCount": len(tools),
        "latencyMs": ms,
        "error": err_str or None,
    }


def call_connector_tool(slug: str, tool_name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    raw = _get_raw_connector(_slugify(slug))
    if not raw:
        return {"ok": False, "error": f"Conector '{slug}' no encontrado."}
    args = arguments if isinstance(arguments, dict) else {}
    t0 = time.monotonic()
    try:
        if raw["kind"] == "mcp-stdio":
            resps = _stdio_rpc_session(
                raw["config"],
                [
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "initialize",
                        "params": {
                            "protocolVersion": "2024-11-05",
                            "capabilities": {},
                            "clientInfo": {"name": "andromeda-os", "version": APP_VERSION},
                        },
                    },
                    {"jsonrpc": "2.0", "method": "notifications/initialized"},
                    {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "tools/call",
                        "params": {"name": tool_name, "arguments": args},
                    },
                ],
                timeout=30.0,
            )
            call_r = next((x for x in resps if x.get("id") == 2), {})
            if call_r.get("error"):
                raise RuntimeError(str(call_r["error"]))
            ms = int((time.monotonic() - t0) * 1000)
            result = call_r.get("result")
            _log_call(raw["slug"], tool_name, True, ms, json.dumps(result, ensure_ascii=False)[:250])
            return {"ok": True, "slug": raw["slug"], "tool": tool_name, "latencyMs": ms, "result": result}

        if raw["kind"] == "mcp-http":
            call_r = _http_rpc_call(
                raw["config"],
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": tool_name, "arguments": args},
                },
                timeout=35.0,
                allow_self_mcp=(raw["slug"] == "andromeda-self-mcp"),
            )
            if call_r.get("error"):
                raise RuntimeError(str(call_r["error"]))
            ms = int((time.monotonic() - t0) * 1000)
            result = call_r.get("result")
            _log_call(raw["slug"], tool_name, True, ms, json.dumps(result, ensure_ascii=False)[:250])
            return {"ok": True, "slug": raw["slug"], "tool": tool_name, "latencyMs": ms, "result": result}

        # REST API connector
        cfg = raw["config"]
        base_url = str(cfg.get("baseUrl") or "").rstrip("/")
        eps = cfg.get("endpoints") or []
        ep = next((e for e in eps if isinstance(e, dict) and e.get("name") == tool_name), None)
        if not ep:
            raise ValueError(f"Endpoint '{tool_name}' no definido en '{raw['slug']}'.")
        method = str(ep.get("method") or "GET").upper()
        path = str(ep.get("path") or "/")
        remaining = dict(args)
        for m in re.findall(r"\{([a-zA-Z0-9_]+)\}", path):
            if m in remaining:
                path = path.replace("{" + m + "}", str(remaining.pop(m)))
        url = base_url + (path if path.startswith("/") else "/" + path)
        headers = _build_rest_headers(cfg)
        if method in ("GET", "DELETE"):
            r = _safe_httpx_request(method, url, timeout=20.0, headers=headers, params=remaining or None)
        else:
            r = _safe_httpx_request(method, url, timeout=20.0, headers=headers, json=remaining or {})
        ms = int((time.monotonic() - t0) * 1000)
        try:
            data: Any = r.json()
        except Exception:
            data = r.text[:4000]
        ok = 200 <= r.status_code < 400
        _log_call(raw["slug"], tool_name, ok, ms, f"HTTP {r.status_code}")
        return {"ok": ok, "slug": raw["slug"], "tool": tool_name, "statusCode": r.status_code, "latencyMs": ms, "data": data}
    except Exception as exc:
        ms = int((time.monotonic() - t0) * 1000)
        _log_call(raw["slug"], tool_name, False, ms, str(exc))
        return {"ok": False, "slug": raw["slug"], "tool": tool_name, "latencyMs": ms, "error": str(exc)}


def resolve_connector_commands(text: str) -> list[dict[str, Any]]:
    _ensure_seeded()
    low = (text or "").lower()
    matched = []
    for c in list_connectors().get("connectors", []):
        slug = c["slug"]
        if f"@{slug}" in low or f"/mcp {slug}" in low or f"/{slug}" in low:
            matched.append({"slug": slug, "name": c["name"], "kind": c["kind"], "toolsCount": c["toolsCount"]})
    return matched


# ---------------------------------------------------------------------------
# API Keys Management (SHA-256 hashed at rest)
# ---------------------------------------------------------------------------
def create_api_key(label: str = "External Client", scopes: list[str] | None = None) -> dict[str, Any]:
    _ensure_seeded()
    clean_label = (label or "External Client").strip()[:80]
    raw_secret = f"ANDR-API-{secrets.token_urlsafe(24)}"
    key_id = f"k_{secrets.token_hex(6)}"
    prefix = raw_secret[:15] + "..."
    key_hash = _hash_key(raw_secret)
    sc = scopes if isinstance(scopes, list) and scopes else ["all"]
    now = _now_iso()
    with _LOCK:
        with _conn() as conn:
            conn.execute(
                "INSERT INTO api_keys (key_id, label, key_prefix, key_hash, scopes_json, revoked, created_at) VALUES (?, ?, ?, ?, ?, 0, ?)",
                (key_id, clean_label, prefix, key_hash, json.dumps(sc), now),
            )
            conn.commit()
    return {
        "ok": True,
        "keyId": key_id,
        "label": clean_label,
        "apiKey": raw_secret,
        "keyPrefix": prefix,
        "scopes": sc,
        "createdAt": now,
    }


def list_api_keys() -> dict[str, Any]:
    _ensure_seeded()
    with _LOCK:
        with _conn() as conn:
            rows = conn.execute(
                "SELECT key_id, label, key_prefix, scopes_json, revoked, created_at, last_used_at FROM api_keys ORDER BY created_at DESC"
            ).fetchall()
    return {
        "ok": True,
        "keys": [
            {
                "keyId": r["key_id"],
                "label": r["label"],
                "keyPrefix": r["key_prefix"],
                "scopes": json.loads(r["scopes_json"] or '["all"]'),
                "revoked": bool(r["revoked"]),
                "createdAt": r["created_at"],
                "lastUsedAt": r["last_used_at"],
            }
            for r in rows
        ],
    }


def revoke_api_key(key_id: str) -> dict[str, Any]:
    _ensure_seeded()
    with _LOCK:
        with _conn() as conn:
            cur = conn.execute("UPDATE api_keys SET revoked=1 WHERE key_id=?", (str(key_id).strip(),))
            conn.commit()
    return {"ok": True, "keyId": key_id, "revoked": cur.rowcount > 0}


def delete_api_key(key_id: str) -> dict[str, Any]:
    _ensure_seeded()
    with _LOCK:
        with _conn() as conn:
            cur = conn.execute("DELETE FROM api_keys WHERE key_id=?", (str(key_id).strip(),))
            conn.commit()
    return {"ok": True, "keyId": key_id, "deleted": cur.rowcount > 0}


def verify_bearer_token(auth_header: str) -> dict[str, Any]:
    """Validate Authorization: Bearer ANDR-API-... header (fail-closed when empty)."""
    _ensure_seeded()
    hdr = (auth_header or "").strip()
    if not hdr:
        with _LOCK:
            with _conn() as conn:
                active = int(conn.execute("SELECT COUNT(*) FROM api_keys WHERE revoked=0").fetchone()[0])
        if active > 0:
            return {"ok": False, "error": "API Key requerida (usa Authorization: Bearer <ANDR-API-...>)."}
        return {"ok": False, "error": "No hay API Key configurada. Crea una en MCP & APIs y envíala en Authorization: Bearer <ANDR-API-...>."}
    if not hdr.lower().startswith("bearer "):
        return {"ok": False, "error": "Formato Authorization inválido (usa Bearer <ANDR-API-...>)."}
    token = hdr[7:].strip()
    if not token:
        return {"ok": False, "error": "Token Bearer vacío."}
    thash = _hash_key(token)
    with _LOCK:
        with _conn() as conn:
            row = conn.execute("SELECT key_id, revoked FROM api_keys WHERE key_hash=?", (thash,)).fetchone()
            if not row or int(row["revoked"]) == 1:
                return {"ok": False, "error": "API Key inválida o revocada."}
            conn.execute("UPDATE api_keys SET last_used_at=? WHERE key_id=?", (_now_iso(), row["key_id"]))
            conn.commit()
            return {"ok": True, "mode": "api-key", "keyId": row["key_id"]}


# ---------------------------------------------------------------------------
# Native HTTP MCP Server (JSON-RPC 2.0) — 8 real Andromeda tools
# ---------------------------------------------------------------------------
ANDROMEDA_MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "andromeda_list_bots",
        "description": "Lista todos los bots locales de ANDROMEDA OS.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "andromeda_list_skills",
        "description": "Lista las skills y plugins instalados en el Hub de ANDROMEDA OS.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "andromeda_list_models",
        "description": "Lista modelos disponibles (freellmapi/auto-free, Ollama local, DeepSeek, OpenRouter).",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "andromeda_chat",
        "description": "Envía un prompt al router inteligente de ANDROMEDA OS (con caché semántico y keep_alive).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Mensaje para el modelo"},
                "model": {"type": "string", "description": "Modelo opcional (ej. freellmapi/auto-free, ollama/huihui_ai/qwen2.5-abliterate:3b)"},
            },
            "required": ["prompt"],
        },
    },
    {
        "name": "andromeda_guide",
        "description": "Consulta al Guía Maestro Autónomo de ANDROMEDA OS.",
        "inputSchema": {
            "type": "object",
            "properties": {"message": {"type": "string", "description": "Pregunta o meta"}},
            "required": ["message"],
        },
    },
    {
        "name": "andromeda_list_connectors",
        "description": "Lista todos los conectores MCP y REST API registrados en ANDROMEDA OS.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "andromeda_call_connector",
        "description": "Ejecuta una herramienta de cualquier conector MCP o endpoint REST API registrado.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string"},
                "tool": {"type": "string"},
                "arguments": {"type": "object"},
            },
            "required": ["slug", "tool"],
        },
    },
    {
        "name": "andromeda_blood_browse",
        "description": "Navega y extrae contenido (markdown, html, links, tables, extract) con Blood Browser (~29 MB RAM, ejecuta JS sin Chromium).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL https:// a consultar"},
                "action": {"type": "string", "enum": ["markdown", "html", "text", "links", "metadata", "tables", "extract"], "default": "markdown"},
                "spec": {"type": "string", "description": "JSON selector spec cuando action='extract'"},
                "mainOnly": {"type": "boolean", "default": True},
            },
            "required": ["url"],
        },
    },
    {
        "name": "andromeda_swarm_status",
        "description": "Consulta el estado de la cola paralela persistente multi-agente (SQLite WAL).",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "andromeda_marketplace_discover",
        "description": "Descubre e inspecciona activos certificados del Marketplace Human + A2A de ANDROMEDA OS (skill, plugin, super_company, bot, cybersecurity, research_lab, playbook) con score SAST, guía paso a paso y triggers / y @.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string", "description": "Opcional: slug exacto para obtener detalle completo, guía paso a paso y A2A Agent Card"},
                "asset_type": {"type": "string", "enum": ["", "skill", "plugin", "super_company", "bot", "cybersecurity", "research_lab", "playbook"]},
                "category": {"type": "string"},
                "pricing": {"type": "string", "enum": ["", "free", "paid", "installed"]},
                "q": {"type": "string", "description": "Búsqueda por texto"},
                "sort": {"type": "string", "enum": ["featured", "installs", "rating", "newest"]},
                "buyer_email": {"type": "string"},
            },
        },
    },
    {
        "name": "andromeda_marketplace_install",
        "description": "Instala (o desinstala / solicita checkout HITL) un activo certificado del Marketplace de ANDROMEDA OS verificando SHA-256 y firma digital; nunca evade pagos (devuelve 403 + checkoutUrl si es de pago sin licencia).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string", "description": "Slug del activo certificado a instalar"},
                "action": {"type": "string", "enum": ["install", "installed", "uninstall", "checkout"], "default": "install"},
                "download_token": {"type": "string", "description": "Token de descarga de compra verificada (opcional)"},
                "buyer_email": {"type": "string", "description": "Email del comprador para validar entitlement o generar checkout"},
                "buyer_name": {"type": "string"},
                "license_key": {"type": "string", "description": "Licencia ANDR-... opcional"},
            },
            "required": ["slug"],
        },
    },
    {
        "name": "andromeda_app_factory",
        "description": "Radar global de apps, arbitraje cross-market, minería de foros, plan financiero $/mes, Andromeda Open APIs y scaffold multi-plataforma.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["sources", "radar", "arbitrage", "forums", "revenue_plan", "open_apis", "projects", "scaffold"]},
                "niche": {"type": "string"},
                "monthlyGoalUsd": {"type": "number"},
                "name": {"type": "string"},
                "stack": {"type": "string", "enum": ["expo_rn", "andromeda_ios_native", "flutter", "pwa_web"]},
            },
        },
    },
    {
        "name": "andromeda_outcome_engine",
        "description": "Andromeda Outcome Engine: gestiona metas de negocio ($/mes MRR), registra experimentos y planifica el próximo sprint.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["list", "create", "experiment", "next_sprint"]},
                "outcomeId": {"type": "string"},
                "title": {"type": "string"},
                "targetValue": {"type": "number"},
            },
        },
    },
]


def _execute_andromeda_mcp_tool(name: str, args: dict[str, Any]) -> Any:
    if name == "andromeda_list_bots":
        from freefall.bot_factory import list_local_orca_bots

        return {"bots": list_local_orca_bots()}
    if name == "andromeda_list_skills":
        from freefall.plugins_skills_hub import list_hub_items

        return list_hub_items()
    if name == "andromeda_list_models":
        from freefall.model_router_catalog import get_models_catalog

        return get_models_catalog()
    if name == "andromeda_chat":
        from freefall.model_router_catalog import call_llm_with_model

        provider, reply = call_llm_with_model(
            "Responde en español de forma clara y directa.",
            str(args.get("prompt") or ""),
            model_id=str(args.get("model") or "freellmapi/auto-free"),
        )
        return {"providerUsed": provider, "reply": reply}
    if name == "andromeda_guide":
        from freefall.andromeda_guide import guide_chat

        return guide_chat(str(args.get("message") or ""))
    if name == "andromeda_list_connectors":
        return list_connectors()
    if name == "andromeda_call_connector":
        return call_connector_tool(
            str(args.get("slug") or ""),
            str(args.get("tool") or ""),
            args.get("arguments") if isinstance(args.get("arguments"), dict) else {},
        )
    if name == "andromeda_blood_browse":
        from freefall.blood_browser_engine import run_blood_action

        return run_blood_action(
            action=str(args.get("action") or "markdown"),
            url=str(args.get("url") or ""),
            spec=str(args.get("spec") or ""),
            main_only=bool(args.get("mainOnly", True)),
        )
    if name == "andromeda_swarm_status":
        from freefall.persistent_swarm_queue import get_swarm_queue_status

        return get_swarm_queue_status()
    if name == "andromeda_marketplace_discover":
        from freefall.marketplace_client import a2a_marketplace_action

        act = "detail" if str(args.get("slug") or "").strip() else "discover"
        return a2a_marketplace_action(act, args)
    if name == "andromeda_marketplace_install":
        from freefall.marketplace_client import a2a_marketplace_action

        act = str(args.get("action") or "install").strip().lower()
        return a2a_marketplace_action(act, args)
    if name == "andromeda_app_factory":
        from freefall.andromeda_guide import execute_tool_by_name
        return execute_tool_by_name("app_factory", args)
    if name == "andromeda_outcome_engine":
        from freefall.andromeda_guide import execute_tool_by_name
        return execute_tool_by_name("outcome_engine", args)
    raise ValueError(f"Tool MCP desconocida: {name}")


def handle_mcp_jsonrpc(body: dict[str, Any]) -> dict[str, Any]:
    """Process a JSON-RPC 2.0 MCP request."""
    req_id = body.get("id")
    method = str(body.get("method") or "")
    params = body.get("params") if isinstance(body.get("params"), dict) else {}

    if method == "notifications/initialized":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "andromeda-os", "version": APP_VERSION},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": ANDROMEDA_MCP_TOOLS}}
    if method == "tools/call":
        tname = str(params.get("name") or "")
        targs = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        try:
            out = _execute_andromeda_mcp_tool(tname, targs)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, default=str)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)}],
                    "isError": True,
                },
            }
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


# ---------------------------------------------------------------------------
# OpenAI-Compatible API Gateway (`/v1/models`, `/v1/chat/completions`) + OpenAPI 3.0.3
# ---------------------------------------------------------------------------
def openai_list_models() -> dict[str, Any]:
    from freefall.model_router_catalog import get_models_catalog

    cat = get_models_catalog()
    now_ts = int(time.time())
    return {
        "object": "list",
        "data": [
            {
                "id": m["id"],
                "object": "model",
                "created": now_ts,
                "owned_by": m.get("provider", "andromeda"),
            }
            for m in cat.get("models", [])
        ],
    }


def openai_chat_completions(body: dict[str, Any]) -> dict[str, Any]:
    from freefall.model_router_catalog import call_llm_with_model

    model_id = str(body.get("model") or "freellmapi/auto-free")
    msgs = body.get("messages") if isinstance(body.get("messages"), list) else []
    sys_parts = [str(m.get("content") or "") for m in msgs if isinstance(m, dict) and m.get("role") == "system"]
    usr_parts = [str(m.get("content") or "") for m in msgs if isinstance(m, dict) and m.get("role") != "system"]
    sys_prompt = "\n".join(sys_parts).strip() or "Eres ANDROMEDA OS, un asistente autónomo."
    usr_prompt = "\n".join(usr_parts).strip() or "Hola"
    max_tokens = body.get("max_tokens")
    temp = float(body.get("temperature", 0.35))
    provider_used, reply = call_llm_with_model(
        sys_prompt,
        usr_prompt,
        model_id=model_id,
        temperature=temp,
        max_tokens=int(max_tokens) if max_tokens else None,
    )
    return {
        "id": f"chatcmpl-{secrets.token_hex(8)}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": provider_used or model_id,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": reply},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": len(usr_prompt) // 4, "completion_tokens": len(reply) // 4, "total_tokens": (len(usr_prompt) + len(reply)) // 4},
    }


def openai_chat_completions_stream(body: dict[str, Any]) -> Generator[dict[str, Any], None, None]:
    from freefall.model_router_catalog import stream_llm_with_model

    cid = f"chatcmpl-{secrets.token_hex(8)}"
    created = int(time.time())
    model_id = str(body.get("model") or "freellmapi/auto-free")
    msgs = body.get("messages") if isinstance(body.get("messages"), list) else []
    sys_parts = [str(m.get("content") or "") for m in msgs if isinstance(m, dict) and m.get("role") == "system"]
    usr_parts = [str(m.get("content") or "") for m in msgs if isinstance(m, dict) and m.get("role") != "system"]
    sys_prompt = "\n".join(sys_parts).strip() or "Eres ANDROMEDA OS, un asistente autónomo."
    usr_prompt = "\n".join(usr_parts).strip() or "Hola"
    max_tokens = body.get("max_tokens")
    temp = float(body.get("temperature", 0.35))

    for ev in stream_llm_with_model(
        sys_prompt,
        usr_prompt,
        model_id=model_id,
        temperature=temp,
        max_tokens=int(max_tokens) if max_tokens else None,
    ):
        if ev.get("type") == "token" and ev.get("delta"):
            yield {
                "id": cid,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model_id,
                "choices": [{"index": 0, "delta": {"content": ev["delta"]}, "finish_reason": None}],
            }
        elif ev.get("type") == "done":
            yield {
                "id": cid,
                "object": "chat.completion.chunk",
                "created": created,
                "model": str(ev.get("providerUsed") or model_id),
                "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
            }


def get_openapi_spec(base_url: str = "http://127.0.0.1:4849") -> dict[str, Any]:
    return {
        "openapi": "3.0.3",
        "info": {
            "title": "ANDROMEDA OS MCP & External API Gateway",
            "version": APP_VERSION,
            "description": "Conecta cualquier proyecto, Claude Desktop, Cursor, n8n, LangChain u OpenAI SDK con los bots, skills y modelos de ANDROMEDA OS.",
        },
        "servers": [{"url": base_url}],
        "paths": {
            "/mcp": {"post": {"summary": "MCP HTTP Server (JSON-RPC 2.0)"}},
            "/v1/models": {"get": {"summary": "OpenAI-compatible list models"}},
            "/v1/chat/completions": {"post": {"summary": "OpenAI-compatible chat completions (JSON & SSE)"}},
            "/connectors": {"get": {"summary": "List MCP & REST API connectors"}},
            "/connectors/register": {"post": {"summary": "Register MCP or REST API connector"}},
            "/connectors/import-claude": {"post": {"summary": "Import Claude mcpServers JSON"}},
            "/connectors/test": {"post": {"summary": "Test connector and discover tools"}},
            "/connectors/call": {"post": {"summary": "Invoke a tool/endpoint on a connector"}},
            "/api-keys": {"get": {"summary": "List external API keys"}},
            "/api-keys/create": {"post": {"summary": "Create ANDR-API-... key"}},
            "/api-keys/revoke": {"post": {"summary": "Revoke an API key"}},
            "/marketplace/catalog": {"get": {"summary": "List certified Human + A2A Marketplace assets"}},
            "/marketplace/asset/{slug}": {"get": {"summary": "Get certified asset details, step-by-step guide, and A2A card"}},
            "/marketplace/installed": {"get": {"summary": "List locally installed certified Marketplace assets"}},
            "/marketplace/install": {"post": {"summary": "Verify and install a certified Marketplace asset"}},
            "/marketplace/uninstall": {"post": {"summary": "Uninstall a Marketplace asset cleanly"}},
            "/marketplace/checkout": {"post": {"summary": "Create a Stripe Checkout session for a paid Marketplace asset"}},
        },
    }


def get_mcp_client_snippets(base_url: str = "http://127.0.0.1:4849") -> dict[str, Any]:
    mcp_url = f"{base_url.rstrip('/')}/mcp"
    claude_cfg = {
        "mcpServers": {
            "andromeda-os": {
                "url": mcp_url,
                "headers": {"Authorization": "Bearer TU_API_KEY_ANDR_API"},
            }
        }
    }
    openai_py = (
        "from openai import OpenAI\n\n"
        f'client = OpenAI(base_url="{base_url.rstrip("/")}/v1", api_key="TU_API_KEY_ANDR_API")\n'
        'resp = client.chat.completions.create(\n'
        '    model="freellmapi/auto-free",\n'
        '    messages=[{"role": "user", "content": "Hola Andromeda"}],\n'
        ")\n"
        "print(resp.choices[0].message.content)\n"
    )
    curl_mcp = (
        f'curl -sS -X POST "{mcp_url}" \\\n'
        '  -H "Content-Type: application/json" \\\n'
        '  -H "Authorization: Bearer TU_API_KEY_ANDR_API" \\\n'
        '  -d \'{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}\''
    )
    return {
        "ok": True,
        "mcpUrl": mcp_url,
        "openApiUrl": f"{base_url.rstrip('/')}/api/v1/openapi.json",
        "openAiBaseUrl": f"{base_url.rstrip('/')}/v1",
        "toolsCount": len(ANDROMEDA_MCP_TOOLS),
        "tools": ANDROMEDA_MCP_TOOLS,
        "claudeDesktopConfig": json.dumps(claude_cfg, indent=2),
        "cursorMcpJson": json.dumps(claude_cfg, indent=2),
        "pythonOpenAiSnippet": openai_py,
        "curlMcpSnippet": curl_mcp,
    }
