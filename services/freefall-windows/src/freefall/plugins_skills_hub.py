"""ANDROMEDA OS — Unified Plugins & Skills Hub, Categorized Catalog, Publisher & / @ Resolver.

Provides:
- Categorized catalog of Skills and Plugins (curated + reel-extracted + user-published)
- 1-click Install / Download / Uninstall synced with ~/.agents/skills, skills_memory.json, and ~/.andromeda/plugins
- Publish new Skills or Plugins (also syncs to andromeda-web :4880 /api/marketplace/publish)
- Automatic invocation resolver for Bots & Super Empresas via `/slug`, `@slug`, or natural-language match
"""

from __future__ import annotations

import json
import os
import re
import shutil
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HOME_DIR = Path.home()
ANDROMEDA_DIR = HOME_DIR / ".andromeda"
AGENTS_SKILLS_DIR = HOME_DIR / ".agents" / "skills"
SERVICE_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = SERVICE_ROOT.parent.parent
PLUGINS_DIR = REPO_ROOT / "downloads" / "andromeda_plugins"
REGISTRY_PATH = ANDROMEDA_DIR / "hub_registry.json"
MARKETPLACE_INSTALLED_PATH = ANDROMEDA_DIR / "marketplace_installed.json"
SKILLS_MEMORY_FILE = SERVICE_ROOT / "skills_memory.json"

CATEGORIES: list[dict[str, str]] = [
    {"id": "web-design", "label": "Desarrollo Web & Landing", "icon": "globe"},
    {"id": "marketing-sales", "label": "Marketing & Ventas", "icon": "megaphone"},
    {"id": "automation-apis", "label": "Automatización & APIs", "icon": "cpu"},
    {"id": "security-audit", "label": "Seguridad & Auditoría", "icon": "shield"},
    {"id": "finance-ops", "label": "Finanzas & Operaciones", "icon": "chart"},
    {"id": "productivity-system", "label": "Productividad & Sistema", "icon": "wrench"},
]

CATEGORY_MAP = {c["id"]: c["label"] for c in CATEGORIES}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", (text or "").strip().lower()).strip("-")
    return s[:64] or "custom-item"


def _load_json(path: Path, default: Any) -> Any:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return default


def _save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------------------------------------------------------------------
# Curated Seed Items (7 Reel-Extracted Skills/Plugins + Core Andromeda Items)
# ---------------------------------------------------------------------------
SEED_ITEMS: list[dict[str, Any]] = [
    {
        "slug": "motionsites-web-builder",
        "kind": "skill",
        "name": "MotionSites Cinematic Web Builder",
        "category": "web-design",
        "description": "16 diseños web de clase mundial, efectos liquid-glass, video loops y autoverificación visual para crear landings cinematográficas de alta conversión.",
        "aliases": ["web-builder", "landing-builder", "motionsites"],
        "author": "Motionsites-AI / Andromeda",
        "sourceRepo": "https://github.com/Motionsites-AI/claude-skill",
        "version": "1.2.0",
        "priceUsd": 0,
        "defaultInstalled": True,
        "content": """---
name: motionsites-web-builder
description: Construye landing pages y sitios web cinematográficos de alta conversión con gusto visual real, tipografía editorial, micro-animaciones y autoverificación.
category: web-design
triggers: ["/motionsites-web-builder", "/web-builder", "@web-builder", "@motionsites"]
source: https://github.com/Motionsites-AI/claude-skill
---

# MotionSites Cinematic Web Builder

## Objetivo
Eliminar diseños genéricos de plantilla y construir landing pages modernas de alto impacto visual y alta conversión.

## Reglas de Diseño Obligatorias
1. **Jerarquía Editorial & Contraste**: Usa escalas tipográficas marcadas (Hero `clamp(2.5rem, 5vw, 4.5rem)`), fondos profundos con gradientes radiales sutiles (`#050814` -> `#0c1328`) o superficies claras limpias con glassmorphism controlado.
2. **Hero Cinematográfico**:
   - Titular orientado a resultado concreto en 1 línea + subtítulo de propuesta de valor + CTA primario y secundario encima del fold.
   - Incluye métricas de prueba social, badge de arquitectura/versión y vista previa interactiva o video loop limpio.
3. **Secciones de Conversión**:
   - **Problema → Solución** con tarjetas asimétricas (Bento Grid).
   - **Arquitectura / Módulos interactivos** con pestañas o badges claros.
   - **Pricing Transparente** con plan recomendado resaltado (`PRO`), anclaje de valor y botones funcionales de checkout.
   - **Marketplace / Ecosistema** en vivo conectado a la API.
   - **FAQ y CTA final** sin fricción.
4. **Rendimiento y Responsive**:
   - CSS moderno (`grid`, `clamp()`, `backdrop-filter`, transiciones `cubic-bezier(0.16, 1, 0.3, 1)`), 100% responsive en móvil y escritorio.
5. **Bucle de Autoverificación**:
   - Tras construir la página, verifica HTTP 200, ausencia de errores en consola y legibilidad en móvil/desktop antes de entregar.
""",
    },
    {
        "slug": "hormozi-marketing-team",
        "kind": "skill",
        "name": "Hormozi Marketing Team & Council (50+ Frameworks)",
        "category": "marketing-sales",
        "description": "Convierte cualquier bot o empresa en un equipo completo de marketing: Grand Slam Offers, pricing, hooks, anuncios, retención y consejo de estrategia.",
        "aliases": ["marketing-team", "hormozi", "offer"],
        "author": "Hormozi Skills / Andromeda",
        "sourceRepo": "https://github.com/elkadrinaoufal1996/hormozi-marketing-ultimate",
        "version": "1.1.0",
        "priceUsd": 0,
        "defaultInstalled": True,
        "content": """---
name: hormozi-marketing-team
description: Equipo completo de marketing con frameworks de $100M Offers, $100M Leads, pricing, hooks, anuncios y debate de consejo estratégico.
category: marketing-sales
triggers: ["/hormozi-marketing-team", "/marketing-team", "/offer", "@hormozi", "@marketing-team"]
source: https://github.com/elkadrinaoufal1996/hormozi-marketing-ultimate
---

# Hormozi Marketing Team & Council

## Ecuación de Valor
`Valor = (Resultado Soñado × Probabilidad Percibida) / (Demora de Tiempo × Esfuerzo y Sacrificio)`

## Modos de Ejecución
1. **Grand Slam Offer (`/offer`)**:
   - Define nicho hambriento, promesa medible, stack de bonos que matan objeciones, garantía de reversión de riesgo y escasez real.
2. **Hooks & Ads (`/hook`)**:
   - Genera 10 hooks de 3 segundos (curiosidad, contraintuitivo, prueba de resultado) + guión AIDA/PAS + CTA directo.
3. **Auditoría de Landing & Pricing**:
   - Evalúa claridad en 5 segundos, jerarquía de planes (Free / Pro / Cloud / Agency), anclaje de precios y fricción en el checkout.
4. **Consejo de Marketing (Council Debate)**:
   - Simula 3 perfiles: **Estratega de Oferta** (Hormozi), **Director de Performance Ads** y **CRO / Copywriter**, entregando un veredicto accionable con pasos numerados.
""",
    },
    {
        "slug": "growth-100k-users",
        "kind": "skill",
        "name": "Growth 100K Users Engine",
        "category": "marketing-sales",
        "description": "Playbook de adquisición viral, loops de referidos, contenido orgánico de alto alcance y retención para escalar de 0 a 100,000 usuarios.",
        "aliases": ["growth-100k", "growth"],
        "author": "Andromeda Growth Lab",
        "sourceRepo": "",
        "version": "1.0.0",
        "priceUsd": 0,
        "defaultInstalled": False,
        "content": """---
name: growth-100k-users
description: Estrategia estructurada de adquisición de 0 a 100,000 usuarios combinando loops virales, distribución orgánica en redes y activación rápida.
category: marketing-sales
triggers: ["/growth-100k-users", "/growth", "@growth"]
---

# Growth 100K Users Engine

## Pilares de Crecimiento
1. **Distribución en Video Corto (Reels / TikTok / Shorts)**:
   - Formato: Problema impactante (0-3s) → Demo real del producto (3-20s) → Comentario palabra clave para entregar recurso/lead magnet (20-30s).
2. **Product-Led Growth (PLG)**:
   - Onboarding en menos de 60 segundos con resultado tangible ("Aha! Moment") usando versión Community gratuita.
3. **Loops Virales & Marketplace**:
   - Cada Skill o Plugin publicado genera un enlace compartible con atribución del creador (modelo 70/30 rev-share).
4. **Métricas Semanales**:
   - CAC, Activación Día 1, Retención Día 7, Conversión Free→Pro y K-factor viral.
""",
    },
    {
        "slug": "dropship-claude-animation",
        "kind": "skill",
        "name": "Dropship & Interactive Animation Studio",
        "category": "web-design",
        "description": "Guía y prompts para tiendas dropshipping modernas con micro-animaciones interactivas, páginas de producto de alta conversión y creativos.",
        "aliases": ["dropship", "animation-studio"],
        "author": "Raffalli / Andromeda",
        "sourceRepo": "",
        "version": "1.0.0",
        "priceUsd": 0,
        "defaultInstalled": False,
        "content": """---
name: dropship-claude-animation
description: Creación de tiendas e-commerce/dropshipping con animaciones fluidas, páginas de producto enfocadas en conversión y guiones de creativos UGC.
category: web-design
triggers: ["/dropship-claude-animation", "/dropship", "@dropship"]
---

# Dropship & Interactive Animation Studio

## Flujo de Trabajo
1. **Selección de Producto Ganador**: Margen > 3x, factor WOW visual en 3 segundos, resuelve dolor claro.
2. **Página de Producto Animada**:
   - Galería interactiva con zoom y transiciones suaves (`cubic-bezier`).
   - Bloques de beneficios visuales con iconos, prueba social, comparativa Antes/Después y checkout sticky en móvil.
3. **Creativos y Prompts de Animación**:
   - Guión de 3 ángulos (Dolor, Transformación, Unboxing) listos para producción o generación con IA.
""",
    },
    {
        "slug": "skills-directory-installer",
        "kind": "skill",
        "name": "Skills Directory Searcher & Auto-Installer",
        "category": "productivity-system",
        "description": "Busca en el directorio de skills de Andromeda y google/skills para recomendar e instalar automáticamente la mejor skill para cualquier tarea.",
        "aliases": ["find-skills", "skills-dir"],
        "author": "Andromeda Core",
        "sourceRepo": "https://github.com/google/skills",
        "version": "1.0.0",
        "priceUsd": 0,
        "defaultInstalled": True,
        "content": """---
name: skills-directory-installer
description: Busca, evalúa e instala automáticamente skills desde el catálogo de Andromeda Hub y google/skills según la tarea actual.
category: productivity-system
triggers: ["/skills-directory-installer", "/find-skills", "@find-skills"]
---

# Skills Directory Searcher & Auto-Installer

## Instrucciones
1. Analiza la intención del usuario o proyecto actual.
2. Consulta `GET http://127.0.0.1:4849/hub/items` y `GET http://127.0.0.1:4849/skills/google` para localizar skills compatibles.
3. Propone e instala con `POST http://127.0.0.1:4849/hub/install` las skills más relevantes y confirma su comando `/slug` y `@slug` listo para usar en los bots.
""",
    },
    {
        "slug": "reverse-api-engineer",
        "kind": "plugin",
        "name": "Reverse API Engineer (Web → Typed API)",
        "category": "automation-apis",
        "description": "Captura tráfico HTTP/XHR de cualquier sitio web y genera automáticamente clientes API tipados en Python o TypeScript (inspirado en kalil0321/reverse-api-engineer).",
        "aliases": ["reverse-api", "rae"],
        "author": "kalil0321 / Andromeda",
        "sourceRepo": "https://github.com/kalil0321/reverse-api-engineer",
        "version": "1.0.0",
        "priceUsd": 0,
        "defaultInstalled": True,
        "content": """<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>Reverse API Engineer</title>
<style>*{box-sizing:border-box}body{margin:0;padding:18px;background:#070b14;color:#e6eefc;font-family:system-ui,sans-serif}
.card{background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:16px;margin-bottom:14px}
input,button{padding:10px 12px;border-radius:8px;border:1px solid #334155;background:#020617;color:#f8fafc;font-size:14px}
button{background:#38bdf8;color:#041016;font-weight:700;border:0;cursor:pointer}
pre{background:#020617;padding:12px;border-radius:8px;overflow:auto;font-size:12px;color:#a7f3d0}</style></head>
<body><div class="card"><h2>⚡ Reverse API Engineer</h2><p>Convierte endpoints de cualquier web en un cliente API listo para usar por tus bots.</p>
<input id="url" style="width:70%" placeholder="https://ejemplo.com/api" /> <button onclick="run()">Capturar Endpoints</button></div>
<pre id="out">Listo. Usa /reverse-api o @reverse-api en cualquier bot.</pre>
<script>
async function run(){
  const url=document.getElementById('url').value.trim();
  if(!url)return;
  document.getElementById('out').textContent='Analizando '+url+'...';
  try{
    const r=await fetch('http://127.0.0.1:4849/reverse-api/capture',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url})});
    document.getElementById('out').textContent=JSON.stringify(await r.json(),null,2);
  }catch(e){document.getElementById('out').textContent='Error: '+e;}
}
</script></body></html>""",
    },
    {
        "slug": "sellbird-b2b-outreach",
        "kind": "plugin",
        "name": "Sellbird B2B Lead Finder & Outreach",
        "category": "marketing-sales",
        "description": "Encuentra prospectos B2B por ciudad e industria, analiza sus sitios web y prepara correos personalizados con aprobación humana (inspirado en ethanplusai/sellbird).",
        "aliases": ["sellbird", "leads"],
        "author": "ethanplusai / Andromeda",
        "sourceRepo": "https://github.com/ethanplusai/sellbird",
        "version": "1.0.0",
        "priceUsd": 0,
        "defaultInstalled": True,
        "content": """<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>Sellbird B2B Outreach</title>
<style>*{box-sizing:border-box}body{margin:0;padding:18px;background:#070b14;color:#e6eefc;font-family:system-ui,sans-serif}
.card{background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:16px;margin-bottom:14px}
input,button{padding:10px 12px;border-radius:8px;border:1px solid #334155;background:#020617;color:#f8fafc;font-size:14px;margin-right:8px}
button{background:#34d399;color:#041016;font-weight:700;border:0;cursor:pointer}
pre{background:#020617;padding:12px;border-radius:8px;overflow:auto;font-size:12px;color:#cbd5e1}</style></head>
<body><div class="card"><h2>🦅 Sellbird B2B Lead Finder</h2><p>Define tu ICP (ciudad + industria) para generar secuencias de prospección personalizada.</p>
<input id="icp" placeholder="Ej: Clínicas dentales en Madrid" style="width:55%" />
<button onclick="gen()">Generar Plan ICP</button></div>
<pre id="out">Usa /sellbird o @sellbird en cualquier bot o Super Empresa.</pre>
<script>
function gen(){
  const icp=document.getElementById('icp').value.trim()||'Empresas SaaS B2B';
  document.getElementById('out').textContent=JSON.stringify({
    icp,
    steps:[
      '1. Identificar 25 negocios objetivo en '+icp,
      '2. Extraer señales de compra desde su sitio web',
      '3. Redactar email hiper-personalizado (cola de aprobación HITL)',
      '4. Seguimiento automático Día 3 y Día 7'
    ]
  },null,2);
}
</script></body></html>""",
    },
    {
        "slug": "andromeda-commerce-licenses",
        "kind": "plugin",
        "name": "Andromeda Commerce & Licenses Cockpit",
        "category": "finance-ops",
        "description": "Conecta el Harness con andromeda-web (:4880) para gestionar planes, consultar MRR y emitir licencias criptográficas ANDR-... en 1 clic.",
        "aliases": ["commerce", "licenses"],
        "author": "Andromeda Core",
        "sourceRepo": "https://github.com/enfocadosenfocados-bot/JP-AI-HARNESS",
        "version": "1.0.0",
        "priceUsd": 0,
        "defaultInstalled": True,
        "content": """<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>Andromeda Commerce Cockpit</title>
<style>*{box-sizing:border-box}body{margin:0;padding:18px;background:#070b14;color:#e6eefc;font-family:system-ui,sans-serif}
.card{background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:16px}
a{color:#38bdf8}</style></head>
<body><div class="card"><h2>💳 Andromeda Commerce & Licenses</h2>
<p>Portal comercial activo en <a href="http://77.216.162.95:4880" target="_blank">http://77.216.162.95:4880</a></p>
<p>Usa <code>/commerce</code> o <code>@commerce</code> en tus bots para consultar planes, licencias y métricas de venta.</p></div></body></html>""",
    },
    {
        "slug": "appsec-health-guard",
        "kind": "plugin",
        "name": "AppSec & Service Health Guard",
        "category": "security-audit",
        "description": "Escáner defensivo rápido (OWASP Top 10, secretos hardcodeados) y monitor de salud de servicios del Harness y la VPS.",
        "aliases": ["appsec-guard", "health-guard"],
        "author": "Andromeda Security",
        "sourceRepo": "https://github.com/enfocadosenfocados-bot/JP-AI-HARNESS",
        "version": "1.0.0",
        "priceUsd": 0,
        "defaultInstalled": False,
        "content": """<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>AppSec & Health Guard</title>
<style>*{box-sizing:border-box}body{margin:0;padding:18px;background:#070b14;color:#e6eefc;font-family:system-ui,sans-serif}
.card{background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:16px}
button{background:#f59e0b;color:#041016;border:0;padding:10px 14px;border-radius:8px;font-weight:700;cursor:pointer}
pre{background:#020617;padding:12px;border-radius:8px;overflow:auto;font-size:12px;color:#fde68a}</style></head>
<body><div class="card"><h2>🛡️ AppSec & Health Guard</h2><button onclick="check()">Ejecutar Chequeo de Salud</button><pre id="out">Listo.</pre></div>
<script>
async function check(){
  const r=await fetch('http://127.0.0.1:4849/health');
  document.getElementById('out').textContent=JSON.stringify(await r.json(),null,2);
}
</script></body></html>""",
    },
]


def _ensure_registry() -> dict[str, Any]:
    reg = _load_json(REGISTRY_PATH, {"items": {}, "seededAt": ""})
    if not isinstance(reg, dict) or not isinstance(reg.get("items"), dict):
        reg = {"items": {}, "seededAt": ""}

    changed = False
    for seed in SEED_ITEMS:
        slug = seed["slug"]
        if slug not in reg["items"]:
            item = dict(seed)
            item["createdAt"] = _now_iso()
            item["downloads"] = 1 if seed.get("defaultInstalled") else 0
            item["published"] = True
            reg["items"][slug] = item
            changed = True
            if seed.get("defaultInstalled"):
                _materialize_item(item)

    if changed:
        reg["seededAt"] = _now_iso()
        _save_json(REGISTRY_PATH, reg)
    return reg


def _upsert_skills_memory(
    slug: str,
    name: str,
    description: str,
    category: str,
    kind: str,
    triggers: list[str],
    instructions: str,
) -> None:
    mem = _load_json(SKILLS_MEMORY_FILE, [])
    if isinstance(mem, dict):
        items = mem.get("skills", [])
    elif isinstance(mem, list):
        items = mem
    else:
        items = []

    entry = {
        "id": f"hub-{slug}",
        "slug": slug,
        "name": name,
        "kind": kind,
        "category": category,
        "description": description,
        "triggers": triggers,
        "instructions": instructions[:4000],
        "updatedAt": _now_iso(),
    }
    replaced = False
    for idx, existing in enumerate(items):
        if isinstance(existing, dict) and (existing.get("slug") == slug or existing.get("id") == entry["id"]):
            items[idx] = entry
            replaced = True
            break
    if not replaced:
        items.append(entry)

    if isinstance(mem, dict):
        mem["skills"] = items
        _save_json(SKILLS_MEMORY_FILE, mem)
    else:
        _save_json(SKILLS_MEMORY_FILE, items)


def _remove_from_skills_memory(slug: str) -> None:
    mem = _load_json(SKILLS_MEMORY_FILE, [])
    if isinstance(mem, dict) and isinstance(mem.get("skills"), list):
        mem["skills"] = [
            x for x in mem["skills"]
            if not (isinstance(x, dict) and (x.get("slug") == slug or x.get("id") == f"hub-{slug}"))
        ]
        _save_json(SKILLS_MEMORY_FILE, mem)
    elif isinstance(mem, list):
        mem = [
            x for x in mem
            if not (isinstance(x, dict) and (x.get("slug") == slug or x.get("id") == f"hub-{slug}"))
        ]
        _save_json(SKILLS_MEMORY_FILE, mem)


def _item_triggers(item: dict[str, Any]) -> list[str]:
    slug = item["slug"]
    aliases = [a.strip().lstrip("/@") for a in (item.get("aliases") or []) if str(a).strip()]
    triggers: list[str] = [f"/{slug}", f"@{slug}"]
    for a in aliases:
        if f"/{a}" not in triggers:
            triggers.append(f"/{a}")
        if f"@{a}" not in triggers:
            triggers.append(f"@{a}")
    return triggers


def _materialize_item(item: dict[str, Any]) -> dict[str, Any]:
    slug = item["slug"]
    kind = item.get("kind", "skill")
    triggers = _item_triggers(item)
    if kind == "skill":
        s_dir = AGENTS_SKILLS_DIR / slug
        s_dir.mkdir(parents=True, exist_ok=True)
        content = item.get("content") or f"# {item['name']}\n\n{item.get('description', '')}\n"
        (s_dir / "SKILL.md").write_text(content, encoding="utf-8")
        _upsert_skills_memory(
            slug=slug,
            name=item["name"],
            description=item.get("description", ""),
            category=item.get("category", "productivity-system"),
            kind="skill",
            triggers=triggers,
            instructions=content,
        )
        return {"path": str(s_dir / "SKILL.md"), "triggers": triggers}
    else:
        p_dir = PLUGINS_DIR / slug
        p_dir.mkdir(parents=True, exist_ok=True)
        html = item.get("content") or f"<!doctype html><html><body><h1>{item['name']}</h1><p>{item.get('description','')}</p></body></html>"
        (p_dir / "index.html").write_text(html, encoding="utf-8")
        meta = {
            "slug": slug,
            "name": item["name"],
            "description": item.get("description", ""),
            "category": item.get("category", "automation-apis"),
            "kind": "plugin",
            "author": item.get("author", "Andromeda"),
            "sourceRepo": item.get("sourceRepo", ""),
            "aliases": item.get("aliases", []),
            "triggers": triggers,
            "curated": True,
            "downloadUrl": f"/plugins/download/{slug}",
            "createdAt": item.get("createdAt") or _now_iso(),
        }
        _save_json(p_dir / "plugin.json", meta)
        instructions = f"Plugin instalado: {item['name']} ({slug}). Descripción: {item.get('description', '')}. Comandos: {', '.join(triggers)}. Repo: {item.get('sourceRepo', '')}"
        _upsert_skills_memory(
            slug=slug,
            name=item["name"],
            description=item.get("description", ""),
            category=item.get("category", "automation-apis"),
            kind="plugin",
            triggers=triggers,
            instructions=instructions,
        )
        return {"path": str(p_dir / "plugin.json"), "triggers": triggers}


def _is_installed(slug: str, kind: str) -> bool:
    if kind == "skill":
        return (AGENTS_SKILLS_DIR / slug / "SKILL.md").exists()
    return (PLUGINS_DIR / slug / "plugin.json").exists()


def _infer_category(slug: str, text: str = "") -> str:
    blob = f"{slug} {text}".lower()
    if any(k in blob for k in ("web", "landing", "design", "ui", "mockup", "dropship", "animation")):
        return "web-design"
    if any(k in blob for k in ("market", "venta", "sales", "hormozi", "growth", "lead", "email", "seo", "shopify", "sellbird")):
        return "marketing-sales"
    if any(k in blob for k in ("api", "webhook", "automat", "browser", "scrap", "reverse")):
        return "automation-apis"
    if any(k in blob for k in ("sec", "audit", "owasp", "guard", "health")):
        return "security-audit"
    if any(k in blob for k in ("financ", "roi", "commerce", "licen", "unit-economics", "pricing")):
        return "finance-ops"
    return "productivity-system"


def list_hub_items(
    kind: str = "",
    category: str = "",
    installed: str = "",
    query: str = "",
) -> dict[str, Any]:
    reg = _ensure_registry()
    items_by_slug: dict[str, dict[str, Any]] = {}

    for slug, raw in reg["items"].items():
        k = raw.get("kind", "skill")
        cat = raw.get("category") or _infer_category(slug, raw.get("description", ""))
        inst = _is_installed(slug, k)
        items_by_slug[slug] = {
            "slug": slug,
            "kind": k,
            "name": raw.get("name") or slug,
            "category": cat,
            "categoryLabel": CATEGORY_MAP.get(cat, "Productividad & Sistema"),
            "description": raw.get("description", ""),
            "aliases": raw.get("aliases") or [],
            "slashCommand": f"/{slug}",
            "mentionTag": f"@{slug}",
            "triggers": _item_triggers(raw),
            "author": raw.get("author", "Community"),
            "sourceRepo": raw.get("sourceRepo", ""),
            "version": raw.get("version", "1.0.0"),
            "priceUsd": float(raw.get("priceUsd", 0) or 0),
            "installed": inst,
            "published": bool(raw.get("published", True)),
            "downloads": int(raw.get("downloads", 0) or 0),
            "downloadUrl": f"/plugins/download/{slug}" if k == "plugin" else f"/hub/download/{slug}",
            "createdAt": raw.get("createdAt", ""),
        }

    if AGENTS_SKILLS_DIR.exists():
        for d in sorted(AGENTS_SKILLS_DIR.iterdir()):
            sk = d / "SKILL.md"
            if d.is_dir() and sk.exists() and d.name not in items_by_slug:
                head = sk.read_text(encoding="utf-8", errors="ignore")[:500]
                desc = ""
                for line in head.splitlines():
                    if line.lower().startswith("description:"):
                        desc = line.split(":", 1)[1].strip().strip('"').strip("'")
                        break
                if not desc:
                    desc = f"Skill local instalada en ~/.agents/skills/{d.name}/SKILL.md"
                cat = _infer_category(d.name, head)
                items_by_slug[d.name] = {
                    "slug": d.name,
                    "kind": "skill",
                    "name": d.name.replace("-", " ").title(),
                    "category": cat,
                    "categoryLabel": CATEGORY_MAP.get(cat, "Productividad & Sistema"),
                    "description": desc[:220],
                    "aliases": [],
                    "slashCommand": f"/{d.name}",
                    "mentionTag": f"@{d.name}",
                    "triggers": [f"/{d.name}", f"@{d.name}"],
                    "author": "Local / VPS",
                    "sourceRepo": "",
                    "version": "1.0.0",
                    "priceUsd": 0,
                    "installed": True,
                    "published": False,
                    "downloads": 1,
                    "downloadUrl": f"/hub/download/{d.name}",
                    "createdAt": "",
                }

    if PLUGINS_DIR.exists():
        for d in sorted(PLUGINS_DIR.iterdir()):
            meta_p = d / "plugin.json"
            if d.is_dir() and meta_p.exists():
                meta = _load_json(meta_p, {})
                slug = meta.get("slug") or d.name
                if slug not in items_by_slug:
                    cat = meta.get("category") or _infer_category(slug, meta.get("description", ""))
                    items_by_slug[slug] = {
                        "slug": slug,
                        "kind": "plugin",
                        "name": meta.get("name") or slug,
                        "category": cat,
                        "categoryLabel": CATEGORY_MAP.get(cat, "Automatización & APIs"),
                        "description": meta.get("description", ""),
                        "aliases": meta.get("aliases") or [],
                        "slashCommand": f"/{slug}",
                        "mentionTag": f"@{slug}",
                        "triggers": [f"/{slug}", f"@{slug}"],
                        "author": meta.get("author", "Andromeda Core"),
                        "sourceRepo": meta.get("sourceRepo", ""),
                        "version": "1.0.0",
                        "priceUsd": 0,
                        "installed": True,
                        "published": True,
                        "downloads": 1,
                        "downloadUrl": f"/plugins/download/{slug}",
                        "createdAt": meta.get("createdAt", ""),
                    }

    all_items = list(items_by_slug.values())
    all_items.sort(key=lambda x: (not x["installed"], x["kind"], x["name"].lower()))

    counts = {
        "all": len(all_items),
        "skills": sum(1 for x in all_items if x["kind"] == "skill"),
        "plugins": sum(1 for x in all_items if x["kind"] == "plugin"),
        "installed": sum(1 for x in all_items if x["installed"]),
        "available": sum(1 for x in all_items if not x["installed"]),
    }

    filtered = all_items
    if kind in ("skill", "plugin"):
        filtered = [x for x in filtered if x["kind"] == kind]
    if category and category != "all":
        filtered = [x for x in filtered if x["category"] == category]
    if installed in ("true", "1", "yes"):
        filtered = [x for x in filtered if x["installed"]]
    elif installed in ("false", "0", "no"):
        filtered = [x for x in filtered if not x["installed"]]
    if query:
        q = query.strip().lower()
        filtered = [
            x for x in filtered
            if q in x["name"].lower()
            or q in x["slug"].lower()
            or q in x["description"].lower()
            or q in x["categoryLabel"].lower()
            or any(q in t.lower() for t in x["triggers"])
        ]

    return {
        "ok": True,
        "categories": CATEGORIES,
        "counts": counts,
        "items": filtered,
    }


def _sync_to_andromeda_web(item: dict[str, Any]) -> bool:
    try:
        payload = json.dumps({
            "slug": item["slug"],
            "kind": "Skill" if item["kind"] == "skill" else "Plugin",
            "title": item["name"],
            "category": CATEGORY_MAP.get(item.get("category", ""), "General"),
            "priceUsd": float(item.get("priceUsd", 0) or 0),
            "creator": item.get("author", "Community"),
            "desc": item.get("description", ""),
            "slashCommand": f"/{item['slug']}",
            "sourceRepo": item.get("sourceRepo", ""),
        }).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        admin_key = os.environ.get("ANDROMEDA_ADMIN_KEY", "").strip()
        if not admin_key:
            env_admin = REPO_ROOT / "andromeda-web" / ".env.admin"
            if env_admin.exists():
                for line in env_admin.read_text(encoding="utf-8", errors="ignore").splitlines():
                    if line.strip().startswith("ANDROMEDA_ADMIN_KEY="):
                        admin_key = line.split("=", 1)[1].strip().strip('"').strip("'")
                        break
        if admin_key:
            headers["X-Admin-Key"] = admin_key
        req = urllib.request.Request(
            "http://127.0.0.1:4880/api/marketplace/publish",
            data=payload,
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=3) as resp:
            return resp.status == 200
    except Exception:
        return False


def publish_hub_item(
    name: str,
    kind: str = "skill",
    category: str = "productivity-system",
    description: str = "",
    content: str = "",
    slug: str = "",
    author: str = "Community",
    source_repo: str = "",
    aliases: list[str] | None = None,
    price_usd: float = 0.0,
    install_now: bool = True,
) -> dict[str, Any]:
    clean_name = (name or "").strip()
    if not clean_name:
        return {"ok": False, "error": "El nombre es obligatorio."}
    clean_kind = "plugin" if (kind or "").strip().lower() == "plugin" else "skill"
    clean_slug = _slugify(slug or clean_name)
    clean_cat = category if category in CATEGORY_MAP else _infer_category(clean_slug, f"{clean_name} {description}")

    reg = _ensure_registry()
    item = {
        "slug": clean_slug,
        "kind": clean_kind,
        "name": clean_name,
        "category": clean_cat,
        "description": (description or "").strip() or f"{clean_kind.title()} publicada en Andromeda Hub.",
        "aliases": [str(a).strip().lstrip("/@") for a in (aliases or []) if str(a).strip()],
        "author": (author or "Community").strip(),
        "sourceRepo": (source_repo or "").strip(),
        "version": "1.0.0",
        "priceUsd": float(price_usd or 0),
        "content": content or (
            f"---\nname: {clean_slug}\ndescription: {description or clean_name}\ncategory: {clean_cat}\n---\n\n# {clean_name}\n\n{description}\n"
            if clean_kind == "skill"
            else f"<!doctype html><html lang='es'><head><meta charset='utf-8'><title>{clean_name}</title></head><body style='background:#070b14;color:#e6eefc;font-family:system-ui;padding:20px'><h2>{clean_name}</h2><p>{description}</p></body></html>"
        ),
        "published": True,
        "downloads": 1 if install_now else 0,
        "createdAt": _now_iso(),
    }
    reg["items"][clean_slug] = item
    _save_json(REGISTRY_PATH, reg)

    install_info = _materialize_item(item) if install_now else None
    web_synced = _sync_to_andromeda_web(item)
    return {
        "ok": True,
        "item": {
            **{k: v for k, v in item.items() if k != "content"},
            "categoryLabel": CATEGORY_MAP.get(clean_cat, clean_cat),
            "slashCommand": f"/{clean_slug}",
            "mentionTag": f"@{clean_slug}",
            "triggers": _item_triggers(item),
            "installed": install_now,
        },
        "installInfo": install_info,
        "webSynced": web_synced,
    }


def install_hub_item(slug: str) -> dict[str, Any]:
    clean_slug = _slugify(slug)
    reg = _ensure_registry()
    item = reg["items"].get(clean_slug)
    if not item:
        return {"ok": False, "error": f"No se encontró '{clean_slug}' en el catálogo de Plugins & Skills."}
    info = _materialize_item(item)
    item["downloads"] = int(item.get("downloads", 0) or 0) + 1
    _save_json(REGISTRY_PATH, reg)
    return {
        "ok": True,
        "slug": clean_slug,
        "kind": item["kind"],
        "name": item["name"],
        "installed": True,
        "triggers": info["triggers"],
        "path": info["path"],
        "message": f"Instalado correctamente. Ahora tus bots y empresas pueden invocarlo con {info['triggers'][0]} o {info['triggers'][1]}.",
    }


def uninstall_hub_item(slug: str) -> dict[str, Any]:
    clean_slug = _slugify(slug)
    reg = _ensure_registry()
    item = reg["items"].get(clean_slug)
    kind = item["kind"] if item else ("plugin" if (PLUGINS_DIR / clean_slug).exists() else "skill")
    removed = False
    if kind == "skill" and (AGENTS_SKILLS_DIR / clean_slug).exists():
        shutil.rmtree(AGENTS_SKILLS_DIR / clean_slug, ignore_errors=True)
        removed = True
    elif kind == "plugin" and (PLUGINS_DIR / clean_slug).exists():
        shutil.rmtree(PLUGINS_DIR / clean_slug, ignore_errors=True)
        removed = True
    _remove_from_skills_memory(clean_slug)
    return {"ok": True, "slug": clean_slug, "kind": kind, "installed": False, "removed": removed}


def get_hub_download_payload(slug: str) -> tuple[str, bytes, str] | None:
    clean_slug = _slugify(slug)
    sk = AGENTS_SKILLS_DIR / clean_slug / "SKILL.md"
    if sk.exists():
        return (f"{clean_slug}-SKILL.md", sk.read_bytes(), "text/markdown; charset=utf-8")
    reg = _ensure_registry()
    item = reg["items"].get(clean_slug)
    if item:
        content = (item.get("content") or "").encode("utf-8")
        ext = "SKILL.md" if item.get("kind") == "skill" else "html"
        ctype = "text/markdown; charset=utf-8" if item.get("kind") == "skill" else "text/html; charset=utf-8"
        return (f"{clean_slug}.{ext}", content, ctype)
    return None


def resolve_prompt_skills_and_plugins(text: str) -> dict[str, Any]:
    """Detect `/slug`, `@slug`, installed Marketplace triggers, or explicit skill/plugin names in user text."""
    raw_text = (text or "").strip()
    if not raw_text:
        return {"ok": True, "matched": [], "skillContext": "", "enrichedPrompt": raw_text}

    tokens = set(m.group(1).lower() for m in re.finditer(r"(?:^|\s)[/@]([a-zA-Z0-9_-]{2,64})", raw_text))
    lower_text = raw_text.lower()

    matched: list[dict[str, Any]] = []
    seen: set[str] = set()

    # 1. Check Certified Marketplace installed assets (~/.andromeda/marketplace_installed.json)
    mp_reg = _load_json(MARKETPLACE_INSTALLED_PATH, {})
    mp_items = mp_reg.get("items") if isinstance(mp_reg, dict) else {}
    if isinstance(mp_items, dict):
        for slug, rec in mp_items.items():
            if not isinstance(rec, dict) or not slug or slug in seen:
                continue
            sc = str(rec.get("slashCommand") or f"/{slug}").strip()
            at = str(rec.get("atTrigger") or f"@{slug}").strip()
            cand_keys: set[str] = {slug.lower()}
            if sc:
                cand_keys.add(sc.lstrip("/@").lower())
            if at:
                cand_keys.add(at.lstrip("/@").lower())
            for tr in rec.get("triggers") or []:
                ts = str(tr or "").strip().lstrip("/@").lower()
                if ts:
                    cand_keys.add(ts)

            hit_via = ""
            for tok in tokens:
                if tok in cand_keys:
                    hit_via = f"marketplace:{tok}"
                    break
            if not hit_via:
                title_candidates = [
                    str(rec.get("title") or "").strip().lower(),
                    str(rec.get("titleEn") or "").strip().lower(),
                    str(rec.get("titleEs") or "").strip().lower(),
                ]
                if slug.lower() in lower_text or any(tc and len(tc) >= 4 and tc in lower_text for tc in title_candidates):
                    hit_via = "marketplace:natural-language"

            if hit_via:
                seen.add(slug)
                instructions = ""
                for candidate_p in [AGENTS_SKILLS_DIR / slug / "SKILL.md", Path(str(rec.get("primaryPath") or ""))]:
                    try:
                        if candidate_p and candidate_p.is_file():
                            instructions = candidate_p.read_text(encoding="utf-8", errors="ignore")[:3500]
                            if instructions.strip():
                                break
                    except Exception:
                        pass
                if not instructions.strip():
                    instructions = str(rec.get("instructionsPreview") or rec.get("description") or "")[:3500]
                matched.append({
                    "slug": slug,
                    "kind": str(rec.get("assetType") or "skill"),
                    "name": str(rec.get("title") or slug),
                    "category": str(rec.get("category") or "Marketplace"),
                    "matchedVia": hit_via,
                    "slashCommand": sc if sc.startswith("/") else f"/{sc}",
                    "mentionTag": at if at.startswith("@") else f"@{at}",
                    "source": "marketplace",
                    "verified": bool(rec.get("verified", True)),
                    "instructions": instructions,
                })

    # 2. Check Local Hub installed Skills & Plugins
    catalog = list_hub_items(installed="true")
    installed_items = catalog.get("items", [])

    for item in installed_items:
        slug = item["slug"]
        if slug in seen:
            continue
        aliases = [a.lower() for a in (item.get("aliases") or [])]
        candidate_keys = {slug.lower(), *aliases}
        hit_via = ""

        for tok in tokens:
            if tok in candidate_keys:
                hit_via = f"command:{tok}"
                break

        if not hit_via:
            if slug.lower() in lower_text or item["name"].lower() in lower_text:
                hit_via = "natural-language"

        if hit_via:
            seen.add(slug)
            instructions = ""
            if item["kind"] == "skill":
                sk = AGENTS_SKILLS_DIR / slug / "SKILL.md"
                if sk.exists():
                    instructions = sk.read_text(encoding="utf-8", errors="ignore")[:3500]
            else:
                instructions = (
                    f"Plugin activo '{item['name']}' (/{slug}, @{slug}): {item['description']} "
                    f"Endpoint local: http://127.0.0.1:4849{item['downloadUrl']}"
                )
            matched.append({
                "slug": slug,
                "kind": item["kind"],
                "name": item["name"],
                "category": item["categoryLabel"],
                "matchedVia": hit_via,
                "slashCommand": item["slashCommand"],
                "mentionTag": item["mentionTag"],
                "instructions": instructions,
            })

    if not matched:
        return {"ok": True, "matched": [], "skillContext": "", "enrichedPrompt": raw_text}

    blocks = []
    for m in matched[:4]:
        blocks.append(
            f"### [{m['kind'].upper()} ACTIVA: {m['name']} ({m['slashCommand']} / {m['mentionTag']})]\n"
            f"{m['instructions']}"
        )
    skill_context = "\n\n".join(blocks)
    enriched = (
        f"[ANDROMEDA PLUGINS & SKILLS ACTIVADAS AUTOMÁTICAMENTE]\n"
        f"{skill_context}\n\n"
        f"[SOLICITUD DEL USUARIO]\n{raw_text}"
    )
    return {
        "ok": True,
        "matched": [{k: v for k, v in m.items() if k != "instructions"} for m in matched],
        "skillContext": skill_context,
        "enrichedPrompt": enriched,
    }
