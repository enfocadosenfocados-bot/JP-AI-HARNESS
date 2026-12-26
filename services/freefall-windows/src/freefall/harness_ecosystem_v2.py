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
        mn = re.search(r"^name:\s*(.+)$", block, re.MULTILINE)
        md = re.search(r"^description:\s*(.+)$", block, re.MULTILINE)
        if mn:
            name = mn.group(1).strip().strip("\"'")
        if md:
            desc = md.group(1).strip().strip("\"'")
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
    if BOTS_HOME_DIR.exists():
        sources.extend(BOTS_HOME_DIR.rglob("*.md"))
    if DOWNLOADS_DIR.exists():
        for fp in DOWNLOADS_DIR.iterdir():
            if fp.is_file() and fp.suffix.lower() in (".pdf", ".xlsx", ".csv", ".md", ".txt", ".py"):
                sources.append(fp)
    if SKILLS_MEMORY_FILE.exists():
        sources.append(SKILLS_MEMORY_FILE)
    for fp in sources[:120]:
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
# 6. RESPONSIVE MOBILE WEB DASHBOARD (GET /mobile)
# ============================================================================

def render_mobile_dashboard_html() -> str:
    secret = str(get_remote_config().get("webhookSecret") or "jp-harness-local")
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no" />
<meta name="apple-mobile-web-app-capable" content="yes" />
<meta name="theme-color" content="#070b14" />
<title>ANDROMEDA OS — App Móvil & Voz</title>
<style>
  :root {{ --bg:#070b14; --card:#0f172a; --border:#1e293b; --accent:#34d399; --accent2:#818cf8; --txt:#e2e8f0; --muted:#94a3b8; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--txt); padding-bottom:76px; }}
  .topbar {{ position:sticky; top:0; z-index:20; background:#0b1120ee; backdrop-filter:blur(10px); border-bottom:1px solid var(--border); padding:10px 12px; display:flex; align-items:center; justify-content:space-between; gap:8px; }}
  .brand {{ font-weight:800; font-size:15px; background:linear-gradient(90deg,#34d399,#38bdf8,#a78bfa); -webkit-background-clip:text; color:transparent; }}
  .topbar select {{ width:auto; max-width:56%; margin:0; padding:6px 8px; font-size:12px; background:#020617; color:#fff; border:1px solid #334155; border-radius:8px; }}
  .wrap {{ padding:12px; max-width:680px; margin:0 auto; }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:14px; padding:12px; margin-bottom:12px; }}
  h2 {{ margin:0 0 8px; font-size:15px; color:var(--accent); }}
  label {{ font-size:11px; color:var(--muted); display:block; margin:6px 0 4px; }}
  input, select, textarea {{ width:100%; background:#020617; color:#fff; border:1px solid #334155; border-radius:10px; padding:10px; margin-bottom:8px; font-size:14px; }}
  button {{ width:100%; background:linear-gradient(90deg,#10b981,#059669); color:#020617; font-weight:700; border:0; border-radius:10px; padding:11px; font-size:14px; cursor:pointer; }}
  button.sec {{ background:#1e293b; color:#e2e8f0; margin-top:6px; }}
  button.voice {{ background:linear-gradient(90deg,#6366f1,#a855f7); color:#fff; font-size:15px; padding:13px; margin-bottom:8px; }}
  button.voice.rec {{ background:linear-gradient(90deg,#ef4444,#f97316); animation:pulse 1s infinite; }}
  @keyframes pulse {{ 0%,100% {{ opacity:1; }} 50% {{ opacity:.7; }} }}
  .chips {{ display:flex; flex-wrap:wrap; gap:6px; margin-bottom:8px; }}
  .chip {{ width:auto; font-size:11px; padding:6px 10px; border-radius:999px; background:#1e293b; color:#cbd5e1; border:1px solid #334155; }}
  .chatbox {{ max-height:310px; overflow:auto; display:flex; flex-direction:column; gap:8px; margin-bottom:8px; }}
  .msg {{ padding:9px 11px; border-radius:12px; font-size:13px; line-height:1.45; white-space:pre-wrap; }}
  .msg.u {{ background:#1d4ed833; border:1px solid #3b82f655; align-self:flex-end; max-width:90%; }}
  .msg.a {{ background:#020617; border:1px solid #1e293b; align-self:flex-start; width:100%; }}
  pre {{ white-space:pre-wrap; background:#020617; padding:10px; border-radius:10px; font-size:12px; max-height:320px; overflow:auto; border:1px solid #1e293b; }}
  .row {{ display:grid; grid-template-columns:1fr 1fr; gap:8px; }}
  .tab {{ display:none; }}
  .tab.active {{ display:block; }}
  .nav {{ position:fixed; bottom:0; left:0; right:0; z-index:30; background:#0b1120f5; border-top:1px solid var(--border); display:grid; grid-template-columns:repeat(5,1fr); padding:6px 4px; }}
  .nav button {{ background:transparent; color:var(--muted); font-size:10px; padding:6px 2px; border-radius:8px; font-weight:600; }}
  .nav button.active {{ color:var(--accent); background:#10b9811a; }}
  .bar {{ height:8px; background:#020617; border-radius:99px; overflow:hidden; margin:8px 0; }}
  .bar > div {{ height:100%; background:linear-gradient(90deg,#10b981,#38bdf8); width:0%; transition:width .4s; }}
</style>
</head>
<body>
  <div class="topbar">
    <div class="brand">🌌 ANDROMEDA OS</div>
    <select id="globalModel" title="Modelo LLM Global"><option value="auto">🤖 Auto (Smart)</option></select>
  </div>

  <div class="wrap">
    <!-- TAB 1: GUÍA MAESTRO + VOZ -->
    <div id="tab-guide" class="tab active">
      <div class="card">
        <h2>🧭 Guía Maestro + Control por Voz</h2>
        <button id="micBtn" class="voice" onclick="toggleVoice()">🎤 Mantén o Toca para Hablar con Andromeda</button>
        <div id="voiceStatus" style="font-size:11px;color:#94a3b8;margin-bottom:8px;">STT local (faster-whisper) + Respuesta hablada (edge-tts)</div>
        <audio id="voiceAudio" controls style="width:100%;display:none;margin-bottom:8px;"></audio>
        <div id="guideChat" class="chatbox"></div>
        <div id="guideChips" class="chips"></div>
        <textarea id="guideInput" rows="2" placeholder="Escribe o dicta tu orden al Guía Maestro..."></textarea>
        <div class="row">
          <button onclick="sendGuide()">Enviar</button>
          <button class="sec" style="margin-top:0" onclick="execGuidePlan()">🚀 Ejecutar Plan</button>
        </div>
      </div>
    </div>

    <!-- TAB 2: CONSEJO 3-LLM -->
    <div id="tab-council" class="tab">
      <div class="card">
        <h2>🧠 Consejo Multi-LLM (3 Modelos)</h2>
        <label>Modo del Consejo</label>
        <select id="cPreset">
          <option value="monetizacion">💰 Monetización</option>
          <option value="programacion">💻 Programación</option>
          <option value="investigacion">🔬 Investigación</option>
          <option value="growth">📈 Growth & Marketing</option>
          <option value="automatizacion">🤖 Automatización</option>
          <option value="redteam">⚖️ Red Team / Riesgos</option>
        </select>
        <div class="row">
          <div><label>Experto 1</label><select id="cM1" class="m-pick"></select></div>
          <div><label>Experto 2</label><select id="cM2" class="m-pick"></select></div>
        </div>
        <div class="row">
          <div><label>Experto 3</label><select id="cM3" class="m-pick"></select></div>
          <div><label>Juez / Moderador</label><select id="cJudge" class="m-pick"></select></div>
        </div>
        <textarea id="cTopic" rows="3" placeholder="Tema o decisión a debatir por los 3 modelos..."></textarea>
        <button onclick="runCouncil()">⚡ Iniciar Debate Multi-LLM</button>
        <pre id="cOut" style="margin-top:8px;">Listo para debatir.</pre>
      </div>
    </div>

    <!-- TAB 3: SUPER EMPRESA -->
    <div id="tab-super" class="tab">
      <div class="card">
        <h2>🚀 Creador Super Empresa</h2>
        <label>Nombre de tu Empresa / Proyecto</label>
        <input id="seName" placeholder="Ej: Agencia IA B2B o Mi SaaS" />
        <label>Objetivo Completo</label>
        <textarea id="seGoal" rows="3" placeholder="Describe qué quieres construir y facturar..."></textarea>
        <button onclick="startSuperCompany()">🚀 Crear Super Empresa (Rust + Skills)</button>
        <div class="bar"><div id="seBar"></div></div>
        <pre id="seOut">Esperando objetivo...</pre>
      </div>
    </div>

    <!-- TAB 4: VIDEO & YOUTUBE STUDIO -->
    <div id="tab-video" class="tab">
      <div class="card">
        <h2>🎬 Video & YouTube Studio</h2>
        <label>Tema / Título del Video</label>
        <input id="vTitle" placeholder="Ej: 3 Automatizaciones IA que ahorran 20 horas" />
        <label>Guion o Ideas</label>
        <textarea id="vScript" rows="3" placeholder="Escribe el guion para narrar o genera el paquete viral primero..."></textarea>
        <label>Formato</label>
        <select id="vRatio"><option value="9:16">📱 9:16 Shorts / Reels / TikTok</option><option value="16:9">🖥️ 16:9 YouTube Horizontal</option></select>
        <div class="row">
          <button onclick="genYtScript()">✨ Guion Viral</button>
          <button class="sec" style="margin-top:0" onclick="renderMp4()">🎞️ Render MP4</button>
        </div>
        <div id="vDownload" style="margin-top:8px;"></div>
        <pre id="vOut" style="margin-top:8px;">Listo para producir.</pre>
      </div>
    </div>

    <!-- TAB 5: CONTROL & HITL -->
    <div id="tab-ctrl" class="tab">
      <div class="card">
        <h2>⚙️ Control Freefall, HITL & Token Saver</h2>
        <label>PIN / Secret</label>
        <input id="secret" value="{secret}" />
        <label>Acción Rápida</label>
        <select id="action">
          <option value="task">🖥️ Tarea Autónoma Freefall</option>
          <option value="rag">📚 Buscar en Memoria RAG</option>
          <option value="status">🛡️ Estado Watchdog & Costos</option>
        </select>
        <textarea id="prompt" rows="2" placeholder="Orden directa..."></textarea>
        <button onclick="runCmd()">Ejecutar Orden</button>
        <button class="sec" onclick="resumeHitl()">✅ Aprobar / Reanudar Pausa HITL</button>
        <button class="sec" onclick="checkTokenSaver()">⚡ Ver Ahorro de Tokens (lean-ctx)</button>
        <pre id="out" style="margin-top:8px;">Listo.</pre>
      </div>
    </div>
  </div>

  <div class="nav">
    <button class="active" onclick="openTab('guide',this)">🧭<br>Guía/Voz</button>
    <button onclick="openTab('council',this)">🧠<br>Consejo</button>
    <button onclick="openTab('super',this)">🚀<br>Empresa</button>
    <button onclick="openTab('video',this)">🎬<br>Video</button>
    <button onclick="openTab('ctrl',this)">⚙️<br>Control</button>
  </div>

<script>
let mediaRecorder = null;
let audioChunks = [];

function openTab(name, btn) {{
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.getElementById('tab-' + name).classList.add('active');
  document.querySelectorAll('.nav button').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
}}

async function loadModels() {{
  try {{
    const r = await fetch('/models/catalog');
    const d = await r.json();
    const models = d.models || [];
    const opts = models.map(m => `<option value="${{m.id}}">${{m.label}}${{m.available ? '' : ' (configurar key)'}}</option>`).join('');
    document.getElementById('globalModel').innerHTML = opts;
    document.querySelectorAll('.m-pick').forEach(sel => sel.innerHTML = opts);
  }} catch (e) {{}}
}}

function renderGuide(st) {{
  const box = document.getElementById('guideChat');
  box.innerHTML = (st.messages || []).map(m => `<div class="msg ${{m.role === 'user' ? 'u' : 'a'}}">${{m.text}}</div>`).join('');
  box.scrollTop = box.scrollHeight;
  const chips = document.getElementById('guideChips');
  chips.innerHTML = (st.quickReplies || []).map(q => `<button class="chip" onclick="sendGuide(${{JSON.stringify(q)}})">${{q}}</button>`).join('');
}}

async function loadGuide() {{
  try {{
    const r = await fetch('/guide/state');
    const d = await r.json();
    if (d.state) renderGuide(d.state);
  }} catch (e) {{}}
}}

async function sendGuide(presetMsg) {{
  const inp = document.getElementById('guideInput');
  const msg = (presetMsg !== undefined ? presetMsg : inp.value).trim();
  if (!msg) return;
  inp.value = '';
  const r = await fetch('/guide/chat', {{
    method: 'POST', headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{ message: msg, modelId: document.getElementById('globalModel').value }})
  }});
  const d = await r.json();
  if (d.state) renderGuide(d.state);
}}

async function execGuidePlan() {{
  document.getElementById('voiceStatus').textContent = '⏳ Ejecutando plan del Guía Maestro...';
  const r = await fetch('/guide/execute-all', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: '{{}}' }});
  const d = await r.json();
  if (d.state) renderGuide(d.state);
  document.getElementById('voiceStatus').textContent = d.ok ? '✅ Plan ejecutado.' : (d.error || 'Sin pasos pendientes.');
}}

async function toggleVoice() {{
  const btn = document.getElementById('micBtn');
  const st = document.getElementById('voiceStatus');
  if (mediaRecorder && mediaRecorder.state === 'recording') {{
    mediaRecorder.stop();
    btn.classList.remove('rec');
    btn.textContent = '🎤 Mantén o Toca para Hablar con Andromeda';
    st.textContent = '⏳ Transcribiendo y ejecutando tu voz...';
    return;
  }}
  try {{
    const stream = await navigator.mediaDevices.getUserMedia({{ audio: true }});
    audioChunks = [];
    mediaRecorder = new MediaRecorder(stream);
    mediaRecorder.ondataavailable = e => audioChunks.push(e.data);
    mediaRecorder.onstop = async () => {{
      stream.getTracks().forEach(t => t.stop());
      const blob = new Blob(audioChunks, {{ type: 'audio/webm' }});
      const reader = new FileReader();
      reader.onloadend = async () => {{
        const r = await fetch('/voice/command', {{
          method: 'POST', headers: {{'Content-Type': 'application/json'}},
          body: JSON.stringify({{ audioBase64: reader.result, filename: 'mobile.webm', modelId: document.getElementById('globalModel').value, speakReply: true }})
        }});
        const d = await r.json();
        if (d.state) renderGuide(d.state);
        st.textContent = d.ok ? ('🎙️ Dijiste: "' + d.transcript + '"') : ('❌ ' + (d.error || 'Error de voz'));
        if (d.audioDataUri) {{
          const aud = document.getElementById('voiceAudio');
          aud.src = d.audioDataUri;
          aud.style.display = 'block';
          aud.play().catch(() => {{}});
        }}
      }};
      reader.readAsDataURL(blob);
    }};
    mediaRecorder.start();
    btn.classList.add('rec');
    btn.textContent = '⏹️ Grabando... Toca para Enviar Orden';
    st.textContent = '🔴 Escuchando tu micrófono...';
  }} catch (e) {{
    st.textContent = '❌ Permiso de micrófono requerido (en algunos navegadores móviles usa HTTPS o Tailscale Serve).';
  }}
}}

async function runCouncil() {{
  const out = document.getElementById('cOut');
  out.textContent = '⏳ Los 3 modelos están debatiendo...';
  const r = await fetch('/council/run', {{
    method: 'POST', headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{
      topic: document.getElementById('cTopic').value,
      preset: document.getElementById('cPreset').value,
      models: [document.getElementById('cM1').value, document.getElementById('cM2').value, document.getElementById('cM3').value],
      judgeModel: document.getElementById('cJudge').value
    }})
  }});
  const d = await r.json();
  out.textContent = d.report || d.error || JSON.stringify(d, null, 2);
}}

async function startSuperCompany() {{
  const out = document.getElementById('seOut');
  out.textContent = '⏳ Iniciando Super Empresa...';
  const r = await fetch('/super-company/start', {{
    method: 'POST', headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{ companyName: document.getElementById('seName').value, goal: document.getElementById('seGoal').value, botCount: 6, researchPillars: 2 }})
  }});
  const d = await r.json();
  if (!d.jobId) {{ out.textContent = JSON.stringify(d, null, 2); return; }}
  const poll = setInterval(async () => {{
    const jr = await fetch('/super-company/jobs/' + d.jobId);
    const jd = await jr.json();
    const job = jd.job || jd;
    document.getElementById('seBar').style.width = (job.progressPct || 0) + '%';
    out.textContent = `Estado: ${{job.status}} (${{job.progressPct}}%) · ETA: ${{job.etaRemainingSeconds}}s\\nPaso: ${{job.currentStep}}`;
    if (job.status === 'done' || job.status === 'error') clearInterval(poll);
  }}, 2500);
}}

async function genYtScript() {{
  const out = document.getElementById('vOut');
  out.textContent = '⏳ Generando paquete viral de YouTube...';
  const r = await fetch('/video/youtube-script', {{
    method: 'POST', headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{ topic: document.getElementById('vTitle').value, format: document.getElementById('vRatio').value, modelId: document.getElementById('globalModel').value }})
  }});
  const d = await r.json();
  out.textContent = d.package || d.error || JSON.stringify(d, null, 2);
}}

async function renderMp4() {{
  const out = document.getElementById('vOut');
  out.textContent = '⏳ Renderizando MP4 con edge-tts + FFmpeg...';
  const r = await fetch('/video/render-quick', {{
    method: 'POST', headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{ title: document.getElementById('vTitle').value, scriptText: document.getElementById('vScript').value || document.getElementById('vTitle').value, aspectRatio: document.getElementById('vRatio').value }})
  }});
  const d = await r.json();
  out.textContent = JSON.stringify(d, null, 2);
  if (d.downloadUrl) {{
    document.getElementById('vDownload').innerHTML = `<a href="${{d.downloadUrl}}" download style="display:block;text-align:center;background:#38bdf8;color:#020617;padding:10px;border-radius:10px;font-weight:700;text-decoration:none;">⬇️ Descargar MP4 (${{d.sizeKb}} KB)</a>`;
  }}
}}

async function runCmd() {{
  const out = document.getElementById('out');
  out.textContent = '⏳ Ejecutando...';
  const r = await fetch('/remote/webhook', {{
    method: 'POST', headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{ secret: document.getElementById('secret').value, action: document.getElementById('action').value, prompt: document.getElementById('prompt').value }})
  }});
  const d = await r.json();
  out.textContent = d.report || JSON.stringify(d, null, 2);
}}

async function resumeHitl() {{
  await fetch('/hitl/resume', {{ method:'POST', headers:{{'Content-Type':'application/json'}}, body: JSON.stringify({{note:'Aprobado desde /mobile'}}) }});
  document.getElementById('out').textContent = '✅ Pausa HITL reanudada.';
}}

async function checkTokenSaver() {{
  const r = await fetch('/enterprise/token-saver');
  const d = await r.json();
  document.getElementById('out').textContent = d.statusText || JSON.stringify(d, null, 2);
}}

loadModels();
loadGuide();
</script>
</body>
</html>"""
