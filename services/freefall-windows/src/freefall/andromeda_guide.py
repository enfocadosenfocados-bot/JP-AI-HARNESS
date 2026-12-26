"""ANDROMEDA OS — Guía Maestro Autónomo (Interactive Copilot Connected to All 17 Power Suite Modules).

Proactively interviews the user step-by-step, advises which Andromeda Power Suite tools to use,
builds an executable structured action plan, and executes ANY Andromeda module directly from the chat.
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from freefall.advanced_harness_suite import (
    create_org_group,
    query_rag_memory,
    run_karpathy_loop,
    smart_route_prompt,
)
from freefall.andromeda_enterprise import (
    ANDROMEDA_HOME,
    audit_record,
    finance_log_entry,
    finance_summary,
    get_token_saver_status,
    kg_add_node,
    kg_query,
    vault_list_secrets,
    vault_set_secret,
)
from freefall.andromeda_openclaw_dsh import (
    _quick_llm_call,
    creator_mode_build_plugin,
    gateway_ingest,
    generate_slides_deck,
)
from freefall.bot_factory import architect_company_from_goal
from freefall.harness_power_modules import SCHEDULER, run_multi_llm_council
from freefall.security_auditor import audit_project_security
from freefall.setup_automator import generate_setup_plan
from freefall.skill_learner import learn_skills_from_sources
from freefall.super_company_builder import start_super_company_job
from freefall.video_youtube_studio import generate_youtube_package, render_quick_mp4
from freefall.web_skill_researcher import research_topic_to_skills


GUIDE_STATE_PATH = ANDROMEDA_HOME / "guide_session.json"


def _detect_live_mobile_urls() -> dict[str, str]:
    import os
    import shutil
    import socket
    import subprocess

    port = os.getenv("FREEFALL_BRIDGE_PORT", "4849").strip() or "4849"
    lan_ip = "127.0.0.1"
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        lan_ip = s.getsockname()[0]
        s.close()
    except Exception:
        pass

    tailscale_ip = ""
    if shutil.which("tailscale"):
        try:
            proc = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True, timeout=3)
            if proc.returncode == 0:
                lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
                if lines:
                    tailscale_ip = lines[0]
        except Exception:
            pass

    return {
        "port": port,
        "lanUrl": f"http://{lan_ip}:{port}/mobile",
        "tailscaleUrl": f"http://{tailscale_ip}:{port}/mobile" if tailscale_ip else "",
        "localUrl": f"http://127.0.0.1:{port}/mobile",
    }


AVAILABLE_TOOLS_DOC = """
HERRAMIENTAS EJECUTABLES DE LA SUITE AUTÓNOMA DE PODER DE ANDROMEDA OS:
1. super_company: Crea una Super Empresa completa (investiga Web/YouTube/PDFs con Rust, sintetiza skills, diseña todos los bots con prompts largos, auto-limpia disco y programa auto-mejora). Params: {"goal": "...", "companyName": "...", "botCount": 6, "researchPillars": 2, "refreshHours": 72}
2. architect_company: Diseña rápidamente un organigrama de bots especialistas y sus prompts listos para desplegar. Params: {"goal": "...", "companyName": "...", "botCount": 6}
3. setup_plan: Genera el plan técnico dinámico de cuentas, APIs, CRM, pagos y hosting que necesita el proyecto (para Setup Auto HITL). Params: {"goal": "...", "companyName": "..."}
4. council_debate: Lanza debate entre 3 expertos (presets: monetizacion, programacion, investigacion, growth, automatizacion, redteam). Params: {"topic": "...", "preset": "monetizacion"}
5. web_research: Investiga un tema en Internet con motor Rust, sintetiza una SKILL.md y borra temporales. Params: {"topic": "...", "includeWeb": true, "includeYoutube": false, "includePdfs": false}
6. learn_skills: Convierte apuntes/texto o URLs en una SKILL.md reutilizable. Params: {"rawText": "...", "skillNameHint": "..."}
7. security_audit: Auditoría defensiva AppSec/SAST (OWASP Top 10, secretos, SQLi, XSS, IDOR). Params: {"targetPath": "services/freefall-windows/src"}
8. creator_plugin: Crea e instala en caliente un widget/dashboard interactivo HTML/CSS/JS en el Canvas. Params: {"pluginName": "...", "prompt": "..."}
9. generate_slides: Genera una presentación ejecutiva navegable (Andromeda Slides). Params: {"topic": "...", "slidesCount": 5}
10. gateway_send: Envía o prueba un mensaje omnicanal (whatsapp, telegram, slack, discord...) con Idempotency-Key. Params: {"channel": "whatsapp", "sender": "AndromedaGuide", "text": "...", "targetBot": "..."}
11. finance_entry: Registra ingresos o costos en Mission Control Financiero (category: revenue, marketing, ops, llm_tokens). Params: {"workspace": "...", "category": "revenue", "amountUsd": 1000, "note": "..."}
12. kg_add: Publica una decisión, lección o SOP en el Shared Knowledge Graph del equipo. Params: {"workspace": "...", "authorBot": "GUIA-MAESTRO", "kind": "decision", "title": "...", "content": "..."}
13. cron_schedule: Programa una tarea recurrente automática (daily o interval). Params: {"name": "...", "prompt": "...", "scheduleType": "daily", "dailyTime": "09:00"}
14. org_create: Crea un grupo de organigrama en Org & Swarm. Params: {"name": "...", "projectPath": "."}
15. smart_router: Clasifica un prompt para optimizar costo de modelos. Params: {"prompt": "..."}
16. token_saver_status: Consulta el estado y ahorro real de tokens de lean-ctx. Params: {}
17. video_youtube_script: Genera paquete viral de YouTube (títulos CTR, guion narrado, conceptos de miniatura y prompts fal.ai). Params: {"topic": "...", "format": "16:9", "style": "explainer"}
18. video_render_mp4: Renderiza un video MP4 real (16:9 o 9:16) con voz neural gratis edge-tts y FFmpeg. Params: {"title": "...", "scriptText": "...", "aspectRatio": "9:16"}
""".strip()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _default_state() -> dict[str, Any]:
    return {
        "sessionId": uuid.uuid4().hex[:10],
        "stage": "discovery",
        "messages": [
            {
                "id": "welcome",
                "role": "assistant",
                "text": (
                    "¡Hola! Soy el **Guía Maestro de ANDROMEDA OS** 🧭.\n\n"
                    "Estoy conectado a las **17 herramientas de la Suite Autónoma de Poder**. "
                    "Dime qué proyecto, negocio, app o automatización quieres crear hoy; te haré 2 o 3 preguntas rápidas, "
                    "te recomendaré las mejores herramientas de Andromeda, armaremos tu **Plan Ejecutable** y lo pondremos en marcha desde este mismo chat.\n\n"
                    "**¿Qué te gustaría construir o lograr hoy?**"
                ),
                "timestamp": _now_iso(),
            }
        ],
        "quickReplies": [
            "📱 Conectar mi celular y trabajar por voz",
            "Quiero crear una empresa o negocio autónomo desde cero",
            "Quiero crear videos virales de YouTube / Shorts automáticamente",
            "Quiero construir una app / SaaS y auditar su seguridad",
        ],
        "recommendedTools": ["super_company", "council_debate", "setup_plan"],
        "actionPlan": [],
        "updatedAt": _now_iso(),
    }


def load_guide_state() -> dict[str, Any]:
    if GUIDE_STATE_PATH.exists():
        try:
            data = json.loads(GUIDE_STATE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("messages"), list):
                return data
        except Exception:
            pass
    st = _default_state()
    save_guide_state(st)
    return st


def save_guide_state(state: dict[str, Any]) -> None:
    ANDROMEDA_HOME.mkdir(parents=True, exist_ok=True)
    state["updatedAt"] = _now_iso()
    GUIDE_STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def reset_guide_state() -> dict[str, Any]:
    st = _default_state()
    save_guide_state(st)
    return {"ok": True, "state": st}


def execute_tool_by_name(tool: str, params: dict[str, Any]) -> dict[str, Any]:
    """Dispatch real execution to any Andromeda Power Suite module."""
    t = (tool or "").strip().lower()
    p = params or {}
    try:
        if t == "super_company":
            res = start_super_company_job(
                goal=str(p.get("goal") or ""),
                company_name=str(p.get("companyName") or ""),
                bot_count=int(p.get("botCount", 6) or 6),
                include_web=bool(p.get("includeWeb", True)),
                include_youtube=bool(p.get("includeYoutube", False)),
                include_pdfs=bool(p.get("includePdfs", False)),
                research_pillars=int(p.get("researchPillars", 2) or 2),
                refresh_hours=int(p.get("refreshHours", 72) or 72),
            )
            summary = f"🚀 Super Empresa lanzada (Job `{res.get('jobId')}`, ETA ~{res.get('etaSeconds')}s). Puedes ver su barra de progreso en vivo en la pestaña Creador Super Empresa."
        elif t == "architect_company":
            res = architect_company_from_goal(
                goal=str(p.get("goal") or ""),
                company_name=str(p.get("companyName") or ""),
                bot_count=int(p.get("botCount", 6) or 6),
            )
            summary = f"🤖 Organigrama diseñado: **{res.get('groupName')}** con **{res.get('count')} bots especialistas** (vía {res.get('llmUsed')})."
        elif t == "setup_plan":
            res = generate_setup_plan(
                goal=str(p.get("goal") or ""),
                company_name=str(p.get("companyName") or ""),
            )
            plats = ", ".join(s.get("platform", "") for s in (res.get("steps") or []))
            summary = f"⚙️ Plan de Setup generado ({len(res.get('steps') or [])} pasos): {plats}."
        elif t == "council_debate":
            res = run_multi_llm_council(
                str(p.get("topic") or ""),
                str(p.get("preset") or "monetizacion"),
            )
            summary = f"🧠 Consenso del Consejo Multi-LLM ({p.get('preset', 'monetizacion')}):\n\n{(res.get('report') or '')[:1400]}"
        elif t == "web_research":
            res = research_topic_to_skills(
                topic=str(p.get("topic") or ""),
                include_web=bool(p.get("includeWeb", True)),
                include_youtube=bool(p.get("includeYoutube", False)),
                include_pdfs=bool(p.get("includePdfs", False)),
                max_sources=int(p.get("maxSources", 3) or 3),
            )
            summary = f"🌐 Investigación completada → Skill `{res.get('skillSlug')}` ({res.get('sourcesAnalyzed', 0)} fuentes, auto-limpieza Rust OK)."
        elif t == "learn_skills":
            res = learn_skills_from_sources(
                raw_text=str(p.get("rawText") or ""),
                urls=p.get("urls") or [],
                skill_name_hint=str(p.get("skillNameHint") or ""),
            )
            summary = f"📖 Skill aprendida: `{res.get('skillSlug')}`."
        elif t == "security_audit":
            res = audit_project_security(
                target_path=str(p.get("targetPath") or "services/freefall-windows/src"),
                send_to_group=str(p.get("sendToGroup") or ""),
            )
            summary = f"🛡️ Auditoría AppSec completada: **Score {res.get('score')}/100** ({res.get('filesScanned')} archivos, {len(res.get('findings') or [])} hallazgos)."
        elif t == "creator_plugin":
            res = creator_mode_build_plugin(
                prompt=str(p.get("prompt") or ""),
                plugin_name=str(p.get("pluginName") or "Andromeda Widget"),
            )
            summary = f"🎨 Micro-plugin instalado en caliente: **{(res.get('plugin') or {}).get('name')}** (listo en Canvas & Plugins)."
        elif t == "generate_slides":
            res = generate_slides_deck(
                topic=str(p.get("topic") or ""),
                notes=str(p.get("notes") or ""),
                slides_count=int(p.get("slidesCount", 5) or 5),
            )
            summary = f"📊 Presentación generada: **{res.get('title')}** ({res.get('slidesCount')} diapositivas listas en Canvas & Plugins)."
        elif t == "gateway_send":
            res = gateway_ingest(
                channel=str(p.get("channel") or "whatsapp"),
                sender=str(p.get("sender") or "AndromedaGuide"),
                text=str(p.get("text") or ""),
                idempotency_key=str(p.get("idempotencyKey") or f"guide-{uuid.uuid4().hex[:8]}"),
                target_bot=str(p.get("targetBot") or "ORCHESTRATOR"),
            )
            summary = f"📡 Mensaje enviado al Gateway Omnicanal ({p.get('channel', 'whatsapp')})."
        elif t == "finance_entry":
            res = finance_log_entry(
                workspace=str(p.get("workspace") or "default"),
                category=str(p.get("category") or "revenue"),
                amount_usd=float(p.get("amountUsd", 0) or 0),
                actor="GUIA-MAESTRO",
                note=str(p.get("note") or ""),
            )
            summary = f"📊 Movimiento registrado en Finanzas: [{res.get('category')}] ${res.get('amountUsd')}."
        elif t == "kg_add":
            res = kg_add_node(
                workspace=str(p.get("workspace") or "default"),
                author_bot=str(p.get("authorBot") or "GUIA-MAESTRO"),
                kind=str(p.get("kind") or "decision"),
                title=str(p.get("title") or "Decisión del Guía"),
                content=str(p.get("content") or ""),
            )
            summary = f"🕸️ Guardado en Knowledge Graph: **{res.get('title')}**."
        elif t == "cron_schedule":
            res = SCHEDULER.add_schedule(
                str(p.get("name") or "Tarea Andromeda"),
                str(p.get("prompt") or "Revisar métricas diarias"),
                str(p.get("scheduleType") or "daily"),
                int(p.get("intervalMinutes", 60) or 60),
                str(p.get("dailyTime") or "09:00"),
            )
            summary = f"⏰ Automatización Cron creada: **{(res.get('schedule') or {}).get('name', 'OK')}**."
        elif t == "org_create":
            res = create_org_group(str(p.get("name") or "MI-EMPRESA"), str(p.get("projectPath") or "."))
            summary = f"🏢 Organigrama creado: **{(res.get('group') or {}).get('name', 'OK')}**."
        elif t == "smart_router":
            res = smart_route_prompt(str(p.get("prompt") or ""))
            summary = f"🧭 Smart Router: complejidad `{res.get('tier')}` → modelo sugerido `{res.get('recommendedModel')}`."
        elif t == "token_saver_status":
            res = get_token_saver_status()
            summary = f"⚡ Token Saver (`lean-ctx`): installed={res.get('installed')} · {res.get('version')}\n{res.get('statusText', '')}"
        elif t == "video_youtube_script":
            res = generate_youtube_package(
                topic=str(p.get("topic") or ""),
                video_format=str(p.get("format") or "16:9"),
                style=str(p.get("style") or "explainer"),
                model_id=str(p.get("modelId") or "auto"),
            )
            summary = f"🎬 Paquete viral YouTube generado ({res.get('llmUsed')}):\n\n{(res.get('package') or '')[:1400]}"
        elif t == "video_render_mp4":
            res = render_quick_mp4(
                title=str(p.get("title") or "Andromeda Video"),
                script_text=str(p.get("scriptText") or p.get("title") or ""),
                aspect_ratio=str(p.get("aspectRatio") or "9:16"),
                voice=str(p.get("voice") or "es-CO-SalomeNeural"),
            )
            summary = f"🎞️ Video MP4 renderizado (`{res.get('filename')}`, {res.get('sizeKb')} KB). Descarga: `{res.get('downloadUrl')}`."
        else:
            return {"ok": False, "error": f"Herramienta desconocida: {tool}"}

        audit_record("ANDROMEDA-GUIDE", "GUIA-MAESTRO", f"guide.tool.{t}", "ok" if res.get("ok", True) else "error", summary[:180])
        return {"ok": bool(res.get("ok", True)), "tool": t, "summary": summary, "data": res}
    except Exception as exc:
        return {"ok": False, "tool": t, "error": str(exc), "summary": f"❌ Error ejecutando {t}: {exc}"}


def guide_chat(user_message: str, model_id: str = "auto") -> dict[str, Any]:
    """Process one turn with the proactive Andromeda Master Guide."""
    clean = (user_message or "").strip()
    if not clean:
        return {"ok": False, "error": "Escribe un mensaje para el Guía Maestro."}

    state = load_guide_state()
    state["messages"].append({
        "id": f"u_{uuid.uuid4().hex[:8]}",
        "role": "user",
        "text": clean,
        "timestamp": _now_iso(),
    })

    # Instant built-in interactive walkthrough for connecting a mobile phone (PC or VPS + Voice)
    low = clean.lower()
    if any(k in low for k in ["conectar mi celular", "conectar celular", "desde el cel", "desde mi celular", "app movil", "app móvil", "trabajar por voz"]):
        urls = _detect_live_mobile_urls()
        ts_line = (
            f"   - **URL Tailscale detectada (lista ahora):** `{urls['tailscaleUrl']}`\n"
            if urls["tailscaleUrl"]
            else "   - **URL Tailscale:** instala Tailscale en tu PC/VPS y celular, y abre `http://<TU_IP_TAILSCALE>:4849/mobile`\n"
        )
        mobile_reply = (
            "📱 **Guía Paso a Paso: Conectar tu Celular a ANDROMEDA OS (Igual que en PC + Control por Voz)**\n\n"
            "### Paso 1 — Abre la App Móvil de Andromeda\n"
            "Elige la opción según dónde estés:\n"
            f"1. **Desde cualquier lugar del mundo (Recomendado con Tailscale gratis):**\n"
            f"{ts_line}"
            f"2. **En la misma red Wi-Fi que tu PC/servidor:**\n"
            f"   - Abre en Chrome o Safari de tu celular: `{urls['lanUrl']}`\n\n"
            "### Paso 2 — Instálala como App Nativa en tu Pantalla de Inicio (PWA)\n"
            "- **Android (Chrome):** Toca los 3 puntos `⋮` → **Agregar a la pantalla principal**.\n"
            "- **iPhone (Safari):** Toca el botón **Compartir** `⬆️` → **Agregar a inicio**.\n\n"
            "### Paso 3 — Controla todo por Voz 🎤 o Chat\n"
            "- En la pestaña **🧭 Guía + Voz**, presiona **🎤 Grabar Orden de Voz**, habla tu instrucción (ejemplo: *\"Crea un paquete viral de YouTube sobre IA\"* o *\"Lanza un Consejo Multi-LLM para mi SaaS\"*) y suelta.\n"
            "- Andromeda transcribe tu audio en local (`faster-whisper` $0), ejecuta la herramienta y te responde por texto y **audio hablado** (`edge-tts` $0).\n"
            "- También puedes cambiar de pestaña abajo para abrir **🧠 Consejo 3-LLM**, **🚀 Super Empresa**, **🎬 Video Studio** y **⚙️ Control HITL**.\n\n"
            "¿Ya pudiste abrir el enlace en tu celular, o quieres que probemos un comando ahora mismo?"
        )
        state["messages"].append({
            "id": f"a_{uuid.uuid4().hex[:8]}",
            "role": "assistant",
            "text": mobile_reply,
            "llmUsed": "andromeda-live-mobile-guide",
            "timestamp": _now_iso(),
        })
        state["quickReplies"] = [
            "Ya lo abrí en el celular, créame una Super Empresa",
            "Quiero generar un video corto de YouTube 9:16",
            "Muéstrame el estado de Token Saver (lean-ctx)",
        ]
        state["recommendedTools"] = ["token_saver_status", "video_youtube_script", "super_company"]
        save_guide_state(state)
        return {"ok": True, "llmUsed": "andromeda-live-mobile-guide", "mobileUrls": urls, "state": state}

    # Keep recent conversation window compact
    recent_msgs = state["messages"][-12:]
    history_text = "\n".join(f"{m['role'].upper()}: {m['text'][:600]}" for m in recent_msgs)
    user_turns = sum(1 for m in state["messages"] if m["role"] == "user")

    sys_prompt = f"""Eres el GUÍA MAESTRO AUTÓNOMO de ANDROMEDA OS.
Tu misión es llevar al usuario de la mano para crear y ejecutar lo que necesita usando las herramientas reales de la Suite Autónoma de Poder.

{AVAILABLE_TOOLS_DOC}

REGLAS ESTRICTAS DE COMPORTAMIENTO:
1. Sé proactivo, claro, directo y motivador en ESPAÑOL.
2. Si es el PRIMER turno del usuario y su idea es general, hazle exactamente 2 o 3 preguntas concretas y cortas (industria/nicho, meta principal, recursos/plazo) y aconséjale qué herramientas de Andromeda encajan mejor.
3. Si el usuario ya respondió tus preguntas (turno >= 2) O dio detalles suficientes O pidió "haz el plan" / "ejecuta", cambia `stage` a `"plan_ready"` y genera un `actionPlan` de 3 a 5 pasos REALES y concretos usando EXCLUSIVAMENTE nombres de herramientas del catálogo de arriba (`super_company`, `architect_company`, `setup_plan`, `council_debate`, `web_research`, `learn_skills`, `security_audit`, `creator_plugin`, `generate_slides`, `gateway_send`, `finance_entry`, `kg_add`, `cron_schedule`, `org_create`, `smart_router`, `token_saver_status`, `video_youtube_script`, `video_render_mp4`).
4. Devuelve SOLO un JSON válido con esta estructura exacta:
{{
  "reply": "Tu respuesta en español (markdown limpio, consejos claros y preguntas o explicación del plan)",
  "stage": "discovery" | "plan_ready",
  "quickReplies": ["opción corta 1", "opción corta 2", "opción corta 3"],
  "recommendedTools": ["tool_1", "tool_2"],
  "actionPlan": [
    {{
      "id": "step-1",
      "title": "Título corto del paso",
      "tool": "council_debate",
      "reason": "Por qué usamos esta herramienta de Andromeda",
      "params": {{"topic": "...", "preset": "monetizacion"}},
      "status": "pending"
    }}
  ]
}}"""

    user_prompt = f"HISTORIAL DE CONVERSACIÓN (turnos usuario={user_turns}):\n{history_text}\n\nResponde al último mensaje del usuario devolviendo SOLO el JSON válido."
    llm_used, raw = _quick_llm_call(sys_prompt, user_prompt, model_id=model_id or "auto")

    parsed: dict[str, Any] = {}
    try:
        m = re.search(r"\{[\s\S]*\}", raw)
        if m:
            parsed = json.loads(m.group(0))
    except Exception:
        parsed = {}

    if not parsed.get("reply"):
        # Deterministic smart fallback if LLM is temporarily unavailable
        if user_turns < 2:
            parsed = {
                "reply": (
                    f"Excelente idea: **{clean}**.\n\n"
                    "Para diseñar el plan exacto y elegir las mejores herramientas de **ANDROMEDA OS** (`Consejo Multi-LLM`, `Creador Super Empresa`, `Setup Auto` y `Canvas`), respóndeme estas 3 preguntas rápidas:\n"
                    "1. **¿A quién le vendes o quién usará esto?** (B2B, consumidor final, interno)\n"
                    "2. **¿Cuál es tu meta concreta en los próximos 90 días?** (ingresos, usuarios o ahorros)\n"
                    "3. **¿Quieres que creemos todo el equipo de bots + el plan de cuentas/APIs + una presentación ejecutiva?**"
                ),
                "stage": "discovery",
                "quickReplies": [
                    "B2B, meta $20k/mes en 90 días, sí crea el plan completo",
                    "Consumidor final, quiero lanzar rápido esta semana",
                    "Solo arma el plan ahora mismo y ejecútalo",
                ],
                "recommendedTools": ["council_debate", "architect_company", "setup_plan", "generate_slides"],
                "actionPlan": [],
            }
        else:
            parsed = {
                "reply": (
                    "¡Perfecto! Con tus respuestas ya tengo tu **Plan Maestro de Ejecución en ANDROMEDA OS**.\n\n"
                    "He seleccionado 4 herramientas de la Suite de Poder para construirlo ahora mismo. "
                    "Puedes hacer clic en **🚀 Ejecutar Todo el Plan** o correr cada paso individualmente:"
                ),
                "stage": "plan_ready",
                "quickReplies": ["Ejecutar todo el plan", "Agregar auditoría de seguridad AppSec", "Crear un dashboard interactivo"],
                "recommendedTools": ["council_debate", "architect_company", "setup_plan", "generate_slides"],
                "actionPlan": [
                    {"id": "step-1", "title": "Debate Estratégico (Consejo Multi-LLM)", "tool": "council_debate", "reason": "Validar modelo de negocio y monetización con 3 expertos", "params": {"topic": clean, "preset": "monetizacion"}, "status": "pending"},
                    {"id": "step-2", "title": "Diseñar Equipo de Bots Especialistas", "tool": "architect_company", "reason": "Crear los roles y prompts expertos para operar el proyecto", "params": {"goal": clean, "botCount": 5}, "status": "pending"},
                    {"id": "step-3", "title": "Generar Plan de Setup Técnico (Cuentas y APIs)", "tool": "setup_plan", "reason": "Listar todas las plataformas, APIs y pagos necesarios", "params": {"goal": clean}, "status": "pending"},
                    {"id": "step-4", "title": "Crear Presentación Ejecutiva (Andromeda Slides)", "tool": "generate_slides", "reason": "Tener un deck profesional listo para equipo o clientes", "params": {"topic": clean[:60], "slidesCount": 5}, "status": "pending"},
                ],
            }

    state["messages"].append({
        "id": f"a_{uuid.uuid4().hex[:8]}",
        "role": "assistant",
        "text": str(parsed.get("reply") or ""),
        "llmUsed": llm_used,
        "timestamp": _now_iso(),
    })
    state["stage"] = str(parsed.get("stage") or state.get("stage") or "discovery")
    if isinstance(parsed.get("quickReplies"), list):
        state["quickReplies"] = [str(x) for x in parsed["quickReplies"][:4]]
    if isinstance(parsed.get("recommendedTools"), list):
        state["recommendedTools"] = [str(x) for x in parsed["recommendedTools"][:6]]
    if isinstance(parsed.get("actionPlan"), list) and parsed["actionPlan"]:
        normalized_plan = []
        for idx, s in enumerate(parsed["actionPlan"], start=1):
            normalized_plan.append({
                "id": str(s.get("id") or f"step-{idx}"),
                "title": str(s.get("title") or f"Paso {idx}"),
                "tool": str(s.get("tool") or "council_debate"),
                "reason": str(s.get("reason") or ""),
                "params": s.get("params") if isinstance(s.get("params"), dict) else {},
                "status": "pending",
                "resultSummary": "",
            })
        state["actionPlan"] = normalized_plan

    save_guide_state(state)
    return {"ok": True, "llmUsed": llm_used, "state": state}


def guide_execute_step(step_id: str = "", tool: str = "", params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute one step of the active plan OR invoke any Power Suite tool directly from the Guide chat."""
    state = load_guide_state()
    target_step = None
    if step_id:
        target_step = next((s for s in state.get("actionPlan") or [] if s.get("id") == step_id), None)
        if not target_step:
            return {"ok": False, "error": f"Paso no encontrado: {step_id}"}
        tool = target_step["tool"]
        params = target_step.get("params") or {}

    exec_res = execute_tool_by_name(tool, params or {})
    if target_step is not None:
        target_step["status"] = "done" if exec_res.get("ok") else "error"
        target_step["resultSummary"] = exec_res.get("summary") or exec_res.get("error") or ""

    state["messages"].append({
        "id": f"t_{uuid.uuid4().hex[:8]}",
        "role": "assistant",
        "text": f"### ⚡ Resultado de `{tool}`\n\n{exec_res.get('summary') or exec_res.get('error')}",
        "toolResult": {"tool": tool, "ok": exec_res.get("ok"), "html": (exec_res.get("data") or {}).get("html")},
        "timestamp": _now_iso(),
    })
    save_guide_state(state)
    return {"ok": exec_res.get("ok", False), "execution": exec_res, "state": state}


def guide_execute_all_pending() -> dict[str, Any]:
    """Execute all pending steps in the active plan sequentially and record every result in the Guide chat."""
    state = load_guide_state()
    pending_ids = [s["id"] for s in (state.get("actionPlan") or []) if s.get("status") != "done"]
    if not pending_ids:
        return {"ok": False, "error": "No hay pasos pendientes en el plan activo.", "state": state}

    results = []
    for sid in pending_ids:
        r = guide_execute_step(step_id=sid)
        results.append({"stepId": sid, "ok": r.get("ok"), "tool": (r.get("execution") or {}).get("tool")})

    state = load_guide_state()
    state["stage"] = "done"
    state["messages"].append({
        "id": f"done_{uuid.uuid4().hex[:8]}",
        "role": "assistant",
        "text": (
            f"🎉 **¡Plan Completo Ejecutado ({len(results)} pasos)!**\n\n"
            "Todos los resultados ya están guardados en tus módulos de **ANDROMEDA OS**. "
            "¿Qué quieres ajustar, escalar o automatizar ahora?"
        ),
        "timestamp": _now_iso(),
    })
    save_guide_state(state)
    return {"ok": True, "executedCount": len(results), "results": results, "state": state}


def guide_chat_stream(user_message: str, model_id: str = "auto"):
    """Stream Guía Maestro tokens in real time via SSE dicts and persist state."""
    clean = (user_message or "").strip()
    if not clean:
        yield {"type": "error", "error": "Escribe un mensaje para el Guía Maestro."}
        return

    state = load_guide_state()
    state["messages"].append({
        "id": f"u_{uuid.uuid4().hex[:8]}",
        "role": "user",
        "text": clean,
        "timestamp": _now_iso(),
    })

    low = clean.lower()
    if any(k in low for k in ["conectar mi celular", "conectar celular", "desde el cel", "desde mi celular", "app movil", "app móvil", "trabajar por voz"]):
        urls = _detect_live_mobile_urls()
        mobile_reply = (
            "📱 **Guía Rápida: Conectar tu Celular a ANDROMEDA OS**\n\n"
            f"- **Red Wi-Fi local:** `{urls['lanUrl']}`\n"
            + (f"- **Tailscale:** `{urls['tailscaleUrl']}`\n" if urls["tailscaleUrl"] else "")
            + "- Pulsa **Agregar a pantalla de inicio** en Chrome/Safari para instalar la PWA."
        )
        state["messages"].append({
            "id": f"a_{uuid.uuid4().hex[:8]}",
            "role": "assistant",
            "text": mobile_reply,
            "llmUsed": "andromeda-live-mobile-guide",
            "timestamp": _now_iso(),
        })
        save_guide_state(state)
        yield {"type": "meta", "providerUsed": "andromeda-live-mobile-guide", "cached": True}
        yield {"type": "token", "delta": mobile_reply}
        yield {"type": "done", "reply": mobile_reply, "providerUsed": "andromeda-live-mobile-guide", "cached": True, "state": state}
        return

    recent_msgs = state["messages"][-8:]
    history_text = "\n".join(f"{m['role'].upper()}: {m['text'][:500]}" for m in recent_msgs)
    user_turns = sum(1 for m in state["messages"] if m["role"] == "user")
    sys_prompt = (
        "Eres el GUÍA MAESTRO AUTÓNOMO de ANDROMEDA OS. Responde en español claro, directo y accionable (markdown breve, sin JSON). "
        "Ayuda al usuario a usar las herramientas de Andromeda (Super Empresa, Consejo Multi-LLM, Setup Auto, OpenModel & Ollama, Plugins & Skills, AppSec, Video Studio)."
    )
    user_prompt = f"HISTORIAL (turnos={user_turns}):\n{history_text}\n\nResponde directamente al último mensaje del usuario."

    from freefall.model_router_catalog import stream_llm_with_model

    collected = []
    provider_used = model_id or "auto"
    cached = False
    ttft_ms = 0
    latency_ms = 0
    for ev in stream_llm_with_model(sys_prompt, user_prompt, model_id=model_id or "auto", temperature=0.35, max_tokens=500):
        etype = ev.get("type")
        if etype == "meta":
            provider_used = str(ev.get("providerUsed") or provider_used)
            cached = bool(ev.get("cached"))
            yield ev
        elif etype == "token":
            collected.append(str(ev.get("delta") or ""))
            yield ev
        elif etype == "done":
            provider_used = str(ev.get("providerUsed") or provider_used)
            cached = bool(ev.get("cached"))
            ttft_ms = int(ev.get("ttftMs") or 0)
            latency_ms = int(ev.get("latencyMs") or 0)
            full_text = str(ev.get("reply") or "".join(collected)).strip()
            state["messages"].append({
                "id": f"a_{uuid.uuid4().hex[:8]}",
                "role": "assistant",
                "text": full_text,
                "llmUsed": provider_used,
                "cached": cached,
                "timestamp": _now_iso(),
            })
            if user_turns >= 2 and not state.get("actionPlan"):
                state["stage"] = "plan_ready"
                state["actionPlan"] = [
                    {"id": "step-1", "title": "Debate Estratégico (Consejo Multi-LLM)", "tool": "council_debate", "reason": "Validar modelo de negocio con 3 expertos", "params": {"topic": clean, "preset": "monetizacion"}, "status": "pending", "resultSummary": ""},
                    {"id": "step-2", "title": "Diseñar Equipo de Bots Especialistas", "tool": "architect_company", "reason": "Crear roles y prompts expertos", "params": {"goal": clean, "botCount": 5}, "status": "pending", "resultSummary": ""},
                    {"id": "step-3", "title": "Generar Plan Técnico (Cuentas y APIs)", "tool": "setup_plan", "reason": "Listar plataformas, APIs y pagos", "params": {"goal": clean}, "status": "pending", "resultSummary": ""},
                ]
            save_guide_state(state)
            yield {
                "type": "done",
                "reply": full_text,
                "providerUsed": provider_used,
                "cached": cached,
                "ttftMs": ttft_ms,
                "latencyMs": latency_ms,
                "state": state,
            }
            return
        elif etype == "error":
            yield ev
            return
