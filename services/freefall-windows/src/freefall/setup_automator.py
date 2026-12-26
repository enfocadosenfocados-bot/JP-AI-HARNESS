from __future__ import annotations

import json
import os
import re
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from freefall.andromeda_openclaw_dsh import _quick_llm_call
from freefall.skill_learner import REPO_ROOT


SETUP_PROFILE_DIR = Path.home() / ".andromeda" / "setup-browser-profile"

_SESSIONS_LOCK = threading.RLock()
_SESSIONS: dict[str, dict[str, Any]] = {}


DEFAULT_PLATFORMS_CATALOG: dict[str, dict[str, str]] = {
    "shopify": {"name": "Shopify Store", "url": "https://accounts.shopify.com/signup", "category": "E-commerce"},
    "meta": {"name": "Meta Business Suite / Facebook Ads", "url": "https://business.facebook.com/", "category": "Ads / Social"},
    "instagram": {"name": "Instagram Profesional", "url": "https://www.instagram.com/accounts/emailsignup/", "category": "Social"},
    "tiktok": {"name": "TikTok Business / Ads", "url": "https://ads.tiktok.com/i18n/signup", "category": "Ads / Social"},
    "stripe": {"name": "Stripe Payments", "url": "https://dashboard.stripe.com/register", "category": "Pagos"},
    "klaviyo": {"name": "Klaviyo Email & SMS", "url": "https://www.klaviyo.com/sign-up", "category": "Retención"},
    "cloudflare": {"name": "Cloudflare / Dominios & Hosting", "url": "https://dash.cloudflare.com/sign-up", "category": "Hosting / DNS"},
    "github": {"name": "GitHub / Repositorios", "url": "https://github.com/signup", "category": "Dev / API"},
    "openrouter": {"name": "OpenRouter / API Keys LLM", "url": "https://openrouter.ai/keys", "category": "APIs IA"},
    "deepseek": {"name": "DeepSeek API Platform", "url": "https://platform.deepseek.com/api_keys", "category": "APIs IA"},
}

HUMAN_GATE_PATTERNS = [
    ("captcha", r"captcha|recaptcha|hcaptcha|turnstile|verify you are human|no soy un robot"),
    ("2fa_phone", r"two-factor|2fa|verification code|código de verificación|sms|phone number|número de teléfono|authenticator"),
    ("login_password", r"sign in|log in|iniciar sesión|create account|crear cuenta|password|contraseña"),
    ("payment", r"credit card|billing|tarjeta de crédito|checkout|payment method"),
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def generate_setup_plan(
    goal: str,
    company_name: str = "",
    selected_platforms: list[str] | None = None,
) -> dict[str, Any]:
    """Generate an ordered technical setup checklist (accounts, APIs, hosting, social) for a company."""
    clean_goal = (goal or "").strip()
    if selected_platforms:
        steps: list[dict[str, Any]] = []
        for idx, pid in enumerate(selected_platforms, start=1):
            key = pid.strip().lower()
            meta = DEFAULT_PLATFORMS_CATALOG.get(key)
            if meta:
                steps.append({
                    "id": f"step-{idx}",
                    "platform": meta["name"],
                    "category": meta["category"],
                    "url": meta["url"],
                    "action": f"Abrir {meta['name']}, crear/vincular cuenta y obtener credenciales/API.",
                    "requiresHuman": True,
                    "status": "pending",
                })
        if steps:
            return {"ok": True, "companyName": company_name or "ANDROMEDA-SETUP", "goal": clean_goal, "steps": steps}

    if not clean_goal:
        return {"ok": False, "error": "Indica la meta o selecciona plataformas para generar el plan de Setup."}

    sys_p = (
        "Eres el Especialista en Onboarding Técnico de ANDROMEDA. "
        "Dado un negocio o meta, devuelve SOLO un JSON con los 5 a 8 pasos ordenados de apertura de cuentas, APIs, redes y hosting: "
        '{"companyName":"...","steps":[{"platform":"Shopify","category":"E-commerce","url":"https://accounts.shopify.com/signup","action":"Crear tienda y activar Shopify Payments","requiresHuman":true}]}'
    )
    llm_used, raw = _quick_llm_call(sys_p, f"Empresa: {company_name or 'Nueva Empresa'}\nMeta: {clean_goal}")
    parsed: dict[str, Any] = {}
    try:
        m = re.search(r"\{[\s\S]*\}", raw)
        if m:
            parsed = json.loads(m.group(0))
    except Exception:
        parsed = {}

    raw_steps = parsed.get("steps") or [
        {"platform": "Dominio & DNS (Cloudflare)", "category": "Infraestructura", "url": "https://dash.cloudflare.com/sign-up", "action": f"Configurar dominio, DNS y SSL para: {clean_goal[:60]}", "requiresHuman": True},
        {"platform": "Repositorios & Deploy (GitHub)", "category": "Tecnología", "url": "https://github.com/signup", "action": "Crear organización y repositorio principal del proyecto", "requiresHuman": True},
        {"platform": "Pagos & Facturación (Stripe)", "category": "Pagos", "url": "https://dashboard.stripe.com/register", "action": "Activar pasarela de cobros y llaves API", "requiresHuman": True},
        {"platform": "APIs de Inteligencia Artificial (OpenRouter)", "category": "APIs IA", "url": "https://openrouter.ai/keys", "action": "Generar API key para los bots del proyecto", "requiresHuman": True},
    ]

    steps = []
    for idx, st in enumerate(raw_steps, start=1):
        steps.append({
            "id": f"step-{idx}",
            "platform": str(st.get("platform") or f"Plataforma {idx}"),
            "category": str(st.get("category") or "Setup"),
            "url": str(st.get("url") or "https://google.com"),
            "action": str(st.get("action") or "Completar registro y verificación"),
            "requiresHuman": bool(st.get("requiresHuman", True)),
            "status": "pending",
        })

    return {
        "ok": True,
        "companyName": str(parsed.get("companyName") or company_name or "ANDROMEDA-EMPRESA"),
        "goal": clean_goal,
        "llmUsed": llm_used,
        "steps": steps,
    }


def _detect_human_gate(url: str, title: str, body_sample: str) -> str | None:
    haystack = f"{url} {title} {body_sample}".lower()
    for gate_name, pattern in HUMAN_GATE_PATTERNS:
        if re.search(pattern, haystack):
            return gate_name
    return None


def _session_log(session_id: str, msg: str) -> None:
    with _SESSIONS_LOCK:
        s = _SESSIONS.get(session_id)
        if not s:
            return
        s.setdefault("logs", []).append(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def _run_setup_worker(session_id: str, steps: list[dict[str, Any]], headless: bool) -> None:
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except Exception as exc:
        with _SESSIONS_LOCK:
            _SESSIONS[session_id]["status"] = "failed"
            _SESSIONS[session_id]["error"] = f"Playwright no disponible: {exc}"
        return

    SETUP_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    _session_log(session_id, "🌐 Abriendo navegador persistente de Andromeda...")

    try:
        with sync_playwright() as p:
            launch_args = ["--no-sandbox", "--disable-blink-features=AutomationControlled"]
            context = p.chromium.launch_persistent_context(
                user_data_dir=str(SETUP_PROFILE_DIR),
                headless=headless,
                args=launch_args,
                viewport={"width": 1280, "height": 800},
            )
            page = context.pages[0] if context.pages else context.new_page()

            for idx, step in enumerate(steps):
                with _SESSIONS_LOCK:
                    sess = _SESSIONS[session_id]
                    if sess.get("stopRequested"):
                        sess["status"] = "stopped"
                        _session_log(session_id, "⏹️ Setup detenido por el usuario.")
                        break
                    sess["currentStepIndex"] = idx
                    sess["steps"][idx]["status"] = "running"

                url = step["url"]
                plat = step["platform"]
                _session_log(session_id, f"➡️ Paso {idx + 1}/{len(steps)}: Navegando a {plat} ({url})")

                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=25000)
                    time.sleep(1.5)
                except Exception as nav_exc:
                    _session_log(session_id, f"⚠️ Aviso navegando a {plat}: {nav_exc}")

                # Try dismissing common cookie consent buttons automatically
                for cookie_text in ("Accept all", "Accept", "Aceptar todo", "Aceptar"):
                    try:
                        btn = page.get_by_role("button", name=cookie_text, exact=False).first
                        if btn.is_visible(timeout=500):
                            btn.click(timeout=1000)
                            break
                    except Exception:
                        pass

                cur_url = page.url
                cur_title = ""
                body_txt = ""
                try:
                    cur_title = page.title()
                    body_txt = (page.inner_text("body") or "")[:1500]
                except Exception:
                    pass

                gate = _detect_human_gate(cur_url, cur_title, body_txt)
                if gate or step.get("requiresHuman"):
                    gate_label = {
                        "captcha": "Verificación CAPTCHA / humano detectada",
                        "2fa_phone": "Verificación de teléfono / SMS / 2FA detectada",
                        "login_password": "Inicio de sesión / registro / contraseña requerido",
                        "payment": "Paso de facturación / tarjeta requerido",
                    }.get(gate or "login_password", "Acción humana requerida en el navegador")

                    with _SESSIONS_LOCK:
                        sess = _SESSIONS[session_id]
                        sess["status"] = "waiting_human"
                        sess["humanGate"] = {
                            "type": gate or "manual_step",
                            "platform": plat,
                            "reason": gate_label,
                            "instruction": f"Completa el paso en la ventana abierta de {plat} ({step['action']}). Andromeda detectará automáticamente cuando termines y continuará solo.",
                            "initialUrl": cur_url,
                        }
                        sess["manualResume"] = False
                        sess["skipStep"] = False
                    _session_log(session_id, f"⏸️ PAUSA HITL ({plat}): {gate_label}. Esperando que completes en el navegador...")

                    # Auto-detect loop: waits until user finishes login/2FA (URL shifts to dashboard or gate disappears) OR manual resume
                    wait_start = time.monotonic()
                    while time.monotonic() - wait_start < 600:
                        time.sleep(1.5)
                        with _SESSIONS_LOCK:
                            sess = _SESSIONS[session_id]
                            if sess.get("stopRequested"):
                                break
                            if sess.get("manualResume") or sess.get("skipStep"):
                                _session_log(session_id, f"▶️ Reanudado por usuario en {plat}.")
                                break
                        # Auto-detect completion in live DOM/URL
                        try:
                            new_url = page.url
                            new_title = page.title()
                            new_body = (page.inner_text("body") or "")[:1200]
                            new_gate = _detect_human_gate(new_url, new_title, new_body)
                            url_changed_to_app = (
                                new_url != cur_url
                                and any(k in new_url.lower() for k in ("dashboard", "admin", "home", "overview", "api_keys", "keys", "business"))
                                and new_gate is None
                            )
                            if url_changed_to_app:
                                _session_log(session_id, f"✨ Auto-detectado: completaste {plat} ({new_url}). Continuando automáticamente...")
                                break
                        except Exception:
                            pass

                    with _SESSIONS_LOCK:
                        sess = _SESSIONS[session_id]
                        sess["humanGate"] = None
                        if sess.get("stopRequested"):
                            sess["status"] = "stopped"
                            break
                        skipped = bool(sess.get("skipStep"))
                        sess["steps"][idx]["status"] = "skipped" if skipped else "done"
                        sess["status"] = "running"
                else:
                    with _SESSIONS_LOCK:
                        _SESSIONS[session_id]["steps"][idx]["status"] = "done"
                    _session_log(session_id, f"✅ Paso completado automáticamente: {plat}")

            with _SESSIONS_LOCK:
                sess = _SESSIONS[session_id]
                if sess["status"] != "stopped":
                    sess["status"] = "completed"
                    _session_log(session_id, "🎉 ¡Automatización Setup completada! Todas las plataformas listas.")
            context.close()
    except Exception as exc:
        with _SESSIONS_LOCK:
            _SESSIONS[session_id]["status"] = "failed"
            _SESSIONS[session_id]["error"] = str(exc)
        _session_log(session_id, f"❌ Error en navegador Setup: {exc}")


def start_setup_session(steps: list[dict[str, Any]], headless: bool = False) -> dict[str, Any]:
    if not steps:
        return {"ok": False, "error": "No hay pasos en el plan de Setup."}
    session_id = uuid.uuid4().hex[:10]
    normalized = [
        {
            "id": str(s.get("id") or f"step-{i}"),
            "platform": str(s.get("platform") or f"Paso {i}"),
            "category": str(s.get("category") or "Setup"),
            "url": str(s.get("url") or "https://google.com"),
            "action": str(s.get("action") or ""),
            "requiresHuman": bool(s.get("requiresHuman", True)),
            "status": "pending",
        }
        for i, s in enumerate(steps, start=1)
    ]
    with _SESSIONS_LOCK:
        _SESSIONS[session_id] = {
            "sessionId": session_id,
            "status": "running",
            "currentStepIndex": 0,
            "steps": normalized,
            "humanGate": None,
            "manualResume": False,
            "skipStep": False,
            "stopRequested": False,
            "logs": [f"[{datetime.now().strftime('%H:%M:%S')}] ⚙️ Sesión de Setup iniciada ({len(normalized)} plataformas)."],
            "error": None,
            "createdAt": _now_iso(),
        }

    # On headless Linux without DISPLAY, fall back cleanly if DISPLAY is missing
    use_headless = bool(headless)
    if os.name != "nt" and not os.environ.get("DISPLAY"):
        use_headless = True

    threading.Thread(target=_run_setup_worker, args=(session_id, normalized, use_headless), daemon=True).start()
    return {"ok": True, "sessionId": session_id, "headless": use_headless}


def get_setup_session(session_id: str) -> dict[str, Any]:
    with _SESSIONS_LOCK:
        s = _SESSIONS.get(session_id)
        if not s:
            return {"ok": False, "error": f"Sesión Setup no encontrada: {session_id}"}
        return {"ok": True, "session": dict(s)}


def resume_setup_session(session_id: str, skip: bool = False) -> dict[str, Any]:
    with _SESSIONS_LOCK:
        s = _SESSIONS.get(session_id)
        if not s:
            return {"ok": False, "error": f"Sesión Setup no encontrada: {session_id}"}
        if skip:
            s["skipStep"] = True
        else:
            s["manualResume"] = True
        return {"ok": True, "sessionId": session_id, "action": "skip" if skip else "resume"}


def stop_setup_session(session_id: str) -> dict[str, Any]:
    with _SESSIONS_LOCK:
        s = _SESSIONS.get(session_id)
        if not s:
            return {"ok": False, "error": f"Sesión Setup no encontrada: {session_id}"}
        s["stopRequested"] = True
        s["manualResume"] = True
        return {"ok": True, "sessionId": session_id}


def get_setup_catalog() -> dict[str, Any]:
    return {
        "ok": True,
        "platforms": [{"id": k, **v} for k, v in DEFAULT_PLATFORMS_CATALOG.items()],
    }
