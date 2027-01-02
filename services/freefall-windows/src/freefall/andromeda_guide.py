"""ANDROMEDA OS — Guía Maestro Autónomo v2.1.5 (Omni-Connected to ALL 55 Harness Tools).

Serves both the full-screen Guía Maestro tab AND the bottom-right Floating Andromeda Mascot.
Supports multi-language responses (es, en, pt, fr, de, zh, ja), real SSE streaming,
direct execution of every harness module, and full automated Plan Execution.
"""

from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from freefall.advanced_harness_suite import (
    create_org_group,
    list_org_groups,
    list_playbooks,
    query_rag_memory,
    reindex_rag_memory,
    run_karpathy_loop,
    run_org_group_project,
    run_playbook,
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
    vault_delete_secret,
    vault_list_secrets,
    vault_set_secret,
)
from freefall.andromeda_openclaw_dsh import (
    _quick_llm_call,
    creator_mode_build_plugin,
    gateway_ingest,
    generate_slides_deck,
)
from freefall.bot_factory import architect_company_from_goal, parse_bots_spec, write_bot_files
from freefall.harness_power_modules import HITL, MACRO_RECORDER, SCHEDULER, run_multi_llm_council
from freefall.platform_preferences import (
    SUPPORTED_UI_LANGS,
    get_platform_language,
    language_prompt_instruction,
    normalize_platform_lang,
    set_platform_language,
)
from freefall.security_auditor import audit_project_security
from freefall.setup_automator import (
    generate_setup_plan,
    get_setup_session,
    resume_setup_session,
    start_setup_session,
    stop_setup_session,
)
from freefall.skill_learner import learn_skills_from_sources
from freefall.super_company_builder import start_super_company_job
from freefall.video_youtube_studio import generate_youtube_package, render_quick_mp4
from freefall.web_skill_researcher import research_topic_to_skills

GUIDE_STATE_PATH = ANDROMEDA_HOME / "guide_session.json"

GUIDE_TOOLS_CATALOG: list[dict[str, str]] = [
    # Navigation, Research & Science
    {"tool": "blood_browser", "category": "Navegación & Ciencia", "desc": "Navegador headless ultra-ligero (~29 MB RAM): markdown, html, links, tables, extract, eval, screenshot, pdf, daemon start/stop, status."},
    {"tool": "web_research", "category": "Navegación & Ciencia", "desc": "Investigación exhaustiva multilingüe (ES/EN/ZH-Baidu/FR/DE/JA/PT) con Blood Browser, Wikipedia, YouTube y PDFs + auto-limpieza."},
    {"tool": "research_lab_start", "category": "Navegación & Ciencia", "desc": "Crea un Laboratorio Científico global multi-país (PubMed, ClinicalTrials, OpenAlex CN/EU/US, Europe PMC, arXiv, Crossref)."},
    {"tool": "research_lab_evolve", "category": "Navegación & Ciencia", "desc": "Evoluciona un Laboratorio Científico existente a la siguiente iteración (v2, v3…)."},
    {"tool": "research_lab_deploy", "category": "Navegación & Ciencia", "desc": "Despliega los bots especialistas de un Laboratorio Científico."},
    # Cybersecurity & AppSec
    {"tool": "cyber_search_repos", "category": "Ciberseguridad & AppSec", "desc": "Busca repositorios públicos de ciberseguridad en GitHub."},
    {"tool": "cyber_ingest_repo", "category": "Ciberseguridad & AppSec", "desc": "Clona temporalmente un repo público de GitHub, sintetiza SKILL.md con Ollama local uncensored y borra el clon."},
    {"tool": "cyber_team_start", "category": "Ciberseguridad & AppSec", "desc": "Crea un equipo defensivo/AppSec/Red-Blue autorizado."},
    {"tool": "cyber_team_deploy", "category": "Ciberseguridad & AppSec", "desc": "Despliega los bots del equipo de ciberseguridad."},
    {"tool": "security_audit", "category": "Ciberseguridad & AppSec", "desc": "Auditoría defensiva AppSec/SAST (OWASP Top 10, secretos, SQLi, XSS, IDOR)."},
    # Companies, Bots & Skills
    {"tool": "super_company", "category": "Empresas & Bots", "desc": "Construye una Super Empresa autónoma completa con investigación multilingüe, skills y auto-mejora."},
    {"tool": "architect_company", "category": "Empresas & Bots", "desc": "Diseña organigrama de bots especialistas y prompts."},
    {"tool": "bot_deploy", "category": "Empresas & Bots", "desc": "Escribe y despliega bots directamente en el workspace local."},
    {"tool": "learn_skills", "category": "Empresas & Bots", "desc": "Convierte texto o URLs en una SKILL.md reutilizable."},
    {"tool": "hub_plugins_skills", "category": "Empresas & Bots", "desc": "Lista, instala, publica o resuelve comandos / y @ del Hub de Plugins & Skills."},
    {"tool": "marketplace_store", "category": "Empresas & Bots", "desc": "Descubre, inspecciona, instala en 1 clic, desinstala o genera checkout del Marketplace Certificado Human + A2A (Skills, Plugins, Super Empresas, Bots, Ciberseguridad, Research Labs, Playbooks)."},
    {"tool": "app_factory", "category": "Empresas & Bots", "desc": "Radar global de apps ganadoras (US/EU/Asia/LATAM), arbitraje legal, minería de foros, plan financiero $/mes, Andromeda Open APIs y scaffolding multi-plataforma."},
    {"tool": "mobile_device_agent", "category": "Automatización", "desc": "Andromeda Mobile Agents (planes/QA Android & iOS con grabación) y Andromeda Motion Studio (anuncios de video programáticos + MP4)."},
    {"tool": "outcome_engine", "category": "Enterprise & Memoria", "desc": "Andromeda Outcome Engine: metas medibles ($/mes MRR), registro de experimentos (worked/failed) en Memoria Episódica y planificación del siguiente sprint."},
    # Models, MCP & Routing
    {"tool": "openmodel_manage", "category": "Modelos & MCP", "desc": "Estado, selección, prewarm, test o pull de modelos Ollama y FreeLLMAPI Auto-Free (0 MB)."},
    {"tool": "mcp_connectors", "category": "Modelos & MCP", "desc": "Lista, registra, prueba, invoca conectores MCP/REST API o crea API Keys."},
    {"tool": "smart_router", "category": "Modelos & MCP", "desc": "Clasifica un prompt para optimizar costo y modelo."},
    {"tool": "token_saver_status", "category": "Modelos & MCP", "desc": "Estado y ahorro real de tokens de lean-ctx (Rust)."},
    # Automation & Execution
    {"tool": "setup_plan", "category": "Automatización", "desc": "Genera checklist técnico dinámico de cuentas, APIs y pagos."},
    {"tool": "setup_start_hitl", "category": "Automatización", "desc": "Inicia, consulta, reanuda o detiene una sesión Setup Auto HITL."},
    {"tool": "freefall_automate", "category": "Automatización", "desc": "Estado Freefall y coordinador HITL (status, hitl_status, hitl_resume)."},
    {"tool": "browser_use_run", "category": "Automatización", "desc": "Navegación autónoma con fallback instantáneo a Blood Browser."},
    {"tool": "cron_schedule", "category": "Automatización", "desc": "Programa, lista, ejecuta ahora o elimina tareas recurrentes 24/7."},
    {"tool": "macro_record", "category": "Automatización", "desc": "Inicia, detiene o consulta grabación de macros de flujo."},
    {"tool": "org_create", "category": "Automatización", "desc": "Crea un grupo en Org & Swarm."},
    {"tool": "org_run_project", "category": "Automatización", "desc": "Ejecuta un proyecto multi-agente paralelo con cola persistente SQLite."},
    {"tool": "karpathy_loop", "category": "Automatización", "desc": "Ejecuta un loop de auto-mejora iterativo sobre una tarea."},
    {"tool": "playbooks_sandbox", "category": "Automatización", "desc": "Lista o ejecuta playbooks y controla el sandbox local."},
    # Knowledge, Content & Enterprise
    {"tool": "council_debate", "category": "Estrategia & Contenido", "desc": "Debate estratégico entre 3 expertos (monetizacion, programacion, investigacion, growth, automatizacion, redteam)."},
    {"tool": "creator_plugin", "category": "Estrategia & Contenido", "desc": "Crea e instala un micro-plugin/widget interactivo HTML/CSS/JS en el Canvas."},
    {"tool": "generate_slides", "category": "Estrategia & Contenido", "desc": "Genera presentación ejecutiva navegable (Andromeda Slides)."},
    {"tool": "video_youtube_script", "category": "Estrategia & Contenido", "desc": "Genera paquete viral de YouTube (títulos, guion, miniatura)."},
    {"tool": "video_render_mp4", "category": "Estrategia & Contenido", "desc": "Renderiza video MP4 con voz neural gratuita y FFmpeg."},
    {"tool": "gateway_send", "category": "Estrategia & Contenido", "desc": "Envía o prueba un mensaje omnicanal (WhatsApp, Telegram, Discord, Slack)."},
    {"tool": "rag_memory", "category": "Enterprise & Memoria", "desc": "Indexa o consulta la memoria semántica RAG local."},
    {"tool": "vault_secrets", "category": "Enterprise & Memoria", "desc": "Guarda, lista o elimina secretos cifrados AES-256 en Andromeda Vault."},
    {"tool": "finance_entry", "category": "Enterprise & Memoria", "desc": "Registra ingresos o costos en Mission Control Financiero."},
    {"tool": "finance_summary", "category": "Enterprise & Memoria", "desc": "Resumen financiero ROI en tiempo real."},
    {"tool": "kg_add", "category": "Enterprise & Memoria", "desc": "Publica una decisión, lección o SOP en el Shared Knowledge Graph."},
    {"tool": "kg_query", "category": "Enterprise & Memoria", "desc": "Consulta el Shared Knowledge Graph del equipo."},
    {"tool": "audit_log", "category": "Enterprise & Memoria", "desc": "Registra o consulta eventos del Audit Trail."},
    {"tool": "voice_mobile", "category": "Enterprise & Memoria", "desc": "Detecta URLs móviles PWA (LAN/Tailscale) y estado de voz."},
    {"tool": "set_language", "category": "Enterprise & Memoria", "desc": "Cambia el idioma global del backend (es, en, pt, fr, de, zh, ja)."},
    # Power Slash Workflows, Episodic RL Memory & Parallel Git Worktrees (v2.1.3)
    {"tool": "slash_grill_me", "category": "Power Workflows", "desc": "Hace 4 preguntas clave antes de construir o sintetiza un brief arquitectónico."},
    {"tool": "slash_plan", "category": "Power Workflows", "desc": "Genera un plan editable paso a paso pendiente de aprobación."},
    {"tool": "slash_boost", "category": "Power Workflows", "desc": "Ejecuta ciclo Solve → Verify → Fix con verificación adversarial y score."},
    {"tool": "slash_goal", "category": "Power Workflows", "desc": "Crea y avanza una misión autónoma persistente en SQLite WAL."},
    {"tool": "episodic_memory_export", "category": "Enterprise & Memoria", "desc": "Busca recuerdos episódicos FTS5 o exporta trayectorias RL (.jsonl: atropos/sharegpt/openai)."},
    {"tool": "git_worktrees_create", "category": "Automatización", "desc": "Crea o lista Git worktrees paralelos aislados por rol de agente."},
    {"tool": "massive_swarm_scale", "category": "Power Workflows", "desc": "Lanza o consulta el enjambre masivo de 6 etapas (/swarm-scale: 5 tablas SQL, cola atómica, work stealing y grader)."},
]

AVAILABLE_TOOLS_DOC = "\n".join(
    f"{idx}. {item['tool']} [{item['category']}]: {item['desc']}"
    for idx, item in enumerate(GUIDE_TOOLS_CATALOG, start=1)
)

_WELCOME_COPY: dict[str, dict[str, Any]] = {
    "es": {
        "text": (
            "¡Hola! Soy **Andromeda**, tu **Asistente Virtual y Guía Maestro**.\n\n"
            "Estoy conectado a **TODAS las funciones de ANDROMEDA OS (55 herramientas en 31 módulos)**: "
            "Super Empresas, Marketplace Certificado Human + A2A, Research Científico Multi-País, Ciberseguridad + GitHub/Ollama Uncensored, "
            "Blood Browser, OpenModel & Ollama, MCP & APIs, Automatizaciones (Cron, Setup HITL, Macros, Swarm, Karpathy), "
            "Vault, Finanzas, Video Studio y cambio de idioma.\n\n"
            "**¿Qué quieres construir o automatizar hoy?**"
        ),
        "replies": [
            "Crear una Super Empresa autónoma",
            "Explorar Marketplace Certificado (Skills, Bots, Packs)",
            "Iniciar investigación científica multi-país",
            "Configurar automatizaciones y cron 24/7",
        ],
    },
    "en": {
        "text": (
            "Hi! I am **Andromeda**, your **Virtual Assistant and Master Guide**.\n\n"
            "I am connected to **ALL ANDROMEDA OS features (55 tools across 31 modules)**: "
            "Super Companies, Certified Human + A2A Marketplace, Multi-Country Scientific Research, Cybersecurity + GitHub/Ollama Uncensored, "
            "Blood Browser, OpenModel & Ollama, MCP & APIs, Automations (Cron, Setup HITL, Macros, Swarm, Karpathy), "
            "Vault, Finance, Video Studio, and instant language switching.\n\n"
            "**What would you like to build or automate today?**"
        ),
        "replies": [
            "Create an autonomous Super Company",
            "Explore Certified Marketplace (Skills, Bots, Packs)",
            "Start multi-country scientific research",
            "Set up 24/7 cron & HITL automations",
        ],
    },
    "pt": {
        "text": (
            "Olá! Sou **Andromeda**, sua **Assistente Virtual e Guia Mestre**.\n\n"
            "Estou conectada a **TODAS as funções do ANDROMEDA OS (55 ferramentas em 31 módulos)**. "
            "Diga o que deseja criar, pesquisar ou automatizar e eu monto e executo o plano para você."
        ),
        "replies": [
            "Criar uma Super Empresa autônoma",
            "Iniciar pesquisa científica global",
            "Criar equipe de cibersegurança",
            "Configurar automações 24/7",
        ],
    },
    "fr": {
        "text": (
            "Bonjour ! Je suis **Andromeda**, votre **Assistant Virtuel et Guide Maître**.\n\n"
            "Je suis connecté à **TOUTES les fonctions d'ANDROMEDA OS (55 outils sur 31 modules)**. "
            "Dites-moi ce que vous souhaitez construire, rechercher ou automatiser."
        ),
        "replies": [
            "Créer une Super Entreprise autonome",
            "Lancer une recherche scientifique mondiale",
            "Créer une équipe cybersécurité",
            "Configurer des automatisations 24/7",
        ],
    },
    "de": {
        "text": (
            "Hallo! Ich bin **Andromeda**, dein **Virtueller Assistent und Master Guide**.\n\n"
            "Ich bin mit **ALLEN Funktionen von ANDROMEDA OS (55 Tools in 29 Modulen)** verbunden. "
            "Sag mir einfach, was wir heute bauen oder automatisieren sollen."
        ),
        "replies": [
            "Autonomes Super-Unternehmen erstellen",
            "Globale Forschung starten",
            "Cybersecurity-Team erstellen",
            "24/7-Automatisierungen einrichten",
        ],
    },
    "zh": {
        "text": (
            "你好！我是 **Andromeda**，你的**虚拟助手与总向导**。\n\n"
            "我已连接 **ANDROMEDA OS 的全部功能（31 个模块、55 个可执行工具）**。"
            "告诉我你想构建、研究或自动化的任务，我将为你规划并直接执行。"
        ),
        "replies": [
            "创建自动化超级公司",
            "启动多国科学研究实验室",
            "创建 GitHub 网络安全团队",
            "配置 24/7 定时自动化",
        ],
    },
    "ja": {
        "text": (
            "こんにちは！**Andromeda**（バーチャルアシスタント＆マスターガイド）です。\n\n"
            "**ANDROMEDA OS の全機能（31 モジュール・55 ツール）**に接続されています。"
            "構築・研究・自動化したい内容を教えてください。"
        ),
        "replies": [
            "自律型スーパー企業を作成",
            "多国間科学研究を開始",
            "サイバーセキュリティチームを構築",
            "24/7 自動化を設定",
        ],
    },
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _detect_live_mobile_urls() -> dict[str, str]:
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


def list_guide_tools() -> dict[str, Any]:
    by_cat: dict[str, list[dict[str, str]]] = {}
    for item in GUIDE_TOOLS_CATALOG:
        by_cat.setdefault(item["category"], []).append(item)
    return {
        "ok": True,
        "total": len(GUIDE_TOOLS_CATALOG),
        "language": get_platform_language(),
        "tools": GUIDE_TOOLS_CATALOG,
        "categories": by_cat,
    }


def _default_state(lang: str | None = None) -> dict[str, Any]:
    code = normalize_platform_lang(lang or get_platform_language(), "es")
    copy = _WELCOME_COPY.get(code, _WELCOME_COPY["es"])
    return {
        "sessionId": uuid.uuid4().hex[:10],
        "stage": "discovery",
        "language": code,
        "toolsCount": len(GUIDE_TOOLS_CATALOG),
        "messages": [
            {
                "id": "welcome",
                "role": "assistant",
                "text": copy["text"],
                "timestamp": _now_iso(),
            }
        ],
        "quickReplies": list(copy["replies"]),
        "recommendedTools": ["super_company", "research_lab_start", "blood_browser", "cron_schedule"],
        "actionPlan": [],
        "updatedAt": _now_iso(),
    }


def load_guide_state() -> dict[str, Any]:
    if GUIDE_STATE_PATH.exists():
        try:
            data = json.loads(GUIDE_STATE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("messages"), list):
                data["toolsCount"] = len(GUIDE_TOOLS_CATALOG)
                return data
        except Exception:
            pass
    st = _default_state()
    save_guide_state(st)
    return st


def save_guide_state(state: dict[str, Any]) -> None:
    ANDROMEDA_HOME.mkdir(parents=True, exist_ok=True)
    state["updatedAt"] = _now_iso()
    state["toolsCount"] = len(GUIDE_TOOLS_CATALOG)
    GUIDE_STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def reset_guide_state(lang: str | None = None) -> dict[str, Any]:
    st = _default_state(lang=lang)
    save_guide_state(st)
    return {"ok": True, "state": st}


def execute_tool_by_name(tool: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Dispatch real execution to ANY of the 55 ANDROMEDA OS harness tools."""
    _aliases = {
        "system_diagnostics": "openmodel_manage",
        "rag_query": "rag_memory",
        "super_company_start": "super_company",
        "cyber_lab_start": "cyber_team_start",
        "council_run": "council_debate",
        "skills_learn": "learn_skills",
        "cron_create": "cron_schedule",
        "marketplace": "marketplace_store",
        "marketplace_discover": "marketplace_store",
        "marketplace_install": "marketplace_store",
        "app_builder": "app_factory",
        "apps": "app_factory",
        "mobile_agents": "mobile_device_agent",
        "motion_studio": "mobile_device_agent",
        "outcomes": "outcome_engine",
    }
    raw_t = (tool or "").strip().lower()
    t = _aliases.get(raw_t, raw_t)
    p = params or {}
    lang = normalize_platform_lang(str(p.get("language") or p.get("targetLanguage") or get_platform_language()), "es")
    try:
        # --- Navigation, Research & Science ---
        if t == "blood_browser":
            from freefall.blood_browser_engine import get_blood_browser_status, run_blood_action, start_blood_cdp_server, stop_blood_cdp_server

            act = str(p.get("action") or "markdown").lower()
            if act == "status":
                res = get_blood_browser_status()
                summary = f"Blood Browser status: installed={res.get('installed')}, version={res.get('version')}, mcp={res.get('mcpRegistered')}."
            elif act == "daemon_start":
                res = start_blood_cdp_server(port=int(p.get("port", 9222) or 9222))
                summary = f"Blood Browser CDP daemon started at {res.get('url')}."
            elif act == "daemon_stop":
                res = stop_blood_cdp_server()
                summary = str(res.get("message") or "Daemon stopped.")
            else:
                res = run_blood_action(
                    action=act,
                    url=str(p.get("url") or "https://example.com"),
                    spec=str(p.get("spec") or ""),
                    script=str(p.get("script") or ""),
                    main_only=bool(p.get("mainOnly", True)),
                )
                summary = f"Blood Browser ({act}) on {res.get('url')}: {str(res.get('output') or res.get('error') or '')[:900]}"
        elif t == "web_research":
            res = research_topic_to_skills(
                topic=str(p.get("topic") or "automatizacion"),
                include_web=bool(p.get("includeWeb", True)),
                include_youtube=bool(p.get("includeYoutube", False)),
                include_pdfs=bool(p.get("includePdfs", False)),
                max_sources=int(p.get("maxSources", 2) or 2),
                target_language=lang,
                search_languages=p.get("searchLanguages") or [lang, "en", "zh"],
                include_baidu=bool(p.get("includeBaidu", True)),
                use_browser=bool(p.get("useBrowser", True)),
            )
            summary = f"Investigación multilingüe completada → `{res.get('skillSlug')}` ({res.get('sourcesAnalyzed', 0)} fuentes, idiomas={res.get('sourcesByLanguage')})."
        elif t == "research_lab_start":
            from freefall.research_investigation_lab import start_research_lab_job

            res = start_research_lab_job(
                topic=str(p.get("topic") or "cancer immunotherapy targeted molecules"),
                domain_id=str(p.get("domainId") or "oncology-medicine"),
                lab_name=str(p.get("labName") or ""),
                team_size=int(p.get("teamSize", 6) or 6),
                target_language=lang,
                regions=p.get("regions"),
                sources=p.get("sources"),
                search_languages=p.get("searchLanguages") or [lang, "en", "zh"],
                include_baidu=bool(p.get("includeBaidu", False)),
                use_browser=bool(p.get("useBrowser", False)),
            )
            summary = f"Laboratorio científico iniciado: `{res.get('labId')}` (job `{res.get('jobId')}`)."
        elif t == "research_lab_evolve":
            from freefall.research_investigation_lab import evolve_research_lab_job

            res = evolve_research_lab_job(
                lab_id=str(p.get("labId") or ""),
                focus_prompt=str(p.get("focusPrompt") or ""),
                target_language=lang,
            )
            if res.get("ok"):
                summary = f"Evolución de laboratorio `{res.get('labId')}` → v{res.get('iteration')} (job `{res.get('jobId')}`)."
            else:
                summary = f"Error en evolución de laboratorio: {res.get('error') or 'error desconocido'}."
        elif t == "research_lab_deploy":
            from freefall.research_investigation_lab import deploy_research_lab

            res = deploy_research_lab(str(p.get("labId") or p.get("jobId") or ""))
            summary = f"Equipo científico desplegado: {res.get('botsCreated', 0)} investigadores."
        # --- Cybersecurity & AppSec ---
        elif t == "cyber_search_repos":
            from freefall.cybersecurity_lab import search_github_security_repos

            res = search_github_security_repos(str(p.get("query") or "owasp appsec"), int(p.get("limit", 5) or 5))
            summary = f"Repos públicos encontrados: {len(res.get('repos') or [])}."
        elif t == "cyber_ingest_repo":
            from freefall.cybersecurity_lab import ingest_github_cyber_repo

            res = ingest_github_cyber_repo(
                repo_url_or_slug=str(p.get("repo") or ""),
                target_language=lang,
                uncensored_model=str(p.get("uncensoredModel") or ""),
                authorized_scope=bool(p.get("authorizedScope", False)),
                max_files=int(p.get("maxFiles", 8) or 8),
            )
            summary = (f"Repo `{res.get('repo')}` procesado vía `{res.get('llmUsed')}` → `{res.get('skillSlug')}`." if res.get("ok") else str(res.get("error") or "Rechazado"))
        elif t == "cyber_team_start":
            from freefall.cybersecurity_lab import start_cyber_team_job

            res = start_cyber_team_job(
                goal=str(p.get("goal") or "Auditoría AppSec defensiva"),
                preset_id=str(p.get("presetId") or "appsec-audit"),
                team_name=str(p.get("teamName") or ""),
                team_size=int(p.get("teamSize", 4) or 4),
                repos=p.get("repos"),
                target_language=lang,
                uncensored_model=str(p.get("uncensoredModel") or ""),
                authorized_scope=bool(p.get("authorizedScope", False)),
            )
            summary = (f"Equipo de ciberseguridad iniciado: `{res.get('teamId')}` (job `{res.get('jobId')}`)." if res.get("ok") else str(res.get("error") or "Rechazado"))
        elif t == "cyber_team_deploy":
            from freefall.cybersecurity_lab import deploy_cyber_team

            res = deploy_cyber_team(str(p.get("teamId") or p.get("jobId") or ""))
            summary = f"Equipo de ciberseguridad desplegado: {res.get('botsCreated', 0)} bots."
        elif t == "security_audit":
            res = audit_project_security(
                target_path=str(p.get("targetPath") or "services/freefall-windows/src"),
                send_to_group=str(p.get("sendToGroup") or ""),
            )
            summary = f"Auditoría AppSec completada: Score {res.get('score')}/100 ({res.get('filesScanned')} archivos, {len(res.get('findings') or [])} hallazgos)."
        # --- Companies, Bots & Skills ---
        elif t == "super_company":
            res = start_super_company_job(
                goal=str(p.get("goal") or "Empresa digital autónoma"),
                company_name=str(p.get("companyName") or ""),
                bot_count=int(p.get("botCount", 6) or 6),
                include_web=bool(p.get("includeWeb", True)),
                include_youtube=bool(p.get("includeYoutube", False)),
                include_pdfs=bool(p.get("includePdfs", False)),
                research_pillars=int(p.get("researchPillars", 2) or 2),
                refresh_hours=int(p.get("refreshHours", 72) or 72),
                target_language=lang,
                search_languages=p.get("searchLanguages") or [lang, "en", "zh"],
            )
            summary = f"Super Empresa lanzada (Job `{res.get('jobId')}`, ETA ~{res.get('etaSeconds')}s)."
        elif t == "architect_company":
            res = architect_company_from_goal(
                goal=str(p.get("goal") or "SaaS B2B") + f"\n\n{language_prompt_instruction(lang)}",
                company_name=str(p.get("companyName") or ""),
                bot_count=int(p.get("botCount", 5) or 5),
            )
            summary = f"Organigrama diseñado: **{res.get('groupName')}** con **{res.get('count')} bots** ({res.get('llmUsed')})."
        elif t == "bot_deploy":
            spec = str(p.get("specText") or "")
            if spec:
                bots = parse_bots_spec(spec)
                written = [write_bot_files(folder=b["slug"], name=b["name"], nickname=b.get("nickname", ""), prompt=b.get("prompt", ""), skills=b.get("skills") or []) for b in bots]
                res = {"ok": True, "count": len(written), "bots": written}
            else:
                folder = str(p.get("folder") or "guide-assistant")
                res = write_bot_files(
                    folder=folder,
                    name=str(p.get("name") or folder.upper()),
                    nickname=str(p.get("nickname") or "Especialista Andromeda"),
                    prompt=str(p.get("prompt") or f"Eres un bot autónomo. {language_prompt_instruction(lang)}"),
                )
            summary = f"Bot(s) desplegado(s): {res.get('count', 1)}."
        elif t == "learn_skills":
            res = learn_skills_from_sources(
                raw_text=str(p.get("rawText") or ""),
                urls=p.get("urls") or [],
                skill_name_hint=str(p.get("skillNameHint") or ""),
            )
            summary = f"Skill aprendida: `{res.get('skillSlug')}`."
        elif t == "hub_plugins_skills":
            from freefall.plugins_skills_hub import install_hub_item, list_hub_items, publish_hub_item, resolve_prompt_skills_and_plugins

            act = str(p.get("action") or "list").lower()
            if act == "install":
                res = install_hub_item(str(p.get("slug") or ""))
                summary = f"Hub install `{p.get('slug')}`: ok={res.get('ok')}."
            elif act == "publish":
                res = publish_hub_item(p)
                summary = f"Hub publish: ok={res.get('ok')}."
            elif act == "resolve":
                res = resolve_prompt_skills_and_plugins(str(p.get("text") or ""))
                summary = f"Comandos resueltos: {len(res.get('matched') or [])}."
            else:
                res = list_hub_items()
                summary = f"Hub Plugins & Skills: {len(res.get('items') or [])} ítems disponibles."
        elif t == "app_factory":
            from freefall.app_factory_engine import (
                build_cross_market_arbitrage,
                design_app_from_revenue_goal,
                launch_app_super_company,
                list_market_intel_sources,
                list_scaffolded_apps,
                mine_forum_pain_points,
                scaffold_app_project,
                scan_global_app_winners,
                search_open_apis_directory,
            )
            act = str(p.get("action") or "sources").strip().lower()
            if act == "radar":
                res = scan_global_app_winners(
                    regions=p.get("regions") if isinstance(p.get("regions"), list) else None,
                    chart_type=str(p.get("chartType") or "top-free"),
                    exclude_giants=bool(p.get("excludeGiants", True)),
                    limit_per_country=int(p.get("limit") or 6),
                )
                return {"ok": bool(res.get("ok")), "tool": t, "summary": f"Radar global: {res.get('totalWinners', 0)} apps indie detectadas.", "data": res}
            if act == "arbitrage":
                res = build_cross_market_arbitrage(
                    app_name=str(p.get("appName") or p.get("name") or "Smart Focus Timer"),
                    source_region=str(p.get("sourceRegion") or "CN"),
                    target_region=str(p.get("targetRegion") or "LATAM"),
                    category=str(p.get("category") or "Productivity"),
                )
                return {"ok": bool(res.get("ok")), "tool": t, "summary": f"Blueprint arbitraje ({res.get('sourceRegion')}→{res.get('targetRegion')}): {res.get('suggestedOriginalBrand')}.", "data": res}
            if act == "forums":
                res = mine_forum_pain_points(niche=str(p.get("niche") or "freelancer invoicing"), limit=int(p.get("limit") or 6))
                return {"ok": bool(res.get("ok")), "tool": t, "summary": f"Foros: {res.get('totalPainPoints', 0)} dolores rentables encontrados.", "data": res}
            if act == "revenue_plan":
                res = design_app_from_revenue_goal(monthly_goal_usd=float(p.get("monthlyGoalUsd") or 5000))
                ue = res.get("unitEconomics") or {}
                return {"ok": bool(res.get("ok")), "tool": t, "summary": f"Plan ${ue.get('monthlyGoalUsd', 0):,.0f}/mes: {ue.get('requiredPayingUsers', 0)} usuarios a ${ue.get('suggestedMonthlyPriceUsd', 0)}/mes.", "data": res}
            if act == "open_apis":
                res = search_open_apis_directory(query=str(p.get("query") or ""), category=str(p.get("category") or ""))
                return {"ok": True, "tool": t, "summary": f"Open APIs Directory: {res.get('total', 0)} APIs verificadas.", "data": res}
            if act == "scaffold":
                res = scaffold_app_project(
                    name=str(p.get("name") or "AndromedaSampleApp"),
                    stack=str(p.get("stack") or "expo_rn"),
                    description=str(p.get("description") or ""),
                )
                return {"ok": bool(res.get("ok")), "tool": t, "summary": f"Proyecto '{(res.get('app') or {}).get('slug')}' generado ({res.get('filesWritten', 0)} archivos).", "data": res}
            if act == "projects":
                res = list_scaffolded_apps()
                return {"ok": True, "tool": t, "summary": f"App Factory: {res.get('total', 0)} proyectos listos.", "data": res}
            if act == "api_synth":
                from freefall.reverse_api_and_clipy import synthesize_typed_client
                eps = p.get("endpoints") if isinstance(p.get("endpoints"), list) else [{"name": "getRates", "method": "GET", "url": "https://api.frankfurter.app/latest"}]
                res = synthesize_typed_client(endpoints=eps, language=str(p.get("language") or "typescript"), server_name=str(p.get("serverName") or "andromeda_api"))
                return {"ok": bool(res.get("ok")), "tool": t, "summary": f"Andromeda API Synthesizer: {res.get('endpointsCount', 0)} endpoints sintetizados (secretos redactados).", "data": res}
            if act == "launch_super_company":
                res = launch_app_super_company(slug=str(p.get("slug") or ""))
                return {"ok": bool(res.get("ok")), "tool": t, "summary": str(res.get("message") or res.get("error")), "data": res}
            res = list_market_intel_sources()
            return {"ok": True, "tool": t, "summary": f"App Factory lista: {res.get('total', 0)} fuentes de inteligencia de mercado.", "data": res}
        elif t == "mobile_device_agent":
            from freefall.mobile_device_agents import (
                create_mobile_qa_plan,
                generate_motion_ad_package,
                get_mobile_agents_status,
                run_mobile_qa_plan,
            )
            act = str(p.get("action") or "status").strip().lower()
            if act == "plan":
                res = create_mobile_qa_plan(str(p.get("appSlug") or "demo-app"), platform=str(p.get("platform") or "android"), goal=str(p.get("goal") or ""))
                return {"ok": bool(res.get("ok")), "tool": t, "summary": f"Plan QA móvil creado ({len((res.get('plan') or {}).get('steps', []))} pasos).", "data": res}
            if act == "run":
                res = run_mobile_qa_plan(str(p.get("appSlug") or "demo-app"))
                return {"ok": bool(res.get("ok")), "tool": t, "summary": f"QA móvil: {res.get('passedSteps', 0)}/{res.get('totalSteps', 0)} pasos OK ({res.get('executionMode')}).", "data": res}
            if act == "motion_ad":
                res = generate_motion_ad_package(str(p.get("appSlug") or "demo-app"), hook=str(p.get("hook") or ""), render_mp4=bool(p.get("renderMp4", False)))
                return {"ok": bool(res.get("ok")), "tool": t, "summary": "Andromeda Motion Studio: paquete de anuncio generado.", "data": res}
            res = get_mobile_agents_status()
            return {"ok": True, "tool": t, "summary": f"Andromeda Mobile Agents activo (ADB={res['capabilities']['adb']}, FFmpeg={res['capabilities']['ffmpeg']}).", "data": res}
        elif t == "outcome_engine":
            from freefall.outcome_engine import create_outcome, list_outcomes, plan_next_sprint, record_experiment
            act = str(p.get("action") or "list").strip().lower()
            if act == "create":
                res = create_outcome(
                    title=str(p.get("title") or "App MRR Goal"),
                    target_value=float(p.get("targetValue") or 5000),
                    app_slug=str(p.get("appSlug") or ""),
                )
                return {"ok": bool(res.get("ok")), "tool": t, "summary": f"Outcome creado: {(res.get('outcome') or {}).get('title')}.", "data": res}
            if act == "experiment":
                res = record_experiment(
                    outcome_id=str(p.get("outcomeId") or ""),
                    channel=str(p.get("channel") or "ASO"),
                    hypothesis=str(p.get("hypothesis") or "Test keywords"),
                    action_taken=str(p.get("actionTaken") or "Updated title"),
                    metric_delta=float(p.get("metricDelta") or 0),
                    verdict=str(p.get("verdict") or "inconclusive"),
                )
                return {"ok": bool(res.get("ok")), "tool": t, "summary": f"Experimento registrado (memorySynced={res.get('memorySynced')}).", "data": res}
            if act == "next_sprint":
                res = plan_next_sprint(str(p.get("outcomeId") or ""))
                return {"ok": bool(res.get("ok")), "tool": t, "summary": f"Sprint semana {res.get('nextWeek')} planificado ({res.get('progressPct')}% de meta).", "data": res}
            res = list_outcomes(app_slug=str(p.get("appSlug") or ""))
            return {"ok": True, "tool": t, "summary": f"Andromeda Outcome Engine: {res.get('total', 0)} metas activas.", "data": res}
        elif t == "marketplace_store":
            from freefall.marketplace_client import a2a_marketplace_action

            act = str(p.get("action") or ("detail" if p.get("slug") and not p.get("action") else "discover")).lower()
            res = a2a_marketplace_action(act, p)
            if act in ("discover", "list", "search", "catalog"):
                summary = f"Marketplace Certificado: {res.get('count', len(res.get('items') or []))} activos ({res.get('installedCount', 0)} instalados)."
            elif act == "installed":
                summary = f"Marketplace instalados localmente: {res.get('count', 0)} activos."
            elif act == "install":
                if res.get("ok"):
                    summary = f"Activo certificado `{res.get('slug')}` ({res.get('assetType')}) instalado. Triggers: {', '.join(res.get('triggers') or [])}."
                elif res.get("paymentRequired"):
                    summary = f"Activo de pago `{res.get('slug')}` requiere compra/licencia (HTTP 403). Checkout: {res.get('checkoutUrl')}."
                else:
                    summary = f"Error instalando `{p.get('slug', '')}`: {res.get('error', 'error')}."
            elif act in ("uninstall", "remove"):
                summary = f"Activo `{res.get('slug')}` desinstalado ({len(res.get('removedPaths') or [])} rutas eliminadas)."
            elif act in ("checkout", "buy", "purchase"):
                summary = f"Checkout Stripe seguro generado para `{res.get('slug')}`: {res.get('checkoutUrl') or res.get('error')}."
            else:
                summary = f"Detalle del activo Marketplace `{res.get('slug') or p.get('slug', '')}`: ok={res.get('ok')}."
        # --- Models, MCP & Routing ---
        elif t == "openmodel_manage":
            from freefall.openmodel_manager import get_openmodels_status, select_default_model, test_openmodel
            from freefall.semantic_cache import prewarm_ollama_model

            act = str(p.get("action") or "status").lower()
            if act == "select":
                res = select_default_model(str(p.get("modelId") or "freellmapi/auto-free"))
                summary = f"Modelo activo seleccionado: `{res.get('selectedModel')}`."
            elif act == "prewarm":
                res = prewarm_ollama_model(str(p.get("modelId") or ""), keep_alive=str(p.get("keepAlive") or "30m"))
                summary = f"Pre-calentamiento Ollama: ok={res.get('ok')}."
            elif act == "test":
                res = test_openmodel(str(p.get("modelId") or "freellmapi/auto-free"))
                summary = f"Test modelo `{p.get('modelId')}`: ok={res.get('ok')}."
            else:
                res = get_openmodels_status()
                summary = f"OpenModel & Ollama: selected={res.get('selectedModel')}, ollama={(res.get('hardware') or {}).get('ollamaOnline')}, local={len(res.get('installedOllamaModels') or [])}."
        elif t == "mcp_connectors":
            from freefall.mcp_api_connectors import call_connector_tool, create_api_key, list_connectors, register_connector, test_and_discover_connector

            act = str(p.get("action") or "list").lower()
            if act == "register":
                res = register_connector(p)
                summary = f"Conector MCP/API registrado: `{res.get('slug')}`."
            elif act == "test":
                res = test_and_discover_connector(str(p.get("slug") or ""))
                summary = f"Test conector `{p.get('slug')}`: ok={res.get('ok')}."
            elif act == "call":
                res = call_connector_tool(str(p.get("slug") or ""), str(p.get("tool") or ""), p.get("arguments") or {})
                summary = f"Tool `{p.get('tool')}` en `{p.get('slug')}` ejecutada: ok={res.get('ok')}."
            elif act == "create_api_key":
                res = create_api_key(str(p.get("label") or "Guide Client"))
                summary = f"API Key creada: `{res.get('keyId')}`."
            else:
                res = list_connectors()
                summary = f"Conectores MCP/APIs activos: {len(res.get('connectors') or [])}."
        elif t == "smart_router":
            res = smart_route_prompt(str(p.get("prompt") or ""))
            summary = f"Smart Router → Tier `{res.get('tier')}` · Modelo `{res.get('recommendedModel')}` ({res.get('reason')})."
        elif t == "token_saver_status":
            res = get_token_saver_status()
            summary = f"Token Saver (`lean-ctx`): installed={res.get('installed')} · {res.get('version')}"
        # --- Automation & Execution ---
        elif t == "setup_plan":
            res = generate_setup_plan(goal=str(p.get("goal") or ""), company_name=str(p.get("companyName") or ""))
            plats = ", ".join(s.get("platform", "") for s in (res.get("steps") or []))
            summary = f"Plan de Setup generado ({len(res.get('steps') or [])} pasos): {plats}."
        elif t == "setup_start_hitl":
            act = str(p.get("action") or "start").lower()
            if act == "status":
                res = get_setup_session(str(p.get("sessionId") or ""))
            elif act == "resume":
                res = resume_setup_session(str(p.get("sessionId") or ""), skip=bool(p.get("skip", False)))
            elif act == "stop":
                res = stop_setup_session(str(p.get("sessionId") or ""))
            else:
                steps = p.get("steps") or generate_setup_plan(goal=str(p.get("goal") or "Setup")).get("steps") or []
                res = start_setup_session(steps=steps, headless=bool(p.get("headless", True)))
            summary = f"Setup Auto HITL ({act}): ok={res.get('ok')} session={res.get('sessionId', p.get('sessionId', ''))}."
        elif t == "freefall_automate":
            act = str(p.get("action") or "hitl_status").lower()
            if act == "hitl_resume":
                res = HITL.resume(str(p.get("note") or "Resumed from Guía Maestro"))
                summary = f"HITL reanudado: {res}"
            else:
                res = {"ok": True, "hitl": HITL.status(), "service": "freefall-ready"}
                summary = f"Freefall/HITL status: paused={(res['hitl'] or {}).get('paused', False)}."
        elif t == "browser_use_run":
            from freefall.blood_browser_engine import run_blood_action

            url = str(p.get("startUrl") or p.get("url") or "https://example.com")
            res = run_blood_action("markdown", url, main_only=True)
            res["engine"] = "blood-browser-accelerated"
            summary = f"Navegación autónoma ({url}): {str(res.get('output') or res.get('error') or '')[:600]}"
        elif t == "cron_schedule":
            act = str(p.get("action") or ("add" if p.get("name") or p.get("prompt") else "list")).lower()
            if act == "list":
                res = SCHEDULER.list_schedules()
                summary = f"Tareas cron activas: {len(res.get('schedules') or [])}."
            elif act == "delete":
                res = SCHEDULER.delete_schedule(str(p.get("id") or ""))
                summary = f"Cron eliminado: {p.get('id')}."
            elif act == "run_now":
                res = SCHEDULER.run_now(str(p.get("id") or ""))
                summary = f"Cron ejecutado ahora: {p.get('id')} ok={res.get('ok')}."
            else:
                res = SCHEDULER.add_schedule(
                    name=str(p.get("name") or "Tarea Andromeda"),
                    prompt=str(p.get("prompt") or ""),
                    schedule_type=str(p.get("scheduleType") or "daily"),
                    interval_minutes=int(p.get("intervalMinutes", 60) or 60),
                    daily_time=str(p.get("dailyTime") or "09:00"),
                )
                summary = f"Tarea programada 24/7: `{res.get('schedule', {}).get('name') or p.get('name')}`."
        elif t == "macro_record":
            act = str(p.get("action") or "status").lower()
            if act in ("teach_start", "teach_step", "teach_stop", "teach_run", "teach_list", "teach_schedule", "teach_delete", "teach_resume", "teach_status"):
                from freefall.teach_task_engine import (
                    delete_teach_task,
                    get_teach_status,
                    list_teach_tasks,
                    record_teach_step,
                    resume_teach_run,
                    run_teach_task,
                    schedule_teach_task,
                    start_teach_session,
                    stop_and_compile_teach_session,
                )
                if act == "teach_start":
                    res = start_teach_session(
                        name=str(p.get("name") or "Taught Task"),
                        goal=str(p.get("goal") or ""),
                        target_url=str(p.get("targetUrl") or ""),
                        mode=str(p.get("mode") or "hybrid"),
                        language=str(p.get("language") or "es"),
                    )
                    summary = f"Teach-a-Task iniciado: `{res.get('session', {}).get('slug') or p.get('name')}`."
                elif act == "teach_step":
                    res = record_teach_step(
                        action=str(p.get("stepAction") or p.get("step_action") or "click"),
                        target=str(p.get("target") or ""),
                        value=str(p.get("value") or ""),
                        note=str(p.get("note") or ""),
                        hitl_reason=str(p.get("hitlReason") or ""),
                        assert_op=str(p.get("assertOp") or "contains"),
                        assert_expected=str(p.get("assertExpected") or ""),
                    )
                    summary = f"Paso Teach-a-Task #{res.get('stepsCount', 0)} grabado."
                elif act == "teach_stop":
                    res = stop_and_compile_teach_session(
                        description=str(p.get("description") or ""),
                        interval_hours=int(p.get("intervalHours") or 0),
                        auto_schedule=bool(p.get("autoSchedule") or False),
                    )
                    summary = f"Teach-a-Task compilado: `{res.get('task', {}).get('slug') or ''}` (SKILL.md listo)."
                elif act == "teach_run":
                    res = run_teach_task(str(p.get("taskId") or p.get("slug") or ""), dry_run=bool(p.get("dryRun") or False))
                    summary = f"Teach-a-Task ejecutado: status={res.get('status')} ({res.get('passedSteps', 0)}/{res.get('totalSteps', 0)})."
                elif act == "teach_resume":
                    res = resume_teach_run(str(p.get("runId") or ""), str(p.get("approvalNote") or "Approved"))
                    summary = f"Teach-a-Task HITL reanudado: status={res.get('status')}."
                elif act == "teach_schedule":
                    res = schedule_teach_task(
                        str(p.get("taskId") or p.get("slug") or ""),
                        interval_hours=int(p.get("intervalHours") or 24),
                        enabled=bool(p.get("enabled", True)),
                    )
                    summary = f"Teach-a-Task programado 24/7: cada {res.get('task', {}).get('intervalHours', 0)}h."
                elif act == "teach_delete":
                    res = delete_teach_task(str(p.get("taskId") or p.get("slug") or ""))
                    summary = f"Teach-a-Task eliminado: {res.get('deleted', '')}."
                elif act == "teach_status":
                    res = get_teach_status()
                    summary = f"Teach-a-Task status: recording={res.get('recording')} tasks={res.get('tasksCount', 0)}."
                else:
                    res = list_teach_tasks()
                    summary = f"Teach-a-Task list: {res.get('total', 0)} tareas compiladas."
            elif act == "start":
                res = MACRO_RECORDER.start(str(p.get("name") or "guide-macro"))
                summary = f"Macro Recorder ({act}): recording={res.get('recording')} steps={res.get('stepsCount', 0)}."
            elif act == "stop":
                res = MACRO_RECORDER.stop_and_save_skill(str(p.get("description") or ""))
                summary = f"Macro Recorder ({act}): recording={res.get('recording')} steps={res.get('stepsCount', 0)}."
            else:
                res = MACRO_RECORDER.status()
                summary = f"Macro Recorder ({act}): recording={res.get('recording')} steps={res.get('stepsCount', 0)}."
        elif t == "org_create":
            res = create_org_group(str(p.get("name") or "Andromeda Team"), str(p.get("projectPath") or "."))
            summary = f"Grupo Org & Swarm creado: `{res.get('group', {}).get('name') or p.get('name')}`."
        elif t == "org_run_project":
            gid = str(p.get("groupId") or "")
            if not gid:
                gs = list_org_groups().get("groups") or []
                gid = str(gs[0]["id"]) if gs else ""
            res = run_org_group_project(gid, str(p.get("goal") or "Auditoría rápida"))
            summary = f"Proyecto Org & Swarm ejecutado: ok={res.get('ok')}."
        elif t == "karpathy_loop":
            res = run_karpathy_loop(
                target_relative_path=str(p.get("targetPath") or ""),
                eval_command=str(p.get("evalCommand") or "echo 10"),
                goal=str(p.get("goal") or "Optimizar calidad"),
                iterations=max(1, min(3, int(p.get("iterations", 1) or 1))),
            )
            summary = f"Karpathy Loop completado: ok={res.get('ok')} bestScore={res.get('finalScore', res.get('bestScore'))}."
        elif t == "playbooks_sandbox":
            from freefall.advanced_harness_suite import SANDBOX

            act = str(p.get("action") or "list").lower()
            if act == "run":
                res = run_playbook(str(p.get("playbookId") or "morning-brief"), str(p.get("customInput") or ""))
                summary = f"Playbook ejecutado: ok={res.get('ok')}."
            elif act == "sandbox_launch":
                res = SANDBOX.launch_static_preview(str(p.get("directory") or "downloads"), str(p.get("name") or "preview"))
                summary = f"Sandbox lanzado: {res.get('url')}."
            elif act == "sandbox_stop":
                res = SANDBOX.stop_preview(int(p.get("port", 0) or 0))
                summary = f"Sandbox detenido."
            else:
                res = list_playbooks()
                summary = f"Playbooks disponibles: {len(res.get('playbooks') or [])}."
        # --- Strategy, Content & Communication ---
        elif t == "council_debate":
            res = run_multi_llm_council(
                str(p.get("topic") or "Estrategia") + f"\n\n{language_prompt_instruction(lang)}",
                str(p.get("preset") or "monetizacion"),
            )
            summary = f"Consenso Consejo Multi-LLM:\n\n{(res.get('report') or '')[:1200]}"
        elif t == "creator_plugin":
            res = creator_mode_build_plugin(prompt=str(p.get("prompt") or "Dashboard KPI"), plugin_name=str(p.get("pluginName") or "Andromeda Widget"))
            summary = f"Micro-plugin creado: **{(res.get('plugin') or {}).get('name')}**."
        elif t == "generate_slides":
            res = generate_slides_deck(topic=str(p.get("topic") or "Presentación Andromeda"), slides_count=int(p.get("slidesCount", 5) or 5))
            summary = f"Presentación generada: **{res.get('title') or p.get('topic')}** ({res.get('slidesCount') or p.get('slidesCount', 5)} slides)."
        elif t == "video_youtube_script":
            res = generate_youtube_package(
                topic=str(p.get("topic") or "IA Autónoma"),
                video_format=str(p.get("format") or "16:9"),
                style=str(p.get("style") or "explainer"),
                model_id=str(p.get("modelId") or "auto"),
            )
            summary = f"Paquete viral YouTube ({res.get('llmUsed')}):\n\n{(res.get('package') or '')[:1000]}"
        elif t == "video_render_mp4":
            res = render_quick_mp4(
                title=str(p.get("title") or "Andromeda Video"),
                script_text=str(p.get("scriptText") or p.get("title") or ""),
                aspect_ratio=str(p.get("aspectRatio") or "9:16"),
                voice=str(p.get("voice") or "es-CO-SalomeNeural"),
            )
            summary = f"Video MP4 renderizado (`{res.get('filename')}`, {res.get('sizeKb')} KB)."
        elif t == "gateway_send":
            res = gateway_ingest(
                channel=str(p.get("channel") or "whatsapp"),
                sender=str(p.get("sender") or "AndromedaGuide"),
                text=str(p.get("text") or "Prueba desde Guía Maestro"),
                target_bot=str(p.get("targetBot") or "ANDROMEDA-GUIDE"),
            )
            summary = f"Gateway omnicanal `{p.get('channel', 'whatsapp')}` procesado (ok={res.get('ok')})."
        # --- Enterprise, Memory & System ---
        elif t == "rag_memory":
            act = str(p.get("action") or ("query" if p.get("query") else "index")).lower()
            if act == "index":
                res = reindex_rag_memory()
                summary = f"RAG reindexado: {res.get('filesIndexed', res.get('chunks', 0))}."
            else:
                res = query_rag_memory(str(p.get("query") or "andromeda"), limit=int(p.get("limit", 5) or 5))
                summary = f"RAG query: {len(res.get('hits') or res.get('results') or [])} resultados."
        elif t == "vault_secrets":
            act = str(p.get("action") or "list").lower()
            if act == "set":
                res = vault_set_secret(
                    str(p.get("workspace") or "DEFAULT"),
                    str(p.get("service") or "custom"),
                    str(p.get("key") or p.get("keyName") or "TEST_KEY"),
                    str(p.get("value") or ""),
                )
                summary = f"Secreto guardado en Vault AES-256: `{p.get('key') or p.get('keyName')}`."
            elif act == "delete":
                sid = p.get("id") or p.get("secretId")
                if not sid:
                    target_key = str(p.get("key") or p.get("keyName") or "")
                    ws = str(p.get("workspace") or "")
                    items = (vault_list_secrets(ws).get("secrets") or [])
                    for it in items:
                        if it.get("keyName") == target_key or it.get("key_name") == target_key:
                            sid = it.get("id")
                            break
                if sid:
                    res = vault_delete_secret(int(sid))
                    summary = f"Secreto eliminado de Vault (id={sid})."
                else:
                    res = {"ok": False, "error": "Secret ID/key not found"}
                    summary = "No se encontró el secreto en Vault."
            else:
                res = vault_list_secrets(str(p.get("workspace") or "DEFAULT"))
                summary = f"Vault secretos listados: {len(res.get('secrets') or res.get('keys') or [])}."
        elif t == "finance_entry":
            res = finance_log_entry(
                workspace=str(p.get("workspace") or "DEFAULT"),
                category=str(p.get("category") or "revenue"),
                amount_usd=float(p.get("amountUsd", 0) or 0),
                note=str(p.get("note") or "Registrado por Guía Maestro"),
            )
            summary = f"Movimiento financiero registrado: ${p.get('amountUsd', 0)} ({p.get('category', 'revenue')})."
        elif t == "finance_summary":
            res = finance_summary(str(p.get("workspace") or "DEFAULT"))
            summary = f"Resumen financiero: ingresos=${res.get('revenueUsd', 0)}, costos=${res.get('costsUsd', 0)}, neto=${res.get('netProfitUsd', 0)}."
        elif t == "kg_add":
            res = kg_add_node(
                workspace=str(p.get("workspace") or "DEFAULT"),
                author_bot=str(p.get("authorBot") or "GUIA-MAESTRO"),
                kind=str(p.get("kind") or "decision"),
                title=str(p.get("title") or "Decisión"),
                content=str(p.get("content") or ""),
            )
            summary = f"Nodo guardado en Knowledge Graph: **{p.get('title', 'Decisión')}**."
        elif t == "kg_query":
            res = kg_query(query=str(p.get("query") or ""), workspace=str(p.get("workspace") or ""))
            summary = f"Knowledge Graph resultados: {len(res.get('nodes') or res.get('items') or [])}."
        elif t == "audit_log":
            res = audit_record(
                str(p.get("workspace") or "ANDROMEDA-GUIDE"),
                str(p.get("actor") or "GUIA-MAESTRO"),
                str(p.get("action") or "guide.manual_check"),
                str(p.get("status") or "ok"),
                str(p.get("summary") or "Verificación"),
            )
            if not isinstance(res, dict):
                res = {"ok": True, "recorded": True}
            summary = "Evento registrado en Audit Trail."
        elif t == "voice_mobile":
            urls = _detect_live_mobile_urls()
            res = {"ok": True, "mobile": urls}
            summary = f"App Móvil PWA lista: {urls['lanUrl']}" + (f" | Tailscale: {urls['tailscaleUrl']}" if urls["tailscaleUrl"] else "")
        elif t == "set_language":
            res = set_platform_language(str(p.get("language") or "es"))
            summary = f"Idioma global actualizado a **{res['languageName']} ({res['language']})**."
        elif t == "slash_grill_me":
            from freefall.slash_workflows import run_grill_me

            res = run_grill_me(
                topic=str(p.get("topic") or p.get("goal") or ""),
                context_module=str(p.get("contextModule") or "guide"),
                language=str(p.get("language") or get_platform_language()),
                answers=p.get("answers") if isinstance(p.get("answers"), dict) else None,
            )
            summary = f"`/grill-me` listo ({res.get('mode')})."
        elif t == "slash_plan":
            from freefall.slash_workflows import run_plan_preview

            res = run_plan_preview(
                topic=str(p.get("topic") or p.get("goal") or ""),
                context_module=str(p.get("contextModule") or "guide"),
                language=str(p.get("language") or get_platform_language()),
                grilled_brief=str(p.get("grilledBrief") or ""),
            )
            summary = f"`/plan` editable generado: **{res.get('title')}** ({len(res.get('steps') or [])} pasos)."
        elif t == "slash_boost":
            from freefall.slash_workflows import run_boost_svl

            res = run_boost_svl(
                task=str(p.get("task") or p.get("topic") or p.get("goal") or ""),
                verify_command=str(p.get("verifyCommand") or ""),
                max_rounds=int(p.get("maxRounds", 3) or 3),
                language=str(p.get("language") or get_platform_language()),
                workdir=str(p.get("workdir") or ""),
            )
            summary = f"`/boost` completado: {res.get('rounds')} ronda(s), score **{res.get('score')}/100**, verified={res.get('verified')}."
        elif t == "slash_goal":
            from freefall.slash_workflows import create_autonomous_goal, step_autonomous_goal

            created = create_autonomous_goal(
                goal_text=str(p.get("goal") or p.get("topic") or ""),
                criteria=p.get("criteria") if isinstance(p.get("criteria"), list) else None,
                max_iterations=int(p.get("maxIterations", 5) or 5),
                language=str(p.get("language") or get_platform_language()),
            )
            gid = (created.get("goal") or {}).get("goalId", "")
            res = step_autonomous_goal(gid) if (gid and p.get("autoStep", True)) else created
            summary = f"`/goal` creado (`{gid}`) — estado: {(res.get('goal') or {}).get('status')}."
        elif t == "episodic_memory_export":
            from freefall.episodic_memory_rl import export_trajectories, list_episodes

            if p.get("query") or p.get("action") == "search":
                res = list_episodes(query=str(p.get("query") or ""), limit=int(p.get("limit", 10) or 10))
                summary = f"Memoria episódica: {len(res.get('items') or [])} coincidencias (total={res.get('total')})."
            else:
                res = export_trajectories(
                    fmt=str(p.get("format") or "atropos"),
                    min_reward=float(p.get("minReward", 0.0) or 0.0),
                    limit=int(p.get("limit", 500) or 500),
                    save_to_disk=bool(p.get("saveToDisk", False)),
                )
                summary = f"Exportadas {res.get('count', 0)} trayectorias RL en formato `{res.get('format')}`."
        elif t == "git_worktrees_create":
            from freefall.git_worktrees_manager import create_agent_worktrees, list_worktrees

            repo = str(p.get("repoPath") or "")
            if p.get("action") == "list" or not p.get("roles"):
                res = list_worktrees(repo)
                summary = f"Worktrees detectados: {res.get('count', 0)}."
            else:
                res = create_agent_worktrees(repo, p.get("roles"), base_branch=str(p.get("baseBranch") or ""), task_slug=str(p.get("taskSlug") or ""))
                summary = f"Worktrees aislados creados: {len(res.get('created') or [])}."
        elif t == "massive_swarm_scale":
            from freefall.massive_swarm_harness import get_massive_swarm_status, list_massive_swarms, start_massive_swarm

            act = str(p.get("action") or "start").lower()
            if act == "list":
                res = list_massive_swarms()
                summary = f"Enjambres masivos registrados: {res.get('count', 0)}."
            elif act == "status" and p.get("runId"):
                res = get_massive_swarm_status(str(p.get("runId")))
                summary = f"Estado del enjambre `{p.get('runId')}`: {(res.get('run') or {}).get('status', 'unknown')}."
            else:
                res = start_massive_swarm(
                    goal=str(p.get("goal") or "Autonomous 6-stage execution plan"),
                    lead_model=str(p.get("leadModel") or "auto"),
                    helper_model=str(p.get("helperModel") or "auto"),
                    crews_count=int(p.get("crewsCount", 2) or 2),
                    helpers_per_crew=int(p.get("helpersPerCrew", 2) or 2),
                    repo_path=str(p.get("repoPath") or ""),
                    verify_command=str(p.get("verifyCommand") or ""),
                    language=str(p.get("language") or "es"),
                    async_run=bool(p.get("asyncRun", True)),
                )
                summary = f"Enjambre masivo 6 etapas iniciado: `{res.get('runId', '')}`."
        else:
            return {"ok": False, "tool": t, "error": f"Herramienta desconocida: {tool}. Consulta GET /guide/tools."}

        if not isinstance(res, dict):
            res = {"ok": True, "value": res}
        ok_flag = bool(res.get("ok", True))
        try:
            audit_record("ANDROMEDA-GUIDE", "GUIA-MAESTRO", f"guide.tool.{t}", "ok" if ok_flag else "error", summary[:180])
        except Exception:
            pass
        return {"ok": ok_flag, "tool": t, "summary": summary, "data": res}
    except Exception as exc:
        return {"ok": False, "tool": t, "error": str(exc), "summary": f"Error ejecutando {t}: {exc}"}


def _build_guide_system_prompt(lang: str) -> str:
    return (
        f"Eres Andromeda, el Asistente Virtual y Guía Maestro autónomo de ANDROMEDA OS.\n"
        f"{language_prompt_instruction(lang)}\n"
        f"Estás conectado directamente a TODAS las {len(GUIDE_TOOLS_CATALOG)} herramientas del harness:\n"
        f"{AVAILABLE_TOOLS_DOC}\n\n"
        "Cuando el usuario quiera construir algo, investiga/pregunta brevemente si falta un dato clave o propón un "
        "plan ejecutable claro usando nombres exactos de herramientas. Sé directo, útil y nunca menciones marcas externas."
    )



def _infer_action_plan_from_message(clean: str, lang: str = "es") -> list[dict[str, Any]]:
    """Deterministic fallback intent router mapping natural-language requests to exact 55-tool steps."""
    low = (clean or "").lower()
    steps: list[dict[str, Any]] = []

    def add(tool: str, title: str, reason: str, params: dict[str, Any] | None = None) -> None:
        if any(s["tool"] == tool and s.get("params") == (params or {}) for s in steps):
            return
        steps.append({
            "id": f"step-{len(steps) + 1}",
            "title": title,
            "tool": tool,
            "reason": reason,
            "params": params or {},
            "status": "pending",
            "resultSummary": "",
        })

    if any(k in low for k in ("grabar y enseñar", "enseñar tarea", "teach a task", "teach task", "grabar tarea", "grabar flujo")):
        add("macro_record", "Grabar y Enseñar Tarea (1 clic)", "Lista o inicia automatizaciones visuales 24/7 con SKILL.md.", {"action": "teach_list"})

    if any(k in low for k in ("app ", "apps", "app factory", "creación de apps", "crear app", "crear una app", "radar", "arbitraje", "arbitrage", "foros", "forum", "dolores", "pain point", "unit economics", "ganar al mes", "meta de ganancias")):
        if any(k in low for k in ("radar", "ganador", "winner", "china", "asia", "ee. uu.", "eeuu", "europa", "ranking", "trustmrr", "appmagic", "apptweak")):
            add("app_factory", "Escanear Radar Global de Apps", "Detecta apps indie crecientes filtrando gigantes.", {"action": "radar", "regions": ["US", "CN", "JP"], "limit": 6})
        if any(k in low for k in ("arbitraje", "arbitrage", "adaptar", "adáptame", "diferencia")):
            add("app_factory", "Blueprint de Arbitraje Original", "Propone marca propia, mejoras 1★ y localización.", {"action": "arbitrage", "sourceRegion": "CN", "targetRegion": "LATAM", "appName": clean[:40]})
        if any(k in low for k in ("foro", "forum", "reddit", "dolor", "pain", "problema")):
            add("app_factory", "Minar Dolores Rentables en Foros", "Extrae problemas reales con puntaje de rentabilidad.", {"action": "forums", "niche": clean[:50]})
        if any(k in low for k in ("meta", "gananc", "revenue", "mrr", "usd", "$", "mes", "año", "financ")):
            m = re.search(r"(\d[\d,\.]*)", clean.replace(",", ""))
            goal_val = float(m.group(1)) if m and float(m.group(1)) >= 100 else 5000.0
            add("app_factory", "Calcular Plan Financiero (Unit Economics)", "Calcula precio óptimo, usuarios pagos y CAC máximo.", {"action": "revenue_plan", "monthlyGoalUsd": goal_val})
        if any(k in low for k in ("scaffold", "genera la app", "generar app", "programa", "construye", "expo", "swift", "flutter", "pwa")):
            add("app_factory", "Listar Proyectos de App Factory", "Verifica proyectos existentes antes de generar.", {"action": "projects"})
        if any(k in low for k in ("api synth", "sintetiz", "reverse api", "cliente tipado")):
            add("app_factory", "Andromeda API Synthesizer", "Sintetiza cliente tipado ocultando cookies/tokens.", {"action": "api_synth"})
        if not steps:
            add("app_factory", "Consultar Fuentes de App Factory", "Muestra las 22 fuentes de inteligencia de mercado.", {"action": "sources"})

    if any(k in low for k in ("marketplace", "tienda", "70/30", "comprar", "certificado", "certified", "instalar skill", "catalogo", "catálogo")):
        add("marketplace_store", "Explorar Marketplace Certificado", "Lista los 14 activos certificados (Free y Pago Único).", {"action": "discover"})

    if any(k in low for k in ("celular", "movil", "móvil", "android", "iphone", "ios", "qa ", "video promo", "anuncio", "motion studio", "dispositivo")):
        if any(k in low for k in ("anuncio", "video", "promo", "motion")):
            add("mobile_device_agent", "Generar Anuncio en Andromeda Motion Studio", "Crea escena programática 9:16 lista para render MP4.", {"action": "motion_ad", "appSlug": "finflow-latam"})
        else:
            add("mobile_device_agent", "Estado de Andromeda Mobile Agents", "Detecta ADB, emuladores, FFmpeg y conector MCP móvil.", {"action": "status"})

    if any(k in low for k in ("outcome", "sprint", "experimento", "mrr", "meta de negocio", "qué funcionó", "worked")):
        add("outcome_engine", "Revisar Metas en Outcome Engine", "Consulta metas MRR, progreso y experimentos.", {"action": "list"})

    if any(k in low for k in ("super empresa", "super company")):
        add("super_company", "Crear Super Empresa Autónoma", "Organigrama + investigación multilingüe + auto-refresco.", {"goal": clean[:180]})

    if any(k in low for k in ("investig", "research", "pubmed", "arxiv", "ciencia", "paper", "oncolog", "bater", "exoplan")):
        add("research_lab_start", "Iniciar Laboratorio Científico Global", "Consulta PubMed, arXiv, OpenAlex y Europe PMC.", {"topic": clean[:120]})

    if any(k in low for k in ("ciber", "cyber", "owasp", "sast", "vulnerab", "auditoría de seguridad", "security audit")):
        add("cyber_search_repos", "Buscar Repos Defensivos de Ciberseguridad", "Explora repos públicos auditables.", {"query": "OWASP"})

    if any(k in low for k in ("ollama", "modelo", "openmodel", "freellm", "ling-3.3", "vllm")):
        add("openmodel_manage", "Estado de OpenModel & Ollama", "Verifica modelos locales, hardware y FreeLLMAPI.", {"action": "status"})

    if any(k in low for k in ("token", "lean-ctx", "ahorro")):
        add("token_saver_status", "Ahorro de tokens lean-ctx", "Muestra compresión real de contexto en Rust.", {})

    if any(k in low for k in ("cron", "schedule", "automatiza", "cada hora", "diario", "24/7")):
        add("cron_schedule", "Listar Tareas Cron 24/7", "Revisa automatizaciones activas del scheduler.", {"action": "list"})

    if any(k in low for k in ("consejo", "council", "debate", "monetiz")):
        add("council_debate", "Debate en Consejo Multi-LLM", "3 expertos analizan pros, contras y plan de acción.", {"preset": "monetizacion", "question": clean[:200]})

    if any(k in low for k in ("vault", "secreto", "aes-256", "api key")):
        add("vault_secrets", "Listar Secretos Vault AES-256", "Verifica nombres de secretos guardados sin exponer valores.", {"action": "list"})

    if any(k in low for k in ("finanz", "roi", "p&l", "ingres", "costo")):
        add("finance_summary", "Resumen Financiero ROI", "Calcula balance, ingresos y costos acumulados.", {})

    if any(k in low for k in ("mcp", "conector", "connector", "openai gateway")):
        add("mcp_connectors", "Estado de Conectores MCP & APIs", "Lista conectores activos y herramientas expuestas.", {"action": "list"})

    return steps[:6]


def guide_chat(user_message: str, model_id: str = "auto", language: str = "", auto_execute: bool = False) -> dict[str, Any]:
    """Process one turn with the omni-connected Andromeda Master Guide."""
    clean = (user_message or "").strip()
    if not clean:
        return {"ok": False, "error": "Empty message."}
    lang = normalize_platform_lang(language or get_platform_language(), "es")
    state = load_guide_state()
    state["language"] = lang
    state["messages"].append({"id": f"u_{uuid.uuid4().hex[:8]}", "role": "user", "text": clean, "timestamp": _now_iso()})

    # Intercept Power Slash Workflows (/grill-me, /plan, /boost, /goal, /teamwork, /schedule, /learn, /compact)
    from freefall.slash_workflows import dispatch_slash_command
    from freefall.episodic_memory_rl import format_recalled_context, record_episode

    hist_norm = [{"role": m.get("role", "user"), "content": m.get("text", "")} for m in state.get("messages", [])[:-1]]
    slash_res = dispatch_slash_command(clean, language=lang, model_id=model_id or "auto", session_history=hist_norm)
    if slash_res is not None:
        s_reply = str(slash_res.get("reply") or "")
        s_plan = slash_res.get("plan")
        if isinstance(s_plan, dict) and isinstance(s_plan.get("steps"), list):
            state["stage"] = "plan_ready"
            state["actionPlan"] = [
                {
                    "id": str(st.get("id") or f"step-{i}"),
                    "title": str(st.get("title") or st.get("tool") or "step"),
                    "tool": str(st.get("tool") or "openmodel_manage"),
                    "reason": str(st.get("rationale") or ""),
                    "params": st.get("params") if isinstance(st.get("params"), dict) else {},
                    "status": "pending",
                    "resultSummary": "",
                }
                for i, st in enumerate(s_plan["steps"][:6], start=1)
            ]
        state["messages"].append({
            "id": f"a_{uuid.uuid4().hex[:8]}",
            "role": "assistant",
            "text": s_reply,
            "llmUsed": f"slash:{slash_res.get('command')}",
            "timestamp": _now_iso(),
        })
        save_guide_state(state)
        return {"ok": bool(slash_res.get("ok", True)), "command": slash_res.get("command"), "llmUsed": f"slash:{slash_res.get('command')}", "reply": s_reply, "data": slash_res.get("data"), "state": state}

    mem_ctx = format_recalled_context(clean, limit=3, language=lang)
    sys_p = _build_guide_system_prompt(lang) + mem_ctx + (
        "\nAl final incluye SOLO si ya tienes claro el plan un bloque JSON:\n"
        '```json\n{"quickReplies":["..."],"actionPlan":[{"id":"step-1","title":"...","tool":"<exact_tool_name>","reason":"...","params":{}}]}\n```'
    )
    llm_used = "local-router"
    reply = ""
    try:
        from freefall.model_router_catalog import call_llm_with_model

        llm_used, reply = call_llm_with_model(sys_p, clean, model_id=model_id or "freellmapi/auto-free")
    except Exception:
        try:
            llm_used, reply = _quick_llm_call(sys_p, clean)
        except Exception:
            reply = ""

    plan_items: list[dict[str, Any]] = []
    q_replies: list[str] = []
    m = re.search(r"```json\s*(\{[\s\S]*?\})\s*```", reply or "")
    if m:
        try:
            parsed = json.loads(m.group(1))
            if isinstance(parsed.get("actionPlan"), list):
                valid_tools = {x["tool"] for x in GUIDE_TOOLS_CATALOG}
                for idx, st in enumerate(parsed["actionPlan"][:6], start=1):
                    tn = str(st.get("tool") or "").strip()
                    if tn in valid_tools:
                        plan_items.append({
                            "id": str(st.get("id") or f"step-{idx}"),
                            "title": str(st.get("title") or tn),
                            "tool": tn,
                            "reason": str(st.get("reason") or ""),
                            "params": st.get("params") if isinstance(st.get("params"), dict) else {},
                            "status": "pending",
                            "resultSummary": "",
                        })
            if isinstance(parsed.get("quickReplies"), list):
                q_replies = [str(x)[:80] for x in parsed["quickReplies"][:4] if str(x).strip()]
        except Exception:
            pass
        reply = (reply[: m.start()] + reply[m.end() :]).strip()

    if not plan_items:
        plan_items = _infer_action_plan_from_message(clean, lang)
    if not reply:
        copy = _WELCOME_COPY.get(lang, _WELCOME_COPY["es"])
        reply = copy["text"]
    if plan_items:
        state["stage"] = "plan_ready"
        state["actionPlan"] = plan_items
    if q_replies:
        state["quickReplies"] = q_replies

    state["messages"].append({
        "id": f"a_{uuid.uuid4().hex[:8]}",
        "role": "assistant",
        "text": reply,
        "llmUsed": llm_used,
        "timestamp": _now_iso(),
    })
    save_guide_state(state)
    try:
        record_episode(
            module="guide",
            goal=clean,
            outcome=reply[:3000],
            actions=[p.get("tool") for p in plan_items if p.get("tool")],
            lessons=f"Proposed {len(plan_items)} step plan via {llm_used}" if plan_items else "",
            reward=0.88 if reply else 0.3,
            verified=bool(reply),
            language=lang,
            tags=["guide"] + [str(p.get("tool")) for p in plan_items[:3]],
        )
    except Exception:
        pass

    if auto_execute and plan_items:
        exec_all = guide_execute_all_pending()
        return {"ok": True, "llmUsed": llm_used, "reply": reply, "autoExecuted": exec_all, "state": exec_all.get("state", state)}
    return {"ok": True, "llmUsed": llm_used, "reply": reply, "state": state}


def guide_execute_step(step_id: str = "", tool: str = "", params: dict[str, Any] | None = None) -> dict[str, Any]:
    state = load_guide_state()
    target_step = None
    if step_id:
        target_step = next((s for s in state.get("actionPlan") or [] if s.get("id") == step_id), None)
        if not target_step:
            return {"ok": False, "error": f"Step not found: {step_id}"}
        tool = target_step["tool"]
        params = target_step.get("params") or {}

    exec_res = execute_tool_by_name(tool, params or {})
    if target_step is not None:
        target_step["status"] = "done" if exec_res.get("ok") else "error"
        target_step["resultSummary"] = exec_res.get("summary") or exec_res.get("error") or ""

    state["messages"].append({
        "id": f"t_{uuid.uuid4().hex[:8]}",
        "role": "assistant",
        "text": f"### `{tool}`\n\n{exec_res.get('summary') or exec_res.get('error')}",
        "toolResult": {"tool": tool, "ok": exec_res.get("ok"), "html": (exec_res.get("data") or {}).get("html")},
        "timestamp": _now_iso(),
    })
    save_guide_state(state)
    top_summary = str(exec_res.get("summary") or exec_res.get("error") or "")
    return {"ok": bool(exec_res.get("ok", False)), "summary": top_summary, "execution": exec_res, "state": state}


def guide_execute_all_pending() -> dict[str, Any]:
    state = load_guide_state()
    pending_ids = [s["id"] for s in (state.get("actionPlan") or []) if s.get("status") != "done"]
    if not pending_ids:
        return {"ok": False, "error": "No pending steps in active plan.", "state": state}
    results = []
    for sid in pending_ids:
        r = guide_execute_step(step_id=sid)
        results.append({"stepId": sid, "ok": r.get("ok"), "tool": (r.get("execution") or {}).get("tool")})
    state = load_guide_state()
    state["stage"] = "done"
    state["messages"].append({
        "id": f"done_{uuid.uuid4().hex[:8]}",
        "role": "assistant",
        "text": f"Plan ejecutado ({len(results)} pasos). Revisa los resultados en tus módulos de ANDROMEDA OS.",
        "timestamp": _now_iso(),
    })
    save_guide_state(state)
    return {"ok": True, "executedCount": len(results), "results": results, "state": state}


def guide_chat_stream(user_message: str, model_id: str = "auto", language: str = ""):
    """Stream Guía Maestro / Floating Mascot tokens in real time via SSE dicts in active language."""
    clean = (user_message or "").strip()
    if not clean:
        yield {"type": "error", "error": "Empty message."}
        return
    lang = normalize_platform_lang(language or get_platform_language(), "es")
    state = load_guide_state()
    state["language"] = lang
    state["messages"].append({"id": f"u_{uuid.uuid4().hex[:8]}", "role": "user", "text": clean, "timestamp": _now_iso()})

    # Intercept Power Slash Workflows in streaming chat too!
    from freefall.slash_workflows import dispatch_slash_command
    from freefall.episodic_memory_rl import format_recalled_context, record_episode

    hist_norm = [{"role": m.get("role", "user"), "content": m.get("text", "")} for m in state.get("messages", [])[:-1]]
    slash_res = dispatch_slash_command(clean, language=lang, model_id=model_id or "auto", session_history=hist_norm)
    if slash_res is not None:
        s_reply = str(slash_res.get("reply") or "")
        s_plan = slash_res.get("plan")
        if isinstance(s_plan, dict) and isinstance(s_plan.get("steps"), list):
            state["stage"] = "plan_ready"
            state["actionPlan"] = [
                {
                    "id": str(st.get("id") or f"step-{i}"),
                    "title": str(st.get("title") or st.get("tool") or "step"),
                    "tool": str(st.get("tool") or "openmodel_manage"),
                    "reason": str(st.get("rationale") or ""),
                    "params": st.get("params") if isinstance(st.get("params"), dict) else {},
                    "status": "pending",
                    "resultSummary": "",
                }
                for i, st in enumerate(s_plan["steps"][:6], start=1)
            ]
        prov_tag = f"slash:{slash_res.get('command')}"
        state["messages"].append({"id": f"a_{uuid.uuid4().hex[:8]}", "role": "assistant", "text": s_reply, "llmUsed": prov_tag, "timestamp": _now_iso()})
        save_guide_state(state)
        yield {"type": "meta", "providerUsed": prov_tag, "cached": False, "command": slash_res.get("command")}
        for idx in range(0, len(s_reply), 48):
            yield {"type": "token", "delta": s_reply[idx : idx + 48]}
        yield {"type": "done", "reply": s_reply, "providerUsed": prov_tag, "cached": False, "command": slash_res.get("command"), "data": slash_res.get("data"), "state": state}
        return

    low = clean.lower()
    if any(k in low for k in ["conectar mi celular", "conectar celular", "app movil", "app móvil", "connect mobile", "phone pwa"]):
        urls = _detect_live_mobile_urls()
        mobile_reply = (
            f"**Mobile PWA — ANDROMEDA OS**\n\n"
            f"- **Wi-Fi / LAN:** `{urls['lanUrl']}`\n"
            + (f"- **Tailscale:** `{urls['tailscaleUrl']}`\n" if urls["tailscaleUrl"] else "")
            + "- Chrome/Safari → **Add to Home Screen**."
        )
        state["messages"].append({"id": f"a_{uuid.uuid4().hex[:8]}", "role": "assistant", "text": mobile_reply, "llmUsed": "andromeda-mobile-guide", "timestamp": _now_iso()})
        save_guide_state(state)
        yield {"type": "meta", "providerUsed": "andromeda-mobile-guide", "cached": True}
        yield {"type": "token", "delta": mobile_reply}
        yield {"type": "done", "reply": mobile_reply, "providerUsed": "andromeda-mobile-guide", "cached": True, "state": state}
        return

    from freefall.model_router_catalog import stream_llm_with_model

    recent = "\n".join(f"{m['role']}: {str(m.get('text', ''))[:260]}" for m in state["messages"][-6:])
    sys_p = _build_guide_system_prompt(lang) + format_recalled_context(clean, limit=2, language=lang)
    full_text = ""
    provider_used = ""
    cached = False
    ttft_ms = 0
    latency_ms = 0
    for ev in stream_llm_with_model(
        sys_p,
        f"Recent context:\n{recent}\n\nUser request: {clean}",
        model_id=model_id or "freellmapi/auto-free",
        max_tokens=500,
        use_cache=False,
    ):
        etype = ev.get("type")
        if etype == "meta":
            provider_used = str(ev.get("providerUsed") or "")
            cached = bool(ev.get("cached", False))
            yield ev
        elif etype == "token":
            delta = str(ev.get("delta") or "")
            full_text += delta
            yield ev
        elif etype == "done":
            full_text = str(ev.get("reply") or full_text).strip()
            provider_used = str(ev.get("providerUsed") or provider_used)
            cached = bool(ev.get("cached", cached))
            ttft_ms = int(ev.get("ttftMs") or 0)
            latency_ms = int(ev.get("latencyMs") or 0)
            state["messages"].append({
                "id": f"a_{uuid.uuid4().hex[:8]}",
                "role": "assistant",
                "text": full_text,
                "llmUsed": provider_used,
                "cached": cached,
                "timestamp": _now_iso(),
            })
            # Suggest an actionable plan whenever the user asks to create/automate/research
            if any(w in low for w in ["crear", "create", "empresa", "company", "investigar", "research", "automat", "cyber", "seguridad", "security", "build", "construir"]):
                if any(w in low for w in ["cancer", "cáncer", "cientif", "science", "molecul", "planet", "research", "investigación"]):
                    state["actionPlan"] = [
                        {"id": "step-1", "title": "Global Scientific Research Lab", "tool": "research_lab_start", "reason": "PubMed, ClinicalTrials, OpenAlex CN/EU/US, arXiv", "params": {"topic": clean, "language": lang}, "status": "pending", "resultSummary": ""},
                        {"id": "step-2", "title": "Multilingual Web & Baidu Scan", "tool": "web_research", "reason": "Blood Browser + Wikipedia + Baidu", "params": {"topic": clean, "language": lang}, "status": "pending", "resultSummary": ""},
                    ]
                    state["stage"] = "plan_ready"
                elif any(w in low for w in ["cyber", "seguridad", "security", "owasp", "hacking", "appsec"]):
                    state["actionPlan"] = [
                        {"id": "step-1", "title": "AppSec SAST Audit", "tool": "security_audit", "reason": "Scan current code", "params": {"targetPath": "services/freefall-windows/src"}, "status": "pending", "resultSummary": ""},
                        {"id": "step-2", "title": "Search GitHub Security Repos", "tool": "cyber_search_repos", "reason": "OWASP / defensive tools", "params": {"query": "owasp appsec"}, "status": "pending", "resultSummary": ""},
                    ]
                    state["stage"] = "plan_ready"
                else:
                    state["actionPlan"] = [
                        {"id": "step-1", "title": "Multi-LLM Strategic Council", "tool": "council_debate", "reason": "Validate strategy with 3 experts", "params": {"topic": clean, "preset": "monetizacion", "language": lang}, "status": "pending", "resultSummary": ""},
                        {"id": "step-2", "title": "Architect Specialist Team", "tool": "architect_company", "reason": "Design roles and prompts", "params": {"goal": clean, "botCount": 5, "language": lang}, "status": "pending", "resultSummary": ""},
                        {"id": "step-3", "title": "Generate Setup Plan", "tool": "setup_plan", "reason": "Accounts, APIs and payments", "params": {"goal": clean}, "status": "pending", "resultSummary": ""},
                    ]
                    state["stage"] = "plan_ready"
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
