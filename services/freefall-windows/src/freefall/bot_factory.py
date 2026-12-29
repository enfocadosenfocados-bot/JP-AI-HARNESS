from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ORCA_BOTS_DIR = Path.home() / ".orca" / "bots"
GROUPS_DIR = Path(__file__).resolve().parents[4] / "downloads" / "bot_groups"

AVATARS = [
    "mascot:M1", "mascot:M2", "mascot:M3", "mascot:M4",
    "mascot:M5", "mascot:M6", "mascot:M7", "mascot:M8",
    "mascot:B1", "mascot:B2", "mascot:B3", "mascot:B4",
    "mascot:H1", "mascot:H2", "mascot:H3", "mascot:H4",
]


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", (text or "").strip().lower()).strip("-")
    return s[:48] or f"bot-{uuid.uuid4().hex[:6]}"


def _extract_skills(prompt: str) -> list[str]:
    found = re.findall(r"\bskill-[a-z0-9-]+\b", prompt or "", flags=re.IGNORECASE)
    seen: list[str] = []
    for item in found:
        low = item.lower()
        if low not in seen:
            seen.append(low)
    return seen


def parse_bots_spec(text: str) -> list[dict[str, Any]]:
    """Parse numbered/bulleted bot definitions into structured bot specs."""
    raw = (text or "").replace("\r\n", "\n").strip()
    if not raw:
        return []

    # Try JSON array first
    if raw.startswith("[") or raw.startswith("{"):
        try:
            data = json.loads(raw)
            items = data if isinstance(data, list) else data.get("bots", [])
            if isinstance(items, list) and items:
                out = []
                for idx, it in enumerate(items):
                    name = str(it.get("name") or f"BOT-{idx+1}").strip()
                    nick = str(it.get("nickname") or it.get("role") or "").strip()
                    prompt = str(it.get("prompt") or "").strip()
                    display = f"{name} — {nick}" if nick else name
                    out.append({
                        "index": idx + 1,
                        "name": name,
                        "nickname": nick,
                        "displayName": display[:64],
                        "slug": _slugify(name),
                        "prompt": prompt,
                        "skills": it.get("skills") or _extract_skills(prompt),
                        "avatar": it.get("avatar") or AVATARS[idx % len(AVATARS)],
                    })
                return out
        except Exception:
            pass

    # Match numbered headers like:
    # 1. NEXUS-CEO — Director de Operaciones y Orquestador
    # or: 1) NAME - Role  or ### 1. NAME — Role
    header_re = re.compile(
        r"^(?:#{1,4}\s*)?(\d{1,3})[\.\)]\s+([^\n]+?)\s*$",
        flags=re.MULTILINE,
    )
    matches = list(header_re.finditer(raw))
    if not matches:
        # Fallback: treat entire text as a single bot
        first_line = raw.splitlines()[0].strip()[:48]
        return [{
            "index": 1,
            "name": first_line or "CUSTOM-BOT",
            "nickname": "",
            "displayName": first_line or "CUSTOM-BOT",
            "slug": _slugify(first_line or "custom-bot"),
            "prompt": raw,
            "skills": _extract_skills(raw),
            "avatar": AVATARS[0],
        }]

    bots: list[dict[str, Any]] = []
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(raw)
        header_text = m.group(2).strip()

        # Split "NAME — Nickname" or "NAME - Nickname" or "NAME: Nickname"
        parts = re.split(r"\s+[—–-]\s+|\s*:\s+", header_text, maxsplit=1)
        name = parts[0].strip()
        nickname = parts[1].strip() if len(parts) > 1 else ""
        # Clean trailing "(NUEVO)" etc. from nickname if needed, keep readable
        display_name = f"{name} — {nickname}" if nickname else name
        if len(display_name) > 64:
            display_name = display_name[:61].rstrip() + "..."

        body = raw[start:end].strip()
        # Strip leading standalone "text" line copied from markdown code blocks
        lines = body.splitlines()
        if lines and lines[0].strip().lower() in {"text", "markdown", "md", "prompt"}:
            body = "\n".join(lines[1:]).strip()

        bots.append({
            "index": int(m.group(1)),
            "name": name,
            "nickname": nickname,
            "displayName": display_name,
            "slug": _slugify(name),
            "prompt": body,
            "skills": _extract_skills(body),
            "avatar": AVATARS[i % len(AVATARS)],
        })
    return bots


def write_bot_files(
    folder: str,
    name: str,
    nickname: str = "",
    prompt: str = "",
    skills: list[str] | None = None,
    avatar: str = "mascot:M1",
    agent: str = "opencode2",
) -> dict[str, Any]:
    """Write SOUL.md, IDENTITY.md, MEMORY.md, AGENTS.md, skills/ and ensure bot.json."""
    safe_folder = _slugify(folder)
    bot_dir = ORCA_BOTS_DIR / safe_folder
    bot_dir.mkdir(parents=True, exist_ok=True)
    (bot_dir / "memory").mkdir(exist_ok=True)
    (bot_dir / "skills").mkdir(exist_ok=True)

    bot_json_path = bot_dir / "bot.json"
    if bot_json_path.exists():
        try:
            meta = json.loads(bot_json_path.read_text(encoding="utf-8"))
        except Exception:
            meta = {}
    else:
        meta = {}

    if not meta.get("id"):
        meta["id"] = str(uuid.uuid4())
    meta["name"] = meta.get("name") or (f"{name} — {nickname}" if nickname else name)[:64]
    meta["agent"] = meta.get("agent") or agent
    meta["avatar"] = meta.get("avatar") or avatar
    if "members" not in meta:
        meta["members"] = []
    bot_json_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    now_iso = datetime.now(timezone.utc).isoformat()
    full_title = f"{name} — {nickname}" if nickname else name

    soul_content = (
        f"# {full_title}\n\n"
        f"**Nombre:** {name}\n"
        f"**Sobrenombre / Rol:** {nickname or 'Especialista Autónomo'}\n\n"
        f"## Instrucciones y Misión Completa\n\n"
        f"{prompt.strip()}\n"
    )
    (bot_dir / "SOUL.md").write_text(soul_content, encoding="utf-8")

    identity_content = (
        f"# IDENTITY\n\n"
        f"- **Name:** {name}\n"
        f"- **Nickname / Role:** {nickname or 'Especialista'}\n"
        f"- **Folder:** {safe_folder}\n"
        f"- **Created:** {now_iso}\n"
    )
    (bot_dir / "IDENTITY.md").write_text(identity_content, encoding="utf-8")

    agents_content = (
        f"# AGENTS.md — {full_title}\n\n"
        f"Eres **{name}** ({nickname or 'Agente Especialista'}).\n\n"
        f"## Reglas de Operación en JP AI HARNESS\n"
        f"- Lee tu `SOUL.md` y `MEMORY.md` al iniciar cada tarea.\n"
        f"- Colabora con el resto de bots del grupo/organigrama compartiendo hallazgos claros, métricas reales y entregables accionables.\n"
        f"- Puedes usar las herramientas de **JP AI HARNESS Bridge** (`http://127.0.0.1:4849`) y MCP (`freefall_run`, `reverse_api_site`, `clipy_youtube_qa`, `council_debate`, `org_run_project`, `rag_query`, `karpathy_loop`) para investigar, automatizar y automejorarte.\n"
        f"- Registra aprendizajes clave en `MEMORY.md` y en `memory/`.\n"
    )
    (bot_dir / "AGENTS.md").write_text(agents_content, encoding="utf-8")

    memory_path = bot_dir / "MEMORY.md"
    if not memory_path.exists() or len(memory_path.read_text(encoding="utf-8").strip()) < 10:
        skill_list = ", ".join(skills or []) or "ninguna aún"
        memory_content = (
            f"# MEMORY — {name}\n\n"
            f"- Rol: {nickname or 'Especialista'}\n"
            f"- Skills asignadas: {skill_list}\n"
            f"- Creado: {now_iso}\n"
        )
        memory_path.write_text(memory_content, encoding="utf-8")

    created_skills: list[str] = []
    for sk in skills or []:
        sk_slug = _slugify(sk)
        sk_dir = bot_dir / "skills" / sk_slug
        sk_dir.mkdir(parents=True, exist_ok=True)
        sk_file = sk_dir / "SKILL.md"
        if not sk_file.exists():
            sk_file.write_text(
                f"---\nname: {sk_slug}\ndescription: Skill operativa de {name} ({nickname}).\n---\n\n"
                f"# {sk_slug}\n\n"
                f"Skill asignada a **{full_title}**.\n\n"
                f"## Contexto del Bot\n{prompt[:1200]}\n",
                encoding="utf-8",
            )
        created_skills.append(sk_slug)

    return {
        "ok": True,
        "folder": safe_folder,
        "botDir": str(bot_dir),
        "id": meta["id"],
        "name": meta["name"],
        "skills": created_skills,
    }


def save_bot_group_manifest(
    group_name: str,
    members: list[dict[str, Any]],
    orchestrator_note: str = "",
) -> dict[str, Any]:
    """Save group organigram manifest for Council / Org Runner."""
    GROUPS_DIR.mkdir(parents=True, exist_ok=True)
    slug = _slugify(group_name)
    manifest = {
        "groupName": group_name,
        "slug": slug,
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "orchestratorNote": orchestrator_note,
        "members": members,
    }
    path = GROUPS_DIR / f"{slug}.json"
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"ok": True, "path": str(path), "slug": slug, "memberCount": len(members)}


def list_local_orca_bots() -> list[dict[str, Any]]:
    """List bots found in ~/.orca/bots."""
    if not ORCA_BOTS_DIR.exists():
        return []
    out: list[dict[str, Any]] = []
    for entry in sorted(ORCA_BOTS_DIR.iterdir()):
        if not entry.is_dir():
            continue
        bot_json = entry / "bot.json"
        meta: dict[str, Any] = {}
        if bot_json.exists():
            try:
                meta = json.loads(bot_json.read_text(encoding="utf-8"))
            except Exception:
                meta = {}
        out.append({
            "folder": entry.name,
            "id": meta.get("id", ""),
            "name": meta.get("name", entry.name),
            "agent": meta.get("agent", ""),
            "avatar": meta.get("avatar", ""),
            "hasSoul": (entry / "SOUL.md").exists(),
        })
    return out


_BF_LANG_NAMES = {
    "es": "Spanish (Español)",
    "en": "English",
    "fr": "French (Français)",
    "de": "German (Deutsch)",
    "pt": "Portuguese (Português)",
    "zh": "Simplified Chinese (简体中文)",
    "ja": "Japanese (日本語)",
    "ko": "Korean (한국어)",
    "ru": "Russian (Русский)",
}


def architect_company_from_goal(
    goal: str,
    company_name: str = "",
    bot_count: int = 10,
    target_language: str = "es",
) -> dict[str, Any]:
    """Automatically design a complete elite company org chart + deep prompts from a single business goal."""
    clean_goal = (goal or "").strip()
    if not clean_goal:
        return {"ok": False, "error": "Describe the company goal." if str(target_language).lower().startswith("en") else "Describe la meta o negocio que quieres crear."}

    count = max(4, min(16, int(bot_count or 10)))
    grp_name = (company_name or _slugify(clean_goal[:28]).upper().replace("-", " ")).strip()
    t_code = (target_language or "es").strip().lower().split("-", 1)[0]
    lang_label = _BF_LANG_NAMES.get(t_code, "Spanish (Español)")

    if t_code == "en":
        sys_prompt = (
            "You are ANDROMEDA's Senior Enterprise Architect. "
            "You design high-performance autonomous AI companies. "
            f"Write EVERY bot nickname, system prompt, section heading, rule, and KPI strictly in **{lang_label}**. "
            "Each role prompt must include: PRIMARY ROLE, TOOLS & SOURCES, OWNED SKILLS (referencing `skill-...`), COLLABORATION, RULES, and KPIs. "
            "Return ONLY valid JSON with format:\n"
            '{"groupName":"GROUP-NAME","bots":[{"name":"NEXUS-CEO","nickname":"Chief Operations Officer","prompt":"You are NEXUS-CEO..."}]}'
        )
        user_prompt = (
            f"COMPANY GOAL: {clean_goal}\n"
            f"SUGGESTED GROUP NAME: {grp_name}\n"
            f"SPECIALIST BOTS TO DESIGN: {count}\n"
            f"MANDATORY OUTPUT LANGUAGE: {lang_label}\n"
            "Always include a CEO/Orchestrator, CFO/Finance Lead, and Legal/Security Auditor plus domain specialists."
        )
    else:
        sys_prompt = (
            "Eres el Arquitecto Empresarial Senior de ANDROMEDA. "
            "Diseñas estructuras completas de empresas autónomas de alto rendimiento. "
            f"Para cada rol debes redactar un prompt MUY completo, estructurado, nickname y KPIs íntegramente en **{lang_label}** con: "
            "TU FUNCIÓN PRINCIPAL, HERRAMIENTAS Y FUENTES, SKILLS PROPIAS (usando nombres `skill-...`), COLABORACIÓN, REGLAS Y KPIs. "
            "Devuelve SOLO un JSON válido con el formato:\n"
            '{"groupName":"NOMBRE-DEL-GRUPO","bots":[{"name":"NEXUS-CEO","nickname":"Director de Operaciones","prompt":"Eres NEXUS-CEO..."}]}'
        )
        user_prompt = (
            f"META DE LA EMPRESA: {clean_goal}\n"
            f"NOMBRE SUGERIDO DEL GRUPO: {grp_name}\n"
            f"CANTIDAD DE BOTS ESPECIALISTAS A DISEÑAR: {count}\n"
            f"IDIOMA OBLIGATORIO DE SALIDA: {lang_label}\n"
            "Incluye siempre un CEO/Orquestador, un CFO/Finanzas y un Auditor Legal/Seguridad además de los especialistas exactos para lograr la meta."
        )

    import httpx

    deepseek_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    openrouter_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not deepseek_key:
        oc_auth = Path.home() / ".local" / "share" / "opencode" / "auth.json"
        if oc_auth.exists():
            try:
                deepseek_key = str(json.loads(oc_auth.read_text(encoding="utf-8")).get("deepseek", {}).get("key", "")).strip()
            except Exception:
                pass

    endpoints: list[tuple[str, str, str, str]] = []
    if deepseek_key:
        endpoints.append(("deepseek", "https://api.deepseek.com/v1/chat/completions", deepseek_key, "deepseek-chat"))
    if openrouter_key:
        endpoints.append(("openrouter", "https://openrouter.ai/api/v1/chat/completions", openrouter_key, "deepseek/deepseek-chat"))
    endpoints.append(("ollama", "http://127.0.0.1:11434/v1/chat/completions", "ollama", os.getenv("OLLAMA_DEFAULT_MODEL", "huihui_ai/qwen2.5-abliterate:7b")))

    llm_used = "fallback-blueprint"
    parsed_json: dict[str, Any] = {}
    for provider, url, key, model in endpoints:
        try:
            with httpx.Client(timeout=90.0) as client:
                r = client.post(
                    url,
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json={
                        "model": model,
                        "messages": [
                            {"role": "system", "content": sys_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": 0.4,
                    },
                )
                if r.status_code == 200:
                    raw = r.json()["choices"][0]["message"]["content"].strip()
                    m = re.search(r"\{[\s\S]*\}", raw)
                    if m:
                        data = json.loads(m.group(0))
                        if isinstance(data.get("bots"), list) and len(data["bots"]) >= 3:
                            parsed_json = data
                            llm_used = f"{provider}/{model}"
                            break
        except Exception:
            continue

    raw_bots = parsed_json.get("bots") or [
        {"name": "NEXUS-CEO", "nickname": "Director de Operaciones y Orquestador", "prompt": f"Eres NEXUS-CEO, orquestador central para lograr: {clean_goal}.\nSKILLS: skill-orchestrator-playbook\nKPI: Coordinar a todo el equipo hacia la meta mensual."},
        {"name": "STRAT-HUNTER", "nickname": "Investigador de Mercado y Oportunidades", "prompt": f"Eres STRAT-HUNTER, investigador de nichos y ofertas ganadoras para: {clean_goal}.\nSKILLS: skill-market-hunter"},
        {"name": "TECH-ARCHITECT", "nickname": "Arquitecto Técnico y Automatización", "prompt": f"Eres TECH-ARCHITECT, desarrollador de infraestructura, embudos y APIs para: {clean_goal}.\nSKILLS: skill-tech-deployer"},
        {"name": "GROWTH-ADS", "nickname": "Media Buyer y Adquisición de Tráfico", "prompt": f"Eres GROWTH-ADS, estratega de tráfico pagado y orgánico para: {clean_goal}.\nSKILLS: skill-growth-acquisition"},
        {"name": "COPY-CLOSER", "nickname": "Copywriter de Respuesta Directa y Ofertas", "prompt": f"Eres COPY-CLOSER, creador de ofertas irresistibles, guiones y embudos para: {clean_goal}.\nSKILLS: skill-offer-builder"},
        {"name": "AEGIS-SECURITY", "nickname": "Auditor Legal, Compliance y Seguridad AppSec", "prompt": f"Eres AEGIS-SECURITY, auditor de cumplimiento, políticas y seguridad de código para: {clean_goal}.\nSKILLS: skill-compliance-security"},
        {"name": "VAULT-CFO", "nickname": "Director Financiero y Utilidad Neta", "prompt": f"Eres VAULT-CFO, controlador de flujo de caja, márgenes y ROI neto para: {clean_goal}.\nSKILLS: skill-profit-ledger"},
    ]

    final_group = str(parsed_json.get("groupName") or grp_name or "ANDROMEDA-EMPIRE").strip()
    formatted_blocks: list[str] = []
    structured_bots: list[dict[str, Any]] = []
    for idx, b in enumerate(raw_bots, start=1):
        name = str(b.get("name") or f"BOT-{idx}").strip()
        nick = str(b.get("nickname") or "Especialista").strip()
        prompt = str(b.get("prompt") or "").strip()
        display = f"{name} — {nick}" if nick else name
        if len(display) > 64:
            display = display[:61].rstrip() + "..."
        structured_bots.append({
            "index": idx,
            "name": name,
            "nickname": nick,
            "displayName": display,
            "slug": _slugify(name),
            "prompt": prompt,
            "skills": _extract_skills(prompt),
            "avatar": AVATARS[(idx - 1) % len(AVATARS)],
        })
        formatted_blocks.append(f"{idx}. {name} — {nick}\n{prompt}")

    return {
        "ok": True,
        "goal": clean_goal,
        "groupName": final_group,
        "llmUsed": llm_used,
        "count": len(structured_bots),
        "bots": structured_bots,
        "promptText": "\n\n".join(formatted_blocks),
    }
