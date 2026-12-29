from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from freefall.skill_learner import AGENTS_SKILLS_DIR, REPO_ROOT, _slugify


GATEWAY_DIR = REPO_ROOT / "downloads" / "andromeda_gateway"
PLUGINS_DIR = REPO_ROOT / "downloads" / "andromeda_plugins"
SLIDES_DIR = REPO_ROOT / "downloads" / "andromeda_slides"

SUPPORTED_CHANNELS = [
    {"id": "whatsapp", "name": "WhatsApp (Cloud API / Webhook)", "protocol": "webhook"},
    {"id": "telegram", "name": "Telegram Bot", "protocol": "polling/webhook"},
    {"id": "discord", "name": "Discord", "protocol": "gateway/webhook"},
    {"id": "slack", "name": "Slack", "protocol": "events-api"},
    {"id": "signal", "name": "Signal (signal-cli bridge)", "protocol": "local-bridge"},
    {"id": "imessage", "name": "iMessage / BlueBubbles", "protocol": "webhook"},
    {"id": "teams", "name": "Microsoft Teams", "protocol": "bot-webhook"},
    {"id": "webchat", "name": "Andromeda WebChat / Mobile", "protocol": "http/ws"},
]


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------------------
# 1. OpenClaw-style Omnichannel Gateway + Strict Idempotency Ledger
# ---------------------------------------------------------------------------
def gateway_ingest(
    channel: str,
    sender: str,
    text: str,
    idempotency_key: str = "",
    target_bot: str = "",
) -> dict[str, Any]:
    """Unified omnichannel inbox with strict idempotency key deduplication."""
    ch = (channel or "webchat").strip().lower()
    key = (idempotency_key or "").strip() or f"auto-{uuid.uuid4().hex[:12]}"

    ledger_path = GATEWAY_DIR / "idempotency_ledger.json"
    inbox_path = GATEWAY_DIR / "inbox.json"
    ledger: dict[str, str] = _load_json(ledger_path, {})

    if key in ledger:
        return {
            "ok": True,
            "deduplicated": True,
            "idempotencyKey": key,
            "messageId": ledger[key],
            "note": "Acción ignorada por idempotencia estricta (ya procesada).",
        }

    msg_id = f"msg_{uuid.uuid4().hex[:10]}"
    entry = {
        "id": msg_id,
        "idempotencyKey": key,
        "channel": ch,
        "sender": sender or "user",
        "text": text,
        "targetBot": target_bot or "NEXUS-CEO",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "received",
    }

    inbox: list[dict[str, Any]] = _load_json(inbox_path, [])
    inbox.insert(0, entry)
    inbox = inbox[:200]
    ledger[key] = msg_id
    # Cap ledger to last 1000 keys
    if len(ledger) > 1000:
        keys = list(ledger.keys())[-1000:]
        ledger = {k: ledger[k] for k in keys}

    _save_json(inbox_path, inbox)
    _save_json(ledger_path, ledger)
    return {"ok": True, "deduplicated": False, "entry": entry}


def gateway_status() -> dict[str, Any]:
    inbox: list[dict[str, Any]] = _load_json(GATEWAY_DIR / "inbox.json", [])
    ledger: dict[str, str] = _load_json(GATEWAY_DIR / "idempotency_ledger.json", {})
    return {
        "ok": True,
        "channels": SUPPORTED_CHANNELS,
        "inboxCount": len(inbox),
        "idempotencyKeysTracked": len(ledger),
        "recentMessages": inbox[:25],
    }


# ---------------------------------------------------------------------------
# 2. LLM Helper for Creator Mode & Slides (delegates to unified model_router_catalog)
# ---------------------------------------------------------------------------
def _quick_llm_call(system_prompt: str, user_prompt: str, model_id: str = "auto") -> tuple[str, str]:
    from freefall.model_router_catalog import call_llm_with_model

    return call_llm_with_model(system_prompt, user_prompt, model_id=model_id or "auto")


def _strip_code_fences(raw: str) -> str:
    m = re.search(r"```(?:html)?\s*([\s\S]*?)```", raw, flags=re.IGNORECASE)
    return m.group(1).strip() if m else raw.strip()


# ---------------------------------------------------------------------------
# 3. DeepSeek Harness Creator Mode (Hot Micro-Plugins) & OpenClaw Canvas/A2UI
# ---------------------------------------------------------------------------
def creator_mode_build_plugin(prompt: str, plugin_name: str = "", model_id: str = "auto", language: str = "", auto_execute: bool = False) -> dict[str, Any]:
    """Generate and hot-install an interactive HTML/CSS/JS micro-plugin widget for Andromeda Canvas."""
    clean = (prompt or "").strip()
    if not clean:
        return {"ok": False, "error": "Describe qué widget o micro-plugin quieres crear."}

    title = (plugin_name or clean[:36]).strip()
    slug = _slugify(title)

    sys_p = (
        "Eres Creator Mode de ANDROMEDA. Generas un único documento HTML5 autocontenido (CSS + JS inline, sin dependencias externas) "
        "con estética moderna modo oscuro (#0b1020, acentos #34d399 y #38bdf8), totalmente interactivo y funcional. "
        "Devuelve SOLO el código HTML completo empezando por <!doctype html>."
    )
    lang_code = (language or "es").strip().lower().split("-", 1)[0]
    if lang_code == "en":
        sys_p += " Write ALL visible UI labels and headings in English."
    elif lang_code == "fr":
        sys_p += " Redigez TOUS les textes de l interface en francais."
    user_req = f"Build this interactive micro-plugin: {clean}" if lang_code == "en" else f"Crea este micro-plugin interactivo: {clean}"
    llm_used, out = _quick_llm_call(sys_p, user_req, model_id=model_id)
    html = _strip_code_fences(out)
    if "<html" not in html.lower():
        import html as _h
        safe_title = _h.escape(title)
        safe_clean = _h.escape(clean)
        html = f"""<!doctype html>
<html lang="{_h.escape(lang_code)}"><head><meta charset="utf-8"><style>
body{{margin:0;font-family:system-ui,sans-serif;background:#0b1020;color:#e2e8f0;padding:20px}}
.card{{background:#111827;border:1px solid #34d39955;border-radius:12px;padding:18px;max-width:640px;margin:auto}}
h2{{margin-top:0;color:#34d399}}
</style></head><body><div class="card"><h2>✨ {safe_title}</h2><p>{safe_clean}</p></div></body></html>"""

    p_dir = PLUGINS_DIR / slug
    p_dir.mkdir(parents=True, exist_ok=True)
    html_path = p_dir / "index.html"
    html_path.write_text(html, encoding="utf-8")
    meta = {
        "slug": slug,
        "name": title,
        "prompt": clean,
        "llmUsed": llm_used,
        "htmlPath": str(html_path),
        "downloadUrl": f"/plugins/download/{slug}",
        "createdAt": datetime.now(timezone.utc).isoformat(),
    }
    _save_json(p_dir / "plugin.json", meta)
    return {"ok": True, "slug": slug, "pluginPath": str(p_dir), "autoExecute": bool(auto_execute), "plugin": meta, "html": html}


def list_andromeda_plugins() -> list[dict[str, Any]]:
    try:
        from freefall.andromeda_plugins_pack import ensure_curated_plugins_seeded
        ensure_curated_plugins_seeded()
    except Exception:
        pass
    if not PLUGINS_DIR.exists():
        return []
    out: list[dict[str, Any]] = []
    for d in sorted(PLUGINS_DIR.iterdir()):
        meta_p = d / "plugin.json"
        html_p = d / "index.html"
        if d.is_dir() and meta_p.exists():
            meta = _load_json(meta_p, {})
            meta["downloadUrl"] = f"/plugins/download/{meta.get('slug') or d.name}"
            meta["html"] = html_p.read_text(encoding="utf-8") if html_p.exists() else ""
            out.append(meta)
    return out


# ---------------------------------------------------------------------------
# 4. Native Slides / Presentation Generator
# ---------------------------------------------------------------------------
def generate_slides_deck(topic: str, notes: str = "", slides_count: int = 7, model_id: str = "auto") -> dict[str, Any]:
    """Generate a keyboard-navigable HTML slide deck (Andromeda Slides)."""
    clean_topic = (topic or "").strip()
    if not clean_topic:
        return {"ok": False, "error": "Indica el tema de la presentación."}

    slug = _slugify(clean_topic)
    sys_p = (
        "Eres el Generador de Presentaciones de ANDROMEDA. Devuelve SOLO un JSON válido con formato: "
        '{"title":"...","slides":[{"heading":"...","bullets":["...","..."],"takeaway":"..."}]}'
    )
    user_p = f"Crea una presentación ejecutiva de {slides_count} diapositivas en español sobre: {clean_topic}\nNotas adicionales: {notes[:4000]}"
    llm_used, raw = _quick_llm_call(sys_p, user_p, model_id=model_id)

    slides_data: dict[str, Any] = {}
    try:
        m = re.search(r"\{[\s\S]*\}", raw)
        if m:
            slides_data = json.loads(m.group(0))
    except Exception:
        slides_data = {}

    slides = slides_data.get("slides") or [
        {"heading": clean_topic, "bullets": ["Visión general y oportunidad", "Plan de ejecución en fases", "Métricas y KPIs clave"], "takeaway": "Generado por Andromeda Slides"},
        {"heading": "Estrategia y Arquitectura", "bullets": ["Automatización con equipos de bots", "Medición de ROI neto diario", "Escalado controlado"], "takeaway": "Ejecución basada en datos"},
    ]
    title = str(slides_data.get("title") or clean_topic)

    sections = []
    for i, s in enumerate(slides, start=1):
        bullets_html = "".join(f"<li>{b}</li>" for b in s.get("bullets", []))
        takeaway = s.get("takeaway", "")
        sections.append(
            f'<section class="slide" data-idx="{i}">'
            f'<div class="badge">ANDROMEDA SLIDES · {i}/{len(slides)}</div>'
            f'<h1>{s.get("heading","")}</h1>'
            f'<ul>{bullets_html}</ul>'
            f'<div class="takeaway">💡 {takeaway}</div>'
            f'</section>'
        )

    deck_html = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>{title} — Andromeda Slides</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,sans-serif;background:#070b14;color:#f8fafc;height:100vh;overflow:hidden;display:flex;flex-direction:column}}
.deck{{flex:1;position:relative}}.slide{{display:none;height:100%;padding:48px 56px;flex-direction:column;justify-content:center;background:radial-gradient(circle at top right,#1e293b,#070b14)}}
.slide.active{{display:flex}}.badge{{font-size:12px;letter-spacing:1.5px;color:#38bdf8;font-weight:700;margin-bottom:14px}}
h1{{font-size:36px;margin:0 0 22px;background:linear-gradient(90deg,#38bdf8,#34d399);-webkit-background-clip:text;-webkit-text-fill-color:transparent}}
ul{{font-size:20px;line-height:1.7;color:#cbd5e1;max-width:820px}}li{{margin-bottom:10px}}
.takeaway{{margin-top:24px;padding:12px 16px;border-left:3px solid #34d399;background:#0f172a;border-radius:8px;color:#a7f3d0;font-size:15px}}
.bar{{display:flex;justify-content:space-between;align-items:center;padding:10px 20px;background:#0b1020;border-top:1px solid #1e293b}}
button{{background:#34d399;color:#041016;border:0;border-radius:8px;padding:7px 14px;font-weight:700;cursor:pointer}}
</style></head><body>
<div class="deck">{"".join(sections)}</div>
<div class="bar"><button onclick="go(-1)">← Anterior</button><span id="ctr">1 / {len(slides)}</span><button onclick="go(1)">Siguiente →</button></div>
<script>
let cur=0;const ss=[...document.querySelectorAll('.slide')];
function show(i){{cur=(i+ss.length)%ss.length;ss.forEach((s,k)=>s.classList.toggle('active',k===cur));document.getElementById('ctr').textContent=(cur+1)+' / '+ss.length}}
function go(d){{show(cur+d)}}
document.addEventListener('keydown',e=>{{if(e.key==='ArrowRight'||e.key===' ')go(1);if(e.key==='ArrowLeft')go(-1)}});
show(0);
</script></body></html>"""

    SLIDES_DIR.mkdir(parents=True, exist_ok=True)
    out_path = SLIDES_DIR / f"{slug}.html"
    out_path.write_text(deck_html, encoding="utf-8")
    return {
        "ok": True,
        "title": title,
        "slidesCount": len(slides),
        "llmUsed": llm_used,
        "path": str(out_path),
        "html": deck_html,
    }


# ---------------------------------------------------------------------------
# 5. Andromeda Hub (Marketplace of Skills + Hot Plugins)
# ---------------------------------------------------------------------------
def get_andromeda_hub_catalog() -> dict[str, Any]:
    skills: list[dict[str, Any]] = []
    if AGENTS_SKILLS_DIR.exists():
        for d in sorted(AGENTS_SKILLS_DIR.iterdir()):
            sk = d / "SKILL.md"
            if d.is_dir() and sk.exists():
                skills.append({"slug": d.name, "kind": "skill", "size": sk.stat().st_size})
    plugins = list_andromeda_plugins()
    return {
        "ok": True,
        "skillsCount": len(skills),
        "pluginsCount": len(plugins),
        "skills": skills[:100],
        "plugins": [{"slug": p["slug"], "name": p["name"], "createdAt": p.get("createdAt", "")} for p in plugins],
    }
