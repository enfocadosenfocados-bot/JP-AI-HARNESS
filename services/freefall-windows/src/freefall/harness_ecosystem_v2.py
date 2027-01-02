"""JP AI HARNESS — Ecosystem v2 Upgrades (inspired by AstrBot, google/skills, Girru, Hoprig, DeskDive).

Includes:
1. Official `google/skills` catalog explorer & 1-click installer into ~/.agents/skills + skills_memory.json
2. Department-scoped RAG with Role-Based Access Control (RBAC) + Ollama / LM Studio $0 local LLM fallback
3. Git-backed Brain Sync (`~/.orca/bots`, `skills_memory.json`, `org_groups.json`, `schedules.json`)
4. Responsive Mobile Web Dashboard (`GET /mobile`) + Real Telegram Long-Polling Daemon
5. DeskDive (Rust 16 MB) detector & MCP config generator for Claude/Codex/Antigravity/OpenCode
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

from freefall.advanced_harness_suite import (
    BOTS_HOME_DIR,
    ORG_GROUPS_FILE,
    RAG_DB_FILE,
    REMOTE_CONFIG_FILE,
    _extract_file_text,
    get_remote_config,
    get_telemetry_summary,
    run_org_group_project,
)
from freefall.autonomous_executor import (
    AUTO_TOOLS_DIR,
    DOWNLOADS_DIR,
    SERVICE_ROOT,
    SKILLS_MEMORY_FILE,
    WORKSPACE_ROOT,
    _run_subprocess_tree_safe,
    tool_save_or_renew_skill,
)
from freefall.harness_power_modules import HITL, SCHEDULES_FILE, run_multi_llm_council

GOOGLE_SKILLS_REPO = DOWNLOADS_DIR / "google-skills"
USER_AGENTS_SKILLS_DIR = Path.home() / ".agents" / "skills"
BRAIN_SYNC_DIR = DOWNLOADS_DIR / "brain-sync-repo"
DESKDIVE_DIR = AUTO_TOOLS_DIR / "DeskDive"


# ============================================================================
# 1. GOOGLE/SKILLS CATALOG & 1-CLICK INSTALLER
# ============================================================================

def _discover_google_skill_files() -> list[Path]:
    if not GOOGLE_SKILLS_REPO.exists():
        return []
    found: list[Path] = []
    for sk in GOOGLE_SKILLS_REPO.rglob("SKILL.md"):
        if ".git" in sk.parts:
            continue
        found.append(sk)
    return sorted(found)


def _parse_skill_frontmatter(skill_md: Path) -> dict[str, str]:
    text = skill_md.read_text(encoding="utf-8", errors="ignore")
    name = skill_md.parent.name
    desc = ""
    m = re.match(r"^---\s*\n([\s\S]*?)\n---", text)
    if m:
        block = m.group(1)
        try:
            import yaml as _yaml

            parsed_fm = _yaml.safe_load(block)
            if isinstance(parsed_fm, dict):
                if parsed_fm.get("name"):
                    name = str(parsed_fm["name"]).strip()
                if parsed_fm.get("description"):
                    desc = " ".join(str(parsed_fm["description"]).split())
        except Exception:
            pass
        if not desc:
            mn = re.search(r"^name:\s*(.+)$", block, re.MULTILINE)
            md = re.search(r"^description:\s*(.+)$", block, re.MULTILINE)
            if mn and name == skill_md.parent.name:
                name = mn.group(1).strip().strip("\"'")
            if md:
                cand = md.group(1).strip().strip("\"'")
                if cand not in (">-", ">", "|-", "|"):
                    desc = cand
    if not desc:
        for line in text.splitlines():
            clean = line.strip()
            if clean and not clean.startswith(("#", "---")):
                desc = clean[:200]
                break
    return {"name": name, "description": desc[:220], "path": str(skill_md.parent), "installed": (USER_AGENTS_SKILLS_DIR / name).exists()}


def list_google_skills_catalog(search: str = "") -> dict[str, Any]:
    files = _discover_google_skill_files()
    q = str(search or "").strip().lower()
    items = []
    for f in files:
        meta = _parse_skill_frontmatter(f)
        if q and q not in meta["name"].lower() and q not in meta["description"].lower():
            continue
        items.append(meta)
    return {
        "ok": True,
        "repoPresent": GOOGLE_SKILLS_REPO.exists(),
        "totalAvailable": len(files),
        "matched": len(items),
        "skills": items[:60],
    }


def install_google_skill(skill_name: str) -> dict[str, Any]:
    target_name = str(skill_name or "").strip().lower()
    if not target_name:
        return {"ok": False, "error": "Indica el nombre de la skill de google/skills a instalar."}
    for f in _discover_google_skill_files():
        meta = _parse_skill_frontmatter(f)
        if meta["name"].lower() == target_name or f.parent.name.lower() == target_name:
            dest = USER_AGENTS_SKILLS_DIR / meta["name"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                shutil.rmtree(dest, ignore_errors=True)
            shutil.copytree(f.parent, dest)
            # Also register in JP AI HARNESS skills_memory.json
            tool_save_or_renew_skill(
                name=f"google-{meta['name']}",
                category="google-skills",
                trigger_keywords=["google", meta["name"], "skill"],
                procedure=f"Skill oficial de google/skills instalada en {dest}. Descripción: {meta['description']}",
                version_note="Instalada desde github.com/google/skills",
            )
            return {
                "ok": True,
                "installedName": meta["name"],
                "installedPath": str(dest),
                "description": meta["description"],
            }
    return {"ok": False, "error": f"No se encontró la skill '{skill_name}' en google/skills."}


# ============================================================================
# 2. DEPARTMENT-SCOPED RAG (RBAC) + OLLAMA / LM STUDIO $0 LOCAL FALLBACK
# ============================================================================

DEPARTMENT_RBAC: dict[str, list[str]] = {
    "ceo": ["all"],
    "auditor": ["all"],
    "monetizacion": ["monetizacion", "marketing", "general"],
    "marketing": ["marketing", "monetizacion", "general"],
    "programacion": ["dev", "general"],
    "dev": ["dev", "general"],
    "general": ["general"],
}


def _infer_department(path: Path, text: str) -> str:
    bag = (path.name + " " + text[:600]).lower()
    if any(k in bag for k in ("monetiz", "precio", "roi", "propuesta", "plan_financiero", "crm", "venta", "cliente")):
        return "monetizacion"
    if any(k in bag for k in ("marketing", "viral", "youtube", "funnel", "trafficker", "ctr", "growth")):
        return "marketing"
    if path.suffix.lower() in (".py", ".ts", ".tsx", ".js", ".json") or any(k in bag for k in ("arquitectura", "unittest", "api", "sqlite", "github")):
        return "dev"
    return "general"


def reindex_rag_with_departments() -> dict[str, Any]:
    conn = sqlite3.connect(str(RAG_DB_FILE))
    conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS docs_rbac USING fts5(source, title, department, content)")
    conn.execute("DELETE FROM docs_rbac")
    indexed = 0
    counts: dict[str, int] = {}
    sources: list[Path] = []
    if DOWNLOADS_DIR.exists():
        for fp in DOWNLOADS_DIR.iterdir():
            if fp.is_file() and fp.suffix.lower() in (".pdf", ".xlsx", ".csv", ".md", ".txt", ".py"):
                sources.append(fp)
    if SKILLS_MEMORY_FILE.exists():
        sources.append(SKILLS_MEMORY_FILE)
    if BOTS_HOME_DIR.exists():
        sources.extend(sorted(BOTS_HOME_DIR.rglob("*.md")))
    for fp in sources[:2000]:
        text = _extract_file_text(fp)
        if text.strip():
            dept = _infer_department(fp, text)
            conn.execute(
                "INSERT INTO docs_rbac (source, title, department, content) VALUES (?, ?, ?, ?)",
                (str(fp), fp.name, dept, text),
            )
            counts[dept] = counts.get(dept, 0) + 1
            indexed += 1
    conn.commit()
    conn.close()
    return {"ok": True, "indexedDocs": indexed, "byDepartment": counts, "rbacRoles": DEPARTMENT_RBAC}


def query_rag_by_department(query: str, department: str = "all", role: str = "ceo", limit: int = 5) -> dict[str, Any]:
    q = str(query or "").strip()
    if not q:
        return {"ok": False, "error": "Consulta vacía"}
    conn = sqlite3.connect(str(RAG_DB_FILE))
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='docs_rbac'")
    if not cur.fetchone():
        conn.close()
        reindex_rag_with_departments()
        conn = sqlite3.connect(str(RAG_DB_FILE))
        cur = conn.cursor()

    allowed = DEPARTMENT_RBAC.get(str(role or "ceo").lower(), ["general"])
    tokens = [t for t in re.findall(r"[A-Za-z0-9áéíóúñÁÉÍÓÚÑ]{2,}", q)][:8]
    fts_q = " OR ".join(f'"{t}"' for t in tokens) if tokens else q

    try:
        cur.execute(
            "SELECT source, title, department, snippet(docs_rbac, 3, '【', '】', '...', 26) FROM docs_rbac WHERE docs_rbac MATCH ? ORDER BY rank LIMIT 20",
            (fts_q,),
        )
        raw_rows = cur.fetchall()
    except Exception:
        raw_rows = []
    conn.close()

    dept_filter = str(department or "all").strip().lower()
    hits = []
    for src, title, dept, snip in raw_rows:
        if "all" not in allowed and dept not in allowed:
            continue
        if dept_filter != "all" and dept != dept_filter:
            continue
        hits.append({"source": src, "title": title, "department": dept, "snippet": snip})
        if len(hits) >= max(1, min(15, int(limit or 5))):
            break

    return {"ok": True, "query": q, "role": role, "departmentFilter": dept_filter, "allowedDepartments": allowed, "hits": hits}


def detect_local_llms() -> dict[str, Any]:
    """Detect Ollama (11434) and LM Studio (1234) local LLM runtimes for $0 fallback."""
    engines: list[dict[str, Any]] = []
    # Check Ollama
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = [m.get("name") for m in (data.get("models") or []) if m.get("name")]
            engines.append({"engine": "ollama", "online": True, "url": "http://127.0.0.1:11434", "models": models})
    except Exception:
        engines.append({"engine": "ollama", "online": False, "url": "http://127.0.0.1:11434", "models": []})

    # Check LM Studio
    try:
        with urllib.request.urlopen("http://127.0.0.1:1234/v1/models", timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = [m.get("id") for m in (data.get("data") or []) if m.get("id")]
            engines.append({"engine": "lmstudio", "online": True, "url": "http://127.0.0.1:1234", "models": models})
    except Exception:
        engines.append({"engine": "lmstudio", "online": False, "url": "http://127.0.0.1:1234", "models": []})

    return {"ok": True, "anyOnline": any(e["online"] for e in engines), "engines": engines}


# ============================================================================
# 3. GIT BRAIN SYNC (HOPRIG-STYLE SHARED WORKSPACE MEMORY ACROSS PCS)
# ============================================================================

def sync_brain_to_git(remote_url: str = "", push: bool = False) -> dict[str, Any]:
    """Snapshot ~/.orca/bots + skills_memory.json + org_groups.json + schedules.json into a Git repo."""
    BRAIN_SYNC_DIR.mkdir(parents=True, exist_ok=True)
    git_env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}

    if not (BRAIN_SYNC_DIR / ".git").exists():
        _run_subprocess_tree_safe(["git", "init"], BRAIN_SYNC_DIR, 15, git_env)

    # Copy bots
    bots_dst = BRAIN_SYNC_DIR / "bots"
    bots_copied = 0
    if BOTS_HOME_DIR.exists():
        if bots_dst.exists():
            shutil.rmtree(bots_dst, ignore_errors=True)
        shutil.copytree(BOTS_HOME_DIR, bots_dst)
        bots_copied = len([d for d in bots_dst.iterdir() if d.is_dir()])

    # Copy brain JSON files
    brain_files = [SKILLS_MEMORY_FILE, ORG_GROUPS_FILE, SCHEDULES_FILE]
    copied_meta: list[str] = []
    for bf in brain_files:
        if bf.exists():
            shutil.copy2(bf, BRAIN_SYNC_DIR / bf.name)
            copied_meta.append(bf.name)

    _run_subprocess_tree_safe(["git", "add", "-A"], BRAIN_SYNC_DIR, 15, git_env)
    rc_c, out_c, err_c, _ = _run_subprocess_tree_safe(
        ["git", "commit", "-m", f"sync(brain): {time.strftime('%Y-%m-%d %H:%M:%S')} ({bots_copied} bots)"],
        BRAIN_SYNC_DIR,
        15,
        git_env,
    )
    pushed = False
    push_note = ""
    if remote_url.strip():
        _run_subprocess_tree_safe(["git", "remote", "remove", "origin"], BRAIN_SYNC_DIR, 10, git_env)
        _run_subprocess_tree_safe(["git", "remote", "add", "origin", remote_url.strip()], BRAIN_SYNC_DIR, 10, git_env)
    if push:
        rc_p, out_p, err_p, _ = _run_subprocess_tree_safe(["git", "push", "-u", "origin", "HEAD"], BRAIN_SYNC_DIR, 35, git_env)
        pushed = rc_p == 0
        push_note = (out_p + " " + err_p).strip()[:300]

    return {
        "ok": True,
        "repoPath": str(BRAIN_SYNC_DIR),
        "botsSynced": bots_copied,
        "metaFilesSynced": copied_meta,
        "committed": rc_c == 0,
        "commitNote": (out_c or err_c).strip()[:240],
        "pushed": pushed,
        "pushNote": push_note,
    }


# ============================================================================
# 4. DESKDIVE (RUST 16 MB) STATUS + NATIVE MCP REGISTRATION CONFIG
# ============================================================================

def get_deskdive_and_mcp_status() -> dict[str, Any]:
    cargo_path = shutil.which("cargo")
    deskdive_bin = DESKDIVE_DIR / "target" / "release" / "deskdive.exe"
    mcp_config = {
        "mcpServers": {
            "jp-ai-harness": {
                "command": sys.executable,
                "args": ["-m", "freefall.jp_harness_mcp"],
                "env": {"PYTHONPATH": str(SERVICE_ROOT / "src")},
            }
        }
    }
    return {
        "ok": True,
        "deskdiveCloned": DESKDIVE_DIR.exists(),
        "deskdivePath": str(DESKDIVE_DIR),
        "rustCargoInstalled": bool(cargo_path),
        "deskdiveCompiled": deskdive_bin.exists(),
        "nativeMcpServerReady": (SERVICE_ROOT / "src" / "freefall" / "jp_harness_mcp.py").exists(),
        "mcpConfigSnippet": mcp_config,
    }


# ============================================================================
# 5. REAL TELEGRAM LONG-POLLING DAEMON (ASTRBOT-STYLE MOBILE MESSAGING)
# ============================================================================

class TelegramBotDaemon:
    def __init__(self) -> None:
        self._started = False
        self._offset = 0
        self._last_poll = ""
        self._messages_handled = 0

    def start(self, task_runner: Callable[[str], dict[str, Any]]) -> None:
        if self._started:
            return
        self._started = True
        self._runner = task_runner
        t = threading.Thread(target=self._loop, daemon=True)
        t.start()

    def _get_token_and_chats(self) -> tuple[str, set[str]]:
        if not REMOTE_CONFIG_FILE.exists():
            return "", set()
        try:
            cfg = json.loads(REMOTE_CONFIG_FILE.read_text(encoding="utf-8"))
            return str(cfg.get("telegramBotToken") or "").strip(), {str(x) for x in (cfg.get("allowedChatIds") or [])}
        except Exception:
            return "", set()

    def _send_tg(self, token: str, chat_id: int | str, text: str) -> None:
        payload = json.dumps({"chat_id": chat_id, "text": text[:3900]}).encode("utf-8")
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urllib.request.urlopen(req, timeout=15).read()
        except Exception:
            pass

    def _loop(self) -> None:
        while True:
            token, allowed = self._get_token_and_chats()
            if not token:
                time.sleep(15)
                continue
            try:
                url = f"https://api.telegram.org/bot{token}/getUpdates?timeout=20&offset={self._offset}"
                with urllib.request.urlopen(url, timeout=30) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                self._last_poll = time.strftime("%H:%M:%S")
                for upd in data.get("result") or []:
                    self._offset = max(self._offset, int(upd.get("update_id", 0)) + 1)
                    msg = upd.get("message") or {}
                    chat_id = (msg.get("chat") or {}).get("id")
                    text = str(msg.get("text") or "").strip()
                    if not chat_id or not text:
                        continue
                    if allowed and str(chat_id) not in allowed:
                        continue
                    self._messages_handled += 1
                    self._handle_command(token, chat_id, text)
            except Exception:
                time.sleep(8)

    def _handle_command(self, token: str, chat_id: int | str, text: str) -> None:
        low = text.lower()
        if low.startswith("/status"):
            tel = get_telemetry_summary()
            self._send_tg(token, chat_id, f"JP AI HARNESS ONLINE\nLlamadas: {tel['totalCalls']}\nCosto: ${tel['totalCostUsd']} USD\nAhorro vs Opus: ${tel['estimatedSavingsVsOpusUsd']} USD")
        elif low.startswith("/hitl"):
            HITL.resume("Aprobado desde Telegram")
            self._send_tg(token, chat_id, "✅ HITL reanudado desde Telegram.")
        elif low.startswith("/council "):
            res = run_multi_llm_council(text[9:].strip(), "monetizacion")
            self._send_tg(token, chat_id, str(res.get("report") or res.get("error") or "OK"))
        elif low.startswith("/org "):
            res = run_org_group_project("", text[5:].strip())
            self._send_tg(token, chat_id, str(res.get("report") or res.get("error") or "OK"))
        else:
            self._send_tg(token, chat_id, f"⚙️ Ejecutando en JP AI HARNESS: {text[:120]}...")
            res = self._runner(text)
            self._send_tg(token, chat_id, str(res.get("report") or res.get("error") or "Completado"))

    def status(self) -> dict[str, Any]:
        token, _ = self._get_token_and_chats()
        return {
            "ok": True,
            "daemonRunning": self._started,
            "tokenConfigured": bool(token),
            "lastPoll": self._last_poll,
            "messagesHandled": self._messages_handled,
        }


TELEGRAM_DAEMON = TelegramBotDaemon()


# ============================================================================
# 6. INSTALLABLE MOBILE PWA & PAIRING (GET /mobile, manifest.json, sw.js, icon.svg)
# ============================================================================

def get_mobile_icon_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 192 192" fill="none">
  <defs>
    <radialGradient id="bg" cx="35%" cy="25%" r="80%">
      <stop offset="0%" stop-color="#1e1b4b"/>
      <stop offset="55%" stop-color="#0b1120"/>
      <stop offset="100%" stop-color="#040711"/>
    </radialGradient>
    <radialGradient id="orb" cx="35%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#a5f3fc"/>
      <stop offset="48%" stop-color="#6366f1"/>
      <stop offset="100%" stop-color="#0f172a"/>
    </radialGradient>
    <linearGradient id="ring" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#34d399"/>
      <stop offset="50%" stop-color="#38bdf8"/>
      <stop offset="100%" stop-color="#c084fc"/>
    </linearGradient>
  </defs>
  <rect width="192" height="192" rx="44" fill="url(#bg)"/>
  <ellipse cx="96" cy="108" rx="74" ry="26" transform="rotate(-16 96 108)" stroke="url(#ring)" stroke-width="7" opacity="0.9"/>
  <rect x="46" y="42" width="100" height="74" rx="37" fill="url(#orb)" stroke="#a5f3fc" stroke-width="4"/>
  <rect x="58" y="62" width="76" height="36" rx="18" fill="#050a14" stroke="#38bdf8" stroke-width="3"/>
  <circle cx="80" cy="80" r="9" fill="#67e8f9"/>
  <circle cx="112" cy="80" r="9" fill="#34d399"/>
  <path d="M86 90 Q96 98 106 90" stroke="#bae6fd" stroke-width="4" stroke-linecap="round" fill="none"/>
  <line x1="96" y1="42" x2="96" y2="24" stroke="#67e8f9" stroke-width="5" stroke-linecap="round"/>
  <circle cx="96" cy="20" r="7" fill="#34d399"/>
  <rect x="66" y="120" width="60" height="38" rx="16" fill="url(#orb)" stroke="#67e8f9" stroke-width="3"/>
</svg>"""


def get_mobile_manifest_json() -> dict[str, Any]:
    return {
        "name": "ANDROMEDA OS — Mobile Command",
        "short_name": "ANDROMEDA",
        "description": "Controla tu Guía Maestro (55 herramientas), Super Empresas, Research Multi-País, Cyber Lab y Bots 24/7 desde tu celular.",
        "start_url": "/mobile",
        "scope": "/mobile",
        "display": "standalone",
        "orientation": "portrait",
        "background_color": "#070b14",
        "theme_color": "#070b14",
        "icons": [
            {
                "src": "/mobile/icon-192.png",
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any maskable",
            },
            {
                "src": "/mobile/icon-512.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable",
            },
            {
                "src": "/mobile/icon.svg",
                "sizes": "any",
                "type": "image/svg+xml",
                "purpose": "any",
            },
        ],
    }


def get_mobile_sw_js() -> str:
    return """const CACHE = 'andromeda-pwa-v210';
const ASSETS = ['/mobile', '/mobile/manifest.json', '/mobile/icon.svg', '/mobile/icon-192.png', '/mobile/icon-512.png'];
self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS)).catch(() => {}));
  self.skipWaiting();
});
self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
  );
  self.clients.claim();
});
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  const u = new URL(e.request.url);
  if (!ASSETS.includes(u.pathname)) return;
  e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));
});
"""


def _detect_lan_ip() -> str:
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.5)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def get_mobile_pair_info(host_header: str = "") -> dict[str, Any]:
    env_tok = os.environ.get("ANDROMEDA_ACCESS_TOKEN", "").strip()
    secret = env_tok or str(get_remote_config().get("webhookSecret") or "andromeda-local")
    port = os.environ.get("FREEFALL_BRIDGE_PORT", "4849")
    lan_ip = _detect_lan_ip()
    public_host = os.environ.get("ANDROMEDA_PUBLIC_HOST", "").strip()
    host = (host_header or "").strip()
    if public_host and not public_host[0].isdigit():
        base_host = public_host
        scheme = "https"
    elif not host or host.startswith("127.0.0.1") or host.startswith("localhost"):
        base_host = f"{public_host}:{port}" if public_host else f"{lan_ip}:{port}"
        scheme = "http"
    else:
        base_host = host
        scheme = "https" if (":443" in base_host or not base_host[0].isdigit()) else "http"
    mobile_url = f"{scheme}://{base_host}/mobile?token={secret}"
    return {
        "ok": True,
        "pairToken": secret,
        "tokenRequired": bool(env_tok),
        "mode": "cloud" if os.environ.get("ANDROMEDA_TENANT_SLUG") else "local",
        "tenantSlug": os.environ.get("ANDROMEDA_TENANT_SLUG", ""),
        "lanIp": lan_ip,
        "mobileUrl": mobile_url,
        "qrPayload": mobile_url,
    }


def render_mobile_dashboard_html() -> str:
    mode_label = "CLOUD" if os.environ.get("ANDROMEDA_TENANT_SLUG") else "ONLINE"
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<meta name="apple-mobile-web-app-capable" content="yes" />
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
<meta name="apple-mobile-web-app-title" content="ANDROMEDA" />
<meta name="theme-color" content="#070b14" />
<link rel="manifest" href="/mobile/manifest.json" />
<link rel="icon" type="image/svg+xml" href="/mobile/icon.svg" />
<link rel="apple-touch-icon" href="/mobile/icon-192.png" />
<title>ANDROMEDA OS — App Móvil</title>
<style>
  :root {{ --bg:#070b14; --card:#0f172a; --border:#1e293b; --accent:#34d399; --accent2:#38bdf8; --accent3:#818cf8; --txt:#e2e8f0; --muted:#94a3b8; --danger:#f87171; }}
  * {{ box-sizing:border-box; }}
  html, body {{ margin:0; padding:0; max-width:100%; overflow-x:hidden; font-family:system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--txt); }}
  body {{ padding-bottom:84px; }}
  .topbar {{ position:sticky; top:0; z-index:20; background:#0b1120ee; backdrop-filter:blur(12px); border-bottom:1px solid var(--border); padding:10px 10px; display:flex; align-items:center; justify-content:space-between; gap:6px; flex-wrap:nowrap; }}
  .brand-wrap {{ display:flex; align-items:center; gap:6px; min-width:0; }}
  .brand-wrap img {{ width:24px; height:24px; border-radius:6px; flex-shrink:0; }}
  .brand {{ font-weight:800; font-size:13px; letter-spacing:.3px; background:linear-gradient(90deg,#34d399,#38bdf8,#a78bfa); -webkit-background-clip:text; color:transparent; white-space:nowrap; }}
  .pill {{ font-size:9px; font-weight:700; padding:2px 5px; border-radius:999px; background:#10b98122; color:#34d399; border:1px solid #10b98155; white-space:nowrap; }}
  .top-ctrls {{ display:flex; align-items:center; gap:4px; min-width:0; }}
  .topbar select {{ width:auto; max-width:92px; margin:0; padding:5px 5px; font-size:11px; background:#020617; color:#fff; border:1px solid #334155; border-radius:8px; }}
  .install-bar {{ display:none; margin:10px 12px 0; padding:10px 12px; border-radius:12px; background:linear-gradient(90deg,#0f172a,#1e1b4b); border:1px solid #38bdf855; align-items:center; justify-content:space-between; gap:8px; font-size:12px; }}
  .install-bar button {{ width:auto; padding:7px 12px; font-size:12px; }}
  .wrap {{ padding:12px; max-width:680px; margin:0 auto; width:100%; }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:14px; padding:12px; margin-bottom:12px; }}
  h2 {{ margin:0 0 8px; font-size:14.5px; color:var(--accent); }}
  h3 {{ margin:10px 0 6px; font-size:13px; color:var(--accent2); }}
  label {{ font-size:11px; color:var(--muted); display:block; margin:6px 0 4px; }}
  input, select, textarea {{ width:100%; max-width:100%; background:#020617; color:#fff; border:1px solid #334155; border-radius:10px; padding:9px 10px; margin-bottom:8px; font-size:14px; font-family:inherit; }}
  button {{ width:100%; background:linear-gradient(90deg,#10b981,#06b6d4); color:#020617; font-weight:700; border:0; border-radius:10px; padding:10px; font-size:13.5px; cursor:pointer; }}
  button:disabled {{ opacity:.55; cursor:not-allowed; }}
  button.sec {{ background:#1e293b; color:#e2e8f0; margin-top:6px; }}
  button.voice {{ background:linear-gradient(90deg,#6366f1,#a855f7); color:#fff; font-size:14px; padding:11px; margin-bottom:8px; }}
  button.voice.rec {{ background:linear-gradient(90deg,#ef4444,#f97316); animation:pulse 1s infinite; }}
  @keyframes pulse {{ 0%,100% {{ opacity:1; }} 50% {{ opacity:.72; }} }}
  .chips {{ display:flex; flex-wrap:wrap; gap:6px; margin-bottom:8px; }}
  .chip {{ width:auto; font-size:11px; padding:6px 10px; border-radius:999px; background:#1e293b; color:#bae6fd; border:1px solid #38bdf844; font-weight:600; }}
  .chatbox {{ max-height:310px; overflow-y:auto; display:flex; flex-direction:column; gap:8px; margin-bottom:8px; }}
  .msg {{ padding:9px 11px; border-radius:12px; font-size:13px; line-height:1.45; white-space:pre-wrap; word-break:break-word; }}
  .msg.u {{ background:#1d4ed833; border:1px solid #3b82f655; align-self:flex-end; max-width:90%; }}
  .msg.a {{ background:#020617; border:1px solid #1e293b; align-self:flex-start; width:100%; }}
  pre {{ white-space:pre-wrap; word-break:break-word; background:#020617; padding:10px; border-radius:10px; font-size:11.5px; max-height:280px; overflow:auto; border:1px solid #1e293b; margin:8px 0 0; }}
  .row {{ display:grid; grid-template-columns:1fr 1fr; gap:8px; }}
  .tab {{ display:none; }}
  .tab.active {{ display:block; }}
  .nav {{ position:fixed; bottom:0; left:0; right:0; z-index:30; background:#0b1120f7; backdrop-filter:blur(10px); border-top:1px solid var(--border); display:grid; grid-template-columns:repeat(6,1fr); padding:6px 2px calc(6px + env(safe-area-inset-bottom)); gap:2px; }}
  .nav button {{ background:transparent; color:var(--muted); font-size:9.5px; padding:6px 2px; border-radius:8px; font-weight:600; line-height:1.25; }}
  .nav button.active {{ color:var(--accent); background:#10b9811a; }}
  .bar {{ height:8px; background:#020617; border-radius:99px; overflow:hidden; margin:8px 0; }}
  .bar > div {{ height:100%; background:linear-gradient(90deg,#10b981,#38bdf8); width:0%; transition:width .4s; }}
  .muted {{ font-size:11.5px; color:var(--muted); }}
  a.dl {{ display:inline-block; margin-top:6px; padding:8px 12px; border-radius:9px; background:#10b981; color:#020617; font-weight:700; text-decoration:none; font-size:12.5px; }}
</style>
</head>
<body>
  <div class="topbar">
    <div class="brand-wrap">
      <img src="/mobile/icon.svg" alt="ANDROMEDA OS" />
      <div class="brand">ANDROMEDA OS</div>
      <span class="pill" id="modeBadge">{mode_label}</span>
    </div>
    <div class="top-ctrls">
      <select id="langPick" aria-label="Idioma" style="max-width:54px;">
        <option value="es">ES</option><option value="en">EN</option><option value="pt">PT</option>
        <option value="fr">FR</option><option value="de">DE</option><option value="zh">ZH</option><option value="ja">JA</option>
      </select>
      <select id="globalModel" aria-label="Modelo LLM"><option value="freellmapi/auto-free">Auto Free</option></select>
    </div>
  </div>

  <div id="installBar" class="install-bar">
    <span>Instala ANDROMEDA OS como app en tu pantalla de inicio</span>
    <button id="installBtn" type="button">Instalar App</button>
  </div>
  <div id="authBanner" class="install-bar" style="border-color:#f59e0b88;background:#1c1406;">
    <span>Acceso protegido: escanea el QR desde Ajustes → Mobile en ANDROMEDA OS o pega tu token en Control 24/7.</span>
    <button id="btnGoToken" type="button" style="background:#f59e0b;color:#070b14;">Ingresar Token</button>
  </div>

  <div class="wrap">
    <!-- TAB 1: GUIA MAESTRO + VOZ + 55 TOOLS -->
    <div id="tab-guide" class="tab active">
      <div class="card">
        <h2>Guía Maestro + Voz (55 Herramientas)</h2>
        <button id="micBtn" type="button" class="voice">Hablar con Andromeda (Voz)</button>
        <div id="voiceStatus" class="muted" style="margin-bottom:8px;">Streaming SSE en vivo + 55 herramientas + 9 comandos slash</div>
        <audio id="voiceAudio" controls style="width:100%;display:none;margin-bottom:8px;"></audio>
        <div id="teachWrap" style="margin-bottom:10px;padding:10px;border-radius:12px;border:1px solid #f43f5e55;background:linear-gradient(135deg,#1f0d16,#0c1222);">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:6px;">
            <strong style="font-size:12.5px;color:#fda4af;">Grabar y Enseñar Tarea (1 clic)</strong>
            <span id="teachBadge" style="font-size:10px;padding:2px 8px;border-radius:999px;background:#334155;color:#cbd5e1;font-weight:700;">LISTO</span>
          </div>
          <div class="row" style="margin-bottom:6px;">
            <input id="teachName" placeholder="Nombre (ej. Monitor Precios)" style="margin-bottom:0;font-size:12.5px;padding:7px 9px;" />
            <input id="teachUrl" placeholder="https://... (opcional)" style="margin-bottom:0;font-size:12.5px;padding:7px 9px;" />
          </div>
          <div class="row">
            <button id="btnTeachStart" type="button" style="background:linear-gradient(90deg,#f43f5e,#fb7185);color:#fff;font-size:12px;padding:8px;">● Grabar Tarea</button>
            <button id="btnTeachToggle" type="button" class="sec" style="margin-top:0;font-size:12px;padding:8px;">Ver Tareas 24/7</button>
          </div>
          <div id="teachStudio" style="display:none;margin-top:8px;border-top:1px solid #334155;padding-top:8px;">
            <div id="teachRecBox" style="display:none;">
              <div id="teachTimer" style="font-size:11px;color:#fda4af;font-weight:700;margin-bottom:6px;">REC ● 00:00 · 0 pasos</div>
              <div class="row" style="margin-bottom:6px;">
                <select id="teachStepAct" style="margin-bottom:0;font-size:12px;padding:6px 8px;">
                  <option value="navigate">URL / Navegar</option>
                  <option value="extract">Extraer Dato</option>
                  <option value="assert">Verificar (Assert)</option>
                  <option value="click">Click Visual</option>
                  <option value="type">Escribir Texto</option>
                  <option value="hitl_pause">Pausa HITL 2FA</option>
                </select>
                <input id="teachStepTarget" placeholder="URL / selector / clave" style="margin-bottom:0;font-size:12px;padding:6px 8px;" />
              </div>
              <div class="row" style="margin-bottom:6px;">
                <input id="teachStepVal" placeholder="valor / json:ruta / esperado" style="margin-bottom:0;font-size:12px;padding:6px 8px;" />
                <button id="btnTeachAddStep" type="button" class="sec" style="margin-top:0;font-size:11.5px;padding:7px;">+ Añadir Paso</button>
              </div>
              <div class="row" style="margin-bottom:6px;">
                <select id="teachInterval" style="margin-bottom:0;font-size:12px;padding:6px 8px;">
                  <option value="6">Cada 6h (24/7)</option>
                  <option value="24" selected>Cada 24h (24/7)</option>
                  <option value="168">Cada 7 días</option>
                  <option value="0">Solo manual</option>
                </select>
                <button id="btnTeachStop" type="button" style="font-size:11.5px;padding:7px;">Guardar 24/7 + SKILL.md</button>
              </div>
              <div id="teachStepList" style="display:flex;flex-direction:column;gap:4px;margin-top:4px;"></div>
            </div>
            <div id="teachStatus" class="muted" style="margin:6px 0;"></div>
            <div id="teachTasksList" style="display:flex;flex-direction:column;gap:6px;"></div>
          </div>
        </div>
        <div id="guideChat" class="chatbox"></div>
        <div id="guideChips" class="chips"></div>
        <div id="slashBar" class="chips" role="toolbar" aria-label="Power Slash Commands" style="margin-top:4px;overflow-x:auto;flex-wrap:nowrap;"></div>
        <textarea id="guideInput" rows="2" placeholder="Escribe o dicta qué quieres crear (o usa /grill-me, /plan, /boost, /goal)..."></textarea>
        <div class="row">
          <button id="btnSendGuide" type="button">Enviar</button>
          <button id="btnExecPlan" type="button" class="sec" style="margin-top:0">Ejecutar Plan</button>
        </div>
        <h3>Herramienta directa</h3>
        <div class="row">
          <select id="directToolPick" style="margin-bottom:0"></select>
          <button id="btnRunDirect" type="button" class="sec" style="margin-top:0">Ejecutar Tool</button>
        </div>
      </div>
    </div>

    <!-- TAB 2: SUPER EMPRESA -->
    <div id="tab-super" class="tab">
      <div class="card">
        <h2>Creador de Super Empresas</h2>
        <label for="seName">Nombre de la Empresa / Proyecto</label>
        <input id="seName" placeholder="Ej: Agencia IA B2B o Mi SaaS" />
        <label for="seGoal">Objetivo Completo</label>
        <textarea id="seGoal" rows="3" placeholder="Describe qué quieres construir, investigar y automatizar..."></textarea>
        <button id="btnStartSe" type="button">Crear Super Empresa</button>
        <div class="bar"><div id="seBar"></div></div>
        <pre id="seOut">Listo para crear tu Super Empresa 24/7.</pre>
      </div>
    </div>

    <!-- TAB 3: RESEARCH & CYBER LABS -->
    <div id="tab-labs" class="tab">
      <div class="card">
        <h2>Research & Investigation (Ciencia Multi-País)</h2>
        <label for="rlPreset">Área Científica</label>
        <select id="rlPreset"></select>
        <label for="rlTopic">Tema de Investigación</label>
        <input id="rlTopic" placeholder="Ej: Terapias CRISPR oncología China/Europa/EE.UU." />
        <button id="btnRunResearch" type="button">Iniciar Investigación Global</button>
        <pre id="rlOut">Consulta PubMed, ClinicalTrials, OpenAlex, Europe PMC y arXiv.</pre>
      </div>
      <div class="card">
        <h2>Cybersecurity & Hacking (Lab Autorizado)</h2>
        <label for="cyQuery">Buscar repos defensivos en GitHub</label>
        <input id="cyQuery" placeholder="Ej: owasp appsec hardening" />
        <button id="btnCyberSearch" type="button" class="sec">Buscar Repos de Ciberseguridad</button>
        <pre id="cyOut">Listo para auditoría defensiva y modelos Ollama Uncensored.</pre>
      </div>
    </div>

    <!-- TAB 4: CONSEJO 3-LLM -->
    <div id="tab-council" class="tab">
      <div class="card">
        <h2>Consejo Multi-LLM (3 Expertos + Juez)</h2>
        <label for="cPreset">Modo del Consejo</label>
        <select id="cPreset">
          <option value="monetizacion">Monetización</option>
          <option value="programacion">Programación</option>
          <option value="investigacion">Investigación</option>
          <option value="growth">Growth & Marketing</option>
          <option value="automatizacion">Automatización</option>
          <option value="redteam">Red Team / Riesgos</option>
        </select>
        <div class="row">
          <div><label for="cM1">Experto 1</label><select id="cM1" class="m-pick"></select></div>
          <div><label for="cM2">Experto 2</label><select id="cM2" class="m-pick"></select></div>
        </div>
        <div class="row">
          <div><label for="cM3">Experto 3</label><select id="cM3" class="m-pick"></select></div>
          <div><label for="cJudge">Juez</label><select id="cJudge" class="m-pick"></select></div>
        </div>
        <textarea id="cTopic" rows="3" placeholder="Tema o decisión a debatir por los 3 modelos..."></textarea>
        <button id="btnRunCouncil" type="button">Iniciar Debate Multi-LLM</button>
        <pre id="cOut">Listo para debatir.</pre>
      </div>
    </div>

    <!-- TAB 5: VIDEO STUDIO -->
    <div id="tab-video" class="tab">
      <div class="card">
        <h2>Video & YouTube Studio</h2>
        <label for="vTitle">Tema / Título</label>
        <input id="vTitle" placeholder="Ej: 3 Automatizaciones IA que ahorran 20 horas" />
        <label for="vScript">Guion o Ideas</label>
        <textarea id="vScript" rows="3" placeholder="Escribe el guion o genera uno viral..."></textarea>
        <label for="vRatio">Formato</label>
        <select id="vRatio"><option value="9:16">9:16 Shorts / Reels / TikTok</option><option value="16:9">16:9 YouTube</option></select>
        <div class="row">
          <button id="btnGenYt" type="button">Guion Viral</button>
          <button id="btnRenderMp4" type="button" class="sec" style="margin-top:0">Render MP4</button>
        </div>
        <div id="vDownload" style="margin-top:6px;"></div>
        <pre id="vOut">Listo para producir.</pre>
      </div>
    </div>

    <!-- TAB 6: CONTROL 24/7, HITL & PAIRING -->
    <div id="tab-ctrl" class="tab">
      <div class="card">
        <h2>Control 24/7, HITL & Emparejamiento</h2>
        <label for="tokenInput">Token de Acceso Móvil / Cloud</label>
        <input id="tokenInput" type="password" placeholder="Token automático al escanear QR..." />
        <div class="row">
          <button id="btnSaveToken" type="button">Guardar Token</button>
          <button id="btnCopyPair" type="button" class="sec" style="margin-top:0">Copiar Enlace Móvil</button>
        </div>
        <label for="action">Acción Rápida</label>
        <select id="action">
          <option value="status">Estado Watchdog & Costos</option>
          <option value="schedules">Ver Crons 24/7 Activos</option>
          <option value="rag">Buscar en Memoria RAG</option>
          <option value="task">Tarea Autónoma ANDROMEDA</option>
        </select>
        <textarea id="prompt" rows="2" placeholder="Orden o consulta..."></textarea>
        <button id="btnRunCtrl" type="button">Ejecutar</button>
        <div class="row">
          <button id="btnResumeHitl" type="button" class="sec">Aprobar HITL</button>
          <button id="btnTokenSaver" type="button" class="sec">Ahorro lean-ctx</button>
        </div>
        <pre id="out">Listo.</pre>
      </div>
    </div>
  </div>

  <nav class="nav" aria-label="Navegación móvil">
    <button type="button" class="active" data-tab="guide">Guía<br>Voz</button>
    <button type="button" data-tab="super">Super<br>Empresa</button>
    <button type="button" data-tab="labs">Ciencia<br>Cyber</button>
    <button type="button" data-tab="council">Consejo<br>3-LLM</button>
    <button type="button" data-tab="video">Video<br>Studio</button>
    <button type="button" data-tab="ctrl">Control<br>24/7</button>
  </nav>

<script>
const TOKEN_KEY = 'andromeda.mobile.token';
let mediaRecorder = null;
let audioChunks = [];
let deferredInstallPrompt = null;

function initToken() {{
  const params = new URLSearchParams(window.location.search);
  const hashParams = new URLSearchParams((window.location.hash || '').replace(/^#/, ''));
  const urlTok = (params.get('token') || hashParams.get('token') || '').trim();
  if (urlTok) {{
    localStorage.setItem(TOKEN_KEY, urlTok);
    try {{ window.history.replaceState({{}}, '', '/mobile'); }} catch (_e) {{}}
  }}
  const saved = localStorage.getItem(TOKEN_KEY) || '';
  const inp = document.getElementById('tokenInput');
  if (inp) inp.value = saved;
  return saved;
}}

function apiHeaders(extra) {{
  const h = Object.assign({{}}, extra || {{}});
  const tok = localStorage.getItem(TOKEN_KEY) || '';
  if (tok) h['X-Andromeda-Token'] = tok;
  return h;
}}

async function apiFetch(url, opts) {{
  const cfg = Object.assign({{}}, opts || {{}});
  cfg.headers = apiHeaders(cfg.headers);
  const resp = await fetch(url, cfg);
  const ab = document.getElementById('authBanner');
  if (ab) {{
    if (resp.status === 401) ab.style.display = 'flex';
    else if (resp.ok) ab.style.display = 'none';
  }}
  return resp;
}}

function setSelectOptions(sel, items) {{
  sel.replaceChildren();
  for (const it of items) {{
    const opt = document.createElement('option');
    opt.value = it.value;
    opt.textContent = it.label;
    sel.appendChild(opt);
  }}
}}

function openTab(name) {{
  document.querySelectorAll('.tab').forEach((t) => t.classList.remove('active'));
  const target = document.getElementById('tab-' + name);
  if (target) target.classList.add('active');
  document.querySelectorAll('.nav button').forEach((b) => {{
    b.classList.toggle('active', b.dataset.tab === name);
  }});
}}

document.querySelectorAll('.nav button').forEach((btn) => {{
  btn.addEventListener('click', () => openTab(btn.dataset.tab));
}});

function renderGuide(st) {{
  const box = document.getElementById('guideChat');
  box.replaceChildren();
  for (const m of (st.messages || [])) {{
    const div = document.createElement('div');
    div.className = 'msg ' + (m.role === 'user' ? 'u' : 'a');
    div.textContent = String(m.text || '');
    box.appendChild(div);
  }}
  box.scrollTop = box.scrollHeight;
  const chips = document.getElementById('guideChips');
  chips.replaceChildren();
  const replies = (st.quickReplies && st.quickReplies.length)
    ? st.quickReplies
    : ['Crear Super Empresa', 'Investigar ciencia multi-país', 'Estado modelos Ollama'];
  for (const q of replies) {{
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'chip';
    b.textContent = String(q);
    b.addEventListener('click', () => sendGuide(String(q)));
    chips.appendChild(b);
  }}
}}

async function loadInitial() {{
  try {{
    const r = await apiFetch('/models/catalog');
    const d = await r.json();
    const models = (d.models || []).map((m) => ({{
      value: m.id,
      label: m.label + (m.available ? '' : ' (key)')
    }}));
    if (models.length) {{
      setSelectOptions(document.getElementById('globalModel'), models);
      document.querySelectorAll('.m-pick').forEach((sel) => setSelectOptions(sel, models));
    }}
  }} catch (_e) {{}}

  try {{
    const lr = await apiFetch('/settings/language');
    const ld = await lr.json();
    if (ld.ok && ld.language) document.getElementById('langPick').value = ld.language;
  }} catch (_e) {{}}

  try {{
    const gr = await apiFetch('/guide/state');
    const gd = await gr.json();
    if (gd.state) renderGuide(gd.state);
  }} catch (_e) {{}}

  try {{
    const tr = await apiFetch('/guide/tools');
    const td = await tr.json();
    const tools = (td.tools || []).map((t) => ({{ value: t.tool, label: t.tool + ' (' + t.category + ')' }}));
    if (tools.length) setSelectOptions(document.getElementById('directToolPick'), tools);
  }} catch (_e) {{}}

  try {{
    const pr = await apiFetch('/research-lab/presets');
    const pd = await pr.json();
    const presets = (pd.presets || []).map((p) => ({{ value: p.id, label: p.label }}));
    if (presets.length) setSelectOptions(document.getElementById('rlPreset'), presets);
  }} catch (_e) {{}}
}}

async function sendGuide(presetMsg) {{
  const inp = document.getElementById('guideInput');
  const msg = (presetMsg !== undefined ? presetMsg : inp.value).trim();
  if (!msg) return;
  inp.value = '';
  const lang = document.getElementById('langPick').value || 'es';
  const modelId = document.getElementById('globalModel').value || 'freellmapi/auto-free';
  const box = document.getElementById('guideChat');

  const uDiv = document.createElement('div');
  uDiv.className = 'msg u';
  uDiv.textContent = msg;
  const aDiv = document.createElement('div');
  aDiv.className = 'msg a';
  aDiv.textContent = '...';
  box.append(uDiv, aDiv);
  box.scrollTop = box.scrollHeight;

  try {{
    const resp = await apiFetch('/guide/chat-stream', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ message: msg, modelId, language: lang }})
    }});
    if (!resp.ok || !resp.body) throw new Error('HTTP ' + resp.status);
    const reader = resp.body.getReader();
    const dec = new TextDecoder();
    let buf = '';
    let acc = '';
    while (true) {{
      const ch = await reader.read();
      if (ch.done) break;
      buf += dec.decode(ch.value, {{ stream: true }});
      const lines = buf.split('\\n');
      buf = lines.pop() || '';
      for (const ln of lines) {{
        if (!ln.startsWith('data:')) continue;
        const raw = ln.slice(5).trim();
        if (!raw || raw === '[DONE]') continue;
        try {{
          const ev = JSON.parse(raw);
          if (ev.type === 'token' && ev.delta) {{
            acc += ev.delta;
            aDiv.textContent = acc;
            box.scrollTop = box.scrollHeight;
          }} else if (ev.type === 'done' && ev.state) {{
            renderGuide(ev.state);
          }}
        }} catch (_e) {{}}
      }}
    }}
  }} catch (_err) {{
    try {{
      const r = await apiFetch('/guide/chat', {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{ message: msg, modelId, language: lang }})
      }});
      const d = await r.json().catch(() => ({{}}));
      if (!r.ok) {{ aDiv.textContent = d.error || ('HTTP ' + r.status); return; }}
      if (d.state) renderGuide(d.state);
      else aDiv.textContent = d.error || 'Error de conexión';
    }} catch (e2) {{
      aDiv.textContent = 'Error de red: ' + (e2?.message || e2);
    }}
  }}
}}

async function execGuidePlan() {{
  const st = document.getElementById('voiceStatus');
  st.textContent = 'Ejecutando plan del Guía Maestro...';
  try {{
    const r = await apiFetch('/guide/execute-plan', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: '{{}}'
    }});
    const d = await r.json().catch(() => ({{}}));
    if (!r.ok) {{ st.textContent = d.error || ('HTTP ' + r.status); return; }}
    if (d.state) renderGuide(d.state);
    st.textContent = d.ok ? 'Plan ejecutado correctamente.' : (d.error || 'Sin pasos pendientes.');
  }} catch (e) {{
    st.textContent = 'Error de red: ' + (e?.message || e);
  }}
}}

async function runDirectTool() {{
  const tool = document.getElementById('directToolPick').value;
  if (!tool) return;
  const st = document.getElementById('voiceStatus');
  st.textContent = 'Ejecutando ' + tool + '...';
  try {{
    const r = await apiFetch('/guide/execute-step', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ tool, params: {{}} }})
    }});
    const d = await r.json().catch(() => ({{}}));
    if (!r.ok) {{ st.textContent = d.error || ('HTTP ' + r.status); return; }}
    if (d.state) renderGuide(d.state);
    st.textContent = d.ok ? ('Herramienta ' + tool + ' ejecutada.') : (d.error || 'Error');
  }} catch (e) {{
    st.textContent = 'Error de red: ' + (e?.message || e);
  }}
}}

async function toggleVoice() {{
  const btn = document.getElementById('micBtn');
  const st = document.getElementById('voiceStatus');
  if (mediaRecorder && mediaRecorder.state === 'recording') {{
    mediaRecorder.stop();
    btn.classList.remove('rec');
    btn.textContent = 'Hablar con Andromeda (Voz)';
    st.textContent = 'Transcribiendo y ejecutando...';
    return;
  }}
  try {{
    const stream = await navigator.mediaDevices.getUserMedia({{ audio: true }});
    audioChunks = [];
    const mimePick = (typeof MediaRecorder.isTypeSupported === 'function' && MediaRecorder.isTypeSupported('audio/webm'))
      ? 'audio/webm'
      : ((typeof MediaRecorder.isTypeSupported === 'function' && MediaRecorder.isTypeSupported('audio/mp4')) ? 'audio/mp4' : '');
    mediaRecorder = mimePick ? new MediaRecorder(stream, {{ mimeType: mimePick }}) : new MediaRecorder(stream);
    const chosenMime = mediaRecorder.mimeType || mimePick || 'audio/mp4';
    mediaRecorder.ondataavailable = (e) => audioChunks.push(e.data);
    mediaRecorder.onstop = async () => {{
      stream.getTracks().forEach((t) => t.stop());
      const blob = new Blob(audioChunks, {{ type: chosenMime }});
      const reader = new FileReader();
      reader.onloadend = async () => {{
        try {{
          const b64 = String(reader.result || '').split(',')[1] || '';
          const lang = document.getElementById('langPick')?.value || 'es';
          const r = await apiFetch('/voice/command', {{
            method: 'POST',
            headers: {{ 'Content-Type': 'application/json' }},
            body: JSON.stringify({{ audioBase64: b64, mimeType: chosenMime, language: lang, modelId: document.getElementById('globalModel').value }})
          }});
          const d = await r.json().catch(() => ({{}}));
          if (!r.ok) {{ st.textContent = d.error || ('HTTP ' + r.status); return; }}
          if (d.state) renderGuide(d.state);
          st.textContent = d.transcript ? ('Escuché: "' + d.transcript + '"') : (d.error || 'Listo');
          const audioSrc = d.audioDataUri || (d.audioBase64 ? ('data:audio/mp3;base64,' + d.audioBase64) : '');
          if (audioSrc) {{
            const au = document.getElementById('voiceAudio');
            au.src = audioSrc;
            au.style.display = 'block';
            au.play().catch(() => {{}});
          }}
        }} catch (e) {{
          st.textContent = 'Error de red (voz): ' + (e?.message || e);
        }}
      }};
      reader.readAsDataURL(blob);
    }};
    mediaRecorder.start();
    btn.classList.add('rec');
    btn.textContent = 'Detener y Enviar Voz';
    st.textContent = 'Grabando... toca de nuevo para enviar.';
  }} catch (e) {{
    st.textContent = 'Micrófono requiere HTTPS o permisos: ' + e.message;
  }}
}}

async function startSuperCompany() {{
  const out = document.getElementById('seOut');
  const bar = document.getElementById('seBar');
  out.textContent = 'Iniciando creación de Super Empresa...';
  bar.style.width = '15%';
  try {{
    const r = await apiFetch('/super-company/start', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{
        companyName: document.getElementById('seName').value.trim() || 'Mi Super Empresa',
        goal: document.getElementById('seGoal').value.trim(),
        targetLanguage: document.getElementById('langPick')?.value || 'es'
      }})
    }});
    const d = await r.json().catch(() => ({{}}));
    if (!r.ok || !d.jobId) {{
      bar.style.width = '0%';
      out.textContent = d.error || JSON.stringify(d, null, 2);
      return;
    }}
    const jobId = d.jobId;
    const poll = setInterval(async () => {{
      try {{
        const sr = await apiFetch('/super-company/status/' + jobId);
        if (!sr.ok) {{
          clearInterval(poll);
          out.textContent = 'Error consultando estado (HTTP ' + sr.status + ')';
          return;
        }}
        const sd = await sr.json().catch(() => ({{}}));
        const job = sd.job || sd;
        bar.style.width = (job.progress || 25) + '%';
        out.textContent = (job.logs || []).join('\\n') || JSON.stringify(job, null, 2);
        if (job.status === 'completed' || job.status === 'error' || job.status === 'failed' || job.status === 'cancelled') {{
          clearInterval(poll);
        }}
      }} catch (pe) {{
        clearInterval(poll);
        out.textContent = 'Error de red consultando job: ' + (pe?.message || pe);
      }}
    }}, 2500);
  }} catch (e) {{
    bar.style.width = '0%';
    out.textContent = 'Error de red: ' + (e?.message || e);
  }}
}}

async function runResearch() {{
  const out = document.getElementById('rlOut');
  out.textContent = 'Buscando en PubMed, ClinicalTrials, OpenAlex, Europe PMC y arXiv...';
  try {{
    const r = await apiFetch('/research-lab/start', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{
        topic: document.getElementById('rlTopic').value.trim() || 'Oncología inmunoterapia',
        domainId: document.getElementById('rlPreset').value || 'oncology-medicine',
        targetLanguage: document.getElementById('langPick').value || 'es'
      }})
    }});
    const d = await r.json().catch(() => ({{}}));
    out.textContent = !r.ok ? (d.error || ('HTTP ' + r.status)) : JSON.stringify(d, null, 2);
  }} catch (e) {{
    out.textContent = 'Error de red: ' + (e?.message || e);
  }}
}}

async function runCyberSearch() {{
  const out = document.getElementById('cyOut');
  out.textContent = 'Buscando repositorios defensivos en GitHub...';
  try {{
    const r = await apiFetch('/cybersecurity-lab/search-repos', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ query: document.getElementById('cyQuery').value.trim() || 'owasp appsec' }})
    }});
    const d = await r.json().catch(() => ({{}}));
    out.textContent = !r.ok ? (d.error || ('HTTP ' + r.status)) : JSON.stringify(d, null, 2);
  }} catch (e) {{
    out.textContent = 'Error de red: ' + (e?.message || e);
  }}
}}

async function runCouncil() {{
  const out = document.getElementById('cOut');
  out.textContent = 'Debatiendo con los 3 modelos...';
  try {{
    const r = await apiFetch('/council/run', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{
        preset: document.getElementById('cPreset').value,
        topic: document.getElementById('cTopic').value.trim(),
        models: [document.getElementById('cM1').value, document.getElementById('cM2').value, document.getElementById('cM3').value],
        judgeModel: document.getElementById('cJudge').value
      }})
    }});
    const d = await r.json().catch(() => ({{}}));
    if (!r.ok) {{ out.textContent = d.error || ('HTTP ' + r.status); return; }}
    out.textContent = d.report || d.verdict || JSON.stringify(d, null, 2);
  }} catch (e) {{
    out.textContent = 'Error de red: ' + (e?.message || e);
  }}
}}

async function genYtScript() {{
  const out = document.getElementById('vOut');
  out.textContent = 'Generando paquete viral...';
  try {{
    const r = await apiFetch('/video/youtube-script', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ topic: document.getElementById('vTitle').value.trim(), modelId: document.getElementById('globalModel').value }})
    }});
    const d = await r.json().catch(() => ({{}}));
    if (!r.ok) {{ out.textContent = d.error || ('HTTP ' + r.status); return; }}
    if (d.package || d.script) document.getElementById('vScript').value = d.package || d.script;
    out.textContent = JSON.stringify(d, null, 2);
  }} catch (e) {{
    out.textContent = 'Error de red: ' + (e?.message || e);
  }}
}}

async function renderMp4() {{
  const out = document.getElementById('vOut');
  const dl = document.getElementById('vDownload');
  dl.replaceChildren();
  out.textContent = 'Renderizando MP4...';
  try {{
    const r = await apiFetch('/video/render-quick', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{
        title: document.getElementById('vTitle').value.trim() || 'ANDROMEDA Short',
        scriptText: document.getElementById('vScript').value.trim() || 'Demo móvil ANDROMEDA OS',
        aspectRatio: document.getElementById('vRatio').value
      }})
    }});
    const d = await r.json().catch(() => ({{}}));
    out.textContent = !r.ok ? (d.error || ('HTTP ' + r.status)) : JSON.stringify(d, null, 2);
    if (r.ok && d.ok && d.filename) {{
      const tok = localStorage.getItem(TOKEN_KEY) || '';
      const a = document.createElement('a');
      a.className = 'dl';
      a.href = '/video/download/' + encodeURIComponent(d.filename) + (tok ? ('?token=' + encodeURIComponent(tok)) : '');
      a.download = d.filename;
      a.textContent = 'Descargar MP4 (' + d.filename + ')';
      dl.appendChild(a);
    }}
  }} catch (e) {{
    out.textContent = 'Error de red: ' + (e?.message || e);
  }}
}}

async function runCtrl() {{
  const out = document.getElementById('out');
  const act = document.getElementById('action').value;
  const prompt = document.getElementById('prompt').value.trim();
  out.textContent = 'Ejecutando...';
  try {{
    let r;
    if (act === 'status') {{
      r = await apiFetch('/watchdog/status');
    }} else if (act === 'schedules') {{
      r = await apiFetch('/schedules');
    }} else if (act === 'rag') {{
      r = await apiFetch('/rag/query', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }}, body: JSON.stringify({{ query: prompt || 'andromeda' }}) }});
    }} else {{
      r = await apiFetch('/run-task', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }}, body: JSON.stringify({{ prompt, live: false }}) }});
    }}
    const d = await r.json().catch(() => ({{}}));
    if (!r.ok) {{ out.textContent = d.error || ('HTTP ' + r.status); return; }}
    out.textContent = (act !== 'status' && act !== 'schedules' && act !== 'rag') ? (d.report || JSON.stringify(d, null, 2)) : JSON.stringify(d, null, 2);
  }} catch (e) {{
    out.textContent = 'Error de red: ' + (e?.message || e);
  }}
}}

document.getElementById('langPick').addEventListener('change', async (e) => {{
  const code = e.target.value;
  try {{
    const r = await apiFetch('/settings/language', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ language: code, resetWelcome: false }})
    }});
    if (!r.ok) {{
      const st = document.getElementById('voiceStatus');
      if (st) st.textContent = 'Error cambiando idioma (HTTP ' + r.status + ')';
    }}
  }} catch (_err) {{}}
}});

document.getElementById('btnSendGuide').addEventListener('click', () => sendGuide());
document.getElementById('btnExecPlan').addEventListener('click', execGuidePlan);
document.getElementById('btnRunDirect').addEventListener('click', runDirectTool);
document.getElementById('micBtn').addEventListener('click', toggleVoice);
document.getElementById('btnStartSe').addEventListener('click', startSuperCompany);
document.getElementById('btnRunResearch').addEventListener('click', runResearch);
document.getElementById('btnCyberSearch').addEventListener('click', runCyberSearch);
document.getElementById('btnRunCouncil').addEventListener('click', runCouncil);
document.getElementById('btnGenYt').addEventListener('click', genYtScript);
document.getElementById('btnRenderMp4').addEventListener('click', renderMp4);
document.getElementById('btnRunCtrl').addEventListener('click', runCtrl);

document.getElementById('btnSaveToken').addEventListener('click', () => {{
  const val = document.getElementById('tokenInput').value.trim();
  localStorage.setItem(TOKEN_KEY, val);
  document.getElementById('out').textContent = val ? 'Token guardado.' : 'Token limpiado.';
  loadInitial();
}});

document.getElementById('btnCopyPair').addEventListener('click', async () => {{
  const out = document.getElementById('out');
  try {{
    const r = await apiFetch('/mobile/pair');
    const d = await r.json().catch(() => ({{}}));
    if (!r.ok) {{ out.textContent = d.error || ('HTTP ' + r.status); return; }}
    if (d.mobileUrl && navigator.clipboard) {{
      try {{ await navigator.clipboard.writeText(d.mobileUrl); }} catch (_e) {{}}
    }}
    out.textContent = 'Enlace móvil: ' + (d.mobileUrl || JSON.stringify(d));
  }} catch (e) {{
    out.textContent = 'Error de red: ' + (e?.message || e);
  }}
}});

document.getElementById('btnResumeHitl').addEventListener('click', async () => {{
  const out = document.getElementById('out');
  try {{
    const r = await apiFetch('/hitl/resume', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }}, body: JSON.stringify({{ note: 'Aprobado desde /mobile' }}) }});
    const d = await r.json().catch(() => ({{}}));
    out.textContent = r.ok ? 'Pausa HITL reanudada.' : (d.error || ('HTTP ' + r.status));
  }} catch (e) {{
    out.textContent = 'Error de red: ' + (e?.message || e);
  }}
}});

document.getElementById('btnTokenSaver').addEventListener('click', async () => {{
  const out = document.getElementById('out');
  try {{
    const r = await apiFetch('/enterprise/token-saver');
    const d = await r.json().catch(() => ({{}}));
    out.textContent = r.ok ? JSON.stringify(d, null, 2) : (d.error || ('HTTP ' + r.status));
  }} catch (e) {{
    out.textContent = 'Error de red: ' + (e?.message || e);
  }}
}});

window.addEventListener('beforeinstallprompt', (e) => {{
  e.preventDefault();
  deferredInstallPrompt = e;
  document.getElementById('installBar').style.display = 'flex';
}});

document.getElementById('installBtn').addEventListener('click', async () => {{
  if (!deferredInstallPrompt) return;
  deferredInstallPrompt.prompt();
  await deferredInstallPrompt.userChoice;
  deferredInstallPrompt = null;
  document.getElementById('installBar').style.display = 'none';
}});

if ('serviceWorker' in navigator) {{
  navigator.serviceWorker.register('/mobile/sw.js').catch(() => {{}});
}}

document.getElementById('btnGoToken')?.addEventListener('click', () => openTab('ctrl'));
(function initSlashChips() {{
  const bar = document.getElementById('slashBar');
  const inp = document.getElementById('guideInput');
  if (!bar || !inp) return;
  const cmds = ['/grill-me ', '/plan ', '/boost ', '/goal ', '/teamwork ', '/schedule cada 60 min ', '/learn ', '/compact', '/swarm-scale '];
  bar.replaceChildren();
  for (const c of cmds) {{
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'chip';
    btn.style.flexShrink = '0';
    btn.style.borderColor = '#38bdf866';
    btn.style.color = '#7dd3fc';
    btn.textContent = c.trim().split(' ')[0];
    btn.addEventListener('click', () => {{
      inp.value = c + (c === '/compact' ? '' : inp.value);
      inp.focus();
    }});
    bar.appendChild(btn);
  }}
}})();
let teachTick = null;
let teachStartedAt = 0;

function formatElapsed(sec) {{
  const m = String(Math.floor(sec / 60)).padStart(2, '0');
  const s = String(sec % 60).padStart(2, '0');
  return m + ':' + s;
}}

async function refreshTeachUi() {{
  try {{
    const [stR, lsR] = await Promise.all([apiFetch('/teach-task/status'), apiFetch('/teach-task/list')]);
    const st = await stR.json();
    const ls = await lsR.json();
    const badge = document.getElementById('teachBadge');
    const recBox = document.getElementById('teachRecBox');
    const studio = document.getElementById('teachStudio');
    const stepList = document.getElementById('teachStepList');
    const tasksList = document.getElementById('teachTasksList');
    const startBtn = document.getElementById('btnTeachStart');
    if (st.recording && st.session) {{
      if (studio) studio.style.display = 'block';
      if (recBox) recBox.style.display = 'block';
      if (badge) {{ badge.textContent = 'REC ●'; badge.style.background = '#e11d48'; badge.style.color = '#fff'; }}
      if (startBtn) startBtn.disabled = true;
      if (!teachStartedAt) teachStartedAt = Date.now() - (st.session.elapsedSeconds || 0) * 1000;
      const timerEl = document.getElementById('teachTimer');
      if (timerEl) timerEl.textContent = 'REC ● ' + formatElapsed(Math.floor((Date.now() - teachStartedAt) / 1000)) + ' · ' + (st.session.steps || []).length + ' pasos';
      if (!teachTick) {{
        teachTick = setInterval(() => {{
          const el = document.getElementById('teachTimer');
          if (el && teachStartedAt) {{
            const txt = el.textContent || '';
            const suffix = txt.includes('·') ? txt.split('·')[1] : ' 0 pasos';
            el.textContent = 'REC ● ' + formatElapsed(Math.floor((Date.now() - teachStartedAt) / 1000)) + ' ·' + suffix;
          }}
        }}, 1000);
      }}
      if (stepList) {{
        stepList.replaceChildren();
        for (const s of (st.session.steps || [])) {{
          const row = document.createElement('div');
          row.style.cssText = 'font-size:11px;padding:4px 7px;border-radius:7px;background:#020617;border:1px solid #334155;color:#e2e8f0;';
          row.textContent = '#' + s.index + ' [' + s.action + '] ' + (s.target || '') + (s.value ? ' = ' + s.value : '');
          stepList.appendChild(row);
        }}
      }}
    }} else {{
      if (recBox) recBox.style.display = 'none';
      if (badge) {{ badge.textContent = (ls.total || 0) + ' LISTAS'; badge.style.background = '#0f766e'; badge.style.color = '#ccfbf1'; }}
      if (startBtn) startBtn.disabled = false;
      teachStartedAt = 0;
      if (teachTick) {{ clearInterval(teachTick); teachTick = null; }}
    }}
    if (tasksList) {{
      tasksList.replaceChildren();
      for (const tk of (ls.tasks || []).slice(0, 8)) {{
        const card = document.createElement('div');
        card.style.cssText = 'padding:7px 9px;border-radius:9px;background:#020617;border:1px solid #334155;font-size:11.5px;';
        const title = document.createElement('div');
        title.style.cssText = 'font-weight:700;color:#fff;margin-bottom:4px;';
        title.textContent = tk.name + ' · ' + (tk.stepsCount || 0) + ' pasos' + (tk.scheduleEnabled ? (' · cada ' + tk.intervalHours + 'h') : '');
        const btnRow = document.createElement('div');
        btnRow.style.cssText = 'display:flex;gap:6px;';
        const runB = document.createElement('button');
        runB.type = 'button'; runB.textContent = 'Ejecutar'; runB.style.cssText = 'padding:5px 8px;font-size:11px;width:auto;';
        runB.addEventListener('click', async () => {{
          const sEl = document.getElementById('teachStatus');
          if (sEl) sEl.textContent = 'Ejecutando ' + tk.name + '...';
          const r = await apiFetch('/teach-task/run', {{ method:'POST', headers:{{'Content-Type':'application/json'}}, body: JSON.stringify({{ taskId: tk.id }}) }}).then(x => x.json());
          if (sEl) {{
            if (r.status === 'paused_hitl') sEl.textContent = 'PAUSADO HITL: ' + (r.hitlReason || '') + ' (run ' + r.runId + ')';
            else sEl.textContent = (r.status || '').toUpperCase() + ': ' + (r.passedSteps || 0) + '/' + (r.totalSteps || 0) + ' pasos OK';
          }}
          if (r.status === 'paused_hitl' && r.runId) {{
            btnRow.querySelectorAll('[data-hitl-approve]').forEach((el) => el.remove());
            const resB = document.createElement('button');
            resB.setAttribute('data-hitl-approve', r.runId);
            resB.type = 'button'; resB.textContent = 'Aprobar HITL'; resB.style.cssText = 'padding:5px 8px;font-size:11px;width:auto;background:#f59e0b;color:#020617;';
            resB.addEventListener('click', async () => {{
              const rr = await apiFetch('/teach-task/resume', {{ method:'POST', headers:{{'Content-Type':'application/json'}}, body: JSON.stringify({{ runId: r.runId, note: 'Aprobado desde móvil' }}) }}).then(x => x.json());
              if (sEl) sEl.textContent = 'HITL reanudado: ' + (rr.status || '').toUpperCase() + ' (' + (rr.passedSteps || 0) + '/' + (rr.totalSteps || 0) + ')';
              resB.remove();
            }});
            btnRow.appendChild(resB);
          }}
        }});
        const delB = document.createElement('button');
        delB.type = 'button'; delB.textContent = 'Borrar'; delB.style.cssText = 'padding:5px 8px;font-size:11px;width:auto;background:#9f1239;color:#fff;';
        delB.addEventListener('click', async () => {{
          await apiFetch('/teach-task/delete', {{ method:'POST', headers:{{'Content-Type':'application/json'}}, body: JSON.stringify({{ taskId: tk.id }}) }});
          refreshTeachUi();
        }});
        btnRow.appendChild(runB);
        btnRow.appendChild(delB);
        card.appendChild(title);
        card.appendChild(btnRow);
        tasksList.appendChild(card);
      }}
    }}
  }} catch (_e) {{}}
}}

document.getElementById('btnTeachToggle')?.addEventListener('click', () => {{
  const st = document.getElementById('teachStudio');
  if (st) st.style.display = (st.style.display === 'none' || !st.style.display) ? 'block' : 'none';
  refreshTeachUi();
}});

document.getElementById('btnTeachStart')?.addEventListener('click', async () => {{
  const name = (document.getElementById('teachName')?.value || '').trim() || 'Tarea Móvil';
  const targetUrl = (document.getElementById('teachUrl')?.value || '').trim();
  const sEl = document.getElementById('teachStatus');
  try {{
    const resp = await apiFetch('/teach-task/start', {{
      method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ name, targetUrl, mode: 'hybrid', language: document.getElementById('langPick')?.value || 'es' }})
    }});
    const r = await resp.json().catch(() => ({{}}));
    if (!resp.ok || !r.ok) {{
      if (sEl) sEl.textContent = r.error || ('Error iniciando grabación (HTTP ' + resp.status + ')');
      return;
    }}
    if (sEl) sEl.textContent = 'Grabando "' + name + '" — añade pasos y guarda 24/7.';
    teachStartedAt = Date.now();
    refreshTeachUi();
  }} catch (e) {{
    if (sEl) sEl.textContent = 'Error de red: ' + (e?.message || e);
  }}
}});

document.getElementById('btnTeachAddStep')?.addEventListener('click', async () => {{
  const action = document.getElementById('teachStepAct')?.value || 'click';
  const target = (document.getElementById('teachStepTarget')?.value || '').trim();
  const val = (document.getElementById('teachStepVal')?.value || '').trim();
  const body = {{ action, target, value: val }};
  if (action === 'assert') {{ body.assertOp = 'contains'; body.assertExpected = val; }}
  if (action === 'hitl_pause') {{ body.hitlReason = target || val || 'Aprobación 2FA en móvil'; }}
  const sEl = document.getElementById('teachStatus');
  try {{
    const resp = await apiFetch('/teach-task/record-step', {{
      method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify(body)
    }});
    const r = await resp.json().catch(() => ({{}}));
    if (!resp.ok || !r.ok) {{
      if (sEl) sEl.textContent = r.error || ('Error en paso (HTTP ' + resp.status + ')');
      return;
    }}
    if (document.getElementById('teachStepTarget')) document.getElementById('teachStepTarget').value = '';
    if (document.getElementById('teachStepVal')) document.getElementById('teachStepVal').value = '';
    if (sEl) sEl.textContent = 'Paso #' + (r.stepsCount || 0) + ' guardado' + (r.redacted ? ' (secreto ocultado)' : '');
    refreshTeachUi();
  }} catch (e) {{
    if (sEl) sEl.textContent = 'Error de red: ' + (e?.message || e);
  }}
}});

document.getElementById('btnTeachStop')?.addEventListener('click', async () => {{
  const hrs = Number(document.getElementById('teachInterval')?.value || 0);
  const sEl = document.getElementById('teachStatus');
  try {{
    const resp = await apiFetch('/teach-task/stop-and-compile', {{
      method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ intervalHours: hrs, autoSchedule: hrs > 0 }})
    }});
    const r = await resp.json().catch(() => ({{}}));
    if (!resp.ok || !r.ok) {{
      if (sEl) sEl.textContent = r.error || ('Error compilando (HTTP ' + resp.status + ')');
      return;
    }}
    if (sEl) sEl.textContent = 'Compilada "' + (r.task?.name || '') + '" + SKILL.md' + (hrs > 0 ? (' · cada ' + hrs + 'h') : '');
    refreshTeachUi();
  }} catch (e) {{
    if (sEl) sEl.textContent = 'Error de red: ' + (e?.message || e);
  }}
}});

const _initTok = initToken();
if (_initTok || location.hostname === '127.0.0.1' || location.hostname === 'localhost') {{
  setTimeout(refreshTeachUi, 600);
}}
if (_initTok || location.hostname === '127.0.0.1' || location.hostname === 'localhost') {{
  loadInitial();
}} else {{
  const _ab = document.getElementById('authBanner');
  if (_ab) _ab.style.display = 'flex';
}}
</script>
</body>
</html>"""
