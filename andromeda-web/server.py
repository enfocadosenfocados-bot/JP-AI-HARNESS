"""ANDROMEDA OS — Hardened Commercial SaaS Portal, Download Center, Customer Portal & Admin.

Modern Web Guidance & Security Architecture:
- Per-request cryptographic CSP nonce (`script-src 'nonce-...' 'strict-dynamic' 'report-sample'`)
- Full security headers (X-Frame-Options: DENY, nosniff, Referrer-Policy, Permissions-Policy, COOP, CORP)
- Zero inline event handlers (`onclick`/`onsubmit`) & zero `innerHTML` with untrusted data
- Native `<dialog closedby="any">` checkout modal with scroll containment & top-layer transitions
- Accessible `:user-invalid` / `:user-valid` form validation synchronized with `aria-invalid`
- Timing-safe `hmac.compare_digest` admin auth, 256 KB body limit, Stripe HMAC webhook verification
"""

from __future__ import annotations

import hashlib
import hmac
import html as html_lib
import json
import os
import secrets
import sqlite3
from email_service import ensure_outbox_table, list_outbox_emails, send_welcome_license_email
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
MOBILE_PWA_URL = os.environ.get("ANDROMEDA_MOBILE_URL", "https://app.andromeda-os.com/mobile")
MAX_BODY_BYTES = 262_144  # 256 KB

ALLOWED_CORS_ORIGINS = {
    f"http://{PUBLIC_HOST}:4880",
    "http://127.0.0.1:4880",
    "http://localhost:4880",
}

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
    "latest_version": "2.1.1",
    "release_notes": "ANDROMEDA OS v2.1.0: Modo Cloud 24/7 1-Clic invisible desde el escritorio (sin VPS ni SSH), App Móvil PWA instalable con QR/token, cero innerHTML, 6 pestañas (Guía/Voz SSE, Super Empresa, Research, Cyber, Consejo, Video, Control) y Loop Engineer Móvil & Cloud 41/41 PASS. Incluye además mejoras de v2.0.9: Mascota flotante Andromeda posicionada sobre todos los modales (z-10050) y sobre la barra inferior de iconos, formato enriquecido y accesos rápidos sin scrollbar en su chat, modal único de la Suite, idioma español sincronizado desde backend, sistema de correo transaccional y verificación nativa Win/Mac/Linux.",
    "win_url": f"{GITHUB_RELEASES}/latest/download/ANDROMEDA-OS-Setup-2.1.1.exe",
    "linux_url": f"{GITHUB_RELEASES}/latest/download/ANDROMEDA-OS-2.1.1.AppImage",
    "mac_url": f"{GITHUB_RELEASES}/latest/download/ANDROMEDA-OS-2.1.1.dmg",
    "stripe_secret_key": os.environ.get("STRIPE_SECRET_KEY", ""),
    "stripe_webhook_secret": os.environ.get("STRIPE_WEBHOOK_SECRET", ""),
    "stripe_price_pro": os.environ.get("STRIPE_PRICE_PRO", ""),
    "stripe_price_cloud": os.environ.get("STRIPE_PRICE_CLOUD", ""),
    "stripe_price_agency": os.environ.get("STRIPE_PRICE_AGENCY", ""),
    "hetzner_token": os.environ.get("HETZNER_API_TOKEN", ""),
    "resend_api_key": os.environ.get("RESEND_API_KEY", ""),
    "smtp_host": os.environ.get("SMTP_HOST", ""),
    "smtp_port": os.environ.get("SMTP_PORT", "587"),
    "smtp_user": os.environ.get("SMTP_USER", ""),
    "smtp_pass": os.environ.get("SMTP_PASS", ""),
    "smtp_from": os.environ.get("SMTP_FROM", "ANDROMEDA OS <no-reply@andromeda-os.local>"),
    "smtp_use_tls": os.environ.get("SMTP_USE_TLS", "true"),
    "public_base_url": os.environ.get("PUBLIC_BASE_URL", f"http://{PUBLIC_HOST}:4880"),
}

PLAN_MAX_DEVICES = {"COMMUNITY": 1, "PRO": 2, "CLOUD": 3, "AGENCY": 5, "CLIENT": 2}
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
        CREATE TABLE IF NOT EXISTS license_devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            license_key TEXT NOT NULL,
            device_id TEXT NOT NULL,
            device_name TEXT NOT NULL DEFAULT '',
            platform TEXT NOT NULL DEFAULT '',
            active INTEGER NOT NULL DEFAULT 1,
            first_seen_at TEXT NOT NULL,
            last_seen_at TEXT NOT NULL,
            UNIQUE(license_key, device_id)
        );
        CREATE TABLE IF NOT EXISTS revoked_licenses (
            license_key TEXT PRIMARY KEY,
            revoked_at TEXT NOT NULL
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
            access_token TEXT NOT NULL DEFAULT '',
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
    existing_cols = {r["name"] for r in conn.execute("PRAGMA table_info(tenants)").fetchall()}
    for col, ddl in [
        ("access_token", "ALTER TABLE tenants ADD COLUMN access_token TEXT NOT NULL DEFAULT ''"),
        ("stripe_customer_id", "ALTER TABLE tenants ADD COLUMN stripe_customer_id TEXT NOT NULL DEFAULT ''"),
        ("stripe_subscription_id", "ALTER TABLE tenants ADD COLUMN stripe_subscription_id TEXT NOT NULL DEFAULT ''"),
    ]:
        if col not in existing_cols:
            conn.execute(ddl)

    rows = conn.execute("SELECT id FROM tenants WHERE access_token = ''").fetchall()
    for r in rows:
        conn.execute("UPDATE tenants SET access_token = ? WHERE id = ?", (secrets.token_urlsafe(18), r["id"]))

    try:
        conn.execute("ALTER TABLE cloud_instances ADD COLUMN access_token TEXT NOT NULL DEFAULT ''")
    except Exception:
        pass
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
    ensure_outbox_table(conn)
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


def _bind_or_check_device(
    conn: sqlite3.Connection,
    license_key: str,
    plan: str,
    device_id: str,
    device_name: str,
    platform: str,
) -> dict[str, Any]:
    max_dev = PLAN_MAX_DEVICES.get(plan.upper(), 2)
    dev_id = (device_id or "").strip()[:120]
    if not dev_id:
        cnt = conn.execute(
            "SELECT COUNT(*) AS c FROM license_devices WHERE UPPER(license_key) = ? AND active = 1",
            (license_key,),
        ).fetchone()["c"]
        return {"ok": True, "valid": True, "activeDevices": int(cnt), "maxDevices": max_dev}

    now = _now_iso()
    existing = conn.execute(
        "SELECT id, active FROM license_devices WHERE UPPER(license_key) = ? AND device_id = ?",
        (license_key, dev_id),
    ).fetchone()
    active_cnt = int(
        conn.execute(
            "SELECT COUNT(*) AS c FROM license_devices WHERE UPPER(license_key) = ? AND active = 1",
            (license_key,),
        ).fetchone()["c"]
    )
    if existing and int(existing["active"]) == 1:
        conn.execute(
            "UPDATE license_devices SET last_seen_at = ?, device_name = COALESCE(NULLIF(?, ''), device_name), platform = COALESCE(NULLIF(?, ''), platform) WHERE id = ?",
            (now, (device_name or "")[:120], (platform or "")[:60], existing["id"]),
        )
        return {"ok": True, "valid": True, "activeDevices": active_cnt, "maxDevices": max_dev, "deviceId": dev_id}

    if active_cnt >= max_dev:
        return {
            "ok": False,
            "valid": False,
            "seatLimitReached": True,
            "activeDevices": active_cnt,
            "maxDevices": max_dev,
            "error": f"Device seat limit reached ({active_cnt}/{max_dev}). Revoke an old device in your Customer Portal (https://andromeda-os.com/portal) to activate this machine.",
        }

    if existing:
        conn.execute(
            "UPDATE license_devices SET active = 1, last_seen_at = ?, device_name = ?, platform = ? WHERE id = ?",
            (now, (device_name or "")[:120], (platform or "")[:60], existing["id"]),
        )
    else:
        conn.execute(
            """
            INSERT INTO license_devices (license_key, device_id, device_name, platform, active, first_seen_at, last_seen_at)
            VALUES (?, ?, ?, ?, 1, ?, ?)
            """,
            (license_key, dev_id, (device_name or "")[:120], (platform or "")[:60], now, now),
        )
    return {"ok": True, "valid": True, "activeDevices": active_cnt + 1, "maxDevices": max_dev, "deviceId": dev_id}


def verify_license_full(
    license_key: str,
    device_id: str = "",
    device_name: str = "",
    platform: str = "",
) -> dict[str, Any]:
    raw = (license_key or "").strip().upper()
    parts = raw.split("-")
    if len(parts) != 4 or parts[0] != "ANDR":
        return {"ok": False, "valid": False, "error": "Invalid format. Expected ANDR-PLAN-TENANT-SIGNATURE."}
    _, plan, tenant, sig = parts
    if plan not in VALID_PLANS:
        return {"ok": False, "valid": False, "error": f"Unknown plan: {plan}"}
    expected = hmac.new(
        LICENSE_SECRET.encode("utf-8"),
        f"ANDR-{plan}-{tenant}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:10].upper()
    if not hmac.compare_digest(sig, expected):
        return {"ok": False, "valid": False, "error": "Invalid cryptographic signature."}

    with _db() as conn:
        rev = conn.execute("SELECT revoked_at FROM revoked_licenses WHERE UPPER(license_key) = ?", (raw,)).fetchone()
        if rev:
            return {
                "ok": False,
                "valid": False,
                "revoked": True,
                "status": "revoked",
                "plan": plan,
                "tenant": tenant,
                "error": "This license key was revoked or rotated. Use your new key from the Customer Portal.",
            }

        row = conn.execute("SELECT status, plan, slug FROM tenants WHERE UPPER(license_key) = ?", (raw,)).fetchone()
        if row:
            if row["status"] != "active":
                return {
                    "ok": True,
                    "valid": False,
                    "status": row["status"],
                    "plan": row["plan"],
                    "tenant": row["slug"],
                    "error": f"License status is '{row['status']}'. Renew your subscription to reactivate.",
                }
            seat = _bind_or_check_device(conn, raw, row["plan"], device_id, device_name, platform)
            if not seat.get("valid"):
                return {**seat, "status": "active", "plan": row["plan"], "tenant": row["slug"]}
            return {"ok": True, "valid": True, "status": "active", "plan": row["plan"], "tenant": row["slug"], **seat}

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
                    "error": "Agency sub-license is suspended.",
                }
            agency = conn.execute("SELECT status FROM tenants WHERE slug = ?", (sub["agency_slug"],)).fetchone()
            if agency and agency["status"] != "active":
                return {
                    "ok": True,
                    "valid": False,
                    "status": "suspended",
                    "plan": "CLIENT",
                    "tenant": sub["sub_slug"],
                    "error": "Parent Agency account is suspended.",
                }
            seat = _bind_or_check_device(conn, raw, "CLIENT", device_id, device_name, platform)
            if not seat.get("valid"):
                return {**seat, "status": "active", "plan": "CLIENT", "tenant": sub["sub_slug"]}
            return {"ok": True, "valid": True, "status": "active", "plan": "CLIENT", "tenant": sub["sub_slug"], **seat}

        seat = _bind_or_check_device(conn, raw, plan, device_id, device_name, platform)
        if not seat.get("valid"):
            return {**seat, "status": "active", "plan": plan, "tenant": tenant}
        return {"ok": True, "valid": True, "status": "active", "plan": plan, "tenant": tenant, **seat}


def _verify_stripe_signature(raw_body: bytes, sig_header: str, secret: str) -> bool:
    if not secret:
        return True  # Sandbox mode when webhook secret is not configured
    if not sig_header:
        return False
    parts: dict[str, list[str]] = {}
    for item in sig_header.split(","):
        if "=" in item:
            k, v = item.strip().split("=", 1)
            parts.setdefault(k, []).append(v)
    ts = (parts.get("t") or [""])[0]
    sigs = parts.get("v1") or []
    if not ts or not sigs:
        return False
    signed_payload = f"{ts}.".encode("utf-8") + raw_body
    expected = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected, s) for s in sigs)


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
                (name.strip() or clean_slug)[:120],
                (email.strip() or f"{clean_slug.lower()}@client.local")[:160],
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
                INSERT INTO cloud_instances (slug, tenant_slug, backend, port, host, url, mobile_url, status, memory_limit, server_id, access_token, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(slug) DO UPDATE SET
                  backend=excluded.backend, port=excluded.port, host=excluded.host,
                  url=excluded.url, mobile_url=excluded.mobile_url, status=excluded.status,
                  memory_limit=excluded.memory_limit, server_id=excluded.server_id,
                  access_token=excluded.access_token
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
                    str(res.get("accessToken") or ""),
                    _now_iso(),
                ),
            )
    return res


def _common_css() -> str:
    return """
:root{
  --bg:#040711;
  --surface:rgba(12,20,38,.82);
  --surface-strong:#0c1426;
  --border:rgba(56,189,248,.16);
  --border-bright:rgba(52,211,153,.45);
  --text:#edf2ff;
  --muted:#94a3b8;
  --accent:#34d399;
  --accent-2:#38bdf8;
  --danger:#f87171;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:radial-gradient(ellipse 80% 50% at 20% -5%,rgba(56,189,248,.18),transparent 60%),radial-gradient(ellipse 65% 45% at 85% 5%,rgba(52,211,153,.13),transparent 55%),var(--bg);color:var(--text);font-family:'Plus Jakarta Sans',system-ui,-apple-system,sans-serif;line-height:1.55;min-height:100vh}
header{display:flex;justify-content:space-between;align-items:center;padding:15px 32px;border-bottom:1px solid var(--border);background:rgba(4,7,17,.78);position:sticky;top:0;z-index:30;backdrop-filter:blur(16px);flex-wrap:wrap;gap:12px;transition:box-shadow .2s ease,background-color .2s ease}
header.scrolled{background:rgba(4,7,17,.94);box-shadow:0 12px 32px rgba(0,0,0,.45)}
.logo{font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:19px;letter-spacing:1.1px;text-decoration:none;background:linear-gradient(90deg,var(--accent-2),var(--accent),#a5b4fc);-webkit-background-clip:text;-webkit-text-fill-color:transparent;white-space:nowrap}
nav{display:flex;align-items:center;gap:18px;flex-wrap:wrap}
nav a{color:#cbd5e1;text-decoration:none;font-size:13.5px;font-weight:600;transition:color .15s ease}
nav a:hover,nav a[aria-current="page"]{color:var(--accent)}
.wrap{max-width:1180px;margin:0 auto;padding:44px 20px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:7px;padding:11px 20px;border-radius:11px;text-decoration:none;font-weight:700;font-size:14px;cursor:pointer;border:0;transition:transform .15s ease,opacity .15s ease,border-color .15s ease}
@media (prefers-reduced-motion: no-preference){.btn:hover{transform:translateY(-1px)}}
.btn:hover{opacity:.95}
.btn:focus-visible,a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:2px solid var(--accent-2);outline-offset:2px}
.btn-primary{background:linear-gradient(90deg,var(--accent),var(--accent-2));color:#031016}
.btn-ghost{background:rgba(15,23,42,.72);border:1px solid rgba(56,189,248,.32);color:#e2e8f0}
.btn-ghost:hover{border-color:var(--accent)}
.btn-danger{background:rgba(239,68,68,.14);border:1px solid rgba(239,68,68,.45);color:#fca5a5}
.btn-sm{padding:7px 12px;font-size:12px;border-radius:8px}
.card{background:var(--surface);border:1px solid var(--border);border-radius:18px;padding:22px;display:flex;flex-direction:column;gap:10px;backdrop-filter:blur(10px);transition:border-color .2s ease}
.card:hover{border-color:rgba(56,189,248,.34)}
.badge{display:inline-block;font-size:10.5px;font-weight:700;color:var(--accent-2);letter-spacing:.8px;text-transform:uppercase}
.pill-ok{display:inline-block;padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700;background:rgba(52,211,153,.16);color:var(--accent)}
.pill-warn{display:inline-block;padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700;background:rgba(245,158,11,.16);color:#fbbf24}
.pill-bad{display:inline-block;padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700;background:rgba(239,68,68,.16);color:var(--danger)}
code{background:#050811;border:1px solid #1e293b;color:var(--accent-2);padding:3px 7px;border-radius:6px;font-size:12px}
input,select,textarea{background:#050811;border:1px solid #263248;color:#f8fafc;padding:10px 12px;border-radius:10px;font-size:14px;font-family:inherit;transition:border-color .15s ease,background-color .15s ease}
.field{display:flex;flex-direction:column;gap:4px;margin-bottom:12px}
.field label{font-size:12.5px;font-weight:600;color:#cbd5e1}
.hint{font-size:11.5px;color:var(--muted)}
.error-msg{display:none;color:#fca5a5;font-size:12px;margin-top:2px}
input:is(:user-invalid,.user-invalid-fallback),select:is(:user-invalid,.user-invalid-fallback){border-color:var(--danger);background:rgba(127,29,29,.22)}
input:is(:user-invalid,.user-invalid-fallback)+.error-msg,select:is(:user-invalid,.user-invalid-fallback)+.error-msg{display:block}
input:is(:user-valid,.user-valid-fallback){border-color:var(--accent)}
.visually-hidden:where(:not(:focus-within,:active)){position:absolute!important;clip-path:inset(50%)!important;overflow:hidden!important;width:1px!important;height:1px!important;margin:-1px!important;padding:0!important;border:0!important;white-space:nowrap!important}
/* Native modal dialog + mandatory scroll containment */
dialog:modal{overscroll-behavior:contain}
dialog::backdrop{overflow:hidden;overscroll-behavior:contain;background:rgba(2,6,23,.78);backdrop-filter:blur(6px)}
dialog.andromeda-dialog{width:min(480px,calc(100vw - 24px));border:1px solid var(--border-bright);border-radius:18px;padding:26px;background:var(--surface-strong);color:var(--text);box-shadow:0 30px 90px rgba(0,0,0,.6)}
@media (prefers-reduced-motion: no-preference){
  dialog.andromeda-dialog{opacity:0;transform:translateY(10px) scale(.98);transition:opacity .2s ease-out,transform .2s ease-out,display,overlay;transition-behavior:allow-discrete}
  dialog.andromeda-dialog[open]{opacity:1;transform:translateY(0) scale(1)}
  @starting-style{dialog.andromeda-dialog[open]{opacity:0;transform:translateY(12px) scale(.97)}}
}
details.faq-item{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:14px 18px}
details.faq-item+details.faq-item{margin-top:10px}
details.faq-item summary{cursor:pointer;font-weight:700;font-size:14.5px;color:var(--text);list-style:none;display:flex;justify-content:space-between;align-items:center}
details.faq-item summary::-webkit-details-marker{display:none}
details.faq-item summary::after{content:'+';color:var(--accent);font-size:18px}
details.faq-item[open] summary::after{content:'−'}
details.faq-item p{margin:10px 0 0;font-size:13.5px;color:var(--muted)}
footer{text-align:center;padding:34px 20px;color:#64748b;font-size:13px;border-top:1px solid rgba(255,255,255,.06);margin-top:64px}
"""


def _a11y_validation_js() -> str:
    return r"""
const stickyHeader = document.querySelector('header');
if (stickyHeader) {
  window.addEventListener('scroll', () => {
    stickyHeader.classList.toggle('scrolled', window.scrollY > 12);
  }, { passive: true });
}

// Accessible :user-invalid ARIA sync + polite live region + fallback
(function initValidationSync(){
  const supportsUserInvalid = typeof CSS !== 'undefined' && CSS.supports && CSS.supports('selector(:user-invalid)');
  const dirtyState = new WeakMap();
  const flagged = new WeakSet();
  const announced = new WeakSet();
  const announcer = document.createElement('div');
  announcer.setAttribute('aria-live', 'polite');
  announcer.className = 'visually-hidden';
  document.body.append(announcer);
  let announceTimer;

  const linkError = (el, shown) => {
    const errorId = el.dataset && el.dataset.error;
    if (!errorId) return;
    const ids = (el.getAttribute('aria-describedby') || '').split(/\s+/).filter((id) => id && id !== errorId);
    if (shown) ids.push(errorId);
    if (ids.length) el.setAttribute('aria-describedby', ids.join(' '));
    else el.removeAttribute('aria-describedby');
  };

  const syncAria = (el, announce) => {
    if (!el || !el.matches || !el.matches('input, select, textarea')) return;
    const invalid = supportsUserInvalid ? el.matches(':user-invalid') : el.classList.contains('user-invalid-fallback');
    if (invalid) {
      if (announce && !announced.has(el)) {
        const err = el.dataset && el.dataset.error ? document.getElementById(el.dataset.error) : null;
        if (err) {
          clearTimeout(announceTimer);
          announcer.textContent = '';
          announced.add(el);
          announceTimer = setTimeout(() => { announcer.textContent = err.textContent.trim(); }, 350);
        }
      }
      el.setAttribute('aria-invalid', 'true');
      linkError(el, true);
      flagged.add(el);
    } else if (flagged.has(el) || el.getAttribute('aria-invalid') !== 'true') {
      el.setAttribute('aria-invalid', 'false');
      linkError(el, false);
      flagged.delete(el);
      announced.delete(el);
    }
  };

  document.querySelectorAll('input, select, textarea').forEach((el) => syncAria(el, false));
  document.addEventListener('blur', (e) => {
    const el = e.target;
    if (!supportsUserInvalid && el && el.checkValidity) {
      const st = dirtyState.get(el) || { hasInteracted: false, hasBlurred: false };
      st.hasBlurred = true;
      dirtyState.set(el, st);
      if (st.hasInteracted) {
        el.classList.toggle('user-invalid-fallback', !el.validity.valid);
        el.classList.toggle('user-valid-fallback', el.validity.valid);
      }
    }
    syncAria(el, true);
  }, true);
  document.addEventListener('input', (e) => {
    const el = e.target;
    if (!supportsUserInvalid && el && el.checkValidity) {
      const st = dirtyState.get(el) || { hasInteracted: false, hasBlurred: false };
      st.hasInteracted = true;
      dirtyState.set(el, st);
      if (st.hasBlurred) {
        el.classList.toggle('user-invalid-fallback', !el.validity.valid);
        el.classList.toggle('user-valid-fallback', el.validity.valid);
      }
    }
    if (el && el.hasAttribute && el.hasAttribute('aria-invalid')) syncAria(el, false);
  });
  document.addEventListener('invalid', (e) => {
    const el = e.target;
    if (!supportsUserInvalid && el && el.classList) {
      dirtyState.set(el, { hasInteracted: true, hasBlurred: true });
      el.classList.add('user-invalid-fallback');
      el.classList.remove('user-valid-fallback');
    }
    announced.add(el);
    syncAria(el, false);
  }, true);
})();

// Light-dismiss fallback for <dialog closedby="any"> when unsupported (Safari)
if (typeof HTMLDialogElement !== 'undefined' && !('closedBy' in HTMLDialogElement.prototype)) {
  const outside = (e, dialog) => {
    const r = dialog.getBoundingClientRect();
    return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
  };
  document.querySelectorAll('dialog[closedby="any"]').forEach((dialog) => {
    let pressedOutside = false;
    dialog.addEventListener('pointerdown', (e) => { pressedOutside = outside(e, dialog); });
    dialog.addEventListener('pointerup', (e) => { if (pressedOutside && outside(e, dialog)) dialog.close(); });
  });
}
"""


def _header(active: str = "") -> str:
    def _ac(name: str) -> str:
        return ' aria-current="page"' if active == name else ""

    return f"""<header>
  <a class="logo" href="/">🌌 ANDROMEDA OS</a>
  <nav aria-label="Navegación principal">
    <a href="/#modules"{_ac("home")}>Módulos</a>
    <a href="/#pricing">Pricing</a>
    <a href="/#marketplace">Plugins &amp; Skills</a>
    <a href="/#faq">FAQ</a>
    <a href="/download"{_ac("download")}>Descargar App</a>
    <a href="/portal"{_ac("portal")}>Mi Portal</a>
    <a href="/admin"{_ac("admin")}>Admin SaaS</a>
  </nav>
</header>"""


def render_landing_html(nonce: str) -> str:
    cfg = get_config()
    mp_items = get_marketplace_items()
    categories = sorted({m["category"] for m in mp_items})
    ver = html_lib.escape(cfg["latest_version"])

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
            else f'<button type="button" class="btn {"btn-primary" if p["id"] in ("PRO","CLOUD") else "btn-ghost"} js-open-checkout" data-plan="{html_lib.escape(p["id"])}" data-price="{p["priceUsd"]}" data-label="{html_lib.escape(p["name"])}">{html_lib.escape(p["cta"])}</button>'
          }
        </div>
        """
        for p in PLANS
    )

    cat_buttons = "".join(
        f'<button type="button" class="cat-pill js-cat-pill" data-cat="{html_lib.escape(c)}">{html_lib.escape(c)}</button>'
        for c in categories
    )

    mp_cards = "".join(
        f"""
        <div class="card mp-card" data-cat="{html_lib.escape(m['category'])}" data-search="{html_lib.escape((m['title'] + ' ' + m['desc'] + ' ' + m['category'] + ' ' + (m['slashCommand'] or '')).lower())}">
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
.hero{{max-width:1160px;margin:52px auto 28px;padding:0 20px;display:grid;grid-template-columns:1.15fr .85fr;gap:32px;align-items:center}}
@media(max-width:900px){{.hero{{grid-template-columns:1fr;text-align:center;margin-top:36px}}}}
.hero-pill{{display:inline-block;padding:6px 14px;border-radius:999px;background:rgba(56,189,248,.12);border:1px solid rgba(56,189,248,.32);color:#38bdf8;font-size:11.5px;font-weight:700;letter-spacing:.9px;margin-bottom:16px}}
.hero h1{{font-family:'Space Grotesk',sans-serif;font-size:clamp(34px,4.8vw,58px);line-height:1.05;margin:0 0 18px;background:linear-gradient(180deg,#fff 0%,#cbd5e1 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent}}
.hero p{{color:#94a3b8;font-size:17px;margin:0 0 26px;max-width:600px}}
@media(max-width:900px){{.hero p{{margin-inline:auto}}.actions{{justify-content:center}}}}
.actions{{display:flex;gap:12px;flex-wrap:wrap}}
.preview{{background:#060c1a;border:1px solid rgba(56,189,248,.28);border-radius:18px;padding:18px;box-shadow:0 28px 80px rgba(0,0,0,.55);font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;text-align:left}}
.preview-dots{{display:flex;gap:6px;margin-bottom:12px;align-items:center}}
.preview-dots span{{width:10px;height:10px;border-radius:50%;display:inline-block}}
.preview-line{{padding:6px 10px;border-radius:8px;margin-bottom:6px;background:rgba(15,23,42,.8)}}
.preview-line.ok{{border-left:3px solid #34d399;color:#a7f3d0}}
.preview-line.cmd{{border-left:3px solid #38bdf8;color:#bae6fd}}
.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;max-width:1160px;margin:24px auto 0;padding:0 20px}}
.metric{{background:rgba(12,19,36,.78);border:1px solid rgba(56,189,248,.14);border-radius:14px;padding:18px}}
.metric b{{display:block;font-family:'Space Grotesk',sans-serif;font-size:27px;color:#34d399}}
.metric span{{font-size:12.5px;color:#94a3b8}}
.bento{{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:18px}}
.bento .wide{{grid-column:span 2}}
@media(max-width:760px){{.bento .wide{{grid-column:span 1}}}}
.grid4{{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:18px}}
.card.featured{{border-color:#34d399;box-shadow:0 0 38px rgba(52,211,153,.16)}}
.price{{font-family:'Space Grotesk',sans-serif;font-size:38px;font-weight:700}}.price span{{font-size:14px;color:#94a3b8}}
.cat-bar{{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:20px}}
.cat-pill{{background:rgba(15,23,42,.8);border:1px solid rgba(56,189,248,.22);color:#cbd5e1;padding:6px 14px;border-radius:999px;font-size:12px;font-weight:600;cursor:pointer}}
.cat-pill.active,.cat-pill:hover{{border-color:#34d399;color:#34d399;background:rgba(52,211,153,.1)}}
.toggle{{display:inline-flex;background:#0c1324;border:1px solid rgba(56,189,248,.25);border-radius:999px;padding:4px;gap:4px;margin-bottom:22px}}
.toggle button{{background:transparent;border:0;color:#94a3b8;padding:7px 14px;border-radius:999px;font-weight:700;font-size:12.5px;cursor:pointer}}
.toggle button.active{{background:#34d399;color:#041016}}
.steps{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}}
.lic-box{{display:none;margin-top:14px;padding:14px;border-radius:10px;background:#041512;border:1px solid #34d399;color:#a7f3d0;font-size:13px;word-break:break-all}}
</style></head><body>
{_header("home")}
<main>
  <section class="hero" aria-label="Presentación principal">
    <div>
      <div class="hero-pill">v{ver} · MOTOR RUST · MULTI-LLM · CLOUD 24/7 + MÓVIL PWA</div>
      <h1>Construye, entrena y opera empresas autónomas con equipos de IA</h1>
      <p>ANDROMEDA OS une escritorio nativo ligero, un Hub de Plugins &amp; Skills invocables con <code>/comando</code> o <code>@mención</code>, instancias Cloud 24/7 aisladas, Vault AES-256 y control total desde tu celular.</p>
      <div class="actions">
        <a class="btn btn-primary" href="/download">⬇ Descargar App v{ver} Gratis</a>
        <button type="button" class="btn btn-ghost js-open-checkout" data-plan="PRO" data-price="29" data-label="Pro (Desktop + Sync)">🚀 Activar Plan Pro ($29/mes)</button>
        <a class="btn btn-ghost" href="{GITHUB_REPO}" target="_blank" rel="noreferrer">⭐ GitHub Open-Core</a>
      </div>
    </div>
    <div class="preview" aria-label="Vista previa interactiva de comandos">
      <div class="preview-dots">
        <span style="background:#ef4444"></span><span style="background:#f59e0b"></span><span style="background:#34d399"></span>
        <small style="color:#64748b;margin-left:8px">ANDROMEDA OS · Bot Console</small>
      </div>
      <div class="preview-line cmd">&gt; Usa /web-builder y @hormozi para mi SaaS</div>
      <div class="preview-line ok">✓ Skill activa: MotionSites Cinematic Web Builder</div>
      <div class="preview-line ok">✓ Skill activa: Hormozi Marketing Team &amp; Council</div>
      <div class="preview-line cmd">&gt; @sellbird encuentra 25 clínicas en Madrid</div>
      <div class="preview-line ok">✓ Plugin listo: Sellbird B2B Lead Finder</div>
      <div style="display:flex;justify-content:space-between;margin-top:10px;color:#64748b;font-size:11px">
        <span>Tokens ahorrados: 84% (lean-ctx)</span><span>Vault: AES-256 🔒</span>
      </div>
    </div>
  </section>

  <div class="metrics">
    <div class="metric"><b>60–95%</b><span>Ahorro de tokens con lean-ctx Rust</span></div>
    <div class="metric"><b>30+ MCP</b><span>Herramientas nativas + Hub (/ y @)</span></div>
    <div class="metric"><b>AES-256</b><span>Bóveda local de secretos cifrada</span></div>
    <div class="metric"><b>24/7 PWA</b><span>Instancia Cloud dedicada + Móvil</span></div>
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
      <div class="card"><span class="badge">PASO 4</span><strong>Actualizaciones automáticas</strong><p style="color:#94a3b8;font-size:13px;margin:0">Recibe nuevas versiones directo desde GitHub Releases sin perder tus bots ni llaves.</p></div>
    </div>
  </section>

  <section class="wrap" id="pricing">
    <h2 style="font-family:'Space Grotesk',sans-serif;font-size:32px;margin:0 0 8px">Planes claros y escalables</h2>
    <p style="color:#94a3b8;margin:0 0 18px">Empieza gratis o escala a Cloud 24/7 aislado (cgroups en Fase 1 → servidor Hetzner dedicado en Fase 2).</p>
    <div class="toggle" role="group" aria-label="Periodicidad de facturación">
      <button type="button" id="billMonthly" class="active" aria-pressed="true">Mensual</button>
      <button type="button" id="billAnnual" aria-pressed="false">Anual (-17%)</button>
    </div>
    <div class="grid4">{plan_cards}</div>
  </section>

  <section class="wrap" id="marketplace">
    <h2 style="font-family:'Space Grotesk',sans-serif;font-size:30px;margin:0 0 8px">Andromeda Hub · Plugins &amp; Skills ({len(mp_items)})</h2>
    <p style="color:#94a3b8;margin:0 0 18px">Sincronizado en vivo con el Harness. Filtra por categoría o busca por comando.</p>
    <div class="cat-bar">
      <button type="button" class="cat-pill active js-cat-pill" data-cat="all">Todas</button>
      {cat_buttons}
      <input type="search" id="mpSearch" placeholder="Buscar skill o /comando..." aria-label="Buscar en marketplace" style="margin-left:auto;min-width:220px;padding:7px 12px;font-size:12.5px">
    </div>
    <div class="grid4" id="mpGrid">{mp_cards}</div>
  </section>

  <section class="wrap" id="faq" style="max-width:860px">
    <h2 style="font-family:'Space Grotesk',sans-serif;font-size:30px;margin:0 0 18px">Preguntas frecuentes</h2>
    <details class="faq-item"><summary>¿Cómo descargo la app sin que pese gigas?</summary><p>En <code>/download</code> bajas el instalador nativo empaquetado (.exe, .dmg o .AppImage) generado por GitHub Releases. No necesitas clonar el repositorio ni instalar compiladores.</p></details>
    <details class="faq-item"><summary>¿Cómo funciona la instancia Cloud 24/7 para que no se ponga lenta?</summary><p>Cada cliente Cloud recibe un entorno totalmente aislado con límite de memoria y CPU por kernel (<code>cgroups: 1.5 GB RAM</code> en Fase 1) o un servidor dedicado Hetzner <code>cx22</code> (4 GB RAM / 2 vCPU) en Fase 2.</p></details>
    <details class="faq-item"><summary>¿Puedo usarlo desde el celular?</summary><p>Sí. En <code>/download</code> y en tu <code>/portal</code> tienes el acceso directo y código QR al Panel Móvil PWA, además del Gateway para WhatsApp, Telegram, Discord y Slack.</p></details>
    <details class="faq-item"><summary>¿Qué pasa si cancelo mi suscripción?</summary><p>La app verifica tu licencia en línea contra <code>/api/license/verify</code>. Al suspenderse o cancelarse, pasa automáticamente al plan Community manteniendo tus archivos locales intactos.</p></details>
  </section>
</main>

<dialog id="checkoutDialog" class="andromeda-dialog" closedby="any" aria-labelledby="coTitle">
  <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px">
    <div>
      <span class="badge">ACTIVACIÓN INSTANTÁNEA</span>
      <h1 id="coTitle" style="margin:4px 0 6px;font-family:'Space Grotesk',sans-serif;font-size:22px">Activar Licencia</h1>
    </div>
    <button type="button" class="btn btn-ghost btn-sm" id="coCloseX" aria-label="Cerrar ventana">✕</button>
  </div>
  <p id="coPrice" style="color:#94a3b8;font-size:13px;margin:0 0 16px"></p>
  <form id="checkoutForm" novalidate>
    <input type="hidden" id="coPlan" value="PRO" />
    <div class="field">
      <label for="coName">Nombre o Empresa</label>
      <span id="coNameHint" class="hint">Ej: Mi Agencia IA (mínimo 2 caracteres)</span>
      <input id="coName" name="name" type="text" required minlength="2" maxlength="100" autocomplete="organization" aria-describedby="coNameHint" data-error="coNameErr" autofocus>
      <div id="coNameErr" class="error-msg"><span role="img" aria-label="Error">❌</span> Escribe un nombre o empresa (mínimo 2 caracteres).</div>
    </div>
    <div class="field">
      <label for="coEmail">Correo electrónico</label>
      <span id="coEmailHint" class="hint">Formato: tu@empresa.com</span>
      <input id="coEmail" name="email" type="email" required autocomplete="email" aria-describedby="coEmailHint" data-error="coEmailErr">
      <div id="coEmailErr" class="error-msg"><span role="img" aria-label="Error">❌</span> Ingresa un correo válido (ejemplo: tu@empresa.com).</div>
    </div>
    <div style="display:flex;gap:10px;justify-content:flex-end;margin-top:16px">
      <button type="button" class="btn btn-ghost" id="coCancel">Cancelar</button>
      <button type="submit" class="btn btn-primary" id="coBtn">Continuar al Portal</button>
    </div>
  </form>
  <div class="lic-box" id="coResult" role="status" aria-live="polite"></div>
</dialog>

<footer>© 2026 ANDROMEDA OS · Plataforma Autónoma Multi-Agente · v{ver}</footer>
<script nonce="{nonce}">
{_a11y_validation_js()}

const dialog = document.getElementById('checkoutDialog');
const form = document.getElementById('checkoutForm');
const coResult = document.getElementById('coResult');
const coBtn = document.getElementById('coBtn');
let billingMode = 'monthly';

function updatePrices() {{
  document.getElementById('billMonthly').classList.toggle('active', billingMode === 'monthly');
  document.getElementById('billMonthly').setAttribute('aria-pressed', String(billingMode === 'monthly'));
  document.getElementById('billAnnual').classList.toggle('active', billingMode === 'annual');
  document.getElementById('billAnnual').setAttribute('aria-pressed', String(billingMode === 'annual'));
  document.querySelectorAll('.price').forEach((el) => {{
    const v = billingMode === 'annual' ? el.dataset.annual : el.dataset.monthly;
    el.textContent = '$' + v;
    const sp = document.createElement('span');
    sp.textContent = '/mes';
    el.appendChild(sp);
  }});
}}
document.getElementById('billMonthly').addEventListener('click', () => {{ billingMode = 'monthly'; updatePrices(); }});
document.getElementById('billAnnual').addEventListener('click', () => {{ billingMode = 'annual'; updatePrices(); }});

let activeCat = 'all';
function applyMpFilter() {{
  const q = (document.getElementById('mpSearch').value || '').trim().toLowerCase();
  document.querySelectorAll('.mp-card').forEach((c) => {{
    const matchCat = activeCat === 'all' || c.dataset.cat === activeCat;
    const matchQ = !q || (c.dataset.search || '').includes(q);
    c.style.display = (matchCat && matchQ) ? 'flex' : 'none';
  }});
}}
document.querySelectorAll('.js-cat-pill').forEach((btn) => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('.js-cat-pill').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    activeCat = btn.dataset.cat || 'all';
    applyMpFilter();
  }});
}});
document.getElementById('mpSearch').addEventListener('input', applyMpFilter);

document.querySelectorAll('.js-open-checkout').forEach((btn) => {{
  btn.addEventListener('click', () => {{
    document.getElementById('coPlan').value = btn.dataset.plan || 'PRO';
    document.getElementById('coTitle').textContent = 'Activar ' + (btn.dataset.label || btn.dataset.plan);
    document.getElementById('coPrice').textContent = 'Plan ' + billingMode + ': $' + (btn.dataset.price || '29') + ' USD/mes · Emisión inmediata de licencia ANDR-...';
    coResult.style.display = 'none';
    coResult.replaceChildren();
    dialog.showModal();
  }});
}});
document.getElementById('coCloseX').addEventListener('click', () => dialog.close());
document.getElementById('coCancel').addEventListener('click', () => dialog.close());
dialog.addEventListener('close', () => {{ dialog.returnValue = ''; }});

form.addEventListener('submit', async (e) => {{
  e.preventDefault();
  if (!form.checkValidity()) {{
    const first = form.querySelector(':invalid');
    if (first) first.focus();
    return;
  }}
  coBtn.disabled = true;
  coBtn.textContent = 'Procesando...';
  coResult.style.display = 'none';
  coResult.replaceChildren();
  try {{
    const r = await fetch('/api/checkout', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{
        name: document.getElementById('coName').value.trim(),
        email: document.getElementById('coEmail').value.trim(),
        plan: document.getElementById('coPlan').value
      }})
    }});
    const d = await r.json();
    if (d.checkoutUrl) {{
      window.location.href = d.checkoutUrl;
      return;
    }}
    coResult.style.display = 'block';
    if (d.ok) {{
      const strong = document.createElement('strong');
      strong.textContent = '✅ Licencia activada (' + d.plan + ')';
      const br1 = document.createElement('br');
      const lbl = document.createTextNode('Clave: ');
      const code = document.createElement('code');
      code.textContent = d.licenseKey;
      const br2 = document.createElement('br');
      const br3 = document.createElement('br');
      const link = document.createElement('a');
      link.className = 'btn btn-primary btn-sm';
      link.href = d.portalUrl;
      link.textContent = 'Abrir Mi Portal & Descargar →';
      coResult.append(strong, br1, lbl, code, br2, br3, link);
    }} else {{
      coResult.textContent = 'Error: ' + (d.error || 'No se pudo completar');
    }}
  }} catch (err) {{
    coResult.style.display = 'block';
    coResult.textContent = 'Error de conexión: ' + err;
  }} finally {{
    coBtn.disabled = false;
    coBtn.textContent = 'Continuar al Portal';
  }}
}});
</script></body></html>"""


def render_download_html(nonce: str) -> str:
    cfg = get_config()
    v = html_lib.escape(cfg["latest_version"])
    win_url = html_lib.escape(cfg["win_url"])
    linux_url = html_lib.escape(cfg["linux_url"])
    mac_url = html_lib.escape(cfg["mac_url"])
    notes = html_lib.escape(cfg["release_notes"])
    vps_cmd = f"git clone --depth 1 {GITHUB_REPO}.git ANDROMEDA-OS && cd ANDROMEDA-OS && sudo ./scripts/install-andromeda-vps.sh"
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Descargar ANDROMEDA OS v{v} — Desktop + Móvil PWA + VPS</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
<style>{_common_css()}</style></head><body>
{_header("download")}
<main class="wrap">
  <span class="badge">CENTRO DE DESCARGAS · v{v}</span>
  <h1 style="font-family:'Space Grotesk',sans-serif;font-size:clamp(30px,4vw,46px);margin:8px 0">Descarga ligera de ANDROMEDA OS</h1>
  <p style="color:#94a3b8;max-width:740px;margin:0 0 28px">Instaladores nativos empaquetados desde GitHub Releases (sin clonar miles de archivos ni instalar dependencias manualmente). {notes}</p>

  <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:18px;margin-bottom:28px">
    <div class="card" id="card-win">
      <span class="badge">WINDOWS 10 / 11 (x64)</span>
      <h3 style="margin:0">ANDROMEDA OS Setup (.exe)</h3>
      <p style="font-size:13px;color:#94a3b8;margin:0;flex:1">Instalador de un clic con verificador automático de actualizaciones.</p>
      <a class="btn btn-primary" href="{win_url}" target="_blank" rel="noreferrer">⬇ Descargar para Windows</a>
    </div>
    <div class="card" id="card-mac">
      <span class="badge">MACOS (APPLE SILICON / INTEL)</span>
      <h3 style="margin:0">ANDROMEDA OS (.dmg)</h3>
      <p style="font-size:13px;color:#94a3b8;margin:0;flex:1">Arrastra a Aplicaciones y empieza en segundos.</p>
      <a class="btn btn-ghost" href="{mac_url}" target="_blank" rel="noreferrer">⬇ Descargar para macOS</a>
    </div>
    <div class="card" id="card-linux">
      <span class="badge">LINUX (UBUNTU / DEBIAN / ARCH)</span>
      <h3 style="margin:0">ANDROMEDA OS (.AppImage)</h3>
      <p style="font-size:13px;color:#94a3b8;margin:0;flex:1">Ejecutable portable sin instalación compleja.</p>
      <a class="btn btn-ghost" href="{linux_url}" target="_blank" rel="noreferrer">⬇ Descargar para Linux</a>
    </div>
  </div>

  <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px">
    <div class="card">
      <span class="badge">📱 ACCESO DESDE EL CELULAR (PWA)</span>
      <h3 style="margin:0">Controla tus bots desde tu teléfono</h3>
      <p style="font-size:13px;color:#94a3b8;margin:0">Abre este enlace en tu celular y pulsa <strong>"Agregar a pantalla de inicio"</strong> para usarlo como app nativa.</p>
      <div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap;margin-top:8px">
        <div style="background:#fff;padding:10px;border-radius:12px;display:inline-flex" role="img" aria-label="Código QR Móvil PWA">
          <svg width="88" height="88" viewBox="0 0 21 21" xmlns="http://www.w3.org/2000/svg">
            <rect width="21" height="21" fill="#fff"/>
            <path fill="#050811" d="M0 0h7v7H0zM1 1v5h5V1zM2 2h3v3H2zM14 0h7v7h-7zM15 1v5h5V1zM16 2h3v3h-3zM0 14h7v7H0zM1 15v5h5v-5zM2 16h3v3H2zM9 1h2v2H9zM10 4h2v2h-2zM9 8h4v2H9zM14 9h3v2h-3zM9 12h2v3H9zM12 11h3v2h-3zM16 12h2v4h-2zM19 14h2v3h-2zM11 16h4v2h-4zM14 19h5v2h-5zM18 9h2v2h-2zM8 18h2v3H8z"/>
          </svg>
        </div>
        <div style="flex:1;min-width:180px">
          <code style="display:block;word-break:break-all;margin-bottom:10px">{MOBILE_PWA_URL}</code>
          <a class="btn btn-primary btn-sm" href="{MOBILE_PWA_URL}" target="_blank" rel="noreferrer">Abrir Panel Móvil →</a>
        </div>
      </div>
    </div>
    <div class="card">
      <span class="badge">🖥️ INSTALACIÓN EN VPS (1 LÍNEA)</span>
      <h3 style="margin:0">Despliegue 24/7 en tu propio servidor</h3>
      <p style="font-size:13px;color:#94a3b8;margin:0">Ubuntu 22.04 / 24.04 — instala Ollama, Rust, 30+ MCP Tools, Plugins &amp; Skills y este portal.</p>
      <code id="vpsCmd" style="display:block;padding:12px;word-break:break-all">{html_lib.escape(vps_cmd)}</code>
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:6px">
        <button type="button" class="btn btn-primary btn-sm" id="copyVpsBtn">Copiar comando</button>
        <a class="btn btn-ghost btn-sm" href="{GITHUB_RELEASES}" target="_blank" rel="noreferrer">Ver releases en GitHub →</a>
      </div>
    </div>
  </div>
</main>
<footer>© 2026 ANDROMEDA OS · Actualizaciones verificadas vía <code>/api/releases/latest</code></footer>
<script nonce="{nonce}">
{_a11y_validation_js()}
const ua = navigator.userAgent.toLowerCase();
const osId = ua.includes('win') ? 'card-win' : (ua.includes('mac') ? 'card-mac' : 'card-linux');
const osCard = document.getElementById(osId);
if (osCard) osCard.style.borderColor = '#34d399';
document.getElementById('copyVpsBtn').addEventListener('click', (e) => {{
  navigator.clipboard?.writeText(document.getElementById('vpsCmd').textContent);
  e.currentTarget.textContent = '¡Copiado! ✓';
}});
</script></body></html>"""


def render_portal_html(nonce: str) -> str:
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
    <form id="portalLoginForm" novalidate>
      <div class="field" style="margin-top:8px">
        <label for="tokInput">Token de acceso</label>
        <input id="tokInput" type="text" required minlength="6" autocomplete="off" data-error="tokErr" placeholder="token de acceso">
        <div id="tokErr" class="error-msg"><span role="img" aria-label="Error">❌</span> Ingresa un token de acceso válido.</div>
      </div>
      <button type="submit" class="btn btn-primary btn-sm">Entrar a mi Portal</button>
    </form>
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
        <button type="button" class="btn btn-ghost btn-sm" id="copyKeyBtn">Copiar licencia</button>
        <button type="button" class="btn btn-ghost btn-sm" id="resendEmailBtn" style="margin-left:6px">Reenviar correo</button>
        <div id="resendMsg" style="font-size:12px;color:#34d399;margin-top:6px"></div>
      </div>
      <div class="card">
        <span class="badge">DESCARGA &amp; ACTIVACIÓN</span>
        <h3 style="margin:0">Instala ANDROMEDA OS</h3>
        <p style="font-size:13px;color:#94a3b8;margin:0">1. Descarga el instalador ligero.<br>2. Abre la app → <strong>Mi Plan</strong> → pega tu clave <code>ANDR-...</code>.</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:6px">
          <a class="btn btn-primary btn-sm" href="/download">Descargar App</a>
          <a class="btn btn-ghost btn-sm" href="{MOBILE_PWA_URL}" target="_blank" rel="noreferrer">Abrir Móvil PWA</a>
        </div>
      </div>
    </div>

    <div class="card" id="devicesCard">
      <span class="badge">ANTI-PIRACY &amp; ACTIVE DEVICES</span>
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
        <div id="devQuota" style="font-size:13px;color:#cbd5e1">Loading active devices...</div>
        <button type="button" class="btn btn-danger btn-sm" id="rotateKeyBtn">Rotate Leaked Key</button>
      </div>
      <div id="devList" style="display:flex;flex-direction:column;gap:8px;margin-top:6px;font-size:13px"></div>
    </div>

    <div class="card" id="cloudCard" style="display:none">
      <span class="badge">☁️ INSTANCIA CLOUD 24/7 DEDICADA</span>
      <div id="cloudBody" style="font-size:13.5px;color:#cbd5e1"></div>
    </div>

    <div class="card" id="agencyCard" style="display:none">
      <span class="badge">🏢 AGENCY MULTI-TENANT (HASTA 25 SUB-LICENCIAS)</span>
      <p style="font-size:13px;color:#94a3b8;margin:0">Genera claves aisladas <code>ANDR-CLIENT-...</code> para tus clientes.</p>
      <form id="subForm" novalidate style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;align-items:end">
        <div class="field" style="margin:0">
          <label for="subName">Nombre del cliente</label>
          <input id="subName" required minlength="2" data-error="subNameErr" placeholder="Cliente Studio">
          <div id="subNameErr" class="error-msg"><span role="img" aria-label="Error">❌</span> Requerido.</div>
        </div>
        <div class="field" style="margin:0">
          <label for="subEmail">Correo del cliente</label>
          <input id="subEmail" type="email" required data-error="subEmailErr" placeholder="correo@cliente.com">
          <div id="subEmailErr" class="error-msg"><span role="img" aria-label="Error">❌</span> Correo inválido.</div>
        </div>
        <button type="submit" class="btn btn-primary btn-sm" style="height:40px">Crear Sub-Licencia</button>
      </form>
      <div id="subList" style="margin-top:10px;font-size:13px"></div>
    </div>
  </div>
</main>
<footer>© 2026 ANDROMEDA OS</footer>
<script nonce="{nonce}">
{_a11y_validation_js()}
const token = new URLSearchParams(location.search).get('token') || '';
const loginCard = document.getElementById('loginCard');
const portalBody = document.getElementById('portalBody');
const cloudBody = document.getElementById('cloudBody');
const subList = document.getElementById('subList');

document.getElementById('portalLoginForm').addEventListener('submit', (e) => {{
  e.preventDefault();
  const val = document.getElementById('tokInput').value.trim();
  if (val.length < 6) return;
  location.href = '/portal?token=' + encodeURIComponent(val);
}});
document.getElementById('resendEmailBtn')?.addEventListener('click', async () => {{
  const msgEl = document.getElementById('resendMsg');
  msgEl.textContent = 'Enviando...';
  const rr = await fetch('/api/portal/resend-email', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }}, body: JSON.stringify({{ token: currentToken }}) }});
  const rd = await rr.json();
  const st = (rd.emailDelivery && rd.emailDelivery.status) || 'error';
  msgEl.textContent = st === 'sent' ? 'Correo reenviado ✓' : (st === 'queued_no_provider' ? 'Correo guardado en cola (pendiente configurar SMTP/Resend en /admin)' : 'Error: ' + (rd.emailDelivery?.error || rd.error || st));
}});
async function loadPortalDevices() {{
  const devQuota = document.getElementById('devQuota');
  const devList = document.getElementById('devList');
  if (!devQuota || !devList || !token) return;
  try {{
    const r = await fetch('/api/portal/devices?token=' + encodeURIComponent(token));
    const d = await r.json();
    if (!d.ok) {{ devQuota.textContent = d.error || 'Unable to load devices'; return; }}
    devQuota.textContent = 'Active Devices: ' + d.activeDevices + ' / ' + d.maxDevices + ' seats used';
    devList.replaceChildren();
    if (!d.devices || !d.devices.length) {{
      const empty = document.createElement('div');
      empty.style.color = '#94a3b8';
      empty.textContent = 'No devices activated yet. Paste your license key in ANDROMEDA OS Desktop to bind this seat.';
      devList.appendChild(empty);
      return;
    }}
    for (const dev of d.devices) {{
      const row = document.createElement('div');
      row.style.cssText = 'display:flex;justify-content:space-between;align-items:center;gap:8px;padding:8px 10px;border:1px solid #1e293b;border-radius:10px;background:#050811';
      const info = document.createElement('div');
      const strong = document.createElement('strong');
      strong.textContent = (dev.deviceName || dev.deviceId) + ' (' + (dev.platform || 'Desktop') + ') ';
      const pill = document.createElement('span');
      pill.className = dev.active ? 'pill-ok' : 'pill-bad';
      pill.textContent = dev.active ? 'ACTIVE' : 'REVOKED';
      info.append(strong, pill);
      row.appendChild(info);
      if (dev.active) {{
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'btn btn-danger btn-sm';
        btn.textContent = 'Revoke';
        btn.addEventListener('click', async () => {{
          btn.disabled = true;
          await fetch('/api/portal/devices/revoke', {{
            method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
            body: JSON.stringify({{ token, deviceId: dev.deviceId }})
          }});
          loadPortalDevices();
        }});
        row.appendChild(btn);
      }}
      devList.appendChild(row);
    }}
  }} catch (_e) {{ devQuota.textContent = 'Error loading devices'; }}
}}
document.getElementById('rotateKeyBtn')?.addEventListener('click', async () => {{
  const btn = document.getElementById('rotateKeyBtn');
  btn.disabled = true;
  btn.textContent = 'Rotating...';
  try {{
    const r = await fetch('/api/portal/license/rotate', {{
      method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ token }})
    }});
    const d = await r.json();
    if (d.ok && d.licenseKey) {{
      document.getElementById('pKey').textContent = d.licenseKey;
      document.getElementById('resendMsg').textContent = 'New license key issued & old key revoked ✓';
      loadPortalDevices();
    }}
  }} finally {{
    btn.disabled = false;
    btn.textContent = 'Rotate Leaked Key';
  }}
}});
if (token) loadPortalDevices();
document.getElementById('copyKeyBtn').addEventListener('click', (e) => {{
  navigator.clipboard?.writeText(document.getElementById('pKey').textContent);
  e.currentTarget.textContent = '¡Copiada! ✓';
}});

function renderSubs(list) {{
  subList.replaceChildren();
  if (!list.length) {{
    const sp = document.createElement('span');
    sp.style.color = '#94a3b8';
    sp.textContent = 'Sin sub-licencias aún (0/25).';
    subList.appendChild(sp);
    return;
  }}
  const hdr = document.createElement('div');
  hdr.textContent = 'Usadas: ' + list.length + '/25';
  hdr.style.fontWeight = '700';
  subList.appendChild(hdr);
  list.forEach((s) => {{
    const row = document.createElement('div');
    row.style.cssText = 'padding:8px 0;border-bottom:1px solid #1e293b;display:flex;gap:8px;flex-wrap:wrap;align-items:center';
    const b = document.createElement('strong');
    b.textContent = s.clientName;
    const em = document.createTextNode(' (' + s.clientEmail + ')');
    const c = document.createElement('code');
    c.textContent = s.licenseKey;
    const pill = document.createElement('span');
    pill.className = s.status === 'active' ? 'pill-ok' : 'pill-bad';
    pill.textContent = s.status;
    row.append(b, em, c, pill);
    subList.appendChild(row);
  }});
}}

async function loadPortal() {{
  if (!token) {{ loginCard.style.display = 'flex'; return; }}
  const r = await fetch('/api/portal?token=' + encodeURIComponent(token));
  const d = await r.json();
  if (!d.ok) {{ loginCard.style.display = 'flex'; return; }}
  loginCard.style.display = 'none';
  portalBody.style.display = 'flex';
  const t = d.tenant;
  document.getElementById('pName').textContent = t.name + ' (' + t.email + ')';
  document.getElementById('pPlan').textContent = t.plan;
  const pStatus = document.getElementById('pStatus');
  pStatus.textContent = t.status.toUpperCase();
  pStatus.className = t.status === 'active' ? 'pill-ok' : 'pill-bad';
  document.getElementById('pKey').textContent = t.licenseKey;

  if (t.plan === 'CLOUD' || t.plan === 'AGENCY') {{
    document.getElementById('cloudCard').style.display = 'flex';
    cloudBody.replaceChildren();
    const inst = d.cloudInstance;
    if (inst) {{
      const info = document.createElement('div');
      const st = document.createElement('span');
      st.className = 'pill-ok';
      st.textContent = inst.status.toUpperCase();
      const c1 = document.createElement('code'); c1.textContent = inst.backend;
      const c2 = document.createElement('code'); c2.textContent = inst.memoryLimit;
      info.append('Estado: ', st, ' · Backend: ', c1, ' · Límite RAM: ', c2);
      const links = document.createElement('div');
      links.style.margin = '12px 0';
      const a1 = document.createElement('a'); a1.href = inst.url + '/health'; a1.target = '_blank'; a1.rel = 'noreferrer'; a1.style.color = '#38bdf8'; a1.textContent = inst.url;
      const a2 = document.createElement('a'); a2.href = inst.mobileUrl; a2.target = '_blank'; a2.rel = 'noreferrer'; a2.style.color = '#34d399'; a2.textContent = inst.mobileUrl;
      links.append('API: ', a1, ' · Móvil PWA: ', a2);
      const rb = document.createElement('button');
      rb.type = 'button'; rb.className = 'btn btn-ghost btn-sm'; rb.textContent = 'Reiniciar instancia';
      rb.addEventListener('click', async () => {{
        rb.disabled = true;
        await fetch('/api/cloud/action', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }}, body: JSON.stringify({{ token, action: 'restart' }}) }});
        await loadPortal();
      }});
      cloudBody.append(info, links, rb);
    }} else {{
      const txt = document.createElement('p');
      txt.style.margin = '0 0 10px';
      txt.textContent = 'Aún no has provisionado tu instancia 24/7.';
      const pb = document.createElement('button');
      pb.type = 'button'; pb.className = 'btn btn-primary btn-sm'; pb.textContent = 'Provisionar mi Cloud 24/7 ahora';
      pb.addEventListener('click', async () => {{
        pb.disabled = true; pb.textContent = 'Provisionando...';
        await fetch('/api/cloud/provision', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }}, body: JSON.stringify({{ token, backend: 'local-systemd' }}) }});
        await loadPortal();
      }});
      cloudBody.append(txt, pb);
    }}
  }}
  if (t.plan === 'AGENCY') {{
    document.getElementById('agencyCard').style.display = 'flex';
    renderSubs(d.subLicenses || []);
  }}
}}

document.getElementById('subForm').addEventListener('submit', async (e) => {{
  e.preventDefault();
  const r = await fetch('/api/agency/sub-license', {{
    method: 'POST',
    headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{
      token,
      name: document.getElementById('subName').value.trim(),
      email: document.getElementById('subEmail').value.trim()
    }})
  }});
  const d = await r.json();
  if (!d.ok) {{
    alert(d.error || 'Error creando sub-licencia');
  }} else {{
    document.getElementById('subName').value = '';
    document.getElementById('subEmail').value = '';
    await loadPortal();
  }}
}});

loadPortal();
</script></body></html>"""


def render_admin_html(nonce: str) -> str:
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
      <label for="akey" class="visually-hidden">Admin Key</label>
      <input id="akey" type="password" autocomplete="current-password" placeholder="Ingresa Admin Key" />
      <button type="button" class="btn btn-primary btn-sm" id="loadAdminBtn">Entrar / Actualizar</button>
    </div>
  </div>
  <div id="adminMsg" style="font-size:13px;color:#fca5a5;margin-bottom:12px" role="status"></div>

  <div class="kpis">
    <div class="card kpi"><span class="badge">MRR ACTIVO</span><b id="kMrr">$0</b></div>
    <div class="card kpi"><span class="badge">CLIENTES ACTIVOS</span><b id="kClients">0</b></div>
    <div class="card kpi"><span class="badge">INSTANCIAS CLOUD 24/7</span><b id="kCloud">0</b></div>
    <div class="card kpi"><span class="badge">ÚLTIMA VERSIÓN</span><b id="kVer">-</b></div>
  </div>

  <div class="tabs" role="tablist">
    <button type="button" class="active js-tab" data-tab="tTenants" role="tab">Clientes &amp; Licencias</button>
    <button type="button" class="js-tab" data-tab="tCloud" role="tab">Instancias Cloud 24/7</button>
    <button type="button" class="js-tab" data-tab="tConfig" role="tab">Stripe, Hetzner &amp; Releases</button>
  </div>

  <div id="tTenants" class="card">
    <h3 style="margin:0 0 8px">Emitir Licencia / Crear Cliente</h3>
    <form id="createTenantForm" style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px">
      <input id="tname" required placeholder="Nombre cliente" />
      <input id="temail" type="email" required placeholder="correo@cliente.com" />
      <input id="tslug" placeholder="SLUG" />
      <select id="tplan"><option value="PRO">PRO ($29)</option><option value="CLOUD">CLOUD ($79)</option><option value="AGENCY">AGENCY ($199)</option></select>
      <button type="submit" class="btn btn-primary btn-sm">Generar Licencia</button>
    </form>
    <div style="overflow-x:auto">
      <table><thead><tr><th>Cliente</th><th>Plan</th><th>Estado</th><th>MRR</th><th>Licencia</th><th>Acciones</th></tr></thead><tbody id="tenantsBody"></tbody></table>
    </div>
  </div>

  <div id="tCloud" class="card" style="display:none">
    <h3 style="margin:0 0 8px">Provisionar Instancia Cloud 24/7</h3>
    <form id="provForm" style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px">
      <input id="cslug" required placeholder="slug-cliente" />
      <select id="cback"><option value="local-systemd">local-systemd (cgroups 1.5GB RAM)</option><option value="hetzner-api">hetzner-api (cx22 dedicado)</option></select>
      <button type="submit" class="btn btn-primary btn-sm">Provisionar</button>
    </form>
    <div style="overflow-x:auto">
      <table><thead><tr><th>Slug</th><th>Backend</th><th>URL</th><th>RAM</th><th>Estado</th><th>Acciones</th></tr></thead><tbody id="cloudBody"></tbody></table>
    </div>
  </div>

  <div id="tConfig" class="card" style="display:none">
    <h3 style="margin:0 0 8px">Configuración Comercial y Releases (Auto-Updater)</h3>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px" id="cfgGrid"></div>
    <div style="margin-top:14px"><button type="button" class="btn btn-primary btn-sm" id="saveCfgBtn">Guardar Configuración</button> <span id="cfgMsg" style="margin-left:10px;font-size:12px;color:#34d399"></span></div>
  </div>
</main>
<script nonce="{nonce}">
const akey = document.getElementById('akey');
const savedKey = sessionStorage.getItem('andromeda_admin_key');
if (savedKey) akey.value = savedKey;
const hdrs = () => ({{ 'Content-Type': 'application/json', 'X-Admin-Key': akey.value }});

document.querySelectorAll('.js-tab').forEach((btn) => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('.js-tab').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    ['tTenants', 'tCloud', 'tConfig'].forEach((id) => {{
      document.getElementById(id).style.display = id === btn.dataset.tab ? 'flex' : 'none';
    }});
  }});
}});

async function loadAll() {{
  const msg = document.getElementById('adminMsg');
  msg.textContent = '';
  if (!akey.value) {{ msg.textContent = 'Ingresa tu Admin Key para cargar datos.'; return; }}
  const r = await fetch('/api/admin/overview', {{ headers: hdrs() }});
  const d = await r.json();
  if (!d.ok) {{ msg.textContent = d.error || 'Clave inválida'; return; }}
  sessionStorage.setItem('andromeda_admin_key', akey.value);

  document.getElementById('kMrr').textContent = '$' + d.totalMrrUsd;
  document.getElementById('kClients').textContent = String(d.activeClients);
  document.getElementById('kCloud').textContent = String(d.instances.length);
  document.getElementById('kVer').textContent = 'v' + (d.config.latest_version || '2.0.0');

  const tb = document.getElementById('tenantsBody');
  tb.replaceChildren();
  d.tenants.forEach((t) => {{
    const tr = document.createElement('tr');
    const td1 = document.createElement('td');
    const st = document.createElement('strong'); st.textContent = t.name;
    const br = document.createElement('br');
    const em = document.createElement('span'); em.style.cssText = 'color:#94a3b8;font-size:12px'; em.textContent = t.email;
    td1.append(st, br, em);
    const td2 = document.createElement('td'); td2.textContent = t.plan;
    const td3 = document.createElement('td');
    const pill = document.createElement('span'); pill.className = t.status === 'active' ? 'pill-ok' : 'pill-bad'; pill.textContent = t.status;
    td3.appendChild(pill);
    const td4 = document.createElement('td'); td4.textContent = '$' + t.mrrUsd;
    const td5 = document.createElement('td');
    const ck = document.createElement('code'); ck.textContent = t.licenseKey; td5.appendChild(ck);
    const td6 = document.createElement('td'); td6.style.cssText = 'display:flex;gap:6px;flex-wrap:wrap';
    const plink = document.createElement('a'); plink.className = 'btn btn-ghost btn-sm'; plink.href = '/portal?token=' + encodeURIComponent(t.accessToken); plink.target = '_blank'; plink.textContent = 'Portal';
    const sbtn = document.createElement('button');
    sbtn.type = 'button';
    sbtn.className = 'btn btn-sm ' + (t.status === 'active' ? 'btn-danger' : 'btn-primary');
    sbtn.textContent = t.status === 'active' ? 'Suspender' : 'Reactivar';
    sbtn.addEventListener('click', async () => {{
      await fetch('/api/admin/tenants/status', {{ method: 'POST', headers: hdrs(), body: JSON.stringify({{ slug: t.slug, status: t.status === 'active' ? 'suspended' : 'active' }}) }});
      await loadAll();
    }});
    td6.append(plink, sbtn);
    tr.append(td1, td2, td3, td4, td5, td6);
    tb.appendChild(tr);
  }});

  const cb = document.getElementById('cloudBody');
  cb.replaceChildren();
  if (!d.instances.length) {{
    const tr = document.createElement('tr');
    const td = document.createElement('td'); td.colSpan = 6; td.style.color = '#94a3b8'; td.textContent = 'Sin instancias provisionadas.';
    tr.appendChild(td); cb.appendChild(tr);
  }} else {{
    d.instances.forEach((i) => {{
      const tr = document.createElement('tr');
      const td1 = document.createElement('td'); const cs = document.createElement('code'); cs.textContent = i.slug; td1.appendChild(cs);
      const td2 = document.createElement('td'); td2.textContent = i.backend;
      const td3 = document.createElement('td'); const au = document.createElement('a'); au.href = i.url + '/health'; au.target = '_blank'; au.rel = 'noreferrer'; au.style.color = '#38bdf8'; au.textContent = i.url; td3.appendChild(au);
      const td4 = document.createElement('td'); td4.textContent = i.memoryLimit;
      const td5 = document.createElement('td'); const sp = document.createElement('span'); sp.className = 'pill-ok'; sp.textContent = i.status; td5.appendChild(sp);
      const td6 = document.createElement('td'); td6.style.cssText = 'display:flex;gap:6px';
      const rb = document.createElement('button'); rb.type = 'button'; rb.className = 'btn btn-ghost btn-sm'; rb.textContent = 'Reiniciar';
      rb.addEventListener('click', async () => {{ await fetch('/api/cloud/action', {{ method: 'POST', headers: hdrs(), body: JSON.stringify({{ slug: i.slug, action: 'restart' }}) }}); await loadAll(); }});
      const db = document.createElement('button'); db.type = 'button'; db.className = 'btn btn-danger btn-sm'; db.textContent = 'Eliminar';
      db.addEventListener('click', async () => {{ await fetch('/api/cloud/action', {{ method: 'POST', headers: hdrs(), body: JSON.stringify({{ slug: i.slug, action: 'delete' }}) }}); await loadAll(); }});
      td6.append(rb, db);
      tr.append(td1, td2, td3, td4, td5, td6);
      cb.appendChild(tr);
    }});
  }}

  const cfgGrid = document.getElementById('cfgGrid');
  cfgGrid.replaceChildren();
  ['latest_version','release_notes','win_url','linux_url','mac_url','public_base_url','stripe_secret_key','stripe_webhook_secret','stripe_price_pro','stripe_price_cloud','stripe_price_agency','hetzner_token','resend_api_key','smtp_host','smtp_port','smtp_user','smtp_pass','smtp_from','smtp_use_tls'].forEach((k) => {{
    const lbl = document.createElement('label');
    lbl.style.cssText = 'display:flex;flex-direction:column;gap:4px;font-size:12px;color:#94a3b8';
    lbl.textContent = k;
    const inp = document.createElement('input');
    inp.dataset.cfg = k;
    inp.value = d.config[k] || '';
    if (k.includes('secret') || k.includes('token') || k.includes('pass') || k.includes('api_key')) inp.type = 'password';
    lbl.appendChild(inp);
    cfgGrid.appendChild(lbl);
  }});
}}

document.getElementById('loadAdminBtn').addEventListener('click', () => loadAll());
document.getElementById('createTenantForm').addEventListener('submit', async (e) => {{
  e.preventDefault();
  await fetch('/api/admin/tenants', {{ method: 'POST', headers: hdrs(), body: JSON.stringify({{ name: tname.value, email: temail.value, slug: tslug.value, plan: tplan.value }}) }});
  await loadAll();
}});
document.getElementById('provForm').addEventListener('submit', async (e) => {{
  e.preventDefault();
  const r = await fetch('/api/cloud/provision', {{ method: 'POST', headers: hdrs(), body: JSON.stringify({{ slug: cslug.value.trim(), backend: cback.value }}) }});
  const d = await r.json();
  if (!d.ok) alert(d.error || 'Error');
  await loadAll();
}});
document.getElementById('saveCfgBtn').addEventListener('click', async () => {{
  const payload = {{}};
  document.querySelectorAll('[data-cfg]').forEach((el) => {{ payload[el.dataset.cfg] = el.value; }});
  await fetch('/api/admin/config', {{ method: 'POST', headers: hdrs(), body: JSON.stringify(payload) }});
  document.getElementById('cfgMsg').textContent = 'Guardado ✓';
  await loadAll();
}});
if (akey.value) loadAll();
</script></body></html>"""


class AndromedaWebHandler(BaseHTTPRequestHandler):
    def _add_security_headers(self, nonce: str = "", is_html: bool = False) -> None:
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Permissions-Policy", "camera=(), geolocation=(), microphone=()")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin-allow-popups")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        if is_html and nonce:
            csp = (
                f"default-src 'self'; "
                f"script-src 'nonce-{nonce}' 'strict-dynamic' 'report-sample'; "
                f"style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
                f"font-src https://fonts.gstatic.com; "
                f"img-src 'self' data:; "
                f"connect-src 'self' http://{PUBLIC_HOST}:4849 http://127.0.0.1:4849; "
                f"object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
            )
            self.send_header("Content-Security-Policy", csp)

    def _add_cors_if_allowed(self) -> None:
        origin = (self.headers.get("Origin") or "").strip()
        if origin in ALLOWED_CORS_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")

    def _send_html(self, code: int, html: str, nonce: str) -> None:
        raw = html.encode("utf-8")
        self.send_response(code)
        self._add_security_headers(nonce=nonce, is_html=True)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_json(self, code: int, payload: dict[str, Any], allow_cors: bool = False) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._add_security_headers(is_html=False)
        if allow_cors:
            self._add_cors_if_allowed()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _check_admin(self) -> bool:
        provided = (self.headers.get("X-Admin-Key") or "").strip()
        return bool(provided) and hmac.compare_digest(provided, ADMIN_KEY)

    def _tenant_by_token(self, token: str) -> sqlite3.Row | None:
        tok = (token or "").strip()
        if not tok:
            return None
        with _db() as conn:
            return conn.execute("SELECT * FROM tenants WHERE access_token = ?", (tok,)).fetchone()

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self._add_cors_if_allowed()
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
            self._send_json(200, {"ok": True, "plans": PLANS, "marketplace": get_marketplace_items()}, allow_cors=True)
            return
        if path == "/api/marketplace":
            self._send_json(200, {"ok": True, "items": get_marketplace_items()}, allow_cors=True)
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
                allow_cors=True,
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
        if path == "/api/portal/devices":
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            tok = (qs.get("token") or [""])[0]
            t = self._tenant_by_token(tok)
            if not t:
                self._send_json(404, {"ok": False, "error": "Invalid portal token"})
                return
            lkey = str(t["license_key"]).upper()
            max_dev = PLAN_MAX_DEVICES.get(str(t["plan"]).upper(), 2)
            with _db() as conn:
                rows = conn.execute(
                    "SELECT device_id, device_name, platform, active, first_seen_at, last_seen_at FROM license_devices WHERE UPPER(license_key) = ? ORDER BY active DESC, last_seen_at DESC",
                    (lkey,),
                ).fetchall()
            active_cnt = sum(1 for r in rows if int(r["active"]) == 1)
            self._send_json(
                200,
                {
                    "ok": True,
                    "maxDevices": max_dev,
                    "activeDevices": active_cnt,
                    "devices": [
                        {
                            "deviceId": r["device_id"],
                            "deviceName": r["device_name"] or r["device_id"][:12],
                            "platform": r["platform"],
                            "active": bool(r["active"]),
                            "firstSeenAt": r["first_seen_at"],
                            "lastSeenAt": r["last_seen_at"],
                        }
                        for r in rows
                    ],
                },
            )
            return
        if path == "/api/admin/emails":
            if not self._check_admin():
                self._send_json(401, {"ok": False, "error": "Unauthorized admin key"})
                return
            self._send_json(200, {"ok": True, "emails": list_outbox_emails(DB_PATH, 50)})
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

        nonce = secrets.token_urlsafe(16)
        if path.startswith("/download"):
            self._send_html(200, render_download_html(nonce), nonce)
            return
        if path.startswith("/portal"):
            self._send_html(200, render_portal_html(nonce), nonce)
            return
        if path.startswith("/admin"):
            self._send_html(200, render_admin_html(nonce), nonce)
            return
        self._send_html(200, render_landing_html(nonce), nonce)

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length > MAX_BODY_BYTES:
            self._send_json(413, {"ok": False, "error": "Payload Too Large (max 256 KB)"})
            return
        raw_bytes = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw_bytes.decode("utf-8") or "{}")
        except Exception:
            body = {}
        path = urllib.parse.urlparse(self.path).path

        if path == "/api/license/verify":
            vres = verify_license_full(
                str(body.get("licenseKey") or ""),
                device_id=str(body.get("deviceId") or ""),
                device_name=str(body.get("deviceName") or ""),
                platform=str(body.get("platform") or ""),
            )
            http_code = 403 if (vres.get("seatLimitReached") or vres.get("revoked")) else 200
            self._send_json(http_code, vres)
            return

        if path == "/api/cloud/connect":
            lic_key = str(body.get("licenseKey") or "").strip()
            v = verify_license_full(lic_key)
            if not v.get("ok") or not v.get("valid"):
                self._send_json(401, {"ok": False, "error": v.get("error") or "Licencia inválida"})
                return
            plan = str(v.get("plan") or "").upper()
            if plan not in ("CLOUD", "AGENCY"):
                self._send_json(403, {"ok": False, "error": f"Tu plan actual es {plan}. El modo Cloud 24/7 requiere plan CLOUD o AGENCY."})
                return
            tenant_slug = str(v.get("tenant") or v.get("slug") or "").strip().lower()
            if not tenant_slug:
                self._send_json(400, {"ok": False, "error": "Licencia sin slug de tenant"})
                return
            with _db() as conn:
                inst = conn.execute(
                    "SELECT * FROM cloud_instances WHERE lower(slug) = ? OR lower(tenant_slug) = ?",
                    (tenant_slug, tenant_slug),
                ).fetchone()
            if not inst or not inst["url"] or not inst["access_token"]:
                prov = _do_provision(tenant_slug, plan, backend="local-systemd")
                if not prov.get("ok"):
                    self._send_json(500, prov)
                    return
                self._send_json(200, {
                    "ok": True,
                    "mode": "cloud",
                    "slug": prov["slug"],
                    "plan": plan,
                    "url": prov["url"],
                    "mobileUrl": prov["mobileUrl"],
                    "accessToken": prov.get("accessToken", ""),
                    "status": prov.get("status", "online"),
                    "backend": prov.get("backend", "local-systemd"),
                })
                return
            st = control_instance(inst["slug"], "status")
            if st.get("status") != "active":
                control_instance(inst["slug"], "start")
            self._send_json(200, {
                "ok": True,
                "mode": "cloud",
                "slug": inst["slug"],
                "plan": plan,
                "url": inst["url"],
                "mobileUrl": inst["mobile_url"],
                "accessToken": inst["access_token"],
                "status": "online",
                "backend": inst["backend"],
            })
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
                        title[:120],
                        float(body.get("priceUsd", 0) or 0),
                        str(body.get("creator") or "Community")[:80],
                        str(body.get("desc") or "")[:400],
                        str(body.get("slashCommand") or f"/{slug}")[:40],
                        str(body.get("sourceRepo") or "")[:200],
                        _now_iso(),
                    ),
                )
            self._send_json(200, {"ok": True, "slug": slug})
            return

        if path in ("/api/checkout", "/api/stripe/checkout"):
            name = str(body.get("name") or "").strip()
            email = str(body.get("email") or "").strip()
            plan = str(body.get("plan") or "PRO").strip().upper()
            if len(name) < 2 or "@" not in email:
                self._send_json(400, {"ok": False, "error": "Nombre y correo válidos son obligatorios"})
                return
            stripe_res = _create_stripe_checkout(name, email, plan, self.headers.get("Host", ""))
            if stripe_res:
                self._send_json(200, stripe_res)
                return
            res = upsert_tenant(name=name, email=email, plan=plan)
            cfg_now = get_config()
            base_pub = str(cfg_now.get("public_base_url") or f"http://{PUBLIC_HOST}:4880").rstrip("/")
            portal_full = f"{base_pub}{res.get('portalUrl', '')}" if str(res.get("portalUrl", "")).startswith("/") else str(res.get("portalUrl", ""))
            res["emailDelivery"] = send_welcome_license_email(
                DB_PATH, cfg_now, name, email, res["plan"], res["licenseKey"], portal_full, is_sub_license=False
            )
            self._send_json(200, res)
            return

        if path == "/api/stripe/webhook":
            cfg = get_config()
            if not _verify_stripe_signature(raw_bytes, self.headers.get("Stripe-Signature", ""), cfg.get("stripe_webhook_secret", "")):
                self._send_json(400, {"ok": False, "error": "Firma de Stripe inválida"})
                return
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
                cfg_now = get_config()
                base_pub = str(cfg_now.get("public_base_url") or f"http://{PUBLIC_HOST}:4880").rstrip("/")
                em_addr = str(obj.get("customer_email") or meta.get("email") or "").strip()
                if "@" in em_addr:
                    send_welcome_license_email(
                        DB_PATH, cfg_now, str(meta.get("name") or "Cliente"), em_addr,
                        str(meta.get("plan") or "PRO"), "", f"{base_pub}/portal", is_sub_license=False
                    )
                provision_res = None
                if res["plan"] == "CLOUD":
                    provision_res = _do_provision(res["slug"], "CLOUD", backend="local-systemd")
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "handled": ev_type,
                        "slug": res["slug"],
                        "licenseKey": res["licenseKey"],
                        "accessToken": res["accessToken"],
                        "cloud": provision_res,
                    },
                )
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
            if len(c_name) < 2 or "@" not in c_email:
                self._send_json(400, {"ok": False, "error": "Nombre y correo válidos son obligatorios"})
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
                    (t["slug"], c_name[:120], c_email[:160], sub_slug, lic, _now_iso()),
                )
            cfg_now = get_config()
            base_pub = str(cfg_now.get("public_base_url") or f"http://{PUBLIC_HOST}:4880").rstrip("/")
            em_res = send_welcome_license_email(
                DB_PATH, cfg_now, c_name, c_email, "CLIENT", lic, f"{base_pub}/download", is_sub_license=True
            )
            self._send_json(200, {"ok": True, "subSlug": sub_slug, "licenseKey": lic, "status": "active", "emailDelivery": em_res})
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

        if path == "/api/portal/devices/revoke":
            t = self._tenant_by_token(str(body.get("token") or ""))
            if not t:
                self._send_json(404, {"ok": False, "error": "Invalid portal token"})
                return
            dev_id = str(body.get("deviceId") or "").strip()
            if not dev_id:
                self._send_json(400, {"ok": False, "error": "deviceId required"})
                return
            with _db() as conn:
                conn.execute(
                    "UPDATE license_devices SET active = 0 WHERE UPPER(license_key) = ? AND device_id = ?",
                    (str(t["license_key"]).upper(), dev_id),
                )
            self._send_json(200, {"ok": True, "revokedDeviceId": dev_id})
            return

        if path == "/api/portal/license/rotate":
            t = self._tenant_by_token(str(body.get("token") or ""))
            if not t:
                self._send_json(404, {"ok": False, "error": "Invalid portal token"})
                return
            old_key = str(t["license_key"]).upper()
            plan = str(t["plan"]).upper()
            rot_slug = f"{str(t['slug'])[:8]}{secrets.token_hex(2)}".upper()
            new_key = issue_license(plan, rot_slug)
            now = _now_iso()
            with _db() as conn:
                conn.execute("INSERT OR IGNORE INTO revoked_licenses (license_key, revoked_at) VALUES (?, ?)", (old_key, now))
                conn.execute("UPDATE license_devices SET active = 0 WHERE UPPER(license_key) = ?", (old_key,))
                conn.execute("UPDATE tenants SET license_key = ? WHERE id = ?", (new_key, t["id"]))
            cfg_now = get_config()
            base_pub = str(cfg_now.get("public_base_url") or "https://andromeda-os.com").rstrip("/")
            em_res = send_welcome_license_email(
                DB_PATH, cfg_now, t["name"], t["email"], plan, new_key, f"{base_pub}/portal?token={t['access_token']}", is_sub_license=False
            )
            self._send_json(200, {"ok": True, "oldKeyRevoked": True, "licenseKey": new_key, "emailDelivery": em_res})
            return

        if path == "/api/portal/resend-email":
            t = self._tenant_by_token(str(body.get("token") or ""))
            if not t:
                self._send_json(404, {"ok": False, "error": "Token inválido"})
                return
            cfg_now = get_config()
            base_pub = str(cfg_now.get("public_base_url") or f"http://{PUBLIC_HOST}:4880").rstrip("/")
            portal_full = f"{base_pub}/portal?token={t['access_token']}"
            em_res = send_welcome_license_email(
                DB_PATH, cfg_now, t["name"], t["email"], t["plan"], t["license_key"], portal_full, is_sub_license=False
            )
            self._send_json(200, {"ok": em_res.get("ok", False), "emailDelivery": em_res})
            return

        if path == "/api/admin/email/test":
            if not self._check_admin():
                self._send_json(401, {"ok": False, "error": "Unauthorized admin key"})
                return
            target = str(body.get("email") or "").strip()
            if "@" not in target:
                self._send_json(400, {"ok": False, "error": "Correo de prueba inválido"})
                return
            cfg_now = get_config()
            base_pub = str(cfg_now.get("public_base_url") or f"http://{PUBLIC_HOST}:4880").rstrip("/")
            em_res = send_welcome_license_email(
                DB_PATH, cfg_now, "Prueba Admin", target, "PRO", "ANDR-PRO-TEST-0000000000", f"{base_pub}/portal", is_sub_license=False
            )
            self._send_json(200, {"ok": em_res.get("ok", False), "emailDelivery": em_res})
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
