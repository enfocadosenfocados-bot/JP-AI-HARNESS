"""ANDROMEDA OS — Commercial SaaS Portal, Download Center, Customer Portal & Admin.

Routes:
- `/`                         : High-conversion Landing Page (deep-space editorial Bento design)
- `/download`                 : Lightweight Desktop Installers (.exe/.AppImage/.dmg) + Mobile PWA + QR
- `/portal?token=...`         : Customer Portal (License, Downloads, Cloud 24/7 Instance, Agency Sub-Licenses)
- `/admin`                    : Admin Control Center (KPIs, Tenants, Cloud 24/7, Stripe/Hetzner/Releases)
- `/api/health`               : Health check
- `/api/plans`                : Pricing plans + Marketplace
- `/api/marketplace`          : GET live categorized Skills & Plugins
- `/api/marketplace/publish`  : POST sync new Skill/Plugin from Harness Hub
- `/api/releases/latest`      : Latest packaged version metadata for auto-updater
- `/api/license/verify`       : Online HMAC + DB status check (blocks suspended/revoked keys)
- `/api/checkout`             : Instant sandbox checkout or redirect to Stripe Checkout
- `/api/stripe/checkout`      : Stripe Checkout session endpoint
- `/api/stripe/webhook`       : Stripe webhook handler (checkout completed, failed, deleted)
- `/api/portal`               : Customer portal JSON payload (?token=...)
- `/api/cloud/instances`      : List Cloud 24/7 instances (admin)
- `/api/cloud/provision`      : Provision isolated Cloud 24/7 instance (local-systemd or hetzner-api)
- `/api/cloud/action`         : Control Cloud 24/7 instance (start/stop/restart/status/delete)
- `/api/agency/sub-license`   : Create isolated sub-license ANDR-CLIENT-... (up to 25)
- `/api/agency/sub-licenses`  : List agency sub-licenses (?token=...)
- `/api/admin/overview`       : Full admin KPIs, tenants, instances, config
- `/api/admin/tenants`        : GET/POST tenants
- `/api/admin/tenants/status` : POST suspend/reactivate/change plan
- `/api/admin/config`         : POST Stripe, Hetzner & release settings
"""

from __future__ import annotations

import hashlib
import hmac
import html as html_lib
import json
import os
import secrets
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

try:
    from cloud_provisioner import control_instance, provision_instance
except ImportError:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from cloud_provisioner import control_instance, provision_instance


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "andromeda_saas.db"
LICENSE_SECRET = os.environ.get("ANDROMEDA_LICENSE_SECRET", "andromeda-os-hmac-v1-signing-secret")
ADMIN_KEY = os.environ.get("ANDROMEDA_ADMIN_KEY", "andromeda-admin-2026")
PUBLIC_HOST = os.environ.get("ANDROMEDA_PUBLIC_HOST", "77.216.162.95")
GITHUB_REPO = "https://github.com/enfocadosenfocados-bot/JP-AI-HARNESS"
GITHUB_RELEASES = f"{GITHUB_REPO}/releases"
MOBILE_PWA_URL = f"http://{PUBLIC_HOST}:4849/mobile"

PLANS = [
    {
        "id": "COMMUNITY",
        "name": "Community (Open Source)",
        "priceUsd": 0,
        "annualUsd": 0,
        "tagline": "Harness local BYOK / Ollama + Motor Rust + Plugins & Skills (/ y @) + 30 MCP Tools",
        "cta": "Descargar Gratis",
        "features": [
            "Instalador nativo ligero (.exe / .AppImage / .dmg)",
            "Motor Rust + ahorro lean-ctx (60–95% tokens)",
            "Plugins & Skills por categoría invocables con / y @",
            "Modelos locales Ollama ($0) o tus propias API keys",
            "30 herramientas MCP nativas · 1 Super Empresa",
        ],
    },
    {
        "id": "PRO",
        "name": "Pro (Desktop + Sync)",
        "priceUsd": 29,
        "annualUsd": 24,
        "tagline": "Super Empresas ilimitadas, Auto-Mejora, Setup Auto HITL, Vault AES-256, ROI & AppSec",
        "cta": "Obtener Licencia Pro",
        "features": [
            "Todo lo de Community sin límites",
            "Creador de Super Empresas + refresco automático",
            "Setup Auto HITL con navegador persistente",
            "Andromeda Vault AES-256 + AppSec SAST + ROI Live",
            "Actualizaciones prioritarias y soporte por correo",
        ],
    },
    {
        "id": "CLOUD",
        "name": "Cloud Hosted 24/7",
        "priceUsd": 79,
        "annualUsd": 65,
        "tagline": "Instancia dedicada 24/7 aislada sin tocar VPS, Gateway Omnicanal + Panel Móvil PWA",
        "cta": "Lanzar Cloud 24/7",
        "features": [
            "Instancia dedicada 24/7 aislada (cgroups / Hetzner)",
            "Gateway Omnicanal (WhatsApp, Telegram, Discord, Slack)",
            "Panel Móvil PWA + acceso remoto desde el celular",
            "Backups automáticos y reinicio 1-clic desde /portal",
            "Todo lo incluido en el plan Pro",
        ],
    },
    {
        "id": "AGENCY",
        "name": "Agency Multi-Tenant",
        "priceUsd": 199,
        "annualUsd": 165,
        "tagline": "Hasta 25 clientes aislados, 3 nodos Cloud incluidos, White-Label, Audit Trail y RBAC",
        "cta": "Plan Agency",
        "features": [
            "Hasta 25 sub-licencias aisladas (ANDR-CLIENT-...)",
            "3 instancias Cloud 24/7 incluidas (extra $29/mes)",
            "White-Label, Audit Trail Replay exportable y RBAC",
            "Shared Knowledge Graph entre equipos",
            "Rev-Share 80/20 en Andromeda Hub Marketplace",
        ],
    },
]

SEED_MARKETPLACE_ITEMS = [
    {
        "slug": "motionsites-web-builder",
        "kind": "Skill",
        "category": "Desarrollo Web & Landing",
        "title": "MotionSites Cinematic Web Builder",
        "priceUsd": 0,
        "creator": "Motionsites-AI / Andromeda",
        "desc": "16 diseños web de clase mundial, efectos liquid-glass y autoverificación visual para landings de alta conversión.",
        "slashCommand": "/web-builder",
        "sourceRepo": "https://github.com/Motionsites-AI/claude-skill",
    },
    {
        "slug": "hormozi-marketing-team",
        "kind": "Skill",
        "category": "Marketing & Ventas",
        "title": "Hormozi Marketing Team & Council (50+ Frameworks)",
        "priceUsd": 0,
        "creator": "Hormozi Skills / Andromeda",
        "desc": "Grand Slam Offers, pricing, hooks, anuncios y debate de consejo estratégico invocable en cualquier bot.",
        "slashCommand": "/hormozi",
        "sourceRepo": "https://github.com/elkadrinaoufal1996/hormozi-marketing-ultimate",
    },
    {
        "slug": "reverse-api-engineer",
        "kind": "Plugin",
        "category": "Automatización & APIs",
        "title": "Reverse API Engineer (Web → Typed API)",
        "priceUsd": 0,
        "creator": "kalil0321 / Andromeda",
        "desc": "Convierte endpoints HTTP/XHR de cualquier web en clientes API tipados listos para tus bots.",
        "slashCommand": "/reverse-api",
        "sourceRepo": "https://github.com/kalil0321/reverse-api-engineer",
    },
    {
        "slug": "sellbird-b2b-outreach",
        "kind": "Plugin",
        "category": "Marketing & Ventas",
        "title": "Sellbird B2B Lead Finder & Outreach",
        "priceUsd": 0,
        "creator": "ethanplusai / Andromeda",
        "desc": "Encuentra negocios B2B por ciudad e industria y genera secuencias de prospección con control humano.",
        "slashCommand": "/sellbird",
        "sourceRepo": "https://github.com/ethanplusai/sellbird",
    },
    {
        "slug": "blueprint-saas-b2b",
        "kind": "Super Empresa",
        "category": "Finanzas & Operaciones",
        "title": "SaaS B2B Autonomous Studio (8 Bots)",
        "priceUsd": 49,
        "creator": "Andromeda Core",
        "desc": "Organigrama completo para lanzar, vender y dar soporte a un SaaS B2B con métricas de ROI en vivo.",
        "slashCommand": "/saas-b2b",
        "sourceRepo": GITHUB_REPO,
    },
    {
        "slug": "plugin-roi-cockpit",
        "kind": "Plugin",
        "category": "Finanzas & Operaciones",
        "title": "Andromeda Commerce & Licenses Cockpit",
        "priceUsd": 0,
        "creator": "Andromeda Labs",
        "desc": "Widget interactivo conectado a andromeda-web para monitorear MRR y emitir licencias ANDR-...",
        "slashCommand": "/commerce",
        "sourceRepo": GITHUB_REPO,
    },
]

DEFAULT_CONFIG = {
    "latest_version": "2.0.0",
    "release_notes": "Lanzamiento ANDROMEDA OS v2.0.0: Hub unificado de Plugins & Skills (/ y @), verificación real de licencias, Cloud 24/7 aislado y acceso Móvil PWA.",
    "win_url": f"{GITHUB_RELEASES}/latest/download/ANDROMEDA-OS-Setup-2.0.0.exe",
    "linux_url": f"{GITHUB_RELEASES}/latest/download/ANDROMEDA-OS-2.0.0.AppImage",
    "mac_url": f"{GITHUB_RELEASES}/latest/download/ANDROMEDA-OS-2.0.0.dmg",
    "stripe_secret_key": os.environ.get("STRIPE_SECRET_KEY", ""),
    "stripe_webhook_secret": os.environ.get("STRIPE_WEBHOOK_SECRET", ""),
    "stripe_price_pro": os.environ.get("STRIPE_PRICE_PRO", ""),
    "stripe_price_cloud": os.environ.get("STRIPE_PRICE_CLOUD", ""),
    "stripe_price_agency": os.environ.get("STRIPE_PRICE_AGENCY", ""),
    "hetzner_token": os.environ.get("HETZNER_API_TOKEN", ""),
}

VALID_PLANS = {"COMMUNITY", "PRO", "CLOUD", "AGENCY", "CLIENT"}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS tenants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE,
            plan TEXT NOT NULL,
            license_key TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            mrr_usd REAL NOT NULL DEFAULT 0,
            access_token TEXT NOT NULL DEFAULT '',
            stripe_customer_id TEXT NOT NULL DEFAULT '',
            stripe_subscription_id TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS cloud_instances (
            slug TEXT PRIMARY KEY,
            tenant_slug TEXT NOT NULL,
            backend TEXT NOT NULL DEFAULT 'local-systemd',
            port INTEGER NOT NULL DEFAULT 0,
            host TEXT NOT NULL DEFAULT '',
            url TEXT NOT NULL DEFAULT '',
            mobile_url TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'online',
            memory_limit TEXT NOT NULL DEFAULT '1536M',
            server_id TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS agency_sub_licenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agency_slug TEXT NOT NULL,
            client_name TEXT NOT NULL,
            client_email TEXT NOT NULL,
            sub_slug TEXT NOT NULL UNIQUE,
            license_key TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS app_config (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS marketplace_items (
            slug TEXT PRIMARY KEY,
            kind TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'General',
            title TEXT NOT NULL,
            price_usd REAL NOT NULL DEFAULT 0,
            creator TEXT NOT NULL DEFAULT 'Community',
            description TEXT NOT NULL DEFAULT '',
            slash_command TEXT NOT NULL DEFAULT '',
            source_repo TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );
        """
    )
    # Safe column migrations for pre-existing tenants DB
    existing_cols = {r["name"] for r in conn.execute("PRAGMA table_info(tenants)").fetchall()}
    for col, ddl in [
        ("access_token", "ALTER TABLE tenants ADD COLUMN access_token TEXT NOT NULL DEFAULT ''"),
        ("stripe_customer_id", "ALTER TABLE tenants ADD COLUMN stripe_customer_id TEXT NOT NULL DEFAULT ''"),
        ("stripe_subscription_id", "ALTER TABLE tenants ADD COLUMN stripe_subscription_id TEXT NOT NULL DEFAULT ''"),
    ]:
        if col not in existing_cols:
            conn.execute(ddl)

    # Backfill empty access_tokens
    rows = conn.execute("SELECT id FROM tenants WHERE access_token = ''").fetchall()
    for r in rows:
        conn.execute("UPDATE tenants SET access_token = ? WHERE id = ?", (secrets.token_urlsafe(18), r["id"]))

    for k, v in DEFAULT_CONFIG.items():
        conn.execute("INSERT OR IGNORE INTO app_config (key, value) VALUES (?, ?)", (k, v))

    for item in SEED_MARKETPLACE_ITEMS:
        conn.execute(
            """
            INSERT OR IGNORE INTO marketplace_items
            (slug, kind, category, title, price_usd, creator, description, slash_command, source_repo, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["slug"],
                item["kind"],
                item["category"],
                item["title"],
                float(item["priceUsd"]),
                item["creator"],
                item["desc"],
                item["slashCommand"],
                item["sourceRepo"],
                _now_iso(),
            ),
        )
    conn.commit()
    return conn


def get_config() -> dict[str, str]:
    with _db() as conn:
        rows = conn.execute("SELECT key, value FROM app_config").fetchall()
    cfg = dict(DEFAULT_CONFIG)
    for r in rows:
        cfg[r["key"]] = r["value"]
    return cfg


def get_marketplace_items() -> list[dict[str, Any]]:
    with _db() as conn:
        rows = conn.execute("SELECT * FROM marketplace_items ORDER BY created_at DESC").fetchall()
    return [
        {
            "slug": r["slug"],
            "kind": r["kind"],
            "category": r["category"],
            "title": r["title"],
            "priceUsd": r["price_usd"],
            "creator": r["creator"],
            "desc": r["description"],
            "slashCommand": r["slash_command"],
            "sourceRepo": r["source_repo"],
            "createdAt": r["created_at"],
        }
        for r in rows
    ]


def issue_license(plan: str, slug: str) -> str:
    p = (plan or "PRO").strip().upper()
    if p not in VALID_PLANS:
        p = "PRO"
    t = "".join(c for c in (slug or "USER").upper() if c.isalnum())[:10] or "USER"
    payload = f"ANDR-{p}-{t}"
    sig = hmac.new(LICENSE_SECRET.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:10].upper()
    return f"{payload}-{sig}"


def verify_license_full(license_key: str) -> dict[str, Any]:
    raw = (license_key or "").strip().upper()
    parts = raw.split("-")
    if len(parts) != 4 or parts[0] != "ANDR":
        return {"ok": False, "valid": False, "error": "Formato inválido. Debe ser ANDR-PLAN-TENANT-FIRMA."}
    _, plan, tenant, sig = parts
    if plan not in VALID_PLANS:
        return {"ok": False, "valid": False, "error": f"Plan desconocido: {plan}"}
    expected = hmac.new(
        LICENSE_SECRET.encode("utf-8"),
        f"ANDR-{plan}-{tenant}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:10].upper()
    if not hmac.compare_digest(sig, expected):
        return {"ok": False, "valid": False, "error": "Firma criptográfica inválida."}

    with _db() as conn:
        row = conn.execute("SELECT status, plan, slug FROM tenants WHERE UPPER(license_key) = ?", (raw,)).fetchone()
        if row:
            if row["status"] != "active":
                return {
                    "ok": True,
                    "valid": False,
                    "status": row["status"],
                    "plan": row["plan"],
                    "tenant": row["slug"],
                    "error": f"Licencia en estado '{row['status']}'. Renueva tu suscripción para reactivar.",
                }
            return {"ok": True, "valid": True, "status": "active", "plan": row["plan"], "tenant": row["slug"]}

        sub = conn.execute(
            "SELECT status, sub_slug, agency_slug FROM agency_sub_licenses WHERE UPPER(license_key) = ?",
            (raw,),
        ).fetchone()
        if sub:
            if sub["status"] != "active":
                return {
                    "ok": True,
                    "valid": False,
                    "status": sub["status"],
                    "plan": "CLIENT",
                    "tenant": sub["sub_slug"],
                    "error": "Sub-licencia Agency suspendida.",
                }
            agency = conn.execute("SELECT status FROM tenants WHERE slug = ?", (sub["agency_slug"],)).fetchone()
            if agency and agency["status"] != "active":
                return {
                    "ok": True,
                    "valid": False,
                    "status": "suspended",
                    "plan": "CLIENT",
                    "tenant": sub["sub_slug"],
                    "error": "La cuenta Agency principal está suspendida.",
                }
            return {"ok": True, "valid": True, "status": "active", "plan": "CLIENT", "tenant": sub["sub_slug"]}

    # Cryptographically valid standalone key (not suspended in DB)
    return {"ok": True, "valid": True, "status": "active", "plan": plan, "tenant": tenant}


def upsert_tenant(
    name: str,
    email: str,
    plan: str,
    slug: str = "",
    stripe_customer_id: str = "",
    stripe_subscription_id: str = "",
) -> dict[str, Any]:
    clean_plan = (plan or "PRO").strip().upper()
    if clean_plan not in {"COMMUNITY", "PRO", "CLOUD", "AGENCY"}:
        clean_plan = "PRO"
    base_slug = (slug or name or "CLIENT").strip().upper()
    clean_slug = "".join(c for c in base_slug if c.isalnum())[:10] or "CLIENT"
    price_map = {p["id"]: float(p["priceUsd"]) for p in PLANS}
    mrr = price_map.get(clean_plan, 29.0)
    lic = issue_license(clean_plan, clean_slug)
    token = secrets.token_urlsafe(18)

    with _db() as conn:
        existing = conn.execute("SELECT access_token FROM tenants WHERE slug = ?", (clean_slug,)).fetchone()
        if existing and existing["access_token"]:
            token = existing["access_token"]
        conn.execute(
            """
            INSERT INTO tenants (name, email, slug, plan, license_key, status, mrr_usd, access_token, stripe_customer_id, stripe_subscription_id, created_at)
            VALUES (?, ?, ?, ?, ?, 'active', ?, ?, ?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
              name=excluded.name,
              email=excluded.email,
              plan=excluded.plan,
              license_key=excluded.license_key,
              status='active',
              mrr_usd=excluded.mrr_usd,
              stripe_customer_id=CASE WHEN excluded.stripe_customer_id!='' THEN excluded.stripe_customer_id ELSE tenants.stripe_customer_id END,
              stripe_subscription_id=CASE WHEN excluded.stripe_subscription_id!='' THEN excluded.stripe_subscription_id ELSE tenants.stripe_subscription_id END
            """,
            (
                name.strip() or clean_slug,
                email.strip() or f"{clean_slug.lower()}@client.local",
                clean_slug,
                clean_plan,
                lic,
                mrr,
                token,
                stripe_customer_id,
                stripe_subscription_id,
                _now_iso(),
            ),
        )
    return {
        "ok": True,
        "slug": clean_slug,
        "plan": clean_plan,
        "mrrUsd": mrr,
        "licenseKey": lic,
        "status": "active",
        "accessToken": token,
        "portalUrl": f"/portal?token={token}",
    }


def _create_stripe_checkout(name: str, email: str, plan: str, host_header: str) -> dict[str, Any] | None:
    cfg = get_config()
    sk = cfg.get("stripe_secret_key", "").strip()
    price_id = cfg.get(f"stripe_price_{plan.lower()}", "").strip()
    if not sk or not price_id:
        return None
    scheme = "https" if "https" in host_header else "http"
    base_url = f"{scheme}://{host_header}" if host_header else f"http://{PUBLIC_HOST}:4880"
    data = urllib.parse.urlencode(
        {
            "mode": "subscription",
            "customer_email": email,
            "line_items[0][price]": price_id,
            "line_items[0][quantity]": "1",
            "success_url": f"{base_url}/portal?stripe=success&session_id={{CHECKOUT_SESSION_ID}}",
            "cancel_url": f"{base_url}/#pricing",
            "metadata[name]": name,
            "metadata[email]": email,
            "metadata[plan]": plan,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.stripe.com/v1/checkout/sessions",
        data=data,
        headers={
            "Authorization": f"Bearer {sk}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            session = json.loads(resp.read().decode("utf-8"))
            return {"ok": True, "mode": "stripe", "checkoutUrl": session.get("url"), "sessionId": session.get("id")}
    except Exception:
        return None


def _do_provision(tenant_slug: str, plan: str, backend: str = "local-systemd") -> dict[str, Any]:
    cfg = get_config()
    with _db() as conn:
        rows = conn.execute("SELECT port FROM cloud_instances WHERE port > 0").fetchall()
        reserved = {int(r["port"]) for r in rows}
    res = provision_instance(
        slug=tenant_slug,
        plan=plan,
        backend=backend,
        hetzner_token=cfg.get("hetzner_token", ""),
        reserved_ports=reserved,
    )
    if res.get("ok"):
        with _db() as conn:
            conn.execute(
                """
                INSERT INTO cloud_instances (slug, tenant_slug, backend, port, host, url, mobile_url, status, memory_limit, server_id, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(slug) DO UPDATE SET
                  backend=excluded.backend, port=excluded.port, host=excluded.host,
                  url=excluded.url, mobile_url=excluded.mobile_url, status=excluded.status,
                  memory_limit=excluded.memory_limit, server_id=excluded.server_id
                """,
                (
                    res["slug"],
                    tenant_slug.upper(),
                    res["backend"],
                    int(res.get("port") or 0),
                    str(res.get("host") or ""),
                    str(res.get("url") or ""),
                    str(res.get("mobileUrl") or ""),
                    str(res.get("status") or "online"),
                    str(res.get("memoryLimit") or "1536M"),
                    str(res.get("serverId") or ""),
                    _now_iso(),
                ),
            )
    return res


def _common_css() -> str:
    return """
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(circle at 18% 0%,#0f1f40 0%,#050811 48%,#03050c 100%);color:#e6eefc;font-family:'Plus Jakarta Sans',system-ui,sans-serif;line-height:1.55;min-height:100vh}
header{display:flex;justify-content:space-between;align-items:center;padding:16px 32px;border-bottom:1px solid rgba(56,189,248,.16);background:rgba(7,12,25,.84);position:sticky;top:0;z-index:30;backdrop-filter:blur(14px);flex-wrap:wrap;gap:12px}
.logo{font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:19px;letter-spacing:1.2px;text-decoration:none;background:linear-gradient(90deg,#38bdf8,#34d399,#818cf8);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
nav{display:flex;align-items:center;gap:18px;flex-wrap:wrap}
nav a{color:#cbd5e1;text-decoration:none;font-size:13.5px;font-weight:600;transition:.15s}nav a:hover{color:#34d399}
.wrap{max-width:1160px;margin:0 auto;padding:40px 20px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;padding:11px 20px;border-radius:10px;text-decoration:none;font-weight:700;font-size:14px;cursor:pointer;border:0;transition:transform .15s,opacity .15s}
.btn:hover{transform:translateY(-1px);opacity:.95}
.btn-primary{background:linear-gradient(90deg,#34d399,#38bdf8);color:#041016}
.btn-ghost{background:rgba(15,23,42,.75);border:1px solid rgba(56,189,248,.35);color:#e2e8f0}
.btn-danger{background:rgba(239,68,68,.15);border:1px solid rgba(239,68,68,.45);color:#fca5a5}
.btn-sm{padding:7px 12px;font-size:12px;border-radius:8px}
.card{background:rgba(12,19,36,.85);border:1px solid rgba(56,189,248,.16);border-radius:16px;padding:22px;display:flex;flex-direction:column;gap:10px;backdrop-filter:blur(10px)}
.badge{display:inline-block;font-size:10.5px;font-weight:700;color:#38bdf8;letter-spacing:.7px;text-transform:uppercase}
.pill-ok{display:inline-block;padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700;background:rgba(52,211,153,.16);color:#34d399}
.pill-warn{display:inline-block;padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700;background:rgba(245,158,11,.16);color:#fbbf24}
.pill-bad{display:inline-block;padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700;background:rgba(239,68,68,.16);color:#f87171}
code{background:#050811;border:1px solid #1e293b;color:#38bdf8;padding:3px 7px;border-radius:6px;font-size:12px}
input,select,textarea{background:#050811;border:1px solid #1e293b;color:#f8fafc;padding:9px 12px;border-radius:9px;font-size:13.5px;font-family:inherit}
footer{text-align:center;padding:34px 20px;color:#64748b;font-size:13px;border-top:1px solid rgba(255,255,255,.06);margin-top:64px}
"""


def _header(active: str = "") -> str:
    return f"""<header>
  <a class="logo" href="/">🌌 ANDROMEDA OS</a>
  <nav>
    <a href="/#modules" style="{'color:#34d399' if active=='home' else ''}">Módulos</a>
    <a href="/#pricing">Pricing</a>
    <a href="/#marketplace">Plugins &amp; Skills</a>
    <a href="/download" style="{'color:#34d399' if active=='download' else ''}">Descargar App</a>
    <a href="/portal" style="{'color:#34d399' if active=='portal' else ''}">Mi Portal</a>
    <a href="/admin" style="{'color:#34d399' if active=='admin' else ''}">Admin SaaS</a>
  </nav>
</header>"""


def render_landing_html() -> str:
    cfg = get_config()
    mp_items = get_marketplace_items()
    categories = sorted({m["category"] for m in mp_items})

    plan_cards = "".join(
        f"""
        <div class="card {'featured' if p['id']=='PRO' else ''}">
          <div style="display:flex;justify-content:space-between;align-items:center">
            <span class="badge">{html_lib.escape(p['id'])}</span>
            {'<span style="font-size:10px;font-weight:800;background:#34d399;color:#041016;padding:3px 8px;border-radius:999px">MÁS POPULAR</span>' if p['id']=='PRO' else ''}
          </div>
          <h3 style="margin:2px 0 0;font-size:19px">{html_lib.escape(p['name'])}</h3>
          <div class="price" data-monthly="{p['priceUsd']}" data-annual="{p['annualUsd']}">${p['priceUsd']}<span>/mes</span></div>
          <p style="font-size:13px;color:#94a3b8;margin:0">{html_lib.escape(p['tagline'])}</p>
          <ul style="list-style:none;padding:0;margin:6px 0 10px;display:flex;flex-direction:column;gap:7px;font-size:13px;color:#cbd5e1;flex:1">
            {''.join(f'<li>✓ {html_lib.escape(f)}</li>' for f in p['features'])}
          </ul>
          {
            f'<a class="btn btn-ghost" href="/download">{html_lib.escape(p["cta"])}</a>'
            if p['priceUsd'] == 0
            else f'<button class="btn {"btn-primary" if p["id"] in ("PRO","CLOUD") else "btn-ghost"}" onclick="openCheckout(\'{p["id"]}\', {p["priceUsd"]}, \'{html_lib.escape(p["name"])}\')">{html_lib.escape(p["cta"])}</button>'
          }
        </div>
        """
        for p in PLANS
    )

    cat_buttons = "".join(
        f'<button class="cat-pill" onclick="filterCat(\'{html_lib.escape(c)}\', this)">{html_lib.escape(c)}</button>'
        for c in categories
    )

    mp_cards = "".join(
        f"""
        <div class="card mp-card" data-cat="{html_lib.escape(m['category'])}">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:6px">
            <span class="badge">{html_lib.escape(m['kind'])} · {'GRATIS' if m['priceUsd']==0 else '$' + str(int(m['priceUsd']))}</span>
            <span style="font-size:10px;background:rgba(129,140,248,.16);color:#a5b4fc;padding:3px 8px;border-radius:999px;font-weight:600">{html_lib.escape(m['category'])}</span>
          </div>
          <h4 style="margin:2px 0 0;font-size:15.5px">{html_lib.escape(m['title'])}</h4>
          <p style="font-size:13px;color:#94a3b8;margin:0;flex:1">{html_lib.escape(m['desc'])}</p>
          <div style="display:flex;gap:6px;flex-wrap:wrap">
            <code>{html_lib.escape(m['slashCommand'] or '/' + m['slug'])}</code>
            <code>@{html_lib.escape((m['slashCommand'] or m['slug']).lstrip('/'))}</code>
          </div>
          <div style="font-size:12px;color:#64748b">Por {html_lib.escape(m['creator'])} · Rev-Share 80/20</div>
        </div>
        """
        for m in mp_items
    )

    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ANDROMEDA OS — Autonomous Multi-Agent Company Engine</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
<style>
{_common_css()}
.hero{{max-width:1040px;margin:64px auto 36px;text-align:center;padding:0 20px}}
.hero-pill{{display:inline-block;padding:6px 14px;border-radius:999px;background:rgba(56,189,248,.12);border:1px solid rgba(56,189,248,.32);color:#38bdf8;font-size:11.5px;font-weight:700;letter-spacing:.9px;margin-bottom:18px}}
.hero h1{{font-family:'Space Grotesk',sans-serif;font-size:clamp(34px,5.3vw,64px);line-height:1.05;margin:0 0 20px;background:linear-gradient(180deg,#ffffff 0%,#cbd5e1 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent}}
.hero p{{color:#94a3b8;font-size:18px;max-width:780px;margin:0 auto 28px}}
.actions{{display:flex;gap:12px;justify-content:center;flex-wrap:wrap}}
.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;max-width:980px;margin:40px auto 0}}
.metric{{background:rgba(12,19,36,.78);border:1px solid rgba(56,189,248,.14);border-radius:14px;padding:18px;text-align:left}}
.metric b{{display:block;font-family:'Space Grotesk',sans-serif;font-size:27px;color:#34d399}}
.metric span{{font-size:12.5px;color:#94a3b8}}
.bento{{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:18px}}
.bento .wide{{grid-column:span 2}}
@media(max-width:760px){{.bento .wide{{grid-column:span 1}}}}
.grid4{{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:18px}}
.card.featured{{border-color:#34d399;box-shadow:0 0 38px rgba(52,211,153,.16)}}
.price{{font-family:'Space Grotesk',sans-serif;font-size:38px;font-weight:700}}.price span{{font-size:14px;color:#94a3b8}}
.cat-bar{{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:20px}}
.cat-pill{{background:rgba(15,23,42,.8);border:1px solid rgba(56,189,248,.22);color:#cbd5e1;padding:6px 14px;border-radius:999px;font-size:12px;font-weight:600;cursor:pointer}}
.cat-pill.active,.cat-pill:hover{{border-color:#34d399;color:#34d399;background:rgba(52,211,153,.1)}}
.toggle{{display:inline-flex;background:#0c1324;border:1px solid rgba(56,189,248,.25);border-radius:999px;padding:4px;gap:4px;margin-bottom:22px}}
.toggle button{{background:transparent;border:0;color:#94a3b8;padding:7px 14px;border-radius:999px;font-weight:700;font-size:12.5px;cursor:pointer}}
.toggle button.active{{background:#34d399;color:#041016}}
.steps{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}}
.modal-bg{{display:none;position:fixed;inset:0;background:rgba(2,6,23,.82);backdrop-filter:blur(6px);z-index:50;align-items:center;justify-content:center;padding:16px}}
.modal-bg.open{{display:flex}}
.modal{{width:100%;max-width:460px;background:#0c1324;border:1px solid rgba(52,211,153,.4);border-radius:16px;padding:24px}}
.modal input{{width:100%;margin:6px 0 12px}}
.lic-box{{display:none;margin-top:14px;padding:14px;border-radius:10px;background:#041512;border:1px solid #34d399;color:#a7f3d0;font-size:13px;word-break:break-all}}
</style></head><body>
{_header("home")}
<main>
  <div class="hero">
    <div class="hero-pill">v{html_lib.escape(cfg['latest_version'])} · MOTOR RUST · MULTI-LLM · CLOUD 24/7 + MÓVIL PWA</div>
    <h1>Construye, entrena y opera empresas autónomas con equipos de IA</h1>
    <p>ANDROMEDA OS une un escritorio nativo ligero, un Hub de Plugins &amp; Skills invocables con <code>/comando</code> o <code>@mención</code>, instancias Cloud 24/7 aisladas, Vault AES-256 y control total desde tu celular.</p>
    <div class="actions">
      <a class="btn btn-primary" href="/download">⬇ Descargar App v{html_lib.escape(cfg['latest_version'])} Gratis</a>
      <button class="btn btn-ghost" onclick="openCheckout('PRO', 29, 'Pro (Desktop + Sync)')">🚀 Activar Plan Pro ($29/mes)</button>
      <a class="btn btn-ghost" href="{GITHUB_REPO}" target="_blank">⭐ GitHub Open-Core</a>
    </div>
    <div class="metrics">
      <div class="metric"><b>60–95%</b><span>Ahorro de tokens con lean-ctx Rust</span></div>
      <div class="metric"><b>30+ MCP</b><span>Herramientas nativas + Hub (/ y @)</span></div>
      <div class="metric"><b>AES-256</b><span>Bóveda local de secretos cifrada</span></div>
      <div class="metric"><b>24/7 PWA</b><span>Instancia Cloud dedicada + Móvil</span></div>
    </div>
  </div>

  <section class="wrap" id="modules">
    <h2 style="font-family:'Space Grotesk',sans-serif;font-size:32px;margin:0 0 8px">Todo lo que incluye la plataforma</h2>
    <p style="color:#94a3b8;margin:0 0 24px">Un solo sistema operativo diseñado para fundadores, equipos y agencias que necesitan automatización real.</p>
    <div class="bento">
      <div class="card wide">
        <span class="badge">🚀 CREADOR DE SUPER EMPRESAS</span>
        <h3 style="margin:0">Un objetivo → un equipo completo de bots trabajando</h3>
        <p style="color:#94a3b8;margin:0;font-size:14px">Investiga Web, YouTube y PDFs en paralelo con nuestro motor en Rust, sintetiza playbooks <code>SKILL.md</code> reutilizables, diseña roles especializados y programa auto-refresco periódico.</p>
      </div>
      <div class="card">
        <span class="badge">🔌 PLUGINS &amp; SKILLS HUB</span>
        <h3 style="margin:0">Invoca con / o @</h3>
        <p style="color:#94a3b8;margin:0;font-size:14px">Publica o descarga skills y plugins por categoría (Web, Marketing, APIs, Seguridad, Finanzas) y úsalos al instante en cualquier bot.</p>
      </div>
      <div class="card">
        <span class="badge">⚙️ SETUP AUTO HITL</span>
        <h3 style="margin:0">Onboarding asistido</h3>
        <p style="color:#94a3b8;margin:0;font-size:14px">Configura cuentas, APIs y despliegues paso a paso pausando solo en verificaciones humanas (2FA, pagos, CAPTCHAs).</p>
      </div>
      <div class="card">
        <span class="badge">🛡️ VAULT &amp; APPSEC SAST</span>
        <h3 style="margin:0">Seguridad de grado empresarial</h3>
        <p style="color:#94a3b8;margin:0;font-size:14px">Llaves cifradas AES-256-GCM en local y escáner estático defensivo OWASP Top 10 con reportes accionables.</p>
      </div>
      <div class="card">
        <span class="badge">📱 CONTROL DESDE EL CELULAR</span>
        <h3 style="margin:0">Mobile PWA + Gateway</h3>
        <p style="color:#94a3b8;margin:0;font-size:14px">Supervisa tus bots, aprueba tareas y chatea desde WhatsApp, Telegram, Discord o el panel móvil PWA sin instalar apps pesadas.</p>
      </div>
    </div>
  </section>

  <section class="wrap">
    <h2 style="font-family:'Space Grotesk',sans-serif;font-size:30px;margin:0 0 8px">Cómo funciona en 4 pasos</h2>
    <div class="steps" style="margin-top:18px">
      <div class="card"><span class="badge">PASO 1</span><strong>Descarga ligera</strong><p style="color:#94a3b8;font-size:13px;margin:0">Instalador nativo para Windows, Mac o Linux desde <code>/download</code> (sin clonar repositorios).</p></div>
      <div class="card"><span class="badge">PASO 2</span><strong>Elige tu plan</strong><p style="color:#94a3b8;font-size:13px;margin:0">Community gratis o suscripción Pro / Cloud / Agency con emisión instantánea de licencia <code>ANDR-...</code>.</p></div>
      <div class="card"><span class="badge">PASO 3</span><strong>Activa en 1 clic</strong><p style="color:#94a3b8;font-size:13px;margin:0">Pega tu licencia en la app (o abre tu instancia Cloud 24/7 desde <code>/portal</code>).</p></div>
      <div class="card"><span class="badge">PASO 4</span><strong>Actualizaciones automáticas</strong><p style="color:#94a3b8;font-size:13px;margin:0">Recibe nuevas versiones y mejoras directo desde GitHub Releases sin perder tus bots ni llaves.</p></div>
    </div>
  </section>

  <section class="wrap" id="pricing">
    <h2 style="font-family:'Space Grotesk',sans-serif;font-size:32px;margin:0 0 8px">Planes claros y escalables</h2>
    <p style="color:#94a3b8;margin:0 0 18px">Empieza gratis o escala a Cloud 24/7 aislado (cgroups en Fase 1 → servidor Hetzner dedicado en Fase 2).</p>
    <div class="toggle">
      <button id="billMonthly" class="active" onclick="setBilling('monthly')">Mensual</button>
      <button id="billAnnual" onclick="setBilling('annual')">Anual (-17%)</button>
    </div>
    <div class="grid4">{plan_cards}</div>
  </section>

  <section class="wrap" id="marketplace">
    <h2 style="font-family:'Space Grotesk',sans-serif;font-size:30px;margin:0 0 8px">Andromeda Hub · Plugins &amp; Skills ({len(mp_items)})</h2>
    <p style="color:#94a3b8;margin:0 0 18px">Sincronizado en vivo con el Harness. Filtra por categoría y úsalos en tus bots.</p>
    <div class="cat-bar">
      <button class="cat-pill active" onclick="filterCat('all', this)">Todas</button>
      {cat_buttons}
    </div>
    <div class="grid4">{mp_cards}</div>
  </section>
</main>

<div class="modal-bg" id="checkoutModal">
  <div class="modal">
    <h3 id="coTitle" style="margin:0 0 6px;font-family:'Space Grotesk',sans-serif">Activar Licencia</h3>
    <p id="coPrice" style="color:#94a3b8;font-size:13px;margin:0 0 14px"></p>
    <form onsubmit="submitCheckout(event)">
      <input type="hidden" id="coPlan" value="PRO" />
      <label style="font-size:12px;color:#94a3b8">Nombre o Empresa</label>
      <input id="coName" required placeholder="Ej: Mi Agencia IA" />
      <label style="font-size:12px;color:#94a3b8">Correo electrónico</label>
      <input id="coEmail" type="email" required placeholder="tu@empresa.com" />
      <div style="display:flex;gap:10px;justify-content:flex-end;margin-top:8px">
        <button type="button" class="btn btn-ghost" onclick="closeCheckout()">Cancelar</button>
        <button type="submit" class="btn btn-primary" id="coBtn">Continuar al Portal</button>
      </div>
    </form>
    <div class="lic-box" id="coResult"></div>
  </div>
</div>

<footer>© 2026 ANDROMEDA OS · Plataforma Autónoma Multi-Agente · v{html_lib.escape(cfg['latest_version'])}</footer>
<script>
function setBilling(mode){{
  document.getElementById('billMonthly').classList.toggle('active', mode==='monthly');
  document.getElementById('billAnnual').classList.toggle('active', mode==='annual');
  document.querySelectorAll('.price').forEach(el=>{{
    const v = mode==='annual' ? el.dataset.annual : el.dataset.monthly;
    el.innerHTML = '$' + v + '<span>/mes</span>';
  }});
}}
function filterCat(cat, btn){{
  document.querySelectorAll('.cat-pill').forEach(b=>b.classList.remove('active'));
  if(btn) btn.classList.add('active');
  document.querySelectorAll('.mp-card').forEach(c=>{{
    c.style.display = (cat==='all' || c.dataset.cat===cat) ? 'flex' : 'none';
  }});
}}
function openCheckout(plan, price, label){{
  document.getElementById('coPlan').value=plan;
  document.getElementById('coTitle').textContent='Activar '+label;
  document.getElementById('coPrice').textContent='Plan mensual: $'+price+' USD/mes · Emisión inmediata de licencia ANDR-... y acceso a tu Portal.';
  document.getElementById('coResult').style.display='none';
  document.getElementById('checkoutModal').classList.add('open');
}}
function closeCheckout(){{
  document.getElementById('checkoutModal').classList.remove('open');
}}
async function submitCheckout(e){{
  e.preventDefault();
  const btn=document.getElementById('coBtn');
  btn.disabled=true; btn.textContent='Procesando...';
  try{{
    const r=await fetch('/api/checkout',{{
      method:'POST',
      headers:{{'Content-Type':'application/json'}},
      body:JSON.stringify({{
        name:document.getElementById('coName').value.trim(),
        email:document.getElementById('coEmail').value.trim(),
        plan:document.getElementById('coPlan').value
      }})
    }});
    const d=await r.json();
    if(d.checkoutUrl){{
      window.location.href=d.checkoutUrl;
      return;
    }}
    const box=document.getElementById('coResult');
    box.style.display='block';
    if(d.ok){{
      box.innerHTML='<b>✅ Licencia activada ('+d.plan+')</b><br>Clave: <code>'+d.licenseKey+'</code><br><br><a class="btn btn-primary btn-sm" href="'+d.portalUrl+'">Abrir Mi Portal &amp; Descargar →</a>';
    }}else{{
      box.textContent='Error: '+(d.error||'No se pudo completar');
    }}
  }}catch(err){{
    alert('Error de conexión: '+err);
  }}finally{{
    btn.disabled=false; btn.textContent='Continuar al Portal';
  }}
}}
</script></body></html>"""


def render_download_html() -> str:
    cfg = get_config()
    v = html_lib.escape(cfg["latest_version"])
    win_url = html_lib.escape(cfg["win_url"])
    linux_url = html_lib.escape(cfg["linux_url"])
    mac_url = html_lib.escape(cfg["mac_url"])
    notes = html_lib.escape(cfg["release_notes"])
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Descargar ANDROMEDA OS v{v} — Desktop + Móvil PWA + VPS</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
<style>{_common_css()}</style></head><body>
{_header("download")}
<main class="wrap">
  <span class="badge">CENTRO DE DESCARGAS · v{v}</span>
  <h1 style="font-family:'Space Grotesk',sans-serif;font-size:clamp(30px,4vw,46px);margin:8px 0">Descarga ligera de ANDROMEDA OS</h1>
  <p style="color:#94a3b8;max-width:720px;margin:0 0 28px">Instaladores nativos empaquetados (sin clonar miles de archivos ni instalar dependencias manualmente). {notes}</p>

  <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:18px;margin-bottom:28px">
    <div class="card" id="card-win">
      <span class="badge">WINDOWS 10 / 11 (x64)</span>
      <h3 style="margin:0">ANDROMEDA OS Setup (.exe)</h3>
      <p style="font-size:13px;color:#94a3b8;margin:0;flex:1">Instalador de un clic con actualizaciones automáticas.</p>
      <a class="btn btn-primary" href="{win_url}" target="_blank">⬇ Descargar para Windows</a>
    </div>
    <div class="card" id="card-mac">
      <span class="badge">MACOS (APPLE SILICON / INTEL)</span>
      <h3 style="margin:0">ANDROMEDA OS (.dmg)</h3>
      <p style="font-size:13px;color:#94a3b8;margin:0;flex:1">Arrastra a Aplicaciones y empieza en segundos.</p>
      <a class="btn btn-ghost" href="{mac_url}" target="_blank">⬇ Descargar para macOS</a>
    </div>
    <div class="card" id="card-linux">
      <span class="badge">LINUX (UBUNTU / DEBIAN / ARCH)</span>
      <h3 style="margin:0">ANDROMEDA OS (.AppImage)</h3>
      <p style="font-size:13px;color:#94a3b8;margin:0;flex:1">Ejecutable portable sin instalación compleja.</p>
      <a class="btn btn-ghost" href="{linux_url}" target="_blank">⬇ Descargar para Linux</a>
    </div>
  </div>

  <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px">
    <div class="card">
      <span class="badge">📱 ACCESO DESDE EL CELULAR (PWA)</span>
      <h3 style="margin:0">Controla tus bots desde tu teléfono</h3>
      <p style="font-size:13px;color:#94a3b8;margin:0">Abre este enlace en tu celular y pulsa <strong>"Agregar a pantalla de inicio"</strong> para usarlo como app nativa.</p>
      <div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap;margin-top:8px">
        <div style="background:#fff;padding:10px;border-radius:12px;display:inline-flex" aria-label="Código QR Móvil PWA">
          <svg width="88" height="88" viewBox="0 0 21 21" xmlns="http://www.w3.org/2000/svg">
            <rect width="21" height="21" fill="#fff"/>
            <path fill="#050811" d="M0 0h7v7H0zM1 1v5h5V1zM2 2h3v3H2zM14 0h7v7h-7zM15 1v5h5V1zM16 2h3v3h-3zM0 14h7v7H0zM1 15v5h5v-5zM2 16h3v3H2zM9 1h2v2H9zM10 4h2v2h-2zM9 8h4v2H9zM14 9h3v2h-3zM9 12h2v3H9zM12 11h3v2h-3zM16 12h2v4h-2zM19 14h2v3h-2zM11 16h4v2h-4zM14 19h5v2h-5zM18 9h2v2h-2zM8 18h2v3H8z"/>
          </svg>
        </div>
        <div style="flex:1;min-width:180px">
          <code style="display:block;word-break:break-all;margin-bottom:10px">{MOBILE_PWA_URL}</code>
          <a class="btn btn-primary btn-sm" href="{MOBILE_PWA_URL}" target="_blank">Abrir Panel Móvil →</a>
        </div>
      </div>
    </div>
    <div class="card">
      <span class="badge">🖥️ INSTALACIÓN EN VPS (1 LÍNEA)</span>
      <h3 style="margin:0">Despliegue 24/7 en tu propio servidor</h3>
      <p style="font-size:13px;color:#94a3b8;margin:0">Ubuntu 22.04 / 24.04 — instala Ollama, Rust, 30+ MCP Tools, Plugins &amp; Skills y este portal.</p>
      <code style="display:block;padding:12px;word-break:break-all">git clone --depth 1 {GITHUB_REPO}.git ANDROMEDA-OS &amp;&amp; cd ANDROMEDA-OS &amp;&amp; sudo ./scripts/install-andromeda-vps.sh</code>
      <a class="btn btn-ghost btn-sm" href="{GITHUB_RELEASES}" target="_blank" style="align-self:flex-start;margin-top:6px">Ver todas las releases en GitHub →</a>
    </div>
  </div>
</main>
<footer>© 2026 ANDROMEDA OS · Actualizaciones verificadas vía <code>/api/releases/latest</code></footer>
<script>
const ua=navigator.userAgent.toLowerCase();
const id=ua.includes('win')?'card-win':(ua.includes('mac')?'card-mac':'card-linux');
const el=document.getElementById(id);
if(el) el.style.borderColor='#34d399';
</script></body></html>"""


def render_portal_html() -> str:
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mi Portal — ANDROMEDA OS</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
<style>{_common_css()}</style></head><body>
{_header("portal")}
<main class="wrap">
  <span class="badge">PORTAL DEL CLIENTE</span>
  <h1 style="font-family:'Space Grotesk',sans-serif;margin:6px 0 18px">Tu Licencia, Descargas y Cloud 24/7</h1>

  <div class="card" id="loginCard" style="max-width:540px;display:none">
    <h3 style="margin:0">Ingresa tu token de acceso</h3>
    <p style="font-size:13px;color:#94a3b8;margin:0">Recibiste tu enlace personal al activar tu plan. Pégalo aquí para abrir tu portal.</p>
    <div style="display:flex;gap:8px;margin-top:8px">
      <input id="tokInput" style="flex:1" placeholder="token de acceso" />
      <button class="btn btn-primary btn-sm" onclick="location.href='/portal?token='+encodeURIComponent(tokInput.value.trim())">Entrar</button>
    </div>
  </div>

  <div id="portalBody" style="display:none;flex-direction:column;gap:18px">
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px">
      <div class="card">
        <span class="badge">SUSCRIPCIÓN</span>
        <h3 id="pName" style="margin:0"></h3>
        <div style="display:flex;gap:8px;align-items:center">
          <span class="pill-ok" id="pPlan"></span>
          <span id="pStatus" class="pill-ok"></span>
        </div>
        <div style="font-size:12px;color:#94a3b8;margin-top:4px">Tu clave de licencia:</div>
        <code id="pKey" style="padding:10px;display:block;word-break:break-all"></code>
        <button class="btn btn-ghost btn-sm" onclick="navigator.clipboard.writeText(document.getElementById('pKey').textContent);this.textContent='¡Copiada!'">Copiar licencia</button>
      </div>
      <div class="card">
        <span class="badge">DESCARGA &amp; ACTIVACIÓN</span>
        <h3 style="margin:0">Instala ANDROMEDA OS</h3>
        <p style="font-size:13px;color:#94a3b8;margin:0">1. Descarga el instalador ligero.<br>2. Abre la app → <strong>Mi Plan</strong> → pega tu clave <code>ANDR-...</code>.</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:6px">
          <a class="btn btn-primary btn-sm" href="/download">Descargar App</a>
          <a class="btn btn-ghost btn-sm" href="{MOBILE_PWA_URL}" target="_blank">Abrir Móvil PWA</a>
        </div>
      </div>
    </div>

    <div class="card" id="cloudCard" style="display:none">
      <span class="badge">☁️ INSTANCIA CLOUD 24/7 DEDICADA</span>
      <div id="cloudBody" style="font-size:13.5px;color:#cbd5e1"></div>
    </div>

    <div class="card" id="agencyCard" style="display:none">
      <span class="badge">🏢 AGENCY MULTI-TENANT (HASTA 25 SUB-LICENCIAS)</span>
      <p style="font-size:13px;color:#94a3b8;margin:0">Genera claves aisladas <code>ANDR-CLIENT-...</code> para tus clientes.</p>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <input id="subName" placeholder="Nombre del cliente" />
        <input id="subEmail" placeholder="correo@cliente.com" />
        <button class="btn btn-primary btn-sm" onclick="createSub()">Crear Sub-Licencia</button>
      </div>
      <div id="subList" style="margin-top:10px;font-size:13px"></div>
    </div>
  </div>
</main>
<footer>© 2026 ANDROMEDA OS</footer>
<script>
const token = new URLSearchParams(location.search).get('token') || '';
async function loadPortal(){{
  if(!token){{ document.getElementById('loginCard').style.display='flex'; return; }}
  const r = await fetch('/api/portal?token=' + encodeURIComponent(token));
  const d = await r.json();
  if(!d.ok){{ document.getElementById('loginCard').style.display='flex'; return; }}
  document.getElementById('portalBody').style.display='flex';
  const t = d.tenant;
  pName.textContent = t.name + ' (' + t.email + ')';
  pPlan.textContent = t.plan;
  pStatus.textContent = t.status.toUpperCase();
  pStatus.className = t.status === 'active' ? 'pill-ok' : 'pill-bad';
  pKey.textContent = t.licenseKey;

  if(t.plan === 'CLOUD' || t.plan === 'AGENCY'){{
    document.getElementById('cloudCard').style.display='flex';
    const inst = d.cloudInstance;
    if(inst){{
      cloudBody.innerHTML = 'Estado: <span class="pill-ok">'+inst.status.toUpperCase()+'</span> · Backend: <code>'+inst.backend+'</code> · Límite RAM: <code>'+inst.memoryLimit+'</code><br><br>URL API: <a style="color:#38bdf8" href="'+inst.url+'/health" target="_blank">'+inst.url+'</a> · Móvil PWA: <a style="color:#34d399" href="'+inst.mobileUrl+'" target="_blank">'+inst.mobileUrl+'</a><br><br><button class="btn btn-ghost btn-sm" onclick="cloudAction(\'restart\')">Reiniciar instancia</button>';
    }} else {{
      cloudBody.innerHTML = 'Aún no has provisionado tu instancia 24/7.<br><br><button class="btn btn-primary btn-sm" onclick="provisionCloud()">Provisionar mi Cloud 24/7 ahora</button>';
    }}
  }}
  if(t.plan === 'AGENCY'){{
    document.getElementById('agencyCard').style.display='flex';
    renderSubs(d.subLicenses || []);
  }}
}}
async function provisionCloud(){{
  cloudBody.textContent='Provisionando instancia aislada...';
  const r = await fetch('/api/cloud/provision', {{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{token, backend:'local-systemd'}})}});
  await r.json(); loadPortal();
}}
async function cloudAction(action){{
  await fetch('/api/cloud/action', {{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{token, action}})}});
  loadPortal();
}}
function renderSubs(list){{
  if(!list.length){{ subList.innerHTML='<span style="color:#94a3b8">Sin sub-licencias aún (0/25).</span>'; return; }}
  subList.innerHTML = '<div>Usadas: <strong>'+list.length+'/25</strong></div>' + list.map(s=>'<div style="padding:8px 0;border-bottom:1px solid #1e293b"><strong>'+s.clientName+'</strong> ('+s.clientEmail+') · <code>'+s.licenseKey+'</code> · <span class="pill-ok">'+s.status+'</span></div>').join('');
}}
async function createSub(){{
  const r = await fetch('/api/agency/sub-license', {{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{token, name:subName.value.trim(), email:subEmail.value.trim()}})}});
  const d = await r.json();
  if(!d.ok) alert(d.error); else {{ subName.value=''; subEmail.value=''; loadPortal(); }}
}}
loadPortal();
</script></body></html>"""


def render_admin_html() -> str:
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Admin SaaS — ANDROMEDA OS</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
<style>
{_common_css()}
.tabs{{display:flex;gap:8px;margin-bottom:18px;flex-wrap:wrap}}
.tabs button{{background:#0c1324;border:1px solid #1e293b;color:#cbd5e1;padding:9px 16px;border-radius:9px;font-weight:700;cursor:pointer}}
.tabs button.active{{border-color:#34d399;color:#34d399}}
table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{padding:9px 8px;border-bottom:1px solid #1e293b;text-align:left;vertical-align:middle}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px;margin-bottom:20px}}
.kpi b{{display:block;font-family:'Space Grotesk',sans-serif;font-size:28px;color:#34d399}}
</style></head><body>
{_header("admin")}
<main class="wrap">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;margin-bottom:18px">
    <h1 style="font-family:'Space Grotesk',sans-serif;margin:0">🔐 Centro de Control Admin</h1>
    <div style="display:flex;gap:8px;align-items:center">
      <input id="akey" type="password" value="andromeda-admin-2026" placeholder="Admin Key" />
      <button class="btn btn-primary btn-sm" onclick="loadAll()">Actualizar</button>
    </div>
  </div>

  <div class="kpis">
    <div class="card kpi"><span class="badge">MRR ACTIVO</span><b id="kMrr">$0</b></div>
    <div class="card kpi"><span class="badge">CLIENTES ACTIVOS</span><b id="kClients">0</b></div>
    <div class="card kpi"><span class="badge">INSTANCIAS CLOUD 24/7</span><b id="kCloud">0</b></div>
    <div class="card kpi"><span class="badge">ÚLTIMA VERSIÓN</span><b id="kVer">-</b></div>
  </div>

  <div class="tabs">
    <button class="active" onclick="showTab('tTenants', this)">Clientes &amp; Licencias</button>
    <button onclick="showTab('tCloud', this)">Instancias Cloud 24/7</button>
    <button onclick="showTab('tConfig', this)">Stripe, Hetzner &amp; Releases</button>
  </div>

  <div id="tTenants" class="card">
    <h3 style="margin:0 0 8px">Emitir Licencia / Crear Cliente</h3>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px">
      <input id="tname" placeholder="Nombre cliente" />
      <input id="temail" placeholder="correo@cliente.com" />
      <input id="tslug" placeholder="SLUG" />
      <select id="tplan"><option value="PRO">PRO ($29)</option><option value="CLOUD">CLOUD ($79)</option><option value="AGENCY">AGENCY ($199)</option></select>
      <button class="btn btn-primary btn-sm" onclick="createTenant()">Generar Licencia</button>
    </div>
    <div style="overflow-x:auto">
      <table id="tblTenants"><thead><tr><th>Cliente</th><th>Plan</th><th>Estado</th><th>MRR</th><th>Licencia</th><th>Acciones</th></tr></thead><tbody></tbody></table>
    </div>
  </div>

  <div id="tCloud" class="card" style="display:none">
    <h3 style="margin:0 0 8px">Provisionar Instancia Cloud 24/7</h3>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px">
      <input id="cslug" placeholder="slug-cliente" />
      <select id="cback"><option value="local-systemd">local-systemd (cgroups 1.5GB RAM)</option><option value="hetzner-api">hetzner-api (cx22 dedicado)</option></select>
      <button class="btn btn-primary btn-sm" onclick="adminProvision()">Provisionar</button>
    </div>
    <div style="overflow-x:auto">
      <table id="tblCloud"><thead><tr><th>Slug</th><th>Backend</th><th>URL</th><th>RAM</th><th>Estado</th><th>Acciones</th></tr></thead><tbody></tbody></table>
    </div>
  </div>

  <div id="tConfig" class="card" style="display:none">
    <h3 style="margin:0 0 8px">Configuración Comercial y Releases (Auto-Updater)</h3>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px" id="cfgGrid"></div>
    <div style="margin-top:14px"><button class="btn btn-primary btn-sm" onclick="saveConfig()">Guardar Configuración</button> <span id="cfgMsg" style="margin-left:10px;font-size:12px;color:#34d399"></span></div>
  </div>
</main>
<script>
const hdrs=()=>({{'Content-Type':'application/json','X-Admin-Key':akey.value}});
function showTab(id, btn){{
  document.querySelectorAll('.tabs button').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  ['tTenants','tCloud','tConfig'].forEach(t=>document.getElementById(t).style.display=(t===id?'flex':'none'));
}}
async function loadAll(){{
  const r=await fetch('/api/admin/overview',{{headers:hdrs()}});
  const d=await r.json();
  if(!d.ok){{ alert(d.error||'Error'); return; }}
  kMrr.textContent='$'+d.totalMrrUsd;
  kClients.textContent=d.activeClients;
  kCloud.textContent=d.instances.length;
  kVer.textContent='v'+(d.config.latest_version||'2.0.0');

  tblTenants.querySelector('tbody').innerHTML=d.tenants.map(t=>`<tr>
    <td><strong>${{t.name}}</strong><br><span style="color:#94a3b8;font-size:12px">${{t.email}}</span></td>
    <td>${{t.plan}}</td>
    <td><span class="${{t.status==='active'?'pill-ok':'pill-bad'}}">${{t.status}}</span></td>
    <td>$${{t.mrrUsd}}</td>
    <td><code>${{t.licenseKey}}</code></td>
    <td style="display:flex;gap:6px;flex-wrap:wrap">
      <a class="btn btn-ghost btn-sm" href="/portal?token=${{t.accessToken}}" target="_blank">Portal</a>
      <button class="btn ${{t.status==='active'?'btn-danger':'btn-primary'}} btn-sm" onclick="setStatus('${{t.slug}}','${{t.status==='active'?'suspended':'active'}}')">${{t.status==='active'?'Suspender':'Reactivar'}}</button>
    </td>
  </tr>`).join('');

  tblCloud.querySelector('tbody').innerHTML=d.instances.map(i=>`<tr>
    <td><code>${{i.slug}}</code></td><td>${{i.backend}}</td>
    <td><a style="color:#38bdf8" href="${{i.url}}/health" target="_blank">${{i.url}}</a></td>
    <td>${{i.memoryLimit}}</td><td><span class="pill-ok">${{i.status}}</span></td>
    <td style="display:flex;gap:6px">
      <button class="btn btn-ghost btn-sm" onclick="cloudAct('${{i.slug}}','restart')">Reiniciar</button>
      <button class="btn btn-danger btn-sm" onclick="cloudAct('${{i.slug}}','delete')">Eliminar</button>
    </td>
  </tr>`).join('') || '<tr><td colspan="6" style="color:#94a3b8">Sin instancias provisionadas.</td></tr>';

  const fields=['latest_version','release_notes','win_url','linux_url','mac_url','stripe_secret_key','stripe_webhook_secret','stripe_price_pro','stripe_price_cloud','stripe_price_agency','hetzner_token'];
  cfgGrid.innerHTML=fields.map(k=>`<label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:#94a3b8">${{k}}<input data-cfg="${{k}}" value="${{(d.config[k]||'').replace(/\"/g,'&quot;')}}"></label>`).join('');
}}
async function createTenant(){{
  const r=await fetch('/api/admin/tenants',{{method:'POST',headers:hdrs(),body:JSON.stringify({{name:tname.value,email:temail.value,slug:tslug.value,plan:tplan.value}})}});
  await r.json(); loadAll();
}}
async function setStatus(slug, status){{
  await fetch('/api/admin/tenants/status',{{method:'POST',headers:hdrs(),body:JSON.stringify({{slug, status}})}});
  loadAll();
}}
async function adminProvision(){{
  const r=await fetch('/api/cloud/provision',{{method:'POST',headers:hdrs(),body:JSON.stringify({{slug:cslug.value.trim(),backend:cback.value}})}});
  const d=await r.json();
  if(!d.ok) alert(d.error);
  loadAll();
}}
async function cloudAct(slug, action){{
  await fetch('/api/cloud/action',{{method:'POST',headers:hdrs(),body:JSON.stringify({{slug, action}})}});
  loadAll();
}}
async function saveConfig(){{
  const payload={{}};
  document.querySelectorAll('[data-cfg]').forEach(el=>payload[el.dataset.cfg]=el.value);
  await fetch('/api/admin/config',{{method:'POST',headers:hdrs(),body:JSON.stringify(payload)}});
  cfgMsg.textContent='Guardado ✓'; loadAll();
}}
loadAll();
</script></body></html>"""


class AndromedaWebHandler(BaseHTTPRequestHandler):
    def _send_html(self, code: int, html: str) -> None:
        raw = html.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_json(self, code: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Admin-Key")
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _check_admin(self) -> bool:
        return (self.headers.get("X-Admin-Key") or "").strip() == ADMIN_KEY

    def _tenant_by_token(self, token: str) -> sqlite3.Row | None:
        tok = (token or "").strip()
        if not tok:
            return None
        with _db() as conn:
            return conn.execute("SELECT * FROM tenants WHERE access_token = ?", (tok,)).fetchone()

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Admin-Key")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/api/health":
            self._send_json(200, {"ok": True, "service": "andromeda-web-saas", "version": get_config().get("latest_version", "2.0.0")})
            return
        if path == "/api/plans":
            self._send_json(200, {"ok": True, "plans": PLANS, "marketplace": get_marketplace_items()})
            return
        if path == "/api/marketplace":
            self._send_json(200, {"ok": True, "items": get_marketplace_items()})
            return
        if path == "/api/releases/latest":
            cfg = get_config()
            self._send_json(
                200,
                {
                    "ok": True,
                    "version": cfg.get("latest_version", "2.0.0"),
                    "releaseNotes": cfg.get("release_notes", ""),
                    "downloadUrl": f"http://{PUBLIC_HOST}:4880/download",
                    "assets": {
                        "windows": cfg.get("win_url", ""),
                        "linux": cfg.get("linux_url", ""),
                        "macos": cfg.get("mac_url", ""),
                    },
                },
            )
            return
        if path == "/api/portal":
            t = self._tenant_by_token((qs.get("token") or [""])[0])
            if not t:
                self._send_json(404, {"ok": False, "error": "Token inválido"})
                return
            with _db() as conn:
                inst = conn.execute("SELECT * FROM cloud_instances WHERE tenant_slug = ?", (t["slug"],)).fetchone()
                subs = conn.execute(
                    "SELECT client_name, client_email, sub_slug, license_key, status, created_at FROM agency_sub_licenses WHERE agency_slug = ? ORDER BY id DESC",
                    (t["slug"],),
                ).fetchall()
            self._send_json(
                200,
                {
                    "ok": True,
                    "tenant": {
                        "name": t["name"],
                        "email": t["email"],
                        "slug": t["slug"],
                        "plan": t["plan"],
                        "status": t["status"],
                        "licenseKey": t["license_key"],
                        "mrrUsd": t["mrr_usd"],
                    },
                    "cloudInstance": (
                        {
                            "slug": inst["slug"],
                            "backend": inst["backend"],
                            "port": inst["port"],
                            "url": inst["url"],
                            "mobileUrl": inst["mobile_url"],
                            "status": inst["status"],
                            "memoryLimit": inst["memory_limit"],
                        }
                        if inst
                        else None
                    ),
                    "subLicenses": [
                        {
                            "clientName": s["client_name"],
                            "clientEmail": s["client_email"],
                            "subSlug": s["sub_slug"],
                            "licenseKey": s["license_key"],
                            "status": s["status"],
                            "createdAt": s["created_at"],
                        }
                        for s in subs
                    ],
                },
            )
            return
        if path == "/api/agency/sub-licenses":
            t = self._tenant_by_token((qs.get("token") or [""])[0])
            if not t or t["plan"] != "AGENCY":
                self._send_json(403, {"ok": False, "error": "Requiere token de cuenta Agency"})
                return
            with _db() as conn:
                subs = conn.execute("SELECT * FROM agency_sub_licenses WHERE agency_slug = ? ORDER BY id DESC", (t["slug"],)).fetchall()
            self._send_json(
                200,
                {
                    "ok": True,
                    "items": [
                        {
                            "clientName": s["client_name"],
                            "clientEmail": s["client_email"],
                            "subSlug": s["sub_slug"],
                            "licenseKey": s["license_key"],
                            "status": s["status"],
                        }
                        for s in subs
                    ],
                },
            )
            return
        if path == "/api/cloud/instances":
            if not self._check_admin():
                self._send_json(401, {"ok": False, "error": "Unauthorized admin key"})
                return
            with _db() as conn:
                rows = conn.execute("SELECT * FROM cloud_instances ORDER BY created_at DESC").fetchall()
            self._send_json(
                200,
                {
                    "ok": True,
                    "instances": [
                        {
                            "slug": r["slug"],
                            "tenantSlug": r["tenant_slug"],
                            "backend": r["backend"],
                            "port": r["port"],
                            "url": r["url"],
                            "mobileUrl": r["mobile_url"],
                            "status": r["status"],
                            "memoryLimit": r["memory_limit"],
                        }
                        for r in rows
                    ],
                },
            )
            return
        if path in ("/api/admin/tenants", "/api/admin/overview"):
            if not self._check_admin():
                self._send_json(401, {"ok": False, "error": "Unauthorized admin key"})
                return
            with _db() as conn:
                t_rows = conn.execute("SELECT * FROM tenants ORDER BY id DESC").fetchall()
                i_rows = conn.execute("SELECT * FROM cloud_instances ORDER BY created_at DESC").fetchall()
            tenants = [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "email": r["email"],
                    "slug": r["slug"],
                    "plan": r["plan"],
                    "status": r["status"],
                    "licenseKey": r["license_key"],
                    "mrrUsd": r["mrr_usd"],
                    "accessToken": r["access_token"],
                    "createdAt": r["created_at"],
                }
                for r in t_rows
            ]
            instances = [
                {
                    "slug": r["slug"],
                    "tenantSlug": r["tenant_slug"],
                    "backend": r["backend"],
                    "port": r["port"],
                    "url": r["url"],
                    "mobileUrl": r["mobile_url"],
                    "status": r["status"],
                    "memoryLimit": r["memory_limit"],
                }
                for r in i_rows
            ]
            active_tenants = [t for t in tenants if t["status"] == "active"]
            self._send_json(
                200,
                {
                    "ok": True,
                    "totalMrrUsd": round(sum(t["mrrUsd"] for t in active_tenants), 2),
                    "activeClients": len(active_tenants),
                    "tenants": tenants,
                    "instances": instances,
                    "config": get_config(),
                },
            )
            return
        if path.startswith("/download"):
            self._send_html(200, render_download_html())
            return
        if path.startswith("/portal"):
            self._send_html(200, render_portal_html())
            return
        if path.startswith("/admin"):
            self._send_html(200, render_admin_html())
            return
        self._send_html(200, render_landing_html())

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0") or 0)
        raw_body = self.rfile.read(length).decode("utf-8") if length else "{}"
        try:
            body = json.loads(raw_body or "{}")
        except Exception:
            body = {}
        path = urllib.parse.urlparse(self.path).path

        if path == "/api/license/verify":
            self._send_json(200, verify_license_full(str(body.get("licenseKey") or "")))
            return

        if path == "/api/marketplace/publish":
            slug = str(body.get("slug") or "").strip().lower()
            title = str(body.get("title") or "").strip()
            if not slug or not title:
                self._send_json(400, {"ok": False, "error": "slug and title are required"})
                return
            with _db() as conn:
                conn.execute(
                    """
                    INSERT INTO marketplace_items
                    (slug, kind, category, title, price_usd, creator, description, slash_command, source_repo, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(slug) DO UPDATE SET
                      kind=excluded.kind, category=excluded.category, title=excluded.title,
                      price_usd=excluded.price_usd, creator=excluded.creator,
                      description=excluded.description, slash_command=excluded.slash_command,
                      source_repo=excluded.source_repo
                    """,
                    (
                        slug,
                        str(body.get("kind") or "Skill"),
                        str(body.get("category") or "General"),
                        title,
                        float(body.get("priceUsd", 0) or 0),
                        str(body.get("creator") or "Community"),
                        str(body.get("desc") or ""),
                        str(body.get("slashCommand") or f"/{slug}"),
                        str(body.get("sourceRepo") or ""),
                        _now_iso(),
                    ),
                )
            self._send_json(200, {"ok": True, "slug": slug})
            return

        if path in ("/api/checkout", "/api/stripe/checkout"):
            name = str(body.get("name") or "").strip()
            email = str(body.get("email") or "").strip()
            plan = str(body.get("plan") or "PRO").strip().upper()
            if not name or not email:
                self._send_json(400, {"ok": False, "error": "Nombre y correo son obligatorios"})
                return
            stripe_res = _create_stripe_checkout(name, email, plan, self.headers.get("Host", ""))
            if stripe_res:
                self._send_json(200, stripe_res)
                return
            res = upsert_tenant(name=name, email=email, plan=plan)
            self._send_json(200, res)
            return

        if path == "/api/stripe/webhook":
            ev_type = str(body.get("type") or "")
            obj = (body.get("data") or {}).get("object") or {}
            if ev_type == "checkout.session.completed":
                meta = obj.get("metadata") or {}
                res = upsert_tenant(
                    name=str(meta.get("name") or "Cliente Stripe"),
                    email=str(obj.get("customer_email") or meta.get("email") or "cliente@stripe.local"),
                    plan=str(meta.get("plan") or "PRO"),
                    stripe_customer_id=str(obj.get("customer") or ""),
                    stripe_subscription_id=str(obj.get("subscription") or ""),
                )
                if res["plan"] == "CLOUD":
                    _do_provision(res["slug"], "CLOUD", backend="local-systemd")
                self._send_json(200, {"ok": True, "handled": ev_type, "slug": res["slug"]})
                return
            if ev_type in ("invoice.payment_failed", "customer.subscription.deleted"):
                sub_id = str(obj.get("subscription") or obj.get("id") or "")
                if sub_id:
                    with _db() as conn:
                        conn.execute(
                            "UPDATE tenants SET status = 'suspended' WHERE stripe_subscription_id = ?",
                            (sub_id,),
                        )
                self._send_json(200, {"ok": True, "handled": ev_type})
                return
            self._send_json(200, {"ok": True, "ignored": ev_type})
            return

        if path == "/api/cloud/provision":
            is_admin = self._check_admin()
            tenant_row = self._tenant_by_token(str(body.get("token") or ""))
            if not is_admin and (not tenant_row or tenant_row["status"] != "active" or tenant_row["plan"] not in ("CLOUD", "AGENCY")):
                self._send_json(403, {"ok": False, "error": "Requiere plan Cloud/Agency activo o X-Admin-Key"})
                return
            target_slug = str(body.get("slug") or (tenant_row["slug"] if tenant_row else "")).strip().lower()
            if not target_slug:
                self._send_json(400, {"ok": False, "error": "slug requerido"})
                return
            backend = str(body.get("backend") or "local-systemd")
            plan = tenant_row["plan"] if tenant_row else "CLOUD"
            self._send_json(200, _do_provision(target_slug, plan, backend=backend))
            return

        if path == "/api/cloud/action":
            is_admin = self._check_admin()
            tenant_row = self._tenant_by_token(str(body.get("token") or ""))
            if not is_admin and not tenant_row:
                self._send_json(403, {"ok": False, "error": "No autorizado"})
                return
            slug = str(body.get("slug") or (tenant_row["slug"] if tenant_row else "")).strip().lower()
            action = str(body.get("action") or "status").strip().lower()
            if not is_admin and action == "delete":
                self._send_json(403, {"ok": False, "error": "Solo admin puede eliminar instancias"})
                return
            res = control_instance(slug, action)
            if action == "delete":
                with _db() as conn:
                    conn.execute("DELETE FROM cloud_instances WHERE LOWER(slug) = ?", (slug,))
            elif res.get("ok") and res.get("status"):
                with _db() as conn:
                    conn.execute("UPDATE cloud_instances SET status = ? WHERE LOWER(slug) = ?", (res["status"], slug))
            self._send_json(200, res)
            return

        if path == "/api/agency/sub-license":
            t = self._tenant_by_token(str(body.get("token") or ""))
            if not t or t["status"] != "active" or t["plan"] != "AGENCY":
                self._send_json(403, {"ok": False, "error": "Requiere cuenta Agency activa"})
                return
            c_name = str(body.get("name") or "").strip()
            c_email = str(body.get("email") or "").strip()
            if not c_name or not c_email:
                self._send_json(400, {"ok": False, "error": "Nombre y correo del cliente son obligatorios"})
                return
            with _db() as conn:
                cnt = conn.execute("SELECT COUNT(*) AS n FROM agency_sub_licenses WHERE agency_slug = ?", (t["slug"],)).fetchone()["n"]
                if cnt >= 25:
                    self._send_json(400, {"ok": False, "error": "Límite máximo de 25 sub-licencias alcanzado"})
                    return
                sub_slug = "".join(c for c in c_name.upper() if c.isalnum())[:10] or f"SUB{cnt+1}"
                lic = issue_license("CLIENT", sub_slug)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO agency_sub_licenses (agency_slug, client_name, client_email, sub_slug, license_key, status, created_at)
                    VALUES (?, ?, ?, ?, ?, 'active', ?)
                    """,
                    (t["slug"], c_name, c_email, sub_slug, lic, _now_iso()),
                )
            self._send_json(200, {"ok": True, "subSlug": sub_slug, "licenseKey": lic, "status": "active"})
            return

        if path == "/api/admin/tenants":
            if not self._check_admin():
                self._send_json(401, {"ok": False, "error": "Unauthorized admin key"})
                return
            res = upsert_tenant(
                name=str(body.get("name") or "CLIENT"),
                email=str(body.get("email") or "client@local"),
                plan=str(body.get("plan") or "PRO"),
                slug=str(body.get("slug") or ""),
            )
            self._send_json(200, res)
            return

        if path == "/api/admin/tenants/status":
            if not self._check_admin():
                self._send_json(401, {"ok": False, "error": "Unauthorized admin key"})
                return
            slug = str(body.get("slug") or "").strip().upper()
            status = str(body.get("status") or "active").strip().lower()
            if status not in ("active", "suspended"):
                self._send_json(400, {"ok": False, "error": "status inválido"})
                return
            with _db() as conn:
                conn.execute("UPDATE tenants SET status = ? WHERE UPPER(slug) = ?", (status, slug))
            self._send_json(200, {"ok": True, "slug": slug, "status": status})
            return

        if path == "/api/admin/config":
            if not self._check_admin():
                self._send_json(401, {"ok": False, "error": "Unauthorized admin key"})
                return
            with _db() as conn:
                for k, v in body.items():
                    if k in DEFAULT_CONFIG:
                        conn.execute(
                            "INSERT INTO app_config (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                            (k, str(v or "")),
                        )
            self._send_json(200, {"ok": True, "config": get_config()})
            return

        self._send_json(404, {"ok": False, "error": "Not found"})

    def log_message(self, _fmt: str, *_args: Any) -> None:
        return


def main() -> None:
    _db().close()
    host = os.environ.get("ANDROMEDA_WEB_HOST", "0.0.0.0")
    port = int(os.environ.get("ANDROMEDA_WEB_PORT", "4880"))
    server = ThreadingHTTPServer((host, port), AndromedaWebHandler)
    print(f"ANDROMEDA SaaS Web Portal listening on http://{host}:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
