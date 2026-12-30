"""ANDROMEDA OS — Certified Human + Agent-to-Agent (A2A) Marketplace Pages.

Renders:
- /marketplace                (Flagship Storefront for Humans & AI Agents)
- /marketplace/<slug>         (Marketing & Conversion Product Detail Page)
- /dev/<handle>               (Public Certified Developer Profile)
- /creator                    (Certified Developer Portal & 70/30 Wallet)

Strict Security & Modern Web Guidance:
- Pure DOM node construction (createElement + textContent only; no raw HTML injection)
- Zero inline event attribute handlers — all listeners bound inside <script nonce="...">
- Zero literal email addresses in HTML (prevents Cloudflare email-decode script)
- Responsive desktop (1280x800) & mobile (390x844) with 0px horizontal overflow
- in oklab / in oklch gradient interpolation with @supports fallback
- Full Open Graph & Twitter Card SEO tags
"""

from __future__ import annotations

import html as html_lib
import json
from typing import Any

from enterprise_pages import render_enterprise_footer, render_pre_footer_cta

ASSET_TYPE_META: dict[str, dict[str, str]] = {
    "skill": {"en": "Skill", "es": "Skill", "color": "#38bdf8", "bg": "rgba(56,189,248,.14)"},
    "plugin": {"en": "Plugin", "es": "Plugin", "color": "#a5b4fc", "bg": "rgba(129,140,248,.16)"},
    "super_company": {"en": "Super Company", "es": "Super Empresa", "color": "#34d399", "bg": "rgba(52,211,153,.16)"},
    "bot": {"en": "Bot", "es": "Bot", "color": "#f472b6", "bg": "rgba(244,114,182,.15)"},
    "cybersecurity": {"en": "Cybersecurity", "es": "Ciberseguridad", "color": "#fbbf24", "bg": "rgba(251,191,36,.15)"},
    "research_lab": {"en": "Research Lab", "es": "Research Lab", "color": "#2dd4bf", "bg": "rgba(45,212,191,.15)"},
    "playbook": {"en": "Playbook", "es": "Playbook", "color": "#fb923c", "bg": "rgba(251,146,60,.15)"},
}


def _g(obj: dict[str, Any], *keys: str, default: Any = "") -> Any:
    for k in keys:
        if k in obj and obj[k] is not None:
            return obj[k]
    return default


def _as_list(val: Any) -> list[Any]:
    if isinstance(val, list):
        return val
    if isinstance(val, str) and val.strip():
        try:
            parsed = json.loads(val)
            if isinstance(parsed, list):
                return parsed
        except Exception:
            return [line.strip() for line in val.splitlines() if line.strip()]
    return []


def _as_dict(val: Any) -> dict[str, Any]:
    if isinstance(val, dict):
        return val
    if isinstance(val, str) and val.strip():
        try:
            parsed = json.loads(val)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            return {}
    return {}


def _safe_url(raw: str) -> str:
    u = str(raw or "").strip()
    if u.startswith(("https://", "http://")):
        return u
    return ""


def _fmt_price(price_cents: int, lang: str = "en", one_time: bool = False) -> str:
    cents = int(price_cents or 0)
    if cents <= 0:
        return "GRATIS" if lang == "es" else "FREE"
    usd = cents / 100.0
    base = f"${int(usd)}" if cents % 100 == 0 else f"${usd:.2f}"
    if one_time:
        return f"{base} {'Pago Único' if lang == 'es' else 'One-Time'}"
    return base


def _asset_fields(asset: dict[str, Any], lang: str = "en") -> dict[str, Any]:
    es = lang == "es"
    slug = str(_g(asset, "slug", default="")).strip()
    atype = str(_g(asset, "assetType", "asset_type", default="skill")).strip().lower()
    tmeta = ASSET_TYPE_META.get(atype, ASSET_TYPE_META["skill"])
    title = str(_g(asset, "titleEs" if es else "titleEn", "title_es" if es else "title_en", "titleEn", "title_en", "title", default=slug))
    tagline = str(_g(asset, "taglineEs" if es else "taglineEn", "tagline_es" if es else "tagline_en", "taglineEn", "tagline_en", "tagline", default=""))
    desc = str(_g(asset, "descriptionEs" if es else "descriptionEn", "description_es" if es else "description_en", "descriptionEn", "description_en", "description", default=""))
    highlights = _as_list(_g(asset, "highlightsEs" if es else "highlightsEn", "highlights_es" if es else "highlights_en", "highlights_es_json" if es else "highlights_en_json", "highlights", default=[]))
    steps = _as_list(_g(asset, "setupStepsEs" if es else "setupStepsEn", "setup_steps_es" if es else "setup_steps_en", "setup_steps_es_json" if es else "setup_steps_en_json", "setupSteps", default=[]))
    prompts = _as_list(_g(asset, "examplePrompts", "example_prompts", "example_prompts_json", default=[]))
    perms = _as_list(_g(asset, "permissions", "permissions_json", default=[]))
    caps = _as_list(_g(asset, "a2aCapabilities", "a2a_capabilities", "a2a_capabilities_json", default=[]))
    sec_report = _as_dict(_g(asset, "securityReport", "security_report", "security_report_json", default={}))
    dev_obj = _as_dict(_g(asset, "developer", default={}))
    dev_handle = str(_g(dev_obj, "handle", default=_g(asset, "developerHandle", "developer_handle", default="andromeda-labs")))
    dev_name = str(_g(dev_obj, "displayName", "display_name", default=_g(asset, "developerName", "developer_name", default="ANDROMEDA Labs")))
    dev_badge = str(_g(dev_obj, "badge", default=_g(asset, "developerBadge", "developer_badge", default="Certified Partner")))
    dev_status = str(_g(dev_obj, "status", default=_g(asset, "developerStatus", "developer_status", default="certified")))
    price_cents = int(_g(asset, "priceCents", "price_cents", default=0) or 0)
    sec_score = int(_g(asset, "securityScore", "security_score", default=sec_report.get("score", 98)) or 98)
    installs = int(_g(asset, "installsCount", "installs_count", default=0) or 0)
    rating_avg = float(_g(asset, "ratingAvg", "rating_avg", default=5.0) or 5.0)
    rating_cnt = int(_g(asset, "ratingCount", "rating_count", default=0) or 0)
    slash_cmd = str(_g(asset, "slashCommand", "slash_command", default=f"/{slug}")).strip()
    at_trig = str(_g(asset, "atTrigger", "at_trigger", default=f"@{slug}")).strip()
    version = str(_g(asset, "version", default="1.0.0")).strip()
    category = str(_g(asset, "category", default=tmeta["en"])).strip()
    cert_sig = str(_g(asset, "certifiedSignature", "certified_signature", default="")).strip()
    sha256 = str(_g(asset, "bundleSha256", "bundle_sha256", default="")).strip()
    reviews = _as_list(_g(asset, "reviews", default=[]))
    a2a_card = _as_dict(_g(asset, "a2aCard", "a2a_card", default={}))
    featured = bool(_g(asset, "featured", default=False))
    badge = str(_g(asset, "badge", default="")).strip()

    return {
        "id": _g(asset, "id", default=0),
        "slug": slug,
        "assetType": atype,
        "typeLabel": tmeta["es" if es else "en"],
        "typeColor": tmeta["color"],
        "typeBg": tmeta["bg"],
        "category": category,
        "title": title,
        "tagline": tagline,
        "description": desc,
        "highlights": highlights,
        "steps": steps,
        "prompts": prompts,
        "permissions": perms,
        "capabilities": caps,
        "securityScore": sec_score,
        "securityReport": sec_report,
        "priceCents": price_cents,
        "priceLabel": _fmt_price(price_cents, lang, one_time=False),
        "priceOneTime": _fmt_price(price_cents, lang, one_time=True),
        "slashCommand": slash_cmd,
        "atTrigger": at_trig,
        "version": version,
        "installsCount": installs,
        "ratingAvg": rating_avg,
        "ratingCount": rating_cnt,
        "certifiedSignature": cert_sig,
        "bundleSha256": sha256,
        "devHandle": dev_handle,
        "devName": dev_name,
        "devBadge": dev_badge,
        "devStatus": dev_status,
        "reviews": reviews,
        "a2aCard": a2a_card,
        "featured": featured,
        "badge": badge,
    }


MARKETPLACE_CSS = """
html,body{overflow-x:clip;max-width:100%}
.mp-wrap{max-width:1180px;margin:0 auto;padding:34px 20px 24px;width:100%}
.mp-hero{
  position:relative;
  overflow:hidden;
  border-radius:24px;
  padding:42px 32px;
  border:1px solid rgba(56,189,248,.24);
  background:
    radial-gradient(ellipse 75% 75% at 12% 0%,rgba(56,189,248,.22),transparent 58%),
    radial-gradient(ellipse 65% 70% at 92% 10%,rgba(52,211,153,.18),transparent 56%),
    linear-gradient(to bottom var(--in-oklab),rgba(13,22,44,.94),rgba(7,12,25,.97));
  box-shadow:var(--shadow-ambient);
  margin-bottom:26px;
}
@media(max-width:640px){.mp-hero{padding:26px 18px;border-radius:18px}}
.mp-eyebrow{
  display:inline-flex;align-items:center;gap:8px;flex-wrap:wrap;
  padding:6px 14px;border-radius:999px;
  background:rgba(52,211,153,.12);border:1px solid rgba(52,211,153,.36);
  color:#6ee7b7;font-size:11.5px;font-weight:800;letter-spacing:.7px;text-transform:uppercase;
  margin-bottom:14px;max-width:100%;
}
.mp-hero h1{
  font-family:'Space Grotesk',sans-serif;
  font-size:clamp(28px,4.4vw,52px);
  line-height:1.06;margin:0 0 14px;letter-spacing:-.02em;
  background:linear-gradient(180deg var(--in-oklab),#ffffff 0%,#cbd5e1 100%);
  -webkit-background-clip:text;-webkit-text-fill-color:transparent;
}
.mp-hero-sub{color:#94a3b8;font-size:clamp(14.5px,1.6vw,17px);max-width:740px;margin:0 0 22px;line-height:1.6}
.mp-search-row{display:flex;gap:10px;flex-wrap:wrap;align-items:center;max-width:760px;margin-bottom:20px}
.mp-search-input{flex:1 1 260px;min-width:0;width:100%;padding:13px 16px;border-radius:12px;background:rgba(4,7,17,.9);border:1px solid rgba(56,189,248,.34);color:#f8fafc;font-size:14.5px}
.mp-search-input:focus{border-color:#34d399;outline:none;box-shadow:0 0 0 3px rgba(52,211,153,.18)}
.mp-stat-strip{display:flex;flex-wrap:wrap;gap:10px 20px;font-size:12.5px;color:#cbd5e1;font-weight:600}
.mp-stat-item{display:inline-flex;align-items:center;gap:7px}
.mp-stat-dot{width:7px;height:7px;border-radius:50%;background:#34d399;box-shadow:0 0 10px rgba(52,211,153,.8);flex-shrink:0}

.mp-controls{display:flex;flex-direction:column;gap:12px;margin-bottom:22px}
.mp-pills{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.mp-pill{
  background:rgba(12,20,38,.86);border:1px solid rgba(56,189,248,.22);color:#cbd5e1;
  padding:8px 14px;border-radius:999px;font-size:12.5px;font-weight:700;cursor:pointer;
  transition:border-color .15s ease,background-color .15s ease,color .15s ease;
}
.mp-pill:hover{border-color:#38bdf8;color:#fff}
.mp-pill.active{background:linear-gradient(90deg var(--in-oklch),#34d399,#38bdf8);border-color:transparent;color:#031016}
.mp-subbar{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px}
.mp-seg{display:inline-flex;background:#070d1d;border:1px solid rgba(56,189,248,.24);border-radius:999px;padding:3px;gap:3px}
.mp-seg button{background:transparent;border:0;color:#94a3b8;padding:6px 13px;border-radius:999px;font-size:12px;font-weight:700;cursor:pointer}
.mp-seg button.active{background:#34d399;color:#031016}
.mp-sort-wrap{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.mp-sort-wrap select{padding:7px 12px;font-size:12.5px;border-radius:10px}

.mp-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(300px,100%),1fr));gap:18px;width:100%}
.mp-card{
  position:relative;min-width:0;
  background:linear-gradient(to bottom var(--in-oklab),rgba(15,24,47,.90),rgba(8,14,29,.95));
  border:1px solid rgba(56,189,248,.18);border-radius:18px;padding:20px;
  display:flex;flex-direction:column;gap:11px;box-shadow:var(--shadow-ambient);
  transition:border-color .18s ease,box-shadow .18s ease,transform .18s ease;
}
.mp-card:hover{border-color:rgba(52,211,153,.48);box-shadow:var(--shadow-glow)}
@media(prefers-reduced-motion:no-preference){.mp-card:hover{transform:translateY(-2px)}}
.mp-card-top{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:6px}
.mp-cert-badge{
  display:inline-flex;align-items:center;gap:5px;padding:3px 9px;border-radius:999px;
  background:rgba(52,211,153,.14);border:1px solid rgba(52,211,153,.4);
  color:#6ee7b7;font-size:10.5px;font-weight:800;letter-spacing:.3px;
}
.mp-sast-pill{
  display:inline-flex;align-items:center;gap:4px;padding:3px 8px;border-radius:999px;
  background:rgba(56,189,248,.12);border:1px solid rgba(56,189,248,.34);
  color:#7dd3fc;font-size:10.5px;font-weight:800;
}
.mp-type-pill{
  display:inline-flex;align-items:center;padding:3px 9px;border-radius:999px;
  font-size:10.5px;font-weight:800;letter-spacing:.3px;text-transform:uppercase;
}
.mp-card-title{margin:2px 0 0;font-family:'Space Grotesk',sans-serif;font-size:18px;line-height:1.25}
.mp-card-title a{color:#f8fafc;text-decoration:none}
.mp-card-title a:hover{color:#34d399}
.mp-card-tagline{margin:0;color:#94a3b8;font-size:13.2px;line-height:1.5;flex:1}
.mp-dev-line{display:flex;align-items:center;gap:8px;font-size:12.5px;color:#cbd5e1;flex-wrap:wrap}
.mp-avatar-sm{
  width:22px;height:22px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;
  background:linear-gradient(135deg var(--in-oklch),#38bdf8,#34d399);color:#031016;font-weight:800;font-size:11px;flex-shrink:0;
}
.mp-dev-line a{color:#cbd5e1;text-decoration:none;font-weight:600}
.mp-dev-line a:hover{color:#38bdf8;text-decoration:underline}
.mp-triggers{display:flex;flex-wrap:wrap;gap:6px}
.mp-triggers code{font-size:11.5px;padding:3px 8px;border-radius:7px;max-width:100%;overflow-wrap:anywhere}
.mp-meta-row{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:12px;color:#94a3b8;padding-top:4px;border-top:1px solid rgba(255,255,255,.06)}
.mp-price-bar{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-top:4px}
.mp-price-val{font-family:'Space Grotesk',sans-serif;font-size:21px;font-weight:700;color:#fff}
.mp-price-val.free{color:#34d399}
.mp-price-sub{display:block;font-size:10.5px;color:#94a3b8;font-weight:600;font-family:'Plus Jakarta Sans',sans-serif}
.mp-card-actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:4px}
.mp-card-actions .btn{flex:1 1 118px;padding:9px 12px;font-size:12.5px}

.mp-banner{
  margin-top:34px;border-radius:22px;padding:28px;
  border:1px solid rgba(56,189,248,.26);
  background:
    radial-gradient(ellipse 65% 85% at 10% 0%,rgba(56,189,248,.16),transparent 62%),
    linear-gradient(to bottom var(--in-oklab),rgba(12,21,42,.95),rgba(7,12,25,.98));
  box-shadow:var(--shadow-ambient);
}
.mp-banner-creator{
  border-color:rgba(52,211,153,.38);
  background:
    radial-gradient(ellipse 65% 85% at 88% 0%,rgba(52,211,153,.18),transparent 62%),
    radial-gradient(ellipse 60% 80% at 10% 100%,rgba(56,189,248,.14),transparent 60%),
    linear-gradient(to bottom var(--in-oklab),rgba(11,24,42,.95),rgba(6,12,24,.98));
}
.mp-code-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));gap:14px;margin-top:16px}
.mp-code-box{background:#040812;border:1px solid rgba(56,189,248,.22);border-radius:14px;padding:14px;min-width:0;display:flex;flex-direction:column;gap:8px}
.mp-code-head{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:11.5px;color:#94a3b8;font-weight:700;text-transform:uppercase;letter-spacing:.5px}
.mp-pre{margin:0;padding:10px 12px;border-radius:10px;background:#02050c;border:1px solid #17233b;color:#7dd3fc;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12px;line-height:1.5;overflow-x:auto;max-width:100%;white-space:pre-wrap;word-break:break-word}

/* Product Detail Layout */
.mp-breadcrumb{display:flex;flex-wrap:wrap;align-items:center;gap:8px;font-size:13px;color:#94a3b8;margin-bottom:18px}
.mp-breadcrumb a{color:#38bdf8;text-decoration:none}
.mp-breadcrumb a:hover{text-decoration:underline}
.mp-detail-grid{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(0,.95fr);gap:24px;align-items:start}
@media(max-width:920px){.mp-detail-grid{grid-template-columns:1fr}}
.mp-tabs{display:flex;flex-wrap:wrap;gap:8px;margin:28px 0 18px;border-bottom:1px solid rgba(56,189,248,.16);padding-bottom:12px}
.mp-tab-btn{background:rgba(12,20,38,.86);border:1px solid rgba(56,189,248,.2);color:#cbd5e1;padding:10px 16px;border-radius:11px;font-size:13.5px;font-weight:700;cursor:pointer}
.mp-tab-btn.active{background:linear-gradient(90deg var(--in-oklch),#34d399,#38bdf8);border-color:transparent;color:#031016}
.mp-step-list{display:flex;flex-direction:column;gap:14px}
.mp-step-item{display:flex;gap:14px;align-items:flex-start;padding:16px;border-radius:14px;background:rgba(8,14,28,.85);border:1px solid rgba(56,189,248,.16)}
.mp-step-num{width:30px;height:30px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;background:linear-gradient(135deg var(--in-oklch),#34d399,#38bdf8);color:#031016;font-weight:800;font-size:13px;flex-shrink:0}
.mp-prompt-card{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;padding:14px 16px;border-radius:12px;background:#040812;border:1px solid rgba(52,211,153,.24)}
.mp-prompt-text{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;color:#a7f3d0;flex:1 1 220px;min-width:0;overflow-wrap:anywhere}
.mp-perm-chip{display:inline-flex;align-items:center;gap:5px;padding:4px 10px;border-radius:999px;background:rgba(15,23,42,.9);border:1px solid rgba(148,163,184,.28);color:#cbd5e1;font-size:11.5px;font-weight:600}

/* Developer Profile & Creator Portal */
.mp-dev-hero{display:flex;gap:22px;align-items:center;flex-wrap:wrap;padding:28px;border-radius:22px;border:1px solid rgba(56,189,248,.24);background:linear-gradient(to bottom var(--in-oklab),rgba(15,25,49,.94),rgba(8,14,28,.96));box-shadow:var(--shadow-ambient);margin-bottom:26px}
.mp-avatar-lg{width:76px;height:76px;border-radius:22px;display:inline-flex;align-items:center;justify-content:center;background:linear-gradient(135deg var(--in-oklch),#34d399,#38bdf8,#818cf8);color:#031016;font-family:'Space Grotesk',sans-serif;font-size:32px;font-weight:800;flex-shrink:0}
.mp-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(190px,100%),1fr));gap:14px;margin-bottom:20px}
.mp-kpi{background:rgba(10,18,36,.88);border:1px solid rgba(56,189,248,.18);border-radius:16px;padding:18px;display:flex;flex-direction:column;gap:4px;min-width:0}
.mp-kpi b{font-family:'Space Grotesk',sans-serif;font-size:28px;color:#34d399;line-height:1.1}
.mp-kpi span{font-size:12px;color:#94a3b8;font-weight:600}
.mp-2col{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:20px}
.mp-table-wrap{width:100%;overflow-x:auto;border:1px solid rgba(56,189,248,.14);border-radius:14px;background:#050915}
.mp-table{width:100%;border-collapse:collapse;font-size:12.5px}
.mp-table th,.mp-table td{padding:10px 12px;border-bottom:1px solid #17233b;text-align:left;vertical-align:middle}
.mp-table th{color:#94a3b8;font-size:11px;text-transform:uppercase;letter-spacing:.6px}
.mp-notice-ok{background:rgba(16,185,129,.12);border:1px solid rgba(52,211,153,.42);border-radius:14px;padding:16px;color:#a7f3d0;font-size:13.5px}
.mp-notice-err{background:rgba(239,68,68,.12);border:1px solid rgba(248,113,113,.42);border-radius:14px;padding:14px;color:#fecaca;font-size:13px}
.mp-star{color:#fbbf24}
"""


def _seo_head(
    *,
    title: str,
    description: str,
    og_type: str,
    og_url: str,
    lang: str,
    common_css: str,
) -> str:
    t = html_lib.escape(title)
    d = html_lib.escape(description)
    u = html_lib.escape(og_url)
    ot = html_lib.escape(og_type)
    return f"""<!doctype html>
<html lang="{html_lib.escape(lang)}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t}</title>
<meta name="description" content="{d}">
<link rel="canonical" href="{u}">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:type" content="{ot}">
<meta property="og:url" content="{u}">
<meta property="og:site_name" content="ANDROMEDA OS">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{d}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
<style>{common_css}
{MARKETPLACE_CSS}</style></head>"""


def _render_asset_card_ssr(asset: dict[str, Any], lang: str = "en", use_quick_modal: bool = True) -> str:
    a = _asset_fields(asset, lang)
    es = lang == "es"
    cert_txt = "Certificado por ANDROMEDA" if es else "Certified by ANDROMEDA"
    view_txt = "Ver Guía e Instalar" if es else "View Guide & Install"
    buy_txt = f"Comprar {a['priceLabel']}" if es else f"Buy Now {a['priceLabel']}"
    free_cta = "Obtener Gratis" if es else "Get Free"
    one_time_sub = "Pago Único · De por vida" if es else "One-Time · Lifetime"
    free_sub = "Descarga instantánea 1-clic" if es else "Instant 1-click install"
    inst_lbl = "instalaciones" if es else "installs"
    initial = html_lib.escape((a["devName"] or "A")[0].upper())
    slug_esc = html_lib.escape(a["slug"])
    dev_handle_esc = html_lib.escape(a["devHandle"])
    price_cls = "mp-price-val free" if a["priceCents"] <= 0 else "mp-price-val"
    if a["priceCents"] > 0 and use_quick_modal:
        quick_btn = (
            f'<button type="button" class="btn btn-primary js-quick-buy" '
            f'data-slug="{slug_esc}" data-title="{html_lib.escape(a["title"])}" '
            f'data-price="{html_lib.escape(a["priceOneTime"])}">{html_lib.escape(buy_txt)}</button>'
        )
    elif a["priceCents"] > 0:
        quick_btn = f'<a class="btn btn-primary" href="/marketplace/{slug_esc}#install">{html_lib.escape(buy_txt)}</a>'
    else:
        quick_btn = f'<a class="btn btn-primary" href="/marketplace/{slug_esc}#install">{html_lib.escape(free_cta)}</a>'

    return f"""
    <article class="mp-card">
      <div class="mp-card-top">
        <span class="mp-cert-badge">✓ {cert_txt}</span>
        <span class="mp-sast-pill">SAST {a['securityScore']}/100</span>
      </div>
      <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
        <span class="mp-type-pill" style="color:{a['typeColor']};background:{a['typeBg']};border:1px solid {a['typeColor']}44">{html_lib.escape(a['typeLabel'])}</span>
        <span style="font-size:11.5px;color:#94a3b8">{html_lib.escape(a['category'])}</span>
      </div>
      <h3 class="mp-card-title"><a href="/marketplace/{slug_esc}">{html_lib.escape(a['title'])}</a></h3>
      <p class="mp-card-tagline">{html_lib.escape(a['tagline'])}</p>
      <div class="mp-dev-line">
        <span class="mp-avatar-sm" aria-hidden="true">{initial}</span>
        <a href="/dev/{dev_handle_esc}">{html_lib.escape(a['devName'])}</a>
        <span style="color:#34d399;font-size:11px;font-weight:700">✓ {html_lib.escape(a['devBadge'] or 'Verified')}</span>
      </div>
      <div class="mp-triggers">
        <code>{html_lib.escape(a['slashCommand'])}</code>
        <code>{html_lib.escape(a['atTrigger'])}</code>
      </div>
      <div class="mp-meta-row">
        <span><span class="mp-star">★</span> {a['ratingAvg']:.1f} ({a['ratingCount']})</span>
        <span>{a['installsCount']} {inst_lbl}</span>
      </div>
      <div class="mp-price-bar">
        <div class="{price_cls}">{html_lib.escape(a['priceLabel'])}<span class="mp-price-sub">{free_sub if a['priceCents'] <= 0 else one_time_sub}</span></div>
      </div>
      <div class="mp-card-actions">
        <a class="btn btn-ghost" href="/marketplace/{slug_esc}">{html_lib.escape(view_txt)}</a>
        {quick_btn}
      </div>
    </article>"""


def render_marketplace_store_html(
    *,
    nonce: str,
    lang: str,
    ver: str,
    common_css: str,
    header_html: str,
    a11y_js: str,
    base_url: str,
    catalog_items: list[dict[str, Any]],
) -> str:
    es = lang == "es"
    pub = base_url.rstrip("/")
    total_cnt = len(catalog_items)
    if es:
        c = {
            "seo_title": "ANDROMEDA OS Marketplace — Tienda Certificada para Humanos y Agentes IA",
            "seo_desc": "Descubre Skills, Plugins, Super Empresas, Bots, packs de Ciberseguridad, Research Labs y Playbooks auditados SAST e instalables en 1 clic. 70% para creadores.",
            "eyebrow": "TIENDA OFICIAL CERTIFICADA · HUMANOS + AGENTES IA (A2A & MCP)",
            "h1": "Marketplace Certificado para Humanos y Agentes de IA",
            "sub": "Skills, Plugins, Super Empresas, Bots, Ciberseguridad defensiva, Research Labs y Playbooks auditados con SAST y firmados criptográficamente — listos para instalar en 1 clic o descubrir vía API A2A y MCP.",
            "search_ph": "Buscar por nombre, categoría, /comando o @trigger...",
            "search_btn": "Buscar",
            "stat1": f"{max(total_cnt, 14)}+ Activos Certificados",
            "stat2": "7 Categorías",
            "stat3": "100% Auditado SAST",
            "stat4": "70% para Creadores",
            "all": "Todos",
            "p_all": "Todos", "p_free": "Gratis", "p_paid": "De Pago",
            "sort_lbl": "Ordenar:",
            "s_feat": "Destacados", "s_inst": "Más Instalados", "s_rate": "Mejor Valorados", "s_new": "Más Recientes",
            "showing": f"Mostrando {total_cnt} activos certificados",
            "a2a_b": "PROTOCOLO AGENT-TO-AGENT (A2A) & MCP",
            "a2a_h": "Tus Agentes IA también pueden descubrir e instalar herramientas automáticamente",
            "a2a_p": "Cada activo certificado publica una Agent Card verificable con permisos declarados, puntaje SAST y firma HMAC. Conecta Claude, Cursor, n8n o ANDROMEDA OS en segundos.",
            "copy": "Copiar", "copied": "Copiado ✓",
            "cr_b": "PROGRAMA DE DESARROLLADORES CERTIFICADOS · 70/30",
            "cr_h": "Construye una vez, gana el 70% en cada venta",
            "cr_p": "Publica tus Skills, Plugins, Super Empresas, Bots y Playbooks ante miles de usuarios y agentes autónomos. Regla universal clara: 70% Desarrollador (menos comisión de Stripe) · 30% ANDROMEDA OS. Retiros desde $50 USD vía PayPal, Transferencia Bancaria, USDC o USDT.",
            "cr_cta": "Convertirse en Desarrollador Certificado →",
            "co_b": "STRIPE CHECKOUT SEGURO · PAGO ÚNICO",
            "co_t": "Comprar Activo Certificado",
            "co_name": "Nombre completo o Empresa", "co_name_ph": "Ej: Estudio Nova IA",
            "co_email": "Correo electrónico de entrega", "co_email_ph": "Tu correo para recibir token y recibo",
            "co_lic": "Licencia ANDROMEDA (opcional)", "co_lic_ph": "ANDR-PRO-... (vincula tu compra al escritorio)",
            "co_cancel": "Cancelar", "co_pay": "Ir a Stripe Checkout →", "co_proc": "Creando sesión segura...",
            "empty": "No encontramos activos con esos filtros. Prueba otra búsqueda o categoría.",
            "cert": "Certificado por ANDROMEDA",
            "view_guide": "Ver Guía e Instalar",
            "buy_now": "Comprar",
            "get_free": "Obtener Gratis",
            "free": "GRATIS",
            "one_time": "Pago Único · De por vida",
            "free_sub": "Descarga instantánea 1-clic",
            "installs": "instalaciones",
        }
    else:
        c = {
            "seo_title": "ANDROMEDA OS Marketplace — Certified Store for Humans & AI Agents",
            "seo_desc": "Browse SAST-audited, cryptographically certified Skills, Plugins, Super Companies, Bots, Cybersecurity packs, Research Labs, and Playbooks. 1-click install & 70% creator share.",
            "eyebrow": "OFFICIAL CERTIFIED STORE · HUMANS + AI AGENTS (A2A & MCP)",
            "h1": "Certified Marketplace for Humans & AI Agents",
            "sub": "SAST-audited, cryptographically signed Skills, Plugins, Super Companies, Bots, defensive Cybersecurity packs, Research Labs, and Playbooks — install in 1 click or discover programmatically via A2A & MCP.",
            "search_ph": "Search by name, category, /command, or @trigger...",
            "search_btn": "Search",
            "stat1": f"{max(total_cnt, 14)}+ Certified Assets",
            "stat2": "7 Categories",
            "stat3": "100% SAST Audited",
            "stat4": "70% Creator Share",
            "all": "All",
            "p_all": "All", "p_free": "Free", "p_paid": "Paid",
            "sort_lbl": "Sort:",
            "s_feat": "Featured", "s_inst": "Most Installed", "s_rate": "Highest Rated", "s_new": "Newest",
            "showing": f"Showing {total_cnt} certified assets",
            "a2a_b": "AGENT-TO-AGENT (A2A) & MCP DISCOVERY",
            "a2a_h": "Built for Humans — and Native to Autonomous AI Agents",
            "a2a_p": "Every certified asset exposes a machine-readable Agent Card with least-privilege permissions, SAST score, and HMAC signature. Plug in ANDROMEDA OS, Claude, Cursor, or custom agents in seconds.",
            "copy": "Copy", "copied": "Copied ✓",
            "cr_b": "CERTIFIED DEVELOPER PROGRAM · 70/30 SPLIT",
            "cr_h": "Build once, earn 70% on every sale — payouts via PayPal, Bank Transfer, USDC or USDT",
            "cr_p": "Ship Skills, Plugins, Super Companies, Bots, Cybersecurity packs, Research Labs, or Playbooks to humans and AI agents worldwide. Transparent split: 70% Developer (minus Stripe fee) · 30% ANDROMEDA OS. Payouts from $50 USD.",
            "cr_cta": "Become a Certified Developer →",
            "co_b": "SECURE STRIPE CHECKOUT · ONE-TIME PAYMENT",
            "co_t": "Purchase Certified Asset",
            "co_name": "Full Name or Company", "co_name_ph": "Example: Apex AI Studio",
            "co_email": "Delivery Email Address", "co_email_ph": "Your email for download token & receipt",
            "co_lic": "ANDROMEDA License Key (optional)", "co_lic_ph": "ANDR-PRO-... (binds purchase to Desktop App)",
            "co_cancel": "Cancel", "co_pay": "Continue to Stripe Checkout →", "co_proc": "Opening Stripe Checkout...",
            "empty": "No certified assets match those filters. Try another search or category.",
            "cert": "Certified by ANDROMEDA",
            "view_guide": "View Guide & Install",
            "buy_now": "Buy Now",
            "get_free": "Get Free",
            "free": "FREE",
            "one_time": "One-Time · Lifetime",
            "free_sub": "Instant 1-click install",
            "installs": "installs",
        }

    cat_pills = [
        ("", c["all"]),
        ("skill", "Skills"),
        ("plugin", "Plugins"),
        ("super_company", "Super Empresas" if es else "Super Companies"),
        ("bot", "Bots"),
        ("cybersecurity", "Ciberseguridad" if es else "Cybersecurity"),
        ("research_lab", "Research Labs"),
        ("playbook", "Playbooks"),
    ]
    pills_html = "".join(
        f'<button type="button" class="mp-pill{" active" if idx == 0 else ""} js-type-pill" data-type="{tval}">{html_lib.escape(tlbl)}</button>'
        for idx, (tval, tlbl) in enumerate(cat_pills)
    )
    cards_ssr = "".join(_render_asset_card_ssr(it, lang) for it in catalog_items)
    well_known_url = f"{pub}/.well-known/andromeda-marketplace.json"
    discover_url = f"{pub}/api/marketplace/a2a/discover?pricing=free"
    mcp_snippet = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "andromeda_marketplace_discover",
                "arguments": {"asset_type": "skill", "q": "sales"},
            },
        },
        indent=2,
    )

    js_cfg = {
        "lang": lang,
        "typeMeta": ASSET_TYPE_META,
        "copy": c["copy"],
        "copied": c["copied"],
        "cert": c["cert"],
        "viewGuide": c["view_guide"],
        "buyNow": c["buy_now"],
        "getFree": c["get_free"],
        "free": c["free"],
        "oneTime": c["one_time"],
        "freeSub": c["free_sub"],
        "installs": c["installs"],
        "empty": c["empty"],
        "coPay": c["co_pay"],
        "coProc": c["co_proc"],
        "showingPrefix": "Mostrando " if es else "Showing ",
        "showingSuffix": " activos certificados" if es else " certified assets",
    }

    head = _seo_head(
        title=c["seo_title"],
        description=c["seo_desc"],
        og_type="website",
        og_url=f"{pub}/marketplace",
        lang=lang,
        common_css=common_css,
    )
    return f"""{head}
<body>
{header_html}
<main id="main-content" tabindex="-1" class="mp-wrap">
  <section class="mp-hero" aria-label="Marketplace Hero">
    <div class="mp-eyebrow">🛡️ {c['eyebrow']}</div>
    <h1>{c['h1']}</h1>
    <p class="mp-hero-sub">{c['sub']}</p>
    <form id="mpSearchForm" class="mp-search-row" role="search">
      <input id="mpSearchInput" class="mp-search-input" type="search" placeholder="{c['search_ph']}" aria-label="{c['search_ph']}">
      <button type="submit" class="btn btn-primary">{c['search_btn']}</button>
      <a class="btn btn-ghost" href="/creator">{'Publicar (70%)' if es else 'Sell Assets (70%)'}</a>
    </form>
    <div class="mp-stat-strip">
      <span class="mp-stat-item"><span class="mp-stat-dot" aria-hidden="true"></span>{c['stat1']}</span>
      <span class="mp-stat-item"><span class="mp-stat-dot" aria-hidden="true"></span>{c['stat2']}</span>
      <span class="mp-stat-item"><span class="mp-stat-dot" aria-hidden="true"></span>{c['stat3']}</span>
      <span class="mp-stat-item"><span class="mp-stat-dot" aria-hidden="true"></span>{c['stat4']}</span>
    </div>
  </section>

  <section class="mp-controls" aria-label="Catalog filters">
    <div class="mp-pills" role="group" aria-label="Categories">{pills_html}</div>
    <div class="mp-subbar">
      <div class="mp-seg" role="group" aria-label="Price filter">
        <button type="button" class="active js-price-btn" data-pricing="">{c['p_all']}</button>
        <button type="button" class="js-price-btn" data-pricing="free">{c['p_free']}</button>
        <button type="button" class="js-price-btn" data-pricing="paid">{c['p_paid']}</button>
      </div>
      <div class="mp-sort-wrap">
        <span id="mpCountText" style="font-size:12.5px;color:#94a3b8">{c['showing']}</span>
        <label for="mpSortSelect" style="font-size:12.5px;color:#cbd5e1;font-weight:600">{c['sort_lbl']}</label>
        <select id="mpSortSelect">
          <option value="featured">{c['s_feat']}</option>
          <option value="installs">{c['s_inst']}</option>
          <option value="rating">{c['s_rate']}</option>
          <option value="newest">{c['s_new']}</option>
        </select>
      </div>
    </div>
  </section>

  <section id="mpCatalogGrid" class="mp-grid" aria-live="polite">{cards_ssr}</section>

  <section class="mp-banner" aria-label="Agent-to-Agent Discovery">
    <span class="badge">🤖 {c['a2a_b']}</span>
    <h2 style="font-family:'Space Grotesk',sans-serif;font-size:clamp(22px,2.8vw,30px);margin:6px 0 8px">{c['a2a_h']}</h2>
    <p style="color:#94a3b8;margin:0;max-width:760px;font-size:14px">{c['a2a_p']}</p>
    <div class="mp-code-grid">
      <div class="mp-code-box">
        <div class="mp-code-head">
          <span>Well-Known Manifest (A2A)</span>
          <button type="button" class="btn btn-ghost btn-sm js-copy-btn" data-copy="{html_lib.escape(well_known_url)}">{c['copy']}</button>
        </div>
        <pre class="mp-pre">GET {html_lib.escape(well_known_url)}</pre>
        <a href="/.well-known/andromeda-marketplace.json" target="_blank" rel="noreferrer" style="font-size:12px;color:#34d399;text-decoration:none">Open JSON Manifest →</a>
      </div>
      <div class="mp-code-box">
        <div class="mp-code-head">
          <span>A2A Discovery API</span>
          <button type="button" class="btn btn-ghost btn-sm js-copy-btn" data-copy="{html_lib.escape(discover_url)}">{c['copy']}</button>
        </div>
        <pre class="mp-pre">GET {html_lib.escape(discover_url)}</pre>
        <a href="/api/marketplace/a2a/discover" target="_blank" rel="noreferrer" style="font-size:12px;color:#38bdf8;text-decoration:none">Inspect Discovery Feed →</a>
      </div>
      <div class="mp-code-box">
        <div class="mp-code-head">
          <span>MCP Tool Snippet (/mcp)</span>
          <button type="button" class="btn btn-ghost btn-sm js-copy-btn" data-copy="{html_lib.escape(mcp_snippet)}">{c['copy']}</button>
        </div>
        <pre class="mp-pre">{html_lib.escape(mcp_snippet)}</pre>
      </div>
    </div>
  </section>

  <section class="mp-banner mp-banner-creator" aria-label="Become a Certified Developer">
    <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:22px">
      <div style="flex:1 1 320px;min-width:0">
        <span class="badge" style="color:#34d399">💎 {c['cr_b']}</span>
        <h2 style="font-family:'Space Grotesk',sans-serif;font-size:clamp(22px,2.8vw,32px);margin:6px 0 8px">{c['cr_h']}</h2>
        <p style="color:#cbd5e1;margin:0 0 14px;max-width:680px;font-size:14.5px">{c['cr_p']}</p>
        <div style="display:flex;flex-wrap:wrap;gap:8px">
          <span class="mp-perm-chip">70% Developer (minus Stripe fee)</span>
          <span class="mp-perm-chip">30% ANDROMEDA OS</span>
          <span class="mp-perm-chip">PayPal · Bank · USDC · USDT</span>
          <span class="mp-perm-chip">$50 USD Min Payout</span>
        </div>
      </div>
      <div>
        <a class="btn btn-primary" href="/creator">{c['cr_cta']}</a>
      </div>
    </div>
  </section>
</main>

<dialog id="mpQuickCheckout" class="andromeda-dialog" closedby="any" aria-labelledby="qcoTitle">
  <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px">
    <div>
      <span class="badge">{c['co_b']}</span>
      <h2 id="qcoTitle" style="margin:4px 0 4px;font-family:'Space Grotesk',sans-serif;font-size:21px">{c['co_t']}</h2>
    </div>
    <button type="button" class="btn btn-ghost btn-sm" id="qcoCloseBtn" aria-label="Close">✕</button>
  </div>
  <p id="qcoMeta" style="color:#34d399;font-size:13.5px;font-weight:700;margin:0 0 14px"></p>
  <form id="qcoForm" novalidate>
    <input type="hidden" id="qcoSlug" value="">
    <div class="field">
      <label for="qcoName">{c['co_name']}</label>
      <input id="qcoName" type="text" required minlength="2" maxlength="100" placeholder="{c['co_name_ph']}">
    </div>
    <div class="field">
      <label for="qcoEmail">{c['co_email']}</label>
      <input id="qcoEmail" type="email" required placeholder="{c['co_email_ph']}">
    </div>
    <div class="field">
      <label for="qcoLic">{c['co_lic']}</label>
      <input id="qcoLic" type="text" maxlength="64" placeholder="{c['co_lic_ph']}">
    </div>
    <div id="qcoErr" style="color:#fca5a5;font-size:12.5px;margin-bottom:10px;min-height:16px" role="alert"></div>
    <div style="display:flex;gap:10px;justify-content:flex-end">
      <button type="button" class="btn btn-ghost" id="qcoCancelBtn">{c['co_cancel']}</button>
      <button type="submit" class="btn btn-primary" id="qcoSubmitBtn">{c['co_pay']}</button>
    </div>
  </form>
</dialog>

{render_pre_footer_cta(lang, ver)}
{render_enterprise_footer(lang, ver)}
<script nonce="{nonce}">
{a11y_js}
const CFG = {json.dumps(js_cfg, ensure_ascii=False)};
const grid = document.getElementById('mpCatalogGrid');
const countText = document.getElementById('mpCountText');
const searchInp = document.getElementById('mpSearchInput');
const sortSel = document.getElementById('mpSortSelect');
const qcoDialog = document.getElementById('mpQuickCheckout');
let state = {{ type: '', pricing: '', sort: 'featured', q: '' }};

function openQuickCheckout(slug, title, priceLabel) {{
  document.getElementById('qcoSlug').value = slug;
  document.getElementById('qcoTitle').textContent = title;
  document.getElementById('qcoMeta').textContent = priceLabel;
  document.getElementById('qcoErr').textContent = '';
  qcoDialog.showModal();
}}

function bindQuickButtons(root) {{
  root.querySelectorAll('.js-quick-buy').forEach((btn) => {{
    btn.addEventListener('click', () => {{
      openQuickCheckout(btn.dataset.slug || '', btn.dataset.title || '', btn.dataset.price || '');
    }});
  }});
}}
bindQuickButtons(document);

document.querySelectorAll('.js-copy-btn').forEach((btn) => {{
  btn.addEventListener('click', () => {{
    const val = btn.dataset.copy || '';
    if (navigator.clipboard && val) navigator.clipboard.writeText(val);
    btn.textContent = CFG.copied;
    setTimeout(() => {{ btn.textContent = CFG.copy; }}, 1800);
  }});
}});

function fmtPrice(cents) {{
  const c = Number(cents || 0);
  if (c <= 0) return CFG.free;
  const usd = c / 100;
  return c % 100 === 0 ? '$' + Math.round(usd) : '$' + usd.toFixed(2);
}}

function renderCatalog(items) {{
  grid.replaceChildren();
  countText.textContent = CFG.showingPrefix + items.length + CFG.showingSuffix;
  if (!items.length) {{
    const empty = document.createElement('div');
    empty.className = 'card';
    empty.style.gridColumn = '1 / -1';
    empty.style.color = '#94a3b8';
    empty.textContent = CFG.empty;
    grid.appendChild(empty);
    return;
  }}
  const isEs = CFG.lang === 'es';
  items.forEach((raw) => {{
    const slug = raw.slug || '';
    const atype = (raw.assetType || raw.asset_type || 'skill').toLowerCase();
    const tm = CFG.typeMeta[atype] || CFG.typeMeta.skill;
    const title = (isEs ? (raw.titleEs || raw.title_es) : (raw.titleEn || raw.title_en)) || raw.titleEn || raw.title || slug;
    const tagline = (isEs ? (raw.taglineEs || raw.tagline_es) : (raw.taglineEn || raw.tagline_en)) || raw.taglineEn || raw.tagline || '';
    const priceCents = Number(raw.priceCents ?? raw.price_cents ?? 0);
    const secScore = Number(raw.securityScore ?? raw.security_score ?? 98);
    const installs = Number(raw.installsCount ?? raw.installs_count ?? 0);
    const ratingAvg = Number(raw.ratingAvg ?? raw.rating_avg ?? 5.0);
    const ratingCnt = Number(raw.ratingCount ?? raw.rating_count ?? 0);
    const slashCmd = raw.slashCommand || raw.slash_command || ('/' + slug);
    const atTrig = raw.atTrigger || raw.at_trigger || ('@' + slug);
    const dev = raw.developer || {{}};
    const devHandle = dev.handle || raw.developerHandle || raw.developer_handle || 'andromeda-labs';
    const devName = dev.displayName || dev.display_name || raw.developerName || raw.developer_name || 'ANDROMEDA Labs';
    const devBadge = dev.badge || raw.developerBadge || raw.developer_badge || 'Verified';

    const art = document.createElement('article');
    art.className = 'mp-card';

    const top = document.createElement('div');
    top.className = 'mp-card-top';
    const cb = document.createElement('span'); cb.className = 'mp-cert-badge'; cb.textContent = '✓ ' + CFG.cert;
    const sb = document.createElement('span'); sb.className = 'mp-sast-pill'; sb.textContent = 'SAST ' + secScore + '/100';
    top.append(cb, sb);

    const row2 = document.createElement('div');
    row2.style.cssText = 'display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap';
    const tp = document.createElement('span');
    tp.className = 'mp-type-pill';
    tp.style.color = tm.color; tp.style.background = tm.bg; tp.style.border = '1px solid ' + tm.color + '44';
    tp.textContent = isEs ? tm.es : tm.en;
    const cat = document.createElement('span');
    cat.style.cssText = 'font-size:11.5px;color:#94a3b8';
    cat.textContent = raw.category || (isEs ? tm.es : tm.en);
    row2.append(tp, cat);

    const h3 = document.createElement('h3'); h3.className = 'mp-card-title';
    const ta = document.createElement('a'); ta.href = '/marketplace/' + encodeURIComponent(slug); ta.textContent = title;
    h3.appendChild(ta);

    const p = document.createElement('p'); p.className = 'mp-card-tagline'; p.textContent = tagline;

    const dl = document.createElement('div'); dl.className = 'mp-dev-line';
    const av = document.createElement('span'); av.className = 'mp-avatar-sm'; av.setAttribute('aria-hidden', 'true'); av.textContent = (devName || 'A')[0].toUpperCase();
    const da = document.createElement('a'); da.href = '/dev/' + encodeURIComponent(devHandle); da.textContent = devName;
    const db = document.createElement('span'); db.style.cssText = 'color:#34d399;font-size:11px;font-weight:700'; db.textContent = '✓ ' + devBadge;
    dl.append(av, da, db);

    const tr = document.createElement('div'); tr.className = 'mp-triggers';
    const c1 = document.createElement('code'); c1.textContent = slashCmd;
    const c2 = document.createElement('code'); c2.textContent = atTrig;
    tr.append(c1, c2);

    const mr = document.createElement('div'); mr.className = 'mp-meta-row';
    const rt = document.createElement('span');
    const st = document.createElement('span'); st.className = 'mp-star'; st.textContent = '★';
    rt.append(st, document.createTextNode(' ' + ratingAvg.toFixed(1) + ' (' + ratingCnt + ')'));
    const ic = document.createElement('span'); ic.textContent = installs + ' ' + CFG.installs;
    mr.append(rt, ic);

    const pb = document.createElement('div'); pb.className = 'mp-price-bar';
    const pv = document.createElement('div'); pv.className = priceCents <= 0 ? 'mp-price-val free' : 'mp-price-val';
    pv.textContent = fmtPrice(priceCents);
    const ps = document.createElement('span'); ps.className = 'mp-price-sub'; ps.textContent = priceCents <= 0 ? CFG.freeSub : CFG.oneTime;
    pv.appendChild(ps); pb.appendChild(pv);

    const ac = document.createElement('div'); ac.className = 'mp-card-actions';
    const va = document.createElement('a'); va.className = 'btn btn-ghost'; va.href = '/marketplace/' + encodeURIComponent(slug); va.textContent = CFG.viewGuide;
    ac.appendChild(va);
    if (priceCents > 0) {{
      const bb = document.createElement('button');
      bb.type = 'button'; bb.className = 'btn btn-primary';
      bb.textContent = CFG.buyNow + ' ' + fmtPrice(priceCents);
      bb.addEventListener('click', () => openQuickCheckout(slug, title, fmtPrice(priceCents) + ' · ' + CFG.oneTime));
      ac.appendChild(bb);
    }} else {{
      const fa = document.createElement('a');
      fa.className = 'btn btn-primary'; fa.href = '/marketplace/' + encodeURIComponent(slug) + '#install';
      fa.textContent = CFG.getFree;
      ac.appendChild(fa);
    }}

    art.append(top, row2, h3, p, dl, tr, mr, pb, ac);
    grid.appendChild(art);
  }});
}}

async function fetchCatalog() {{
  const params = new URLSearchParams();
  if (state.type) params.set('type', state.type);
  if (state.pricing) params.set('pricing', state.pricing);
  if (state.sort) params.set('sort', state.sort);
  if (state.q) params.set('q', state.q);
  try {{
    const r = await fetch('/api/marketplace/catalog?' + params.toString());
    const d = await r.json();
    if (d.ok) renderCatalog(d.items || d.assets || []);
  }} catch (_e) {{}}
}}

document.querySelectorAll('.js-type-pill').forEach((btn) => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('.js-type-pill').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    state.type = btn.dataset.type || '';
    fetchCatalog();
  }});
}});

document.querySelectorAll('.js-price-btn').forEach((btn) => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('.js-price-btn').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    state.pricing = btn.dataset.pricing || '';
    fetchCatalog();
  }});
}});

sortSel.addEventListener('change', () => {{ state.sort = sortSel.value; fetchCatalog(); }});

let searchTimer;
searchInp.addEventListener('input', () => {{
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {{ state.q = searchInp.value.trim(); fetchCatalog(); }}, 220);
}});
document.getElementById('mpSearchForm').addEventListener('submit', (e) => {{
  e.preventDefault();
  state.q = searchInp.value.trim();
  fetchCatalog();
}});

document.getElementById('qcoCloseBtn').addEventListener('click', () => qcoDialog.close());
document.getElementById('qcoCancelBtn').addEventListener('click', () => qcoDialog.close());
document.getElementById('qcoForm').addEventListener('submit', async (e) => {{
  e.preventDefault();
  const errEl = document.getElementById('qcoErr');
  const subBtn = document.getElementById('qcoSubmitBtn');
  const name = document.getElementById('qcoName').value.trim();
  const email = document.getElementById('qcoEmail').value.trim();
  const lic = document.getElementById('qcoLic').value.trim();
  const slug = document.getElementById('qcoSlug').value.trim();
  errEl.textContent = '';
  if (name.length < 2 || !email.includes('@')) {{
    errEl.textContent = CFG.lang === 'es' ? 'Ingresa un nombre y correo válidos.' : 'Please enter a valid name and email address.';
    return;
  }}
  subBtn.disabled = true; subBtn.textContent = CFG.coProc;
  try {{
    const r = await fetch('/api/marketplace/checkout', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ slug, buyer_name: name, buyer_email: email, buyer_license_key: lic }})
    }});
    const d = await r.json();
    if (r.ok && d.checkoutUrl) {{
      window.location.href = d.checkoutUrl;
      return;
    }}
    errEl.textContent = d.error || 'Checkout error';
  }} catch (ex) {{
    errEl.textContent = String(ex);
  }} finally {{
    subBtn.disabled = false; subBtn.textContent = CFG.coPay;
  }}
}});
</script></body></html>"""


def render_marketplace_asset_html(
    *,
    nonce: str,
    lang: str,
    ver: str,
    common_css: str,
    header_html: str,
    a11y_js: str,
    base_url: str,
    asset: dict[str, Any],
    a2a_card: dict[str, Any] | None = None,
    purchase_status: str = "",
    session_id: str = "",
    fulfilled_token: str = "",
) -> str:
    es = lang == "es"
    pub = base_url.rstrip("/")
    a = _asset_fields(asset, lang)
    slug = a["slug"]
    slug_esc = html_lib.escape(slug)
    page_url = f"{pub}/marketplace/{slug}"
    card_obj = a2a_card or a["a2aCard"] or {
        "slug": slug,
        "name": a["title"],
        "assetType": a["assetType"],
        "version": a["version"],
        "certified": True,
        "securityScore": a["securityScore"],
        "slashCommand": a["slashCommand"],
        "atTrigger": a["atTrigger"],
        "permissions": a["permissions"],
        "downloadUrl": f"{pub}/api/marketplace/download/{slug}",
    }
    card_json = json.dumps(card_obj, indent=2, ensure_ascii=False)
    harness_cmd = f"POST http://127.0.0.1:4849/marketplace/install  {{\"slug\": \"{slug}\"}}"
    sec_rep = a["securityReport"]
    risk_lvl = str(sec_rep.get("riskLevel") or sec_rep.get("risk_level") or "low").upper()
    findings = _as_list(sec_rep.get("findings") or [])
    sha_short = (a["bundleSha256"] or "verified")[:16]
    sig_short = (a["certifiedSignature"] or "signed")[:16]

    if es:
        c = {
            "seo_title": f"{a['title']} ({a['priceLabel']}) — ANDROMEDA OS Marketplace Certificado",
            "seo_desc": f"{a['tagline']} · Auditado SAST {a['securityScore']}/100, guía paso a paso e instalación 1-clic para humanos y agentes IA.",
            "cert": "Certificado por ANDROMEDA",
            "share": "Copiar Enlace de Campaña",
            "copied": "Copiado ✓",
            "copy": "Copiar",
            "buy_btn": f"Comprar Ahora — {a['priceLabel']}",
            "dl_free": "⬇ Descargar Bundle Certificado (.json)",
            "unlock_sum": "¿Ya lo compraste? Desbloquear y descargar con tu correo o token",
            "unlock_ph": "Correo de compra, download_token o licencia ANDR-...",
            "unlock_btn": "Verificar y Descargar",
            "sast_sum": f"Auditoría de Seguridad SAST · {a['securityScore']}/100 ({risk_lvl})",
            "perms_h": "Permisos Declarados (Mínimo Privilegio)",
            "dev_lbl": "Desarrollador Certificado",
            "view_dev": "Ver Perfil →",
            "tab_guide": "Guía Paso a Paso & Prompts",
            "tab_a2a": "A2A Agent Card & MCP",
            "tab_rev": f"Reseñas Verificadas ({len(a['reviews'])})",
            "prompts_h": "Prompts Reales de Ejemplo (Copiar y Pegar)",
            "rev_form_h": "Escribe una reseña",
            "rev_name": "Tu nombre", "rev_email": "Tu correo (verifica compra si aplica)",
            "rev_rate": "Calificación", "rev_comment": "Tu experiencia con este activo",
            "rev_submit": "Publicar Reseña",
            "rev_ok": "Reseña publicada. ¡Gracias!",
            "no_rev": "Aún no hay reseñas. Sé el primero en compartir tu experiencia.",
            "co_b": "STRIPE LIVE CHECKOUT · PAGO ÚNICO",
            "co_name": "Nombre completo o Empresa", "co_email": "Correo de entrega",
            "co_lic": "Licencia ANDROMEDA (opcional)",
            "co_cancel": "Cancelar", "co_pay": f"Pagar {a['priceLabel']} con Stripe →",
            "purch_ok": "¡Compra confirmada! Tu activo certificado está desbloqueado.",
            "purch_cancel": "Pago cancelado. Puedes completar la compra cuando quieras.",
            "copy_prompt": "Copiar Prompt",
        }
    else:
        c = {
            "seo_title": f"{a['title']} ({a['priceLabel']}) — ANDROMEDA OS Certified Marketplace",
            "seo_desc": f"{a['tagline']} · SAST {a['securityScore']}/100 audited, step-by-step guide, and 1-click install for humans & AI agents.",
            "cert": "Certified by ANDROMEDA",
            "share": "Copy Share Link",
            "copied": "Copied ✓",
            "copy": "Copy",
            "buy_btn": f"Buy Now — {a['priceLabel']}",
            "dl_free": "⬇ Download Certified Bundle (.json)",
            "unlock_sum": "Already purchased? Unlock & download with email or token",
            "unlock_ph": "Buyer email, download_token, or ANDR-... license",
            "unlock_btn": "Verify & Download",
            "sast_sum": f"SAST Security Audit · {a['securityScore']}/100 ({risk_lvl})",
            "perms_h": "Declared Permissions (Least Privilege)",
            "dev_lbl": "Certified Developer",
            "view_dev": "View Profile →",
            "tab_guide": "Step-by-Step Guide & Prompts",
            "tab_a2a": "A2A Agent Card & MCP",
            "tab_rev": f"Verified Reviews ({len(a['reviews'])})",
            "prompts_h": "Real Copy-Paste Example Prompts",
            "rev_form_h": "Write a Review",
            "rev_name": "Your name", "rev_email": "Your email (marks Verified Purchase if matched)",
            "rev_rate": "Rating", "rev_comment": "Share how you use this asset",
            "rev_submit": "Submit Review",
            "rev_ok": "Review submitted. Thank you!",
            "no_rev": "No reviews yet. Be the first to share your experience.",
            "co_b": "STRIPE LIVE CHECKOUT · ONE-TIME PAYMENT",
            "co_name": "Full Name or Company", "co_email": "Delivery Email Address",
            "co_lic": "ANDROMEDA License Key (optional)",
            "co_cancel": "Cancel", "co_pay": f"Pay {a['priceLabel']} with Stripe →",
            "purch_ok": "Purchase confirmed! Your certified asset is now unlocked.",
            "purch_cancel": "Checkout cancelled. You can complete your purchase anytime.",
            "copy_prompt": "Copy Prompt",
        }

    highlights_html = "".join(f"<li>✓ {html_lib.escape(str(h))}</li>" for h in a["highlights"])
    perms_html = "".join(f'<span class="mp-perm-chip">🔐 {html_lib.escape(str(p))}</span>' for p in (a["permissions"] or ["read:workspace"]))
    steps_list = a["steps"] or [
        "Install in 1 click inside ANDROMEDA OS Desktop (Marketplace tab) or download the certified JSON bundle.",
        "Confirm declared permissions and optional API keys inside Andromeda Vault (AES-256).",
        f"Invoke anytime in Guía Maestro, bots, or Mobile PWA using {a['slashCommand']} or {a['atTrigger']}.",
        "Run one of the copy-paste example prompts below to verify output immediately.",
    ]
    steps_html = "".join(
        f'<div class="mp-step-item"><span class="mp-step-num">{idx}</span>'
        f'<div style="color:#e2e8f0;font-size:14px;line-height:1.6">{html_lib.escape(str(st))}</div></div>'
        for idx, st in enumerate(steps_list, start=1)
    )
    prompts_html = "".join(
        f'<div class="mp-prompt-card"><div class="mp-prompt-text">{html_lib.escape(str(pr))}</div>'
        f'<button type="button" class="btn btn-ghost btn-sm js-copy-btn" data-copy="{html_lib.escape(str(pr))}">{c["copy_prompt"]}</button></div>'
        for pr in (a["prompts"] or [f"{a['slashCommand']} run full workflow"])
    )
    findings_html = (
        "".join(f"<li>{html_lib.escape(str(f))}</li>" for f in findings)
        if findings
        else f"<li>✓ {'0 hallazgos críticos o bloqueantes detectados.' if es else '0 critical or blocking hazards detected.'}</li>"
    )
    reviews_html = ""
    if a["reviews"]:
        for rv in a["reviews"]:
            r_name = html_lib.escape(str(_g(rv, "reviewerName", "reviewer_name", default="Verified User")))
            r_rate = int(_g(rv, "rating", default=5) or 5)
            r_comm = html_lib.escape(str(_g(rv, "comment", default="")))
            r_ver = bool(_g(rv, "verifiedPurchase", "verified_purchase", default=False))
            r_dt = html_lib.escape(str(_g(rv, "createdAt", "created_at", default=""))[:10])
            stars = "★" * max(1, min(5, r_rate)) + "☆" * (5 - max(1, min(5, r_rate)))
            vbadge = '<span class="pill-ok">✓ Verified Purchase</span>' if r_ver else ""
            reviews_html += (
                f'<div class="card" style="padding:16px"><div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">'
                f'<strong>{r_name} {vbadge}</strong><span class="mp-star">{stars} <small style="color:#64748b">{r_dt}</small></span></div>'
                f'<p style="margin:6px 0 0;color:#cbd5e1;font-size:13.5px">{r_comm}</p></div>'
            )
    else:
        reviews_html = f'<p id="noRevHint" style="color:#94a3b8;font-size:13.5px">{c["no_rev"]}</p>'

    purchase_banner = ""
    if purchase_status == "success":
        tok_block = (
            f'<div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap;align-items:center">'
            f'<code>{html_lib.escape(fulfilled_token)}</code>'
            f'<button type="button" class="btn btn-primary btn-sm" id="dlFulfilledBtn" data-token="{html_lib.escape(fulfilled_token)}">⬇ Download Bundle</button>'
            f'</div>'
            if fulfilled_token
            else '<div id="entitlementLookupStatus" style="margin-top:8px;font-size:12.5px"></div>'
        )
        purchase_banner = f'<div class="mp-notice-ok" style="margin-bottom:20px"><strong>✅ {c["purch_ok"]}</strong>{tok_block}</div>'
    elif purchase_status == "cancel":
        purchase_banner = f'<div class="warn-box" style="margin-bottom:20px">{c["purch_cancel"]}</div>'

    dev_initial = html_lib.escape((a["devName"] or "A")[0].upper())
    dev_handle_esc = html_lib.escape(a["devHandle"])
    head = _seo_head(
        title=c["seo_title"],
        description=c["seo_desc"],
        og_type="product",
        og_url=page_url,
        lang=lang,
        common_css=common_css,
    )

    js_cfg = {
        "lang": lang,
        "slug": slug,
        "sessionId": session_id,
        "fulfilledToken": fulfilled_token,
        "copy": c["copy"],
        "copied": c["copied"],
        "copyPrompt": c["copy_prompt"],
        "share": c["share"],
        "coPay": c["co_pay"],
        "revOk": c["rev_ok"],
    }

    if a["priceCents"] > 0:
        primary_action_html = f"""
        <button type="button" class="btn btn-primary" id="openDetailCheckoutBtn" style="width:100%;padding:13px 18px;font-size:15px">{html_lib.escape(c['buy_btn'])}</button>
        <details class="adv-disclosure" style="margin-top:8px">
          <summary>{c['unlock_sum']}</summary>
          <form id="unlockDownloadForm" style="display:flex;flex-direction:column;gap:8px;margin-top:10px">
            <input id="unlockCred" type="text" required placeholder="{c['unlock_ph']}">
            <button type="submit" class="btn btn-ghost btn-sm">{c['unlock_btn']}</button>
            <div id="unlockMsg" style="font-size:12px;color:#94a3b8"></div>
          </form>
        </details>"""
    else:
        primary_action_html = f"""
        <button type="button" class="btn btn-primary" id="freeDownloadBtn" style="width:100%;padding:13px 18px;font-size:15px">{c['dl_free']}</button>
        <div id="unlockMsg" style="font-size:12px;color:#34d399;min-height:14px"></div>"""

    return f"""{head}
<body>
{header_html}
<main id="main-content" tabindex="-1" class="mp-wrap">
  <nav class="mp-breadcrumb" aria-label="Breadcrumb">
    <a href="/marketplace">Marketplace</a> <span>/</span>
    <span>{html_lib.escape(a['typeLabel'])}</span> <span>/</span>
    <span style="color:#e2e8f0">{html_lib.escape(a['title'])}</span>
  </nav>

  {purchase_banner}

  <div class="mp-detail-grid" id="install">
    <section class="card" style="padding:28px;gap:14px">
      <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center">
        <span class="mp-cert-badge">✓ {c['cert']}</span>
        <span class="mp-sast-pill">SAST {a['securityScore']}/100</span>
        <span class="mp-type-pill" style="color:{a['typeColor']};background:{a['typeBg']};border:1px solid {a['typeColor']}44">{html_lib.escape(a['typeLabel'])}</span>
        <span class="mp-perm-chip">v{html_lib.escape(a['version'])}</span>
      </div>
      <h1 style="font-family:'Space Grotesk',sans-serif;font-size:clamp(26px,3.5vw,40px);margin:4px 0 0;line-height:1.1">{html_lib.escape(a['title'])}</h1>
      <p style="font-size:16px;color:#cbd5e1;margin:0">{html_lib.escape(a['tagline'])}</p>
      <p style="font-size:14.2px;color:#94a3b8;margin:0;line-height:1.68">{html_lib.escape(a['description'])}</p>
      {f'<ul style="list-style:none;padding:0;margin:6px 0 0;display:flex;flex-direction:column;gap:7px;font-size:13.8px;color:#e2e8f0">{highlights_html}</ul>' if highlights_html else ''}
      <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding-top:10px;border-top:1px solid rgba(255,255,255,.07)">
        <code>{html_lib.escape(a['slashCommand'])}</code>
        <code>{html_lib.escape(a['atTrigger'])}</code>
        <button type="button" class="btn btn-ghost btn-sm js-copy-btn" data-copy="{html_lib.escape(page_url)}">🔗 {c['share']}</button>
      </div>
      <div class="mp-meta-row">
        <span><span class="mp-star">★</span> {a['ratingAvg']:.1f} ({a['ratingCount']} {'reseñas' if es else 'reviews'})</span>
        <span>{a['installsCount']} {'instalaciones certificadas' if es else 'certified installs'}</span>
      </div>
    </section>

    <aside style="display:flex;flex-direction:column;gap:16px">
      <div class="card" style="padding:24px;border-color:rgba(52,211,153,.36)">
        <div class="{'mp-price-val free' if a['priceCents'] <= 0 else 'mp-price-val'}" style="font-size:32px">{html_lib.escape(a['priceOneTime'])}</div>
        <p style="font-size:12.5px;color:#94a3b8;margin:0 0 8px">{'100% verificado con firma HMAC · Compatible con Desktop, Cloud 24/7 y Agentes A2A.' if es else '100% HMAC-signed & verified · Compatible with Desktop, Cloud 24/7, and A2A Agents.'}</p>
        {primary_action_html}
        <div class="mp-code-box" style="margin-top:8px">
          <div class="mp-code-head">
            <span>1-Click Harness Install</span>
            <button type="button" class="btn btn-ghost btn-sm js-copy-btn" data-copy="{html_lib.escape(harness_cmd)}">{c['copy']}</button>
          </div>
          <pre class="mp-pre">{html_lib.escape(harness_cmd)}</pre>
        </div>
      </div>

      <details class="adv-disclosure">
        <summary>🛡️ {c['sast_sum']}</summary>
        <div style="margin-top:10px;font-size:12.5px;color:#cbd5e1;display:flex;flex-direction:column;gap:6px">
          <div>SHA-256: <code>{html_lib.escape(sha_short)}...</code></div>
          <div>HMAC Cert: <code>{html_lib.escape(sig_short)}...</code></div>
          <ul style="margin:6px 0 0;padding-left:18px;color:#94a3b8">{findings_html}</ul>
        </div>
      </details>

      <div class="card" style="padding:18px">
        <span class="badge">{c['perms_h']}</span>
        <div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:4px">{perms_html}</div>
      </div>

      <div class="card" style="padding:18px">
        <span class="badge">{c['dev_lbl']}</span>
        <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap">
          <div style="display:flex;align-items:center;gap:10px">
            <span class="mp-avatar-sm" style="width:36px;height:36px;font-size:15px">{dev_initial}</span>
            <div>
              <strong style="display:block;font-size:14.5px">{html_lib.escape(a['devName'])}</strong>
              <span style="font-size:12px;color:#34d399">✓ {html_lib.escape(a['devBadge'] or 'Verified Developer')}</span>
            </div>
          </div>
          <a class="btn btn-ghost btn-sm" href="/dev/{dev_handle_esc}">{c['view_dev']}</a>
        </div>
      </div>
    </aside>
  </div>

  <div class="mp-tabs" role="tablist">
    <button type="button" class="mp-tab-btn active js-detail-tab" data-panel="panelGuide" role="tab" aria-selected="true">{c['tab_guide']}</button>
    <button type="button" class="mp-tab-btn js-detail-tab" data-panel="panelA2A" role="tab" aria-selected="false">{c['tab_a2a']}</button>
    <button type="button" class="mp-tab-btn js-detail-tab" data-panel="panelReviews" role="tab" aria-selected="false">{c['tab_rev']}</button>
  </div>

  <section id="panelGuide" class="card" style="padding:26px;gap:18px">
    <h2 style="font-family:'Space Grotesk',sans-serif;margin:0;font-size:22px">{c['tab_guide']}</h2>
    <div class="mp-step-list">{steps_html}</div>
    <h3 style="font-family:'Space Grotesk',sans-serif;margin:8px 0 0;font-size:18px">⚡ {c['prompts_h']}</h3>
    <div style="display:flex;flex-direction:column;gap:10px">{prompts_html}</div>
  </section>

  <section id="panelA2A" class="card" style="padding:26px;gap:14px;display:none">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px">
      <h2 style="font-family:'Space Grotesk',sans-serif;margin:0;font-size:22px">🤖 {c['tab_a2a']}</h2>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <a class="btn btn-ghost btn-sm" href="/api/marketplace/a2a/agent-card/{slug_esc}" target="_blank" rel="noreferrer">Open Agent Card JSON →</a>
        <button type="button" class="btn btn-ghost btn-sm js-copy-btn" data-copy="{html_lib.escape(card_json)}">{c['copy']} JSON</button>
      </div>
    </div>
    <pre class="mp-pre" id="a2aCardPreview">{html_lib.escape(card_json)}</pre>
  </section>

  <section id="panelReviews" class="card" style="padding:26px;gap:16px;display:none">
    <h2 style="font-family:'Space Grotesk',sans-serif;margin:0;font-size:22px">★ {c['tab_rev']}</h2>
    <div id="reviewsList" style="display:flex;flex-direction:column;gap:12px">{reviews_html}</div>
    <hr style="border:0;border-top:1px solid rgba(56,189,248,.16);margin:6px 0">
    <h3 style="font-family:'Space Grotesk',sans-serif;margin:0;font-size:18px">{c['rev_form_h']}</h3>
    <form id="reviewForm" novalidate style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(220px,100%),1fr));gap:12px">
      <div class="field" style="margin:0"><label for="rvName">{c['rev_name']}</label><input id="rvName" required minlength="2" maxlength="80"></div>
      <div class="field" style="margin:0"><label for="rvEmail">{c['rev_email']}</label><input id="rvEmail" type="email" required></div>
      <div class="field" style="margin:0"><label for="rvRating">{c['rev_rate']}</label>
        <select id="rvRating"><option value="5">5 ★</option><option value="4">4 ★</option><option value="3">3 ★</option><option value="2">2 ★</option><option value="1">1 ★</option></select>
      </div>
      <div class="field" style="grid-column:1 / -1;margin:0"><label for="rvComment">{c['rev_comment']}</label><textarea id="rvComment" rows="3" required minlength="5" maxlength="1200"></textarea></div>
      <div style="grid-column:1 / -1;display:flex;align-items:center;gap:12px;flex-wrap:wrap">
        <button type="submit" class="btn btn-primary btn-sm" id="rvBtn">{c['rev_submit']}</button>
        <span id="rvMsg" style="font-size:12.5px"></span>
      </div>
    </form>
  </section>
</main>

<dialog id="detailCheckoutDialog" class="andromeda-dialog" closedby="any" aria-labelledby="dcoTitle">
  <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px">
    <div>
      <span class="badge">{c['co_b']}</span>
      <h2 id="dcoTitle" style="margin:4px 0 4px;font-family:'Space Grotesk',sans-serif;font-size:21px">{html_lib.escape(a['title'])}</h2>
    </div>
    <button type="button" class="btn btn-ghost btn-sm" id="dcoCloseBtn" aria-label="Close">✕</button>
  </div>
  <p style="color:#34d399;font-size:14px;font-weight:700;margin:0 0 14px">{html_lib.escape(a['priceOneTime'])}</p>
  <form id="dcoForm" novalidate>
    <div class="field"><label for="dcoName">{c['co_name']}</label><input id="dcoName" required minlength="2" maxlength="100"></div>
    <div class="field"><label for="dcoEmail">{c['co_email']}</label><input id="dcoEmail" type="email" required></div>
    <div class="field"><label for="dcoLic">{c['co_lic']}</label><input id="dcoLic" maxlength="64" placeholder="ANDR-PRO-..."></div>
    <div id="dcoErr" style="color:#fca5a5;font-size:12.5px;margin-bottom:10px;min-height:16px" role="alert"></div>
    <div style="display:flex;gap:10px;justify-content:flex-end">
      <button type="button" class="btn btn-ghost" id="dcoCancelBtn">{c['co_cancel']}</button>
      <button type="submit" class="btn btn-primary" id="dcoSubmitBtn">{c['co_pay']}</button>
    </div>
  </form>
</dialog>

{render_pre_footer_cta(lang, ver)}
{render_enterprise_footer(lang, ver)}
<script nonce="{nonce}">
{a11y_js}
const DCFG = {json.dumps(js_cfg, ensure_ascii=False)};

document.querySelectorAll('.js-detail-tab').forEach((btn) => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('.js-detail-tab').forEach((b) => {{ b.classList.remove('active'); b.setAttribute('aria-selected', 'false'); }});
    btn.classList.add('active'); btn.setAttribute('aria-selected', 'true');
    ['panelGuide', 'panelA2A', 'panelReviews'].forEach((id) => {{
      const el = document.getElementById(id);
      if (el) el.style.display = id === btn.dataset.panel ? 'flex' : 'none';
    }});
  }});
}});

document.querySelectorAll('.js-copy-btn').forEach((btn) => {{
  btn.addEventListener('click', () => {{
    const orig = btn.textContent;
    if (navigator.clipboard && btn.dataset.copy) navigator.clipboard.writeText(btn.dataset.copy);
    btn.textContent = DCFG.copied;
    setTimeout(() => {{ btn.textContent = orig; }}, 1800);
  }});
}});

async function triggerBundleDownload(params) {{
  const msgEl = document.getElementById('unlockMsg');
  const qs = new URLSearchParams(params || {{}}).toString();
  const url = '/api/marketplace/download/' + encodeURIComponent(DCFG.slug) + (qs ? '?' + qs : '');
  try {{
    const r = await fetch(url);
    const d = await r.json();
    if (!r.ok || !d.ok) {{
      if (msgEl) {{ msgEl.style.color = '#fca5a5'; msgEl.textContent = d.error || 'Access denied'; }}
      return;
    }}
    const blob = new Blob([JSON.stringify(d, null, 2)], {{ type: 'application/json' }});
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = DCFG.slug + '-certified-bundle.json';
    document.body.appendChild(a); a.click(); a.remove();
    if (msgEl) {{ msgEl.style.color = '#34d399'; msgEl.textContent = DCFG.lang === 'es' ? 'Bundle certificado descargado ✓' : 'Certified bundle downloaded ✓'; }}
  }} catch (ex) {{
    if (msgEl) {{ msgEl.style.color = '#fca5a5'; msgEl.textContent = String(ex); }}
  }}
}}

document.getElementById('freeDownloadBtn')?.addEventListener('click', () => triggerBundleDownload({{}}));
document.getElementById('dlFulfilledBtn')?.addEventListener('click', (e) => {{
  triggerBundleDownload({{ download_token: e.currentTarget.dataset.token || '' }});
}});
document.getElementById('unlockDownloadForm')?.addEventListener('submit', (e) => {{
  e.preventDefault();
  const cred = (document.getElementById('unlockCred').value || '').trim();
  if (!cred) return;
  const p = {{}};
  if (cred.includes('@')) p.email = cred;
  else if (cred.toUpperCase().startsWith('ANDR-')) p.license_key = cred;
  else p.download_token = cred;
  triggerBundleDownload(p);
}});

const dcoDialog = document.getElementById('detailCheckoutDialog');
document.getElementById('openDetailCheckoutBtn')?.addEventListener('click', () => {{
  document.getElementById('dcoErr').textContent = '';
  dcoDialog.showModal();
}});
document.getElementById('dcoCloseBtn')?.addEventListener('click', () => dcoDialog.close());
document.getElementById('dcoCancelBtn')?.addEventListener('click', () => dcoDialog.close());
document.getElementById('dcoForm')?.addEventListener('submit', async (e) => {{
  e.preventDefault();
  const errEl = document.getElementById('dcoErr');
  const subBtn = document.getElementById('dcoSubmitBtn');
  const name = document.getElementById('dcoName').value.trim();
  const email = document.getElementById('dcoEmail').value.trim();
  const lic = document.getElementById('dcoLic').value.trim();
  errEl.textContent = '';
  if (name.length < 2 || !email.includes('@')) {{
    errEl.textContent = DCFG.lang === 'es' ? 'Ingresa nombre y correo válidos.' : 'Enter a valid name and email.';
    return;
  }}
  subBtn.disabled = true;
  try {{
    const r = await fetch('/api/marketplace/checkout', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ slug: DCFG.slug, buyer_name: name, buyer_email: email, buyer_license_key: lic }})
    }});
    const d = await r.json();
    if (r.ok && d.checkoutUrl) {{ window.location.href = d.checkoutUrl; return; }}
    errEl.textContent = d.error || 'Checkout failed';
  }} catch (ex) {{
    errEl.textContent = String(ex);
  }} finally {{
    subBtn.disabled = false; subBtn.textContent = DCFG.coPay;
  }}
}});

if (DCFG.sessionId && !DCFG.fulfilledToken) {{
  const st = document.getElementById('entitlementLookupStatus');
  if (st) {{
    fetch('/api/marketplace/entitlements?session_id=' + encodeURIComponent(DCFG.sessionId))
      .then((r) => r.json())
      .then((d) => {{
        const ents = d.entitlements || [];
        if (ents.length && ents[0].downloadToken) {{
          const code = document.createElement('code'); code.textContent = ents[0].downloadToken;
          const btn = document.createElement('button'); btn.type = 'button'; btn.className = 'btn btn-primary btn-sm';
          btn.style.marginLeft = '8px'; btn.textContent = '⬇ Download Bundle';
          btn.addEventListener('click', () => triggerBundleDownload({{ download_token: ents[0].downloadToken }}));
          st.replaceChildren(code, btn);
        }}
      }}).catch(() => {{}});
  }}
}}

document.getElementById('reviewForm')?.addEventListener('submit', async (e) => {{
  e.preventDefault();
  const msg = document.getElementById('rvMsg');
  const btn = document.getElementById('rvBtn');
  const name = document.getElementById('rvName').value.trim();
  const email = document.getElementById('rvEmail').value.trim();
  const rating = Number(document.getElementById('rvRating').value || 5);
  const comment = document.getElementById('rvComment').value.trim();
  if (name.length < 2 || !email.includes('@') || comment.length < 5) {{
    msg.style.color = '#fca5a5';
    msg.textContent = DCFG.lang === 'es' ? 'Completa nombre, correo y reseña (mín. 5 caracteres).' : 'Fill name, valid email, and comment (min 5 chars).';
    return;
  }}
  btn.disabled = true;
  try {{
    const r = await fetch('/api/marketplace/reviews', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ slug: DCFG.slug, reviewer_name: name, buyer_email: email, rating, comment }})
    }});
    const d = await r.json();
    if (r.ok && d.ok) {{
      msg.style.color = '#34d399'; msg.textContent = DCFG.revOk;
      document.getElementById('noRevHint')?.remove();
      const card = document.createElement('div'); card.className = 'card'; card.style.padding = '16px';
      const head = document.createElement('div'); head.style.cssText = 'display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap';
      const st = document.createElement('strong'); st.textContent = name + ' ';
      if (d.verifiedPurchase || (d.review && d.review.verifiedPurchase)) {{
        const vb = document.createElement('span'); vb.className = 'pill-ok'; vb.textContent = '✓ Verified Purchase';
        st.appendChild(vb);
      }}
      const sr = document.createElement('span'); sr.className = 'mp-star'; sr.textContent = '★'.repeat(rating) + '☆'.repeat(5 - rating);
      head.append(st, sr);
      const cp = document.createElement('p'); cp.style.cssText = 'margin:6px 0 0;color:#cbd5e1;font-size:13.5px'; cp.textContent = comment;
      card.append(head, cp);
      document.getElementById('reviewsList').prepend(card);
      document.getElementById('reviewForm').reset();
    }} else {{
      msg.style.color = '#fca5a5'; msg.textContent = d.error || 'Error';
    }}
  }} catch (ex) {{
    msg.style.color = '#fca5a5'; msg.textContent = String(ex);
  }} finally {{
    btn.disabled = false;
  }}
}});
</script></body></html>"""


def render_developer_profile_html(
    *,
    nonce: str,
    lang: str,
    ver: str,
    common_css: str,
    header_html: str,
    a11y_js: str,
    base_url: str,
    developer: dict[str, Any],
    assets: list[dict[str, Any]],
) -> str:
    es = lang == "es"
    pub = base_url.rstrip("/")
    handle = str(_g(developer, "handle", default="")).strip()
    display_name = str(_g(developer, "displayName", "display_name", default=handle)).strip()
    bio = str(_g(developer, "bio", default="")).strip()
    status = str(_g(developer, "status", default="verified")).strip().lower()
    badge = str(_g(developer, "badge", default="Certified Partner" if status == "certified" else "Verified Developer")).strip()
    website = _safe_url(str(_g(developer, "website", default="")))
    github_url = _safe_url(str(_g(developer, "githubUrl", "github_url", default="")))
    country = str(_g(developer, "country", default="Global")).strip()

    total_assets = len(assets)
    total_installs = sum(int(_g(a, "installsCount", "installs_count", default=0) or 0) for a in assets)
    ratings = [float(_g(a, "ratingAvg", "rating_avg", default=5.0) or 5.0) for a in assets]
    avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else 5.0

    initial = html_lib.escape((display_name or handle or "D")[0].upper())
    links_html = ""
    if website:
        links_html += f'<a class="btn btn-ghost btn-sm" href="{html_lib.escape(website)}" target="_blank" rel="noreferrer">🌐 Website</a>'
    if github_url:
        links_html += f'<a class="btn btn-ghost btn-sm" href="{html_lib.escape(github_url)}" target="_blank" rel="noreferrer">GitHub</a>'

    cards_html = (
        "".join(_render_asset_card_ssr(it, lang, use_quick_modal=False) for it in assets)
        if assets
        else f'<div class="card" style="grid-column:1 / -1;color:#94a3b8">{"Este desarrollador aún no ha publicado activos aprobados." if es else "This developer has no approved assets published yet."}</div>'
    )

    seo_title = f"{display_name} — {'Desarrollador Certificado' if es else 'Certified Developer'} | ANDROMEDA OS"
    seo_desc = bio or (f"Explora los {total_assets} activos certificados de {display_name} en ANDROMEDA OS Marketplace." if es else f"Explore {total_assets} certified AI assets built by {display_name} on ANDROMEDA OS Marketplace.")
    head = _seo_head(
        title=seo_title,
        description=seo_desc,
        og_type="profile",
        og_url=f"{pub}/dev/{handle}",
        lang=lang,
        common_css=common_css,
    )

    return f"""{head}
<body>
{header_html}
<main id="main-content" tabindex="-1" class="mp-wrap">
  <nav class="mp-breadcrumb" aria-label="Breadcrumb">
    <a href="/marketplace">Marketplace</a> <span>/</span>
    <span>{'Desarrolladores' if es else 'Developers'}</span> <span>/</span>
    <span style="color:#e2e8f0">{html_lib.escape(display_name)}</span>
  </nav>

  <section class="mp-dev-hero">
    <div class="mp-avatar-lg" aria-hidden="true">{initial}</div>
    <div style="flex:1 1 280px;min-width:0">
      <div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-bottom:6px">
        <span class="mp-cert-badge">✓ {html_lib.escape(badge)}</span>
        <span class="mp-perm-chip">/{html_lib.escape(handle)}</span>
        {f'<span class="mp-perm-chip">{html_lib.escape(country)}</span>' if country else ''}
      </div>
      <h1 style="font-family:'Space Grotesk',sans-serif;font-size:clamp(26px,3.6vw,38px);margin:0 0 8px">{html_lib.escape(display_name)}</h1>
      <p style="color:#94a3b8;margin:0 0 14px;max-width:680px;font-size:14.5px;line-height:1.6">{html_lib.escape(bio or ("Creador verificado del ecosistema ANDROMEDA OS." if es else "Verified creator building certified tools for the ANDROMEDA OS ecosystem."))}</p>
      <div style="display:flex;flex-wrap:wrap;gap:8px">{links_html}</div>
    </div>
  </section>

  <div class="mp-kpis">
    <div class="mp-kpi"><span>{'ACTIVOS CERTIFICADOS' if es else 'CERTIFIED ASSETS'}</span><b>{total_assets}</b></div>
    <div class="mp-kpi"><span>{'INSTALACIONES TOTALES' if es else 'TOTAL INSTALLS'}</span><b>{total_installs}</b></div>
    <div class="mp-kpi"><span>{'CALIFICACIÓN PROMEDIO' if es else 'AVERAGE RATING'}</span><b>★ {avg_rating:.1f}</b></div>
    <div class="mp-kpi"><span>{'ESTADO DE CERTIFICACIÓN' if es else 'CERTIFICATION STATUS'}</span><b style="font-size:20px">{html_lib.escape(status.upper())}</b></div>
  </div>

  <h2 style="font-family:'Space Grotesk',sans-serif;font-size:24px;margin:8px 0 16px">{'Activos Certificados de ' + html_lib.escape(display_name) if es else 'Certified Assets by ' + html_lib.escape(display_name)}</h2>
  <section class="mp-grid">{cards_html}</section>
</main>
{render_pre_footer_cta(lang, ver)}
{render_enterprise_footer(lang, ver)}
<script nonce="{nonce}">
{a11y_js}
</script></body></html>"""


def render_creator_portal_html(
    *,
    nonce: str,
    lang: str,
    ver: str,
    common_css: str,
    header_html: str,
    a11y_js: str,
    base_url: str,
    initial_token: str = "",
) -> str:
    es = lang == "es"
    pub = base_url.rstrip("/")
    if es:
        c = {
            "seo_title": "Portal de Desarrolladores Certificados (70/30) — ANDROMEDA OS",
            "seo_desc": "Regístrate como Desarrollador Certificado, publica Skills, Plugins, Super Empresas y Bots auditados SAST, y cobra el 70% vía PayPal, Banco, USDC o USDT.",
            "eyebrow": "PORTAL DE CREADORES · REGLA UNIVERSAL 70/30",
            "h1": "Construye, Certifica y Monetiza tus Herramientas IA (70/30)",
            "sub": "30% ANDROMEDA OS · 70% Desarrollador (menos comisión de Stripe). Retención anti-contracargo de 14 días y retiros desde $50 USD por PayPal, Transferencia Bancaria, Crypto USDC o USDT.",
            "tab1": "1. Cuenta y Certificación",
            "tab2": "2. Publicar y Gestionar Activos",
            "tab3": "3. Billetera (70/30) y Retiros",
            "reg_h": "Aplicar como Desarrollador Certificado",
            "login_h": "Ya tengo cuenta (Magic Link o Token)",
            "ml_btn": "Enviar Magic Link al Correo",
            "tok_btn": "Entrar con Creator Token",
            "signout": "Cerrar Sesión",
            "pending_warn": "Tu cuenta está en revisión (Pending Review). Un administrador debe verificar tu perfil antes de publicar activos en la tienda.",
            "save_pay": "Guardar Método de Cobro",
            "submit_asset": "Ejecutar SAST y Enviar a Revisión",
            "sample_btn": "Insertar Bundle Limpio de Ejemplo",
            "req_payout": "Solicitar Retiro (>= $50 USD)",
            "split_box": "30% ANDROMEDA OS · 70% Desarrollador menos comisión de Stripe (~2.9% + $0.30). Ejemplo en venta de $100.00: $30.00 plataforma · $3.20 Stripe · $66.80 netos para ti.",
        }
    else:
        c = {
            "seo_title": "Certified Developer Portal & 70/30 Wallet — ANDROMEDA OS",
            "seo_desc": "Apply as a Certified Developer, publish SAST-audited Skills, Plugins, Super Companies & Bots, and earn 70% via PayPal, Bank Transfer, USDC, or USDT.",
            "eyebrow": "CERTIFIED DEVELOPER PORTAL · UNIVERSAL 70/30 SPLIT",
            "h1": "Build, Certify & Earn 70% on Every Sale",
            "sub": "30% ANDROMEDA OS · 70% Developer (minus Stripe processing fee). 14-day anti-chargeback hold and payouts from $50 USD via PayPal, Bank Transfer, Crypto USDC, or Crypto USDT.",
            "tab1": "1. Account & Certification",
            "tab2": "2. Submit & Manage Assets",
            "tab3": "3. Wallet (70/30) & Payouts",
            "reg_h": "Apply as a Certified Developer",
            "login_h": "Returning Developer Sign In",
            "ml_btn": "Send Magic Link Email",
            "tok_btn": "Sign In with Creator Token",
            "signout": "Sign Out",
            "pending_warn": "Your profile is currently Pending Review. An administrator must verify your developer account before you can submit assets to the storefront.",
            "save_pay": "Save Payout Settings",
            "submit_asset": "Run SAST Scan & Submit Asset",
            "sample_btn": "Insert Clean Sample Bundle",
            "req_payout": "Request Payout (>= $50 USD)",
            "split_box": "30% ANDROMEDA OS · 70% Developer minus Stripe processing fee (~2.9% + $0.30). Example on a $100.00 sale: $30.00 platform · $3.20 Stripe · $66.80 net to you.",
        }

    head = _seo_head(
        title=c["seo_title"],
        description=c["seo_desc"],
        og_type="website",
        og_url=f"{pub}/creator",
        lang=lang,
        common_css=common_css,
    )
    js_cfg = {"lang": lang, "initialToken": initial_token}

    return f"""{head}
<body>
{header_html}
<main id="main-content" tabindex="-1" class="mp-wrap">
  <section class="mp-hero" style="padding:32px 28px">
    <div class="mp-eyebrow">💎 {c['eyebrow']}</div>
    <h1 style="font-size:clamp(26px,3.8vw,44px)">{c['h1']}</h1>
    <p class="mp-hero-sub" style="margin-bottom:0">{c['sub']}</p>
  </section>

  <div class="mp-tabs" role="tablist">
    <button type="button" class="mp-tab-btn active js-cr-tab" data-panel="crTabAccount" role="tab">{c['tab1']}</button>
    <button type="button" class="mp-tab-btn js-cr-tab" data-panel="crTabAssets" role="tab">{c['tab2']}</button>
    <button type="button" class="mp-tab-btn js-cr-tab" data-panel="crTabWallet" role="tab">{c['tab3']}</button>
  </div>

  <!-- TAB 1: ACCOUNT & CERTIFICATION -->
  <section id="crTabAccount" style="display:flex;flex-direction:column;gap:20px">
    <div id="crAuthGrid" class="mp-2col">
      <div class="card" style="padding:24px">
        <span class="badge">{'NUEVO CREADOR' if es else 'NEW DEVELOPER'}</span>
        <h2 style="font-family:'Space Grotesk',sans-serif;margin:0 0 8px;font-size:21px">{c['reg_h']}</h2>
        <form id="crRegForm" novalidate>
          <div class="field"><label for="regHandle">Handle (slug)</label><input id="regHandle" required minlength="3" maxlength="32" placeholder="my-ai-studio"></div>
          <div class="field"><label for="regName">{'Nombre Público / Estudio' if es else 'Display Name / Studio'}</label><input id="regName" required minlength="2" maxlength="80" placeholder="Nova Labs AI"></div>
          <div class="field"><label for="regEmail">{'Correo Electrónico' if es else 'Email Address'}</label><input id="regEmail" type="email" required placeholder="{'Tu correo de creador' if es else 'Your creator email'}"></div>
          <div class="field"><label for="regBio">Bio</label><textarea id="regBio" rows="2" maxlength="400" placeholder="{'Qué construyes para ANDROMEDA OS...' if es else 'What you build for ANDROMEDA OS...'}"></textarea></div>
          <div class="mp-2col" style="gap:10px">
            <div class="field"><label for="regWeb">Website (https://)</label><input id="regWeb" type="url" placeholder="https://example.org"></div>
            <div class="field"><label for="regGh">GitHub URL</label><input id="regGh" type="url" placeholder="https://github.com/org"></div>
          </div>
          <div class="mp-2col" style="gap:10px">
            <div class="field"><label for="regCountry">{'País' if es else 'Country'}</label><input id="regCountry" maxlength="60" placeholder="US / ES / MX"></div>
            <div class="field"><label for="regTax">{'Nombre Fiscal / Legal' if es else 'Legal / Tax Name'}</label><input id="regTax" maxlength="120" placeholder="{'Persona o LLC' if es else 'Individual or LLC'}"></div>
          </div>
          <button type="submit" class="btn btn-primary" id="regBtn" style="width:100%">{c['reg_h']}</button>
          <div id="regMsg" style="margin-top:10px;font-size:13px"></div>
        </form>
      </div>

      <div style="display:flex;flex-direction:column;gap:18px">
        <div class="card" style="padding:24px">
          <span class="badge">MAGIC LINK</span>
          <h2 style="font-family:'Space Grotesk',sans-serif;margin:0 0 8px;font-size:21px">{c['login_h']}</h2>
          <form id="crMagicForm" novalidate>
            <div class="field"><label for="mlEmail">{'Correo de tu cuenta' if es else 'Account Email'}</label><input id="mlEmail" type="email" required placeholder="{'Tu correo registrado' if es else 'Your registered email'}"></div>
            <button type="submit" class="btn btn-primary" id="mlBtn" style="width:100%">{c['ml_btn']}</button>
            <div id="mlMsg" style="margin-top:10px;font-size:13px"></div>
          </form>
        </div>

        <div class="card" style="padding:24px">
          <span class="badge">TOKEN LOGIN</span>
          <form id="crTokForm" novalidate>
            <div class="field"><label for="crTokInput">Creator Token</label><input id="crTokInput" required minlength="8" placeholder="Paste your creator token"></div>
            <button type="submit" class="btn btn-ghost" style="width:100%">{c['tok_btn']}</button>
            <div id="tokMsg" style="margin-top:8px;font-size:12.5px;color:#fca5a5"></div>
          </form>
        </div>
      </div>
    </div>

    <div id="crProfilePanel" style="display:none;flex-direction:column;gap:18px">
      <div class="card" style="padding:24px">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px">
          <div>
            <span class="badge">{'CUENTA DE DESARROLLADOR' if es else 'DEVELOPER ACCOUNT'}</span>
            <h2 id="profName" style="font-family:'Space Grotesk',sans-serif;margin:4px 0 4px;font-size:24px"></h2>
            <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
              <span id="profStatusPill" class="pill-warn">PENDING</span>
              <code id="profHandleCode"></code>
              <a id="profPublicLink" class="btn btn-ghost btn-sm" href="/marketplace" target="_blank" rel="noreferrer">{'Ver Perfil Público →' if es else 'Public Profile →'}</a>
            </div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <button type="button" class="btn btn-ghost btn-sm" id="copyMyTokenBtn">{'Copiar Token' if es else 'Copy Token'}</button>
            <button type="button" class="btn btn-danger btn-sm" id="crSignOutBtn">{c['signout']}</button>
          </div>
        </div>
        <div id="crPendingBanner" class="warn-box" style="display:none;margin-top:14px">{c['pending_warn']}</div>
      </div>

      <div class="card" style="padding:24px">
        <span class="badge">{'CONFIGURACIÓN DE COBROS (70/30)' if es else 'PAYOUT SETTINGS (70/30)'}</span>
        <h3 style="margin:2px 0 8px;font-family:'Space Grotesk',sans-serif">{'Método preferido de retiro' if es else 'Preferred Payout Method'}</h3>
        <div id="savedPayInfo" style="font-size:13px;color:#94a3b8;margin-bottom:8px"></div>
        <form id="crPayoutSetForm" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(220px,100%),1fr));gap:12px;align-items:end">
          <div class="field" style="margin:0"><label for="psMethod">{'Método' if es else 'Method'}</label>
            <select id="psMethod">
              <option value="paypal">PayPal</option>
              <option value="bank_transfer">Bank Transfer (IBAN / SWIFT / ACH)</option>
              <option value="crypto_usdc">Crypto USDC (Base / Ethereum / Solana)</option>
              <option value="crypto_usdt">Crypto USDT (TRC20 / ERC20)</option>
            </select>
          </div>
          <div class="field" style="margin:0"><label for="psDest">{'Destino de Pago' if es else 'Payout Destination'}</label>
            <input id="psDest" required minlength="4" placeholder="PayPal email, IBAN/SWIFT, or 0x... wallet">
          </div>
          <button type="submit" class="btn btn-primary btn-sm" style="height:42px">{c['save_pay']}</button>
        </form>
        <div id="psMsg" style="margin-top:8px;font-size:12.5px"></div>
      </div>
    </div>
  </section>

  <!-- TAB 2: SUBMIT & MANAGE ASSETS -->
  <section id="crTabAssets" style="display:none;flex-direction:column;gap:20px">
    <div id="assetsAuthNotice" class="warn-box">{'Inicia sesión o regístrate en la pestaña 1 para publicar y administrar tus activos.' if es else 'Sign in or register in Tab 1 to submit and manage your certified assets.'}</div>
    <div id="assetsWorkspace" style="display:none;flex-direction:column;gap:20px">
      <div class="card" style="padding:24px">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px">
          <div>
            <span class="badge">{'NUEVO ACTIVO CERTIFICADO' if es else 'NEW CERTIFIED ASSET'}</span>
            <h2 style="font-family:'Space Grotesk',sans-serif;margin:4px 0 0;font-size:22px">{'Enviar Activo con Escáner SAST Automático' if es else 'Submit Asset with Instant SAST Pre-Scan'}</h2>
          </div>
          <button type="button" class="btn btn-ghost btn-sm" id="insertSampleBtn">{c['sample_btn']}</button>
        </div>

        <form id="crAssetForm" novalidate style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr));gap:12px;margin-top:10px">
          <div class="field" style="margin:0"><label for="asSlug">Slug</label><input id="asSlug" required minlength="3" maxlength="60" placeholder="my-growth-skill"></div>
          <div class="field" style="margin:0"><label for="asType">{'Tipo de Activo' if es else 'Asset Type'}</label>
            <select id="asType">
              <option value="skill">Skill</option>
              <option value="plugin">Plugin</option>
              <option value="super_company">Super Company</option>
              <option value="bot">Bot</option>
              <option value="cybersecurity">Cybersecurity (Defensive Only)</option>
              <option value="research_lab">Research Lab</option>
              <option value="playbook">Playbook</option>
            </select>
          </div>
          <div class="field" style="margin:0"><label for="asCat">{'Categoría' if es else 'Category'}</label><input id="asCat" required value="Growth & Automation"></div>
          <div class="field" style="margin:0"><label for="asPrice">{'Precio USD (0 = Gratis, o $5–$999)' if es else 'Price USD (0 = Free, or $5–$999)'}</label><input id="asPrice" type="number" min="0" max="999" step="1" value="29"></div>
          <div class="field" style="margin:0"><label for="asSlash">/slash command</label><input id="asSlash" required placeholder="/my-skill"></div>
          <div class="field" style="margin:0"><label for="asAt">@trigger</label><input id="asAt" required placeholder="@my-skill"></div>
          <div class="field" style="margin:0"><label for="asTitleEn">Title (EN)</label><input id="asTitleEn" required maxlength="100"></div>
          <div class="field" style="margin:0"><label for="asTitleEs">Título (ES)</label><input id="asTitleEs" required maxlength="100"></div>
          <div class="field" style="margin:0"><label for="asTagEn">Tagline (EN)</label><input id="asTagEn" required maxlength="180"></div>
          <div class="field" style="margin:0"><label for="asTagEs">Subtítulo (ES)</label><input id="asTagEs" required maxlength="180"></div>
          <div class="field" style="grid-column:1 / -1;margin:0"><label for="asDescEn">Description (EN)</label><textarea id="asDescEn" rows="2" required></textarea></div>
          <div class="field" style="grid-column:1 / -1;margin:0"><label for="asDescEs">Descripción (ES)</label><textarea id="asDescEs" rows="2" required></textarea></div>
          <div class="field" style="margin:0"><label for="asStepsEn">4 Setup Steps EN (1 per line)</label><textarea id="asStepsEn" rows="4" required></textarea></div>
          <div class="field" style="margin:0"><label for="asStepsEs">4 Pasos de Uso ES (1 por línea)</label><textarea id="asStepsEs" rows="4" required></textarea></div>
          <div class="field" style="margin:0"><label for="asPrompts">Example Prompts (1 per line)</label><textarea id="asPrompts" rows="3" required></textarea></div>
          <div class="field" style="margin:0"><label for="asPerms">Declared Permissions (comma-separated)</label><input id="asPerms" value="read:workspace, write:markdown"></div>
          <div class="field" style="grid-column:1 / -1;margin:0"><label for="asBundle">Bundle JSON (skill_md / config / bots)</label><textarea id="asBundle" rows="6" required></textarea></div>
          <div style="grid-column:1 / -1;display:flex;gap:12px;align-items:center;flex-wrap:wrap">
            <button type="submit" class="btn btn-primary" id="asSubmitBtn">{c['submit_asset']}</button>
            <span id="asMsg" style="font-size:13px"></span>
          </div>
        </form>
        <div id="sastResultBox" style="display:none;margin-top:14px"></div>
      </div>

      <div class="card" style="padding:24px">
        <h3 style="font-family:'Space Grotesk',sans-serif;margin:0 0 10px">{'Mis Activos Enviados' if es else 'My Submitted Assets'}</h3>
        <div class="mp-table-wrap">
          <table class="mp-table">
            <thead><tr><th>Slug</th><th>Type</th><th>Price</th><th>SAST</th><th>Status</th><th>Installs</th><th>Notes</th></tr></thead>
            <tbody id="myAssetsTbody"></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <!-- TAB 3: WALLET (70/30) & PAYOUTS -->
  <section id="crTabWallet" style="display:none;flex-direction:column;gap:20px">
    <div id="walletAuthNotice" class="warn-box">{'Inicia sesión en la pestaña 1 para consultar tu billetera 70/30 y solicitar retiros.' if es else 'Sign in on Tab 1 to view your 70/30 wallet balances and request payouts.'}</div>
    <div id="walletWorkspace" style="display:none;flex-direction:column;gap:20px">
      <div class="mp-kpis">
        <div class="mp-kpi"><span>{'PENDIENTE (RETENCIÓN 14 DÍAS)' if es else 'PENDING (14-DAY HOLD)'}</span><b id="wPending">$0.00</b></div>
        <div class="mp-kpi"><span>{'DISPONIBLE PARA RETIRAR' if es else 'AVAILABLE TO WITHDRAW'}</span><b id="wAvail">$0.00</b></div>
        <div class="mp-kpi"><span>{'GANANCIAS NETAS TOTALES' if es else 'LIFETIME NET EARNINGS'}</span><b id="wLife">$0.00</b></div>
        <div class="mp-kpi"><span>{'TOTAL PAGADO' if es else 'TOTAL PAID OUT'}</span><b id="wPaid">$0.00</b></div>
      </div>

      <div class="mp-notice-ok">💎 <strong>70/30 Split:</strong> {c['split_box']}</div>

      <div class="card" style="padding:24px">
        <h3 style="font-family:'Space Grotesk',sans-serif;margin:0 0 10px">{c['req_payout']}</h3>
        <form id="crPayoutReqForm" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(200px,100%),1fr));gap:12px;align-items:end">
          <div class="field" style="margin:0"><label for="prAmt">{'Monto USD (mín. $50)' if es else 'Amount USD (min $50)'}</label><input id="prAmt" type="number" min="50" step="0.01" required placeholder="50.00"></div>
          <div class="field" style="margin:0"><label for="prMethod">{'Método' if es else 'Method'}</label>
            <select id="prMethod">
              <option value="paypal">PayPal</option>
              <option value="bank_transfer">Bank Transfer</option>
              <option value="crypto_usdc">Crypto USDC</option>
              <option value="crypto_usdt">Crypto USDT</option>
            </select>
          </div>
          <div class="field" style="margin:0"><label for="prDest">{'Destino (PayPal / IBAN / 0x...)' if es else 'Destination (PayPal / IBAN / 0x...)'}</label><input id="prDest" required minlength="4" placeholder="PayPal email, IBAN, or 0x... wallet"></div>
          <button type="submit" class="btn btn-primary btn-sm" style="height:42px">{c['req_payout']}</button>
        </form>
        <div id="prMsg" style="margin-top:8px;font-size:13px"></div>
      </div>

      <div class="card" style="padding:24px">
        <h3 style="font-family:'Space Grotesk',sans-serif;margin:0 0 10px">{'Historial de Libro Mayor (Ledger)' if es else 'Wallet Ledger History'}</h3>
        <div class="mp-table-wrap">
          <table class="mp-table">
            <thead><tr><th>Date</th><th>Type</th><th>Amount</th><th>Status</th><th>Available At</th><th>Note</th></tr></thead>
            <tbody id="wLedgerTbody"></tbody>
          </table>
        </div>
      </div>

      <div class="card" style="padding:24px">
        <h3 style="font-family:'Space Grotesk',sans-serif;margin:0 0 10px">{'Historial de Retiros' if es else 'Payout Requests History'}</h3>
        <div class="mp-table-wrap">
          <table class="mp-table">
            <thead><tr><th>Date</th><th>Amount</th><th>Method</th><th>Destination</th><th>Status</th><th>Reference</th></tr></thead>
            <tbody id="wPayoutsTbody"></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>
</main>
{render_enterprise_footer(lang, ver)}
<script nonce="{nonce}">
{a11y_js}
const CR = {json.dumps(js_cfg, ensure_ascii=False)};
let creatorToken = CR.initialToken || new URLSearchParams(location.search).get('token') || sessionStorage.getItem('andromeda_creator_token') || '';
const crHeaders = () => ({{ 'Content-Type': 'application/json', 'X-Creator-Token': creatorToken, 'Authorization': 'Bearer ' + creatorToken }});
const usd = (cents) => '$' + (Number(cents || 0) / 100).toFixed(2);

document.querySelectorAll('.js-cr-tab').forEach((btn) => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('.js-cr-tab').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    ['crTabAccount', 'crTabAssets', 'crTabWallet'].forEach((id) => {{
      document.getElementById(id).style.display = id === btn.dataset.panel ? 'flex' : 'none';
    }});
    if (btn.dataset.panel === 'crTabWallet' && creatorToken) loadWallet();
  }});
}});

function setSignedOutUI() {{
  document.getElementById('crAuthGrid').style.display = 'grid';
  document.getElementById('crProfilePanel').style.display = 'none';
  document.getElementById('assetsAuthNotice').style.display = 'block';
  document.getElementById('assetsWorkspace').style.display = 'none';
  document.getElementById('walletAuthNotice').style.display = 'block';
  document.getElementById('walletWorkspace').style.display = 'none';
}}

function renderMyAssets(list) {{
  const tb = document.getElementById('myAssetsTbody');
  tb.replaceChildren();
  if (!list.length) {{
    const tr = document.createElement('tr'); const td = document.createElement('td');
    td.colSpan = 7; td.style.color = '#94a3b8'; td.textContent = CR.lang === 'es' ? 'Sin activos enviados aún.' : 'No assets submitted yet.';
    tr.appendChild(td); tb.appendChild(tr); return;
  }}
  list.forEach((a) => {{
    const tr = document.createElement('tr');
    const td1 = document.createElement('td');
    const st = a.reviewStatus || a.review_status || 'in_review';
    if (st === 'approved') {{
      const lk = document.createElement('a'); lk.href = '/marketplace/' + encodeURIComponent(a.slug); lk.style.color = '#38bdf8'; lk.textContent = a.slug;
      td1.appendChild(lk);
    }} else {{
      const cd = document.createElement('code'); cd.textContent = a.slug; td1.appendChild(cd);
    }}
    const td2 = document.createElement('td'); td2.textContent = a.assetType || a.asset_type || '';
    const td3 = document.createElement('td'); td3.textContent = (a.priceCents ?? a.price_cents ?? 0) > 0 ? usd(a.priceCents ?? a.price_cents) : 'FREE';
    const td4 = document.createElement('td'); td4.textContent = (a.securityScore ?? a.security_score ?? 0) + '/100';
    const td5 = document.createElement('td');
    const pill = document.createElement('span');
    pill.className = st === 'approved' ? 'pill-ok' : (st === 'rejected' || st === 'suspended' ? 'pill-bad' : 'pill-warn');
    pill.textContent = st;
    td5.appendChild(pill);
    const td6 = document.createElement('td'); td6.textContent = String(a.installsCount ?? a.installs_count ?? 0);
    const td7 = document.createElement('td'); td7.style.color = '#94a3b8'; td7.textContent = a.reviewNotes || a.review_notes || '';
    tr.append(td1, td2, td3, td4, td5, td6, td7);
    tb.appendChild(tr);
  }});
}}

async function loadCreatorProfile() {{
  if (!creatorToken) {{ setSignedOutUI(); return; }}
  try {{
    const r = await fetch('/api/creator/me', {{ headers: crHeaders() }});
    const d = await r.json();
    if (!r.ok || !d.ok) {{
      sessionStorage.removeItem('andromeda_creator_token');
      creatorToken = '';
      setSignedOutUI();
      return;
    }}
    sessionStorage.setItem('andromeda_creator_token', creatorToken);
    const dev = d.developer || {{}};
    document.getElementById('crAuthGrid').style.display = 'none';
    document.getElementById('crProfilePanel').style.display = 'flex';
    document.getElementById('assetsAuthNotice').style.display = 'none';
    document.getElementById('assetsWorkspace').style.display = 'flex';
    document.getElementById('walletAuthNotice').style.display = 'none';
    document.getElementById('walletWorkspace').style.display = 'flex';

    document.getElementById('profName').textContent = dev.displayName || dev.display_name || dev.handle || '';
    document.getElementById('profHandleCode').textContent = '/dev/' + (dev.handle || '');
    const pubLk = document.getElementById('profPublicLink');
    pubLk.href = '/dev/' + encodeURIComponent(dev.handle || '');
    const st = (dev.status || 'pending').toLowerCase();
    const pill = document.getElementById('profStatusPill');
    pill.textContent = (dev.badge || st).toUpperCase();
    pill.className = (st === 'verified' || st === 'certified') ? 'pill-ok' : (st === 'suspended' ? 'pill-bad' : 'pill-warn');
    document.getElementById('crPendingBanner').style.display = st === 'pending' ? 'block' : 'none';
    const pm = dev.payoutMethod || dev.payout_method || '';
    const pd = dev.payoutDestinationMasked || dev.payout_destination_masked || '';
    document.getElementById('savedPayInfo').textContent = pm ? ('Saved: ' + pm + ' · ' + pd) : (CR.lang === 'es' ? 'Aún no has guardado un método de cobro.' : 'No payout method configured yet.');
    if (pm) {{ document.getElementById('psMethod').value = pm; document.getElementById('prMethod').value = pm; }}
    renderMyAssets(d.assets || []);
    loadWallet();
  }} catch (_e) {{
    setSignedOutUI();
  }}
}}

async function loadWallet() {{
  if (!creatorToken) return;
  try {{
    const r = await fetch('/api/creator/wallet', {{ headers: crHeaders() }});
    const d = await r.json();
    if (!r.ok || !d.ok) return;
    const w = d.wallet || d;
    document.getElementById('wPending').textContent = usd(w.pendingCents ?? w.pending_cents ?? 0);
    document.getElementById('wAvail').textContent = usd(w.availableCents ?? w.available_cents ?? 0);
    document.getElementById('wLife').textContent = usd(w.lifetimeEarningsCents ?? w.lifetime_earnings_cents ?? 0);
    document.getElementById('wPaid').textContent = usd(w.paidOutCents ?? w.paid_out_cents ?? 0);

    const lt = document.getElementById('wLedgerTbody'); lt.replaceChildren();
    const ledger = w.ledger || [];
    if (!ledger.length) {{
      const tr = document.createElement('tr'); const td = document.createElement('td');
      td.colSpan = 6; td.style.color = '#94a3b8'; td.textContent = 'No ledger entries yet.';
      tr.appendChild(td); lt.appendChild(tr);
    }} else {{
      ledger.forEach((e) => {{
        const tr = document.createElement('tr');
        const vals = [
          String(e.createdAt || e.created_at || '').slice(0, 10),
          String(e.entryType || e.entry_type || ''),
          usd(e.amountCents ?? e.amount_cents ?? 0),
          String(e.status || ''),
          String(e.availableAt || e.available_at || '').slice(0, 10),
          String(e.note || '')
        ];
        vals.forEach((v) => {{ const td = document.createElement('td'); td.textContent = v; tr.appendChild(td); }});
        lt.appendChild(tr);
      }});
    }}

    const pt = document.getElementById('wPayoutsTbody'); pt.replaceChildren();
    const payouts = w.payouts || [];
    if (!payouts.length) {{
      const tr = document.createElement('tr'); const td = document.createElement('td');
      td.colSpan = 6; td.style.color = '#94a3b8'; td.textContent = 'No payout requests yet.';
      tr.appendChild(td); pt.appendChild(tr);
    }} else {{
      payouts.forEach((p) => {{
        const tr = document.createElement('tr');
        const vals = [
          String(p.requestedAt || p.requested_at || '').slice(0, 10),
          usd(p.amountCents ?? p.amount_cents ?? 0),
          String(p.payoutMethod || p.payout_method || ''),
          String(p.payoutDestinationMasked || p.payout_destination_masked || ''),
          String(p.status || ''),
          String(p.adminReference || p.admin_reference || p.adminNotes || p.admin_notes || '')
        ];
        vals.forEach((v) => {{ const td = document.createElement('td'); td.textContent = v; tr.appendChild(td); }});
        pt.appendChild(tr);
      }});
    }}
  }} catch (_e) {{}}
}}

document.getElementById('crRegForm').addEventListener('submit', async (e) => {{
  e.preventDefault();
  const msg = document.getElementById('regMsg');
  const btn = document.getElementById('regBtn');
  btn.disabled = true; msg.textContent = '';
  try {{
    const r = await fetch('/api/creator/register', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{
        handle: document.getElementById('regHandle').value.trim(),
        display_name: document.getElementById('regName').value.trim(),
        email: document.getElementById('regEmail').value.trim(),
        bio: document.getElementById('regBio').value.trim(),
        website: document.getElementById('regWeb').value.trim(),
        github_url: document.getElementById('regGh').value.trim(),
        country: document.getElementById('regCountry').value.trim(),
        tax_name: document.getElementById('regTax').value.trim(),
      }})
    }});
    const d = await r.json();
    if (r.ok && d.ok && (d.creatorToken || d.token)) {{
      creatorToken = d.creatorToken || d.token;
      sessionStorage.setItem('andromeda_creator_token', creatorToken);
      await loadCreatorProfile();
    }} else {{
      msg.style.color = '#fca5a5'; msg.textContent = d.error || 'Registration error';
    }}
  }} catch (ex) {{
    msg.style.color = '#fca5a5'; msg.textContent = String(ex);
  }} finally {{ btn.disabled = false; }}
}});

document.getElementById('crMagicForm').addEventListener('submit', async (e) => {{
  e.preventDefault();
  const msg = document.getElementById('mlMsg');
  const r = await fetch('/api/creator/magic-link', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ email: document.getElementById('mlEmail').value.trim() }})
  }});
  const d = await r.json();
  msg.style.color = r.ok ? '#34d399' : '#fca5a5';
  msg.textContent = d.message || d.error || '';
}});

document.getElementById('crTokForm').addEventListener('submit', async (e) => {{
  e.preventDefault();
  creatorToken = document.getElementById('crTokInput').value.trim();
  if (!creatorToken) return;
  await loadCreatorProfile();
  if (!creatorToken) document.getElementById('tokMsg').textContent = 'Invalid creator token.';
}});

document.getElementById('crSignOutBtn').addEventListener('click', () => {{
  sessionStorage.removeItem('andromeda_creator_token');
  creatorToken = '';
  setSignedOutUI();
}});
document.getElementById('copyMyTokenBtn').addEventListener('click', (e) => {{
  if (navigator.clipboard && creatorToken) navigator.clipboard.writeText(creatorToken);
  e.currentTarget.textContent = 'Copied ✓';
}});

document.getElementById('crPayoutSetForm').addEventListener('submit', async (e) => {{
  e.preventDefault();
  const msg = document.getElementById('psMsg');
  const r = await fetch('/api/creator/payout-settings', {{
    method: 'POST', headers: crHeaders(),
    body: JSON.stringify({{ payout_method: document.getElementById('psMethod').value, destination: document.getElementById('psDest').value.trim() }})
  }});
  const d = await r.json();
  msg.style.color = r.ok && d.ok ? '#34d399' : '#fca5a5';
  msg.textContent = r.ok && d.ok ? ('Saved ✓ (' + (d.payoutDestinationMasked || '') + ')') : (d.error || 'Error');
  if (r.ok && d.ok) loadCreatorProfile();
}});

document.getElementById('insertSampleBtn').addEventListener('click', () => {{
  document.getElementById('asSlug').value = 'clean-seo-brief-skill';
  document.getElementById('asSlash').value = '/seo-brief';
  document.getElementById('asAt').value = '@seo-brief';
  document.getElementById('asTitleEn').value = 'Clean SEO Content Brief Architect';
  document.getElementById('asTitleEs').value = 'Arquitecto de Briefs SEO';
  document.getElementById('asTagEn').value = 'Generates structured editorial SEO briefs with search intent and outline.';
  document.getElementById('asTagEs').value = 'Genera briefs editoriales SEO estructurados con intención de búsqueda.';
  document.getElementById('asDescEn').value = 'A verified markdown skill that builds data-backed content briefs and heading structures.';
  document.getElementById('asDescEs').value = 'Una skill verificada en markdown que genera briefs SEO y estructuras de encabezados.';
  document.getElementById('asStepsEn').value = 'Install in 1 click from Marketplace\\nOpen Guía Maestro\\nInvoke with /seo-brief or @seo-brief\\nExport Markdown brief to your workspace';
  document.getElementById('asStepsEs').value = 'Instala en 1 clic desde Marketplace\\nAbre Guía Maestro\\nInvoca con /seo-brief o @seo-brief\\nExporta el brief Markdown a tu espacio';
  document.getElementById('asPrompts').value = '/seo-brief Create a brief for B2B AI automation in 2026\\n@seo-brief Compare 5 target keywords for enterprise SaaS';
  document.getElementById('asBundle').value = JSON.stringify({{ skill_md: '# Clean SEO Content Brief Architect\\n\\n## Instructions\\n1. Analyze target keyword intent.\\n2. Draft H1-H3 outline with FAQ schema.', version: '1.0.0' }}, null, 2);
}});

document.getElementById('crAssetForm').addEventListener('submit', async (e) => {{
  e.preventDefault();
  const msg = document.getElementById('asMsg');
  const box = document.getElementById('sastResultBox');
  let bundleObj;
  try {{ bundleObj = JSON.parse(document.getElementById('asBundle').value); }}
  catch (_err) {{ bundleObj = {{ skill_md: document.getElementById('asBundle').value }}; }}
  const priceCents = Math.round(Number(document.getElementById('asPrice').value || 0) * 100);
  const payload = {{
    slug: document.getElementById('asSlug').value.trim(),
    asset_type: document.getElementById('asType').value,
    category: document.getElementById('asCat').value.trim(),
    price_cents: priceCents,
    slash_command: document.getElementById('asSlash').value.trim(),
    at_trigger: document.getElementById('asAt').value.trim(),
    title_en: document.getElementById('asTitleEn').value.trim(),
    title_es: document.getElementById('asTitleEs').value.trim(),
    tagline_en: document.getElementById('asTagEn').value.trim(),
    tagline_es: document.getElementById('asTagEs').value.trim(),
    description_en: document.getElementById('asDescEn').value.trim(),
    description_es: document.getElementById('asDescEs').value.trim(),
    setup_steps_en: document.getElementById('asStepsEn').value.split('\\n').map((s) => s.trim()).filter(Boolean),
    setup_steps_es: document.getElementById('asStepsEs').value.split('\\n').map((s) => s.trim()).filter(Boolean),
    example_prompts: document.getElementById('asPrompts').value.split('\\n').map((s) => s.trim()).filter(Boolean),
    permissions: document.getElementById('asPerms').value.split(',').map((s) => s.trim()).filter(Boolean),
    bundle: bundleObj,
  }};
  const r = await fetch('/api/creator/assets', {{ method: 'POST', headers: crHeaders(), body: JSON.stringify(payload) }});
  const d = await r.json();
  msg.style.color = r.ok && d.ok ? '#34d399' : '#fca5a5';
  msg.textContent = r.ok && d.ok ? ('Submitted ✓ Status: ' + (d.reviewStatus || (d.asset && d.asset.reviewStatus) || 'in_review')) : (d.error || 'Submission rejected');
  const rep = d.securityReport || d.security_report || (d.asset && (d.asset.securityReport || d.asset.security_report));
  if (rep) {{
    box.style.display = 'block';
    box.className = rep.passed ? 'mp-notice-ok' : 'mp-notice-err';
    box.replaceChildren();
    const h = document.createElement('strong');
    h.textContent = 'SAST Pre-Scan: ' + rep.score + '/100 · Risk: ' + String(rep.riskLevel || '').toUpperCase() + ' · ' + (rep.passed ? 'PASSED' : 'BLOCKED');
    box.appendChild(h);
    if (rep.findings && rep.findings.length) {{
      const ul = document.createElement('ul'); ul.style.margin = '8px 0 0';
      rep.findings.forEach((f) => {{ const li = document.createElement('li'); li.textContent = typeof f === 'string' ? f : JSON.stringify(f); ul.appendChild(li); }});
      box.appendChild(ul);
    }}
  }}
  if (r.ok && d.ok) loadCreatorProfile();
}});

document.getElementById('crPayoutReqForm').addEventListener('submit', async (e) => {{
  e.preventDefault();
  const msg = document.getElementById('prMsg');
  const cents = Math.round(Number(document.getElementById('prAmt').value || 0) * 100);
  const r = await fetch('/api/creator/payouts/request', {{
    method: 'POST', headers: crHeaders(),
    body: JSON.stringify({{ amount_cents: cents, payout_method: document.getElementById('prMethod').value, destination: document.getElementById('prDest').value.trim() }})
  }});
  const d = await r.json();
  msg.style.color = r.ok && d.ok ? '#34d399' : '#fca5a5';
  msg.textContent = r.ok && d.ok ? 'Payout requested ✓' : (d.error || 'Payout failed');
  if (r.ok && d.ok) loadWallet();
}});

loadCreatorProfile();
</script></body></html>"""


def render_marketplace_404_html(
    *,
    nonce: str,
    lang: str,
    ver: str,
    common_css: str,
    header_html: str,
    a11y_js: str,
    base_url: str,
    kind: str = "asset",
) -> str:
    es = lang == "es"
    pub = base_url.rstrip("/")
    if kind == "developer":
        h1 = "Desarrollador no encontrado" if es else "Developer Not Found"
        p = "El perfil de desarrollador que buscas no existe o aún no está verificado." if es else "The developer profile you requested does not exist or is not verified yet."
    else:
        h1 = "Activo no encontrado" if es else "Asset Not Found"
        p = "El activo certificado que buscas no existe o no está publicado en la tienda." if es else "The certified asset you requested does not exist or is not currently published."
    head = _seo_head(
        title=f"{h1} — ANDROMEDA OS Marketplace",
        description=p,
        og_type="website",
        og_url=f"{pub}/marketplace",
        lang=lang,
        common_css=common_css,
    )
    return f"""{head}
<body>
{header_html}
<main id="main-content" tabindex="-1" class="mp-wrap" style="max-width:720px;padding-top:64px">
  <div class="card" style="padding:36px;text-align:center;align-items:center">
    <span class="badge">404 · ANDROMEDA MARKETPLACE</span>
    <h1 style="font-family:'Space Grotesk',sans-serif;font-size:32px;margin:6px 0">{h1}</h1>
    <p style="color:#94a3b8;max-width:480px;margin:0 0 18px">{p}</p>
    <div style="display:flex;gap:10px;flex-wrap:wrap;justify-content:center">
      <a class="btn btn-primary" href="/marketplace">{'Explorar Marketplace →' if es else 'Browse Marketplace →'}</a>
      <a class="btn btn-ghost" href="/creator">{'Portal de Creadores' if es else 'Creator Portal'}</a>
    </div>
  </div>
</main>
{render_enterprise_footer(lang, ver)}
<script nonce="{nonce}">
{a11y_js}
</script></body></html>"""

