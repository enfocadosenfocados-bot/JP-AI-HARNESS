"""JP AI HARNESS — Power Modules for Freefall Windows Bridge:
1. Multi-Purpose Multi-LLM Council (Monetización, Programación, Investigación, Growth, Automatización, Red Team)
2. Human-in-the-Loop (HITL) Pause/Resume Coordinator (for manual Login / 2FA / CAPTCHA)
3. 24/7 Cron Scheduler (interval or daily HH:MM autonomous tasks)
4. Macro Recorder -> Automatic Reusable Skill in skills_memory.json
"""

from __future__ import annotations

import json
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any, Callable

from freefall.autonomous_executor import (
    SERVICE_ROOT,
    _load_deepseek_key,
    tool_save_or_renew_skill,
    tool_windows_uia_inspect,
)

SCHEDULES_FILE = SERVICE_ROOT / "schedules.json"

# ============================================================================
# 1. MULTI-PURPOSE MULTI-LLM COUNCIL (6 Specialized Modes)
# ============================================================================

COUNCIL_PRESETS: dict[str, dict[str, Any]] = {
    "monetizacion": {
        "label": "💰 Monetización y Negocios",
        "description": "Ofertas High-Ticket, unit economics, pricing, embudos y plan para generar ingresos reales.",
        "roles": [
            ("Monetization Strategist", "Experto en modelos de negocio, pricing, ROI, unit economics y monetización rápida."),
            ("Product & Delivery Architect", "Diseña el producto/servicio entregable, stack técnico mínimo viable y automatización."),
            ("Skeptical CFO / QA Critic", "Cuestiona supuestos optimistas, detecta riesgos de churn/costos y exige números realistas."),
        ],
    },
    "programacion": {
        "label": "💻 Programación y Arquitectura",
        "description": "Diseño de software, refactorización, debugging profundo, seguridad y rendimiento.",
        "roles": [
            ("Principal Systems Architect", "Diseña arquitectura limpia, modular, escalable y con contratos claros."),
            ("Security & QA Reviewer", "Audita bugs, edge cases, concurrencia, fugas de memoria y vulnerabilidades."),
            ("Pragmatic Implementation Lead", "Propone el plan de código exacto, tests automatizados y pasos de despliegue sin sobre-ingeniería."),
        ],
    },
    "investigacion": {
        "label": "🔬 Investigación Profunda y Mercado",
        "description": "Análisis competitivo, validación de nichos, estado del arte y síntesis accionable.",
        "roles": [
            ("Lead Market & Tech Researcher", "Identifica tendencias, competidores, brechas de mercado y fuentes clave."),
            ("Fact-Checker & Data Analyst", "Separa hechos verificables de humo/marketing, evalúa métricas y sesgos."),
            ("Strategic Synthesizer", "Traduce la investigación en decisiones concretas y experimento de validación en 7 días."),
        ],
    },
    "growth": {
        "label": "📈 Growth, Marketing y Viralidad",
        "description": "Hooks, retención, adquisición orgánica/paga, funnels y conversión.",
        "roles": [
            ("Viral Content & Hook Strategist", "Crea ángulos virales, ganchos de los primeros 3 segundos y retención."),
            ("Direct-Response Copywriter", "Redacta ofertas irresistibles, CTAs y secuencias de conversión."),
            ("Growth & Funnel Analyst", "Define métricas (CTR, CAC, conversión), experimentos A/B y distribución multicanal."),
        ],
    },
    "automatizacion": {
        "label": "🤖 Automatización y Agentes Autónomos",
        "description": "Diseño de workflows, swarms de agentes, herramientas MCP/API y reducción de costos.",
        "roles": [
            ("Agentic Workflow Architect", "Diseña orquestación multi-agente, memoria, loops de automejora y herramientas."),
            ("Integration & Reliability Engineer", "Resuelve APIs, retries, fallbacks, manejo de errores y observabilidad."),
            ("Cost & Latency Optimizer", "Optimiza enrutamiento de modelos (baratos vs potentes), caché y tiempo de ejecución."),
        ],
    },
    "redteam": {
        "label": "⚖️ Red Team / Auditoría y Riesgos",
        "description": "Estrés-test de planes, detección de puntos de fallo y plan de mitigación.",
        "roles": [
            ("Adversarial Red Teamer", "Busca cómo puede fracasar el proyecto técnica, comercial u operativamente."),
            ("Risk & Compliance Analyst", "Identifica cuellos de botella legales, operativos, de plataforma o dependencia de terceros."),
            ("Resilience Planner", "Construye planes B, salvaguardas, alertas tempranas y mitigaciones concretas."),
        ],
    },
}


def _deepseek_chat_call(system_prompt: str, user_prompt: str, ds_key: str, max_tokens: int = 900) -> str:
    payload = json.dumps(
        {
            "model": "deepseek-chat",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.35,
            "max_tokens": max_tokens,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.deepseek.com/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {ds_key}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=50) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return ((((data.get("choices") or [{}])[0]).get("message") or {}).get("content") or "").strip()


def run_multi_llm_council(
    topic: str,
    preset: str = "monetizacion",
    models: list[str] | None = None,
    judge_model: str = "auto",
) -> dict[str, Any]:
    """Run a 3-expert structured debate + peer-approval synthesis using user-selected LLMs."""
    from freefall.model_router_catalog import call_llm_with_model

    clean_topic = str(topic or "").strip()
    if not clean_topic:
        return {"ok": False, "error": "Escribe el tema o proyecto a debatir en el Consejo Multi-LLM."}

    key = preset if preset in COUNCIL_PRESETS else "monetizacion"
    cfg = COUNCIL_PRESETS[key]
    roles: list[tuple[str, str]] = cfg["roles"]

    selected_models = [str(m).strip() for m in (models or []) if str(m).strip()]
    while len(selected_models) < len(roles):
        selected_models.append("auto")
    judge_m = str(judge_model or "auto").strip() or "auto"

    # Round 1: Parallel independent expert proposals (each with its chosen LLM)
    proposals: dict[str, str] = {}
    models_used: dict[str, str] = {}
    errors: list[str] = []

    def _run_role(rname: str, rdesc: str, assigned_model: str) -> None:
        try:
            sys_p = (
                f"Eres el rol '{rname}' dentro de un Consejo Multi-LLM de alto nivel ({cfg['label']}). "
                f"Tu especialidad: {rdesc} "
                "Responde en español conciso y accionable (máximo 220 palabras) con puntos concretos y medibles."
            )
            used_id, content = call_llm_with_model(
                sys_p,
                f"Analiza y propón tu plan para:\n{clean_topic}",
                model_id=assigned_model,
                max_tokens=550,
            )
            if content:
                proposals[rname] = content
                models_used[rname] = used_id
            else:
                errors.append(f"{rname} ({assigned_model}): respuesta vacía")
        except Exception as exc:
            errors.append(f"{rname} ({assigned_model}): {exc}")

    threads = [
        threading.Thread(target=_run_role, args=(n, d, selected_models[idx]))
        for idx, (n, d) in enumerate(roles)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=90)

    if not proposals:
        return {"ok": False, "error": "; ".join(errors) or "Falló el debate del Consejo."}

    # Round 2: Peer critique & final peer-approved consensus by Judge Model
    debate_bundle = "\n\n".join(
        f"### Propuesta de {rname} (`{models_used.get(rname, 'auto')}`)\n{text}"
        for rname, text in proposals.items()
    )
    moderator_sys = (
        f"Eres el Moderador/Juez del Consejo Multi-LLM ({cfg['label']}). "
        "Acabas de recibir las propuestas de los 3 expertos (cada uno ejecutado con su propio modelo LLM). Ahora sintetiza en español Markdown:\n"
        "1. **Puntos clave de debate y correcciones entre pares** (qué corrigió/mejoró cada experto).\n"
        "2. **Veredicto Aprobado por Consenso** (la decisión final más sólida y rentable/efectiva).\n"
        "3. **Plan de Ejecución Paso a Paso** (pasos concretos numerados listos para ejecutar hoy mismo)."
    )
    judge_used = judge_m
    try:
        judge_used, consensus = call_llm_with_model(
            moderator_sys,
            f"Tema original:\n{clean_topic}\n\n{debate_bundle}",
            model_id=judge_m,
            max_tokens=1400,
        )
        if not consensus:
            consensus = debate_bundle
    except Exception as exc:
        consensus = f"(Error en síntesis final: {exc})\n\n{debate_bundle}"

    models_summary = " · ".join(f"**{r}**: `{m}`" for r, m in models_used.items())
    full_report = (
        f"# 🧠 Consejo Multi-LLM — {cfg['label']}\n"
        f"**Objetivo:** {clean_topic}\n"
        f"**Modelos del Debate:** {models_summary} · **Juez:** `{judge_used}`\n\n"
        f"{consensus}\n\n"
        f"---\n"
        f"<details><summary>Ver posturas individuales de los 3 expertos</summary>\n\n{debate_bundle}\n</details>"
    )
    return {
        "ok": True,
        "preset": key,
        "presetLabel": cfg["label"],
        "roles": [r[0] for r in roles],
        "modelsUsed": models_used,
        "judgeModelUsed": judge_used,
        "proposals": proposals,
        "report": full_report,
    }


# ============================================================================
# 2. HUMAN-IN-THE-LOOP (HITL) PAUSE / RESUME COORDINATOR
# ============================================================================

class HitlCoordinator:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._event = threading.Event()
        self._event.set()  # Not paused initially
        self._state: dict[str, Any] = {
            "paused": False,
            "reason": "",
            "context": "",
            "since": None,
            "userNote": "",
        }

    def pause_and_wait(self, reason: str, context: str = "", timeout_sec: int = 300) -> dict[str, Any]:
        with self._lock:
            self._event.clear()
            self._state = {
                "paused": True,
                "reason": str(reason or "Se requiere intervención manual (Login / 2FA / CAPTCHA)."),
                "context": str(context or ""),
                "since": time.strftime("%H:%M:%S"),
                "userNote": "",
            }
        resumed = self._event.wait(timeout=max(5, int(timeout_sec or 300)))
        with self._lock:
            note = self._state.get("userNote", "")
            self._state["paused"] = False
        return {
            "ok": resumed,
            "resumed": resumed,
            "userNote": note,
            "message": "El usuario completó la verificación manual y reanudó la tarea." if resumed else "Tiempo de espera HITL agotado.",
        }

    def resume(self, user_note: str = "") -> dict[str, Any]:
        with self._lock:
            self._state["userNote"] = str(user_note or "")
            self._state["paused"] = False
            self._event.set()
            return {"ok": True, "state": dict(self._state)}

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {"ok": True, **dict(self._state)}


HITL = HitlCoordinator()


# ============================================================================
# 3. 24/7 CRON SCHEDULER
# ============================================================================

class CronScheduler:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._started = False
        self._runner: Callable[[str], dict[str, Any]] | None = None

    def _load(self) -> list[dict[str, Any]]:
        if not SCHEDULES_FILE.exists():
            return []
        try:
            data = json.loads(SCHEDULES_FILE.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save(self, items: list[dict[str, Any]]) -> None:
        SCHEDULES_FILE.parent.mkdir(parents=True, exist_ok=True)
        SCHEDULES_FILE.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")

    def start(self, runner: Callable[[str], dict[str, Any]]) -> None:
        with self._lock:
            self._runner = runner
            if self._started:
                return
            self._started = True
        t = threading.Thread(target=self._loop, daemon=True)
        t.start()

    def _loop(self) -> None:
        while True:
            time.sleep(20)
            try:
                self._tick()
            except Exception:
                pass

    def _tick(self) -> None:
        now = time.time()
        hm = time.strftime("%H:%M")
        today = time.strftime("%Y-%m-%d")
        with self._lock:
            items = self._load()
            due: list[dict[str, Any]] = []
            for it in items:
                if not it.get("enabled", True):
                    continue
                if it.get("scheduleType") == "daily":
                    if it.get("dailyTime") == hm and it.get("lastRunDate") != today:
                        due.append(dict(it))
                else:
                    interval_sec = max(60, int(it.get("intervalMinutes", 60)) * 60)
                    last_ts = float(it.get("lastRunTs") or 0)
                    if now - last_ts >= interval_sec:
                        due.append(dict(it))
        for item in due:
            self.run_now(str(item["id"]))

    def list_schedules(self) -> dict[str, Any]:
        with self._lock:
            return {"ok": True, "schedules": self._load()}

    def add_schedule(
        self,
        name: str,
        prompt: str,
        schedule_type: str = "interval",
        interval_minutes: int = 60,
        daily_time: str = "08:00",
    ) -> dict[str, Any]:
        clean_name = str(name or "").strip() or f"Tarea {time.strftime('%H:%M')}"
        clean_prompt = str(prompt or "").strip()
        if not clean_prompt:
            return {"ok": False, "error": "Escribe la instrucción de la tarea programada."}
        item = {
            "id": f"cron-{int(time.time() * 1000)}",
            "name": clean_name,
            "prompt": clean_prompt,
            "scheduleType": "daily" if schedule_type == "daily" else "interval",
            "intervalMinutes": max(5, int(interval_minutes or 60)),
            "dailyTime": str(daily_time or "08:00"),
            "enabled": True,
            "createdAt": time.strftime("%Y-%m-%d %H:%M:%S"),
            "lastRunTs": 0,
            "lastRunAt": None,
            "lastRunDate": None,
            "lastOk": None,
            "lastReport": "",
        }
        with self._lock:
            items = self._load()
            items.append(item)
            self._save(items)
        return {"ok": True, "schedule": item}

    def delete_schedule(self, schedule_id: str) -> dict[str, Any]:
        with self._lock:
            items = self._load()
            next_items = [x for x in items if x.get("id") != schedule_id]
            self._save(next_items)
            return {"ok": True, "deleted": len(items) != len(next_items)}

    def run_now(self, schedule_id: str) -> dict[str, Any]:
        with self._lock:
            items = self._load()
            target = next((x for x in items if x.get("id") == schedule_id), None)
        if not target:
            return {"ok": False, "error": f"No existe la tarea programada: {schedule_id}"}
        if not self._runner:
            return {"ok": False, "error": "Runner de Cron no inicializado."}
        res = self._runner(str(target["prompt"]))
        now_ts = time.time()
        with self._lock:
            items = self._load()
            for x in items:
                if x.get("id") == schedule_id:
                    x["lastRunTs"] = now_ts
                    x["lastRunAt"] = time.strftime("%Y-%m-%d %H:%M:%S")
                    x["lastRunDate"] = time.strftime("%Y-%m-%d")
                    x["lastOk"] = bool(res.get("ok"))
                    x["lastReport"] = str(res.get("report") or res.get("error") or "")[:3000]
            self._save(items)
        return {"ok": bool(res.get("ok")), "scheduleId": schedule_id, "result": res}


SCHEDULER = CronScheduler()


# ============================================================================
# 4. MACRO RECORDER -> AUTOMATIC SKILL GENERATOR
# ============================================================================

class MacroRecorder:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._recording = False
        self._name = ""
        self._steps: list[dict[str, Any]] = []
        self._thread: threading.Thread | None = None

    def start(self, name: str) -> dict[str, Any]:
        with self._lock:
            if self._recording:
                return {"ok": False, "error": "Ya hay una grabación de macro en curso."}
            self._recording = True
            self._name = str(name or f"macro-{time.strftime('%H%M%S')}").strip()
            self._steps = []
        self._thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._thread.start()
        return {"ok": True, "recording": True, "name": self._name}

    def _poll_loop(self) -> None:
        last_title = ""
        for _ in range(90):  # max 3 minutes
            with self._lock:
                if not self._recording:
                    return
            try:
                from freefall.win_bridge_api import get_active_window_title

                title = get_active_window_title()
                if title and title != last_title:
                    last_title = title
                    with self._lock:
                        self._steps.append(
                            {
                                "at": time.strftime("%H:%M:%S"),
                                "action": "focus_window",
                                "window": title,
                            }
                        )
            except Exception:
                pass
            time.sleep(1.5)

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "ok": True,
                "recording": self._recording,
                "name": self._name,
                "stepsCount": len(self._steps),
                "steps": list(self._steps[-15:]),
            }

    def stop_and_save_skill(self, description: str = "") -> dict[str, Any]:
        with self._lock:
            if not self._recording:
                return {"ok": False, "error": "No hay ninguna grabación activa."}
            self._recording = False
            name = self._name
            steps = list(self._steps)

        # Also snapshot current desktop UIA windows for richer context
        uia = tool_windows_uia_inspect("", 10)
        lines = [f"Macro grabada ({len(steps)} transiciones de ventana):"]
        for idx, st in enumerate(steps, 1):
            lines.append(f"{idx}. [{st['at']}] Enfocar ventana: {st['window']}")
        if description:
            lines.append(f"Objetivo descrito por el usuario: {description}")
        if uia.get("ok") and uia.get("windows"):
            lines.append("Ventanas UIA detectadas al cerrar: " + ", ".join(w["title"] for w in uia["windows"][:5]))

        procedure = "\n".join(lines)
        keywords = [w.lower() for w in (name + " " + description).replace("-", " ").split() if len(w) >= 3][:10]
        if "macro" not in keywords:
            keywords.append("macro")

        skill_res = tool_save_or_renew_skill(
            name=name,
            category="macro-computer-use",
            trigger_keywords=keywords,
            procedure=procedure,
            version_note=f"Grabada automáticamente ({len(steps)} pasos)",
        )
        return {
            "ok": bool(skill_res.get("ok")),
            "name": name,
            "stepsRecorded": len(steps),
            "steps": steps,
            "skill": skill_res,
        }


MACRO_RECORDER = MacroRecorder()


# ============================================================================
# 5. LOCAL BOT-REPLY WATCHER (NO ORCA CLOUD REQUIRED)
# ============================================================================

BOT_WATCHES_FILE = SERVICE_ROOT / "bot_watches.json"


class LocalBotReplyWatcher:
    """Offline/local replacement for Orca Cloud reply events.

    Bots call POST /bot-watch/register to subscribe to another bot's reply
    or item update without requiring Orca Cloud. Persisted to bot_watches.json.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()

    def _load(self) -> list[dict[str, Any]]:
        if not BOT_WATCHES_FILE.exists():
            return []
        try:
            data = json.loads(BOT_WATCHES_FILE.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save(self, items: list[dict[str, Any]]) -> None:
        BOT_WATCHES_FILE.parent.mkdir(parents=True, exist_ok=True)
        BOT_WATCHES_FILE.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")

    def list_watches(self) -> dict[str, Any]:
        with self._lock:
            items = self._load()
            pending = [w for w in items if w.get("status") == "watching"]
            return {"ok": True, "total": len(items), "pending": len(pending), "watches": items}

    def register(
        self,
        watcher_bot: str,
        target_bot: str,
        item_ref: str = "",
        note: str = "",
    ) -> dict[str, Any]:
        watcher = str(watcher_bot or "").strip()
        target = str(target_bot or "").strip()
        if not watcher or not target:
            return {"ok": False, "error": "Indica watcherBot y targetBot."}
        entry = {
            "id": f"watch-{int(time.time() * 1000)}",
            "watcherBot": watcher,
            "targetBot": target,
            "itemRef": str(item_ref or "").strip(),
            "note": str(note or "").strip(),
            "status": "watching",
            "createdAt": time.strftime("%Y-%m-%d %H:%M:%S"),
            "resolvedAt": None,
            "replySummary": "",
        }
        with self._lock:
            items = self._load()
            items.append(entry)
            self._save(items)
        return {"ok": True, "watch": entry}

    def resolve(self, watch_id: str, reply_summary: str = "") -> dict[str, Any]:
        with self._lock:
            items = self._load()
            found = None
            for w in items:
                if w.get("id") == watch_id:
                    w["status"] = "resolved"
                    w["resolvedAt"] = time.strftime("%Y-%m-%d %H:%M:%S")
                    w["replySummary"] = str(reply_summary or "")[:1500]
                    found = w
                    break
            if not found:
                return {"ok": False, "error": f"Watch no encontrado: {watch_id}"}
            self._save(items)
            return {"ok": True, "watch": found}

    def delete(self, watch_id: str) -> dict[str, Any]:
        with self._lock:
            items = self._load()
            remaining = [w for w in items if w.get("id") != watch_id]
            self._save(remaining)
            return {"ok": True, "deleted": len(remaining) != len(items)}


BOT_WATCHER = LocalBotReplyWatcher()
