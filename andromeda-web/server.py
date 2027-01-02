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
import re
import secrets
import sqlite3
import threading
import time
from email_service import (
    _send_via_resend,
    _send_via_smtp,
    ensure_outbox_table,
    list_outbox_emails,
    send_portal_access_email,
    send_welcome_license_email,
)
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

try:
    from cloud_provisioner import control_instance, get_cloud_runtime_capabilities, pause_idle_tenants, provision_instance, touch_tenant_activity, wake_tenant
except ImportError:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from cloud_provisioner import control_instance, get_cloud_runtime_capabilities, pause_idle_tenants, provision_instance, touch_tenant_activity, wake_tenant


from enterprise_pages import (
    ENTERPRISE_CSS,
    ENTERPRISE_PAGE_SLUGS,
    render_enterprise_footer,
    render_enterprise_page,
    render_pre_footer_cta,
    render_trust_strip,
)
import marketplace_engine as mp_engine
from marketplace_pages import (
    render_creator_portal_html,
    render_developer_profile_html,
    render_marketplace_404_html,
    render_marketplace_asset_html,
    render_marketplace_store_html,
)
from marketplace_seed import seed_official_marketplace

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "andromeda_saas.db"
LICENSE_SECRET = os.environ.get("ANDROMEDA_LICENSE_SECRET", "andromeda-os-hmac-v1-signing-secret")
ADMIN_KEY = os.environ.get("ANDROMEDA_ADMIN_KEY", "").strip()
ADMIN_HOST = os.environ.get("ANDROMEDA_ADMIN_HOST", "admin.andromeda-os.com").strip().lower()
PUBLIC_HOST = os.environ.get("ANDROMEDA_PUBLIC_HOST", "77.216.162.95")
GITHUB_REPO = "https://github.com/enfocadosenfocados-bot/JP-AI-HARNESS"
GITHUB_RELEASES = f"{GITHUB_REPO}/releases"
MOBILE_PWA_URL = os.environ.get("ANDROMEDA_MOBILE_URL", "https://app.andromeda-os.com/mobile")
MAX_BODY_BYTES = 262_144  # 256 KB
_CONTACT_RL_LOCK = threading.Lock()
_CONTACT_RL: dict[str, list[float]] = {}

_ADMIN_LOCK = threading.Lock()
_ADMIN_FAILS: dict[str, list[float]] = {}
_PORTAL_REQ_LOCK = threading.Lock()
_PORTAL_LINK_REQS: dict[str, list[float]] = {}
_RATE_WINDOW_SEC = 900.0
_RATE_MAX_ATTEMPTS = 5
_SIMPLE_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

ALLOWED_CORS_ORIGINS = {
    "https://andromeda-os.com",
    "https://www.andromeda-os.com",
    "https://app.andromeda-os.com",
    f"https://{ADMIN_HOST}",
    f"http://{PUBLIC_HOST}:4880",
    "http://127.0.0.1:4880",
    "http://localhost:4880",
}

PLANS_EN = [
    {
        "id": "COMMUNITY",
        "name": "Community (Open Core)",
        "priceUsd": 0,
        "annualUsd": 0,
        "tagline": "Local BYOK / Ollama Harness + Rust Engine + Plugins & Skills (/ & @) + 55 AI Tools",
        "cta": "Download Free",
        "features": [
            "Lightweight native installer (.exe / .dmg / .AppImage)",
            "Rust engine + lean-ctx token saver (60–95% fewer tokens)",
            "Plugins & Skills by category invocable with / and @",
            "Local Ollama models ($0) or your own API keys",
            "55 Guide tools + MCP Connectors · 1 Super Company",
        ],
    },
    {
        "id": "PRO",
        "name": "Pro (Desktop + Sync)",
        "priceUsd": 29,
        "annualUsd": 24,
        "tagline": "Unlimited Super Companies, Auto-Learning, HITL Setup, AES-256 Vault, Research & Cyber Labs",
        "cta": "Get Pro License",
        "features": [
            "Everything in Community without limits",
            "Multilingual Super Companies + scheduled auto-learning",
            "Research Lab (any discipline) + Authorized Cyber Lab",
            "AES-256 Vault + AppSec SAST + Live ROI + 2 device seats",
            "Priority updates and English email support",
        ],
    },
    {
        "id": "CLOUD",
        "name": "Cloud Hosted 24/7",
        "priceUsd": 79,
        "annualUsd": 65,
        "tagline": "Dedicated isolated 24/7 instance with zero VPS setup, Omnichannel Gateway & Voice Mobile PWA",
        "cta": "Launch Cloud 24/7",
        "features": [
            "Isolated 24/7 dedicated instance (cgroups / Hetzner)",
            "Omnichannel Gateway (WhatsApp, Telegram, Discord, Slack)",
            "Installable HTTPS Voice Mobile PWA with QR pairing",
            "Automatic backups and 1-click restart from /portal",
            "Everything included in Pro + 3 device seats",
        ],
    },
    {
        "id": "AGENCY",
        "name": "Agency Multi-Tenant",
        "priceUsd": 199,
        "annualUsd": 165,
        "tagline": "Up to 25 isolated clients, 3 Cloud nodes included, White-Label, Audit Trail & RBAC",
        "cta": "Start Agency Plan",
        "features": [
            "Up to 25 isolated sub-licenses (ANDR-CLIENT-...)",
            "3 dedicated Cloud 24/7 nodes included (extra $29/mo)",
            "White-Label, exportable Audit Trail Replay & RBAC",
            "Shared Knowledge Graph across client teams",
            "70/30 Rev-Share in ANDROMEDA Certified Marketplace",
        ],
    },
]

PLANS_ES = [
    {
        "id": "COMMUNITY",
        "name": "Community (Open Core)",
        "priceUsd": 0,
        "annualUsd": 0,
        "tagline": "Harness local BYOK / Ollama + Motor Rust + Plugins & Skills (/ y @) + 55 Herramientas IA",
        "cta": "Descargar Gratis",
        "features": [
            "Instalador nativo ligero (.exe / .dmg / .AppImage)",
            "Motor Rust + ahorro lean-ctx (60–95% tokens)",
            "Plugins & Skills por categoría invocables con / y @",
            "Modelos locales Ollama ($0) o tus propias API keys",
            "55 herramientas en Guía Maestro + MCP · 1 Super Empresa",
        ],
    },
    {
        "id": "PRO",
        "name": "Pro (Desktop + Sync)",
        "priceUsd": 29,
        "annualUsd": 24,
        "tagline": "Super Empresas ilimitadas, Auto-Aprendizaje, Setup HITL, Vault AES-256, Ciencia & Cyber Lab",
        "cta": "Obtener Licencia Pro",
        "features": [
            "Todo lo de Community sin límites",
            "Super Empresas multilingües + refresco programado",
            "Research Lab (cualquier tema) + Cyber Lab autorizado",
            "Andromeda Vault AES-256 + AppSec + ROI + 2 dispositivos",
            "Actualizaciones prioritarias y soporte por correo",
        ],
    },
    {
        "id": "CLOUD",
        "name": "Cloud Hosted 24/7",
        "priceUsd": 79,
        "annualUsd": 65,
        "tagline": "Instancia dedicada 24/7 aislada sin tocar VPS, Gateway Omnicanal + Móvil PWA por Voz",
        "cta": "Lanzar Cloud 24/7",
        "features": [
            "Instancia dedicada 24/7 aislada (cgroups / Hetzner)",
            "Gateway Omnicanal (WhatsApp, Telegram, Discord, Slack)",
            "Móvil PWA HTTPS instalable con Voz y emparejamiento QR",
            "Backups automáticos y reinicio 1-clic desde /portal",
            "Todo lo incluido en Pro + 3 dispositivos",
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
            "Rev-Share 70/30 en ANDROMEDA Marketplace Certificado",
        ],
    },
]

PLANS = PLANS_EN

SEED_MARKETPLACE_ITEMS = [
    {
        "slug": "motionsites-web-builder",
        "kind": "Skill",
        "category": "Web & Landing Pages",
        "title": "MotionSites Cinematic Web Builder",
        "priceUsd": 0,
        "creator": "Motionsites-AI / Andromeda",
        "desc": "16 world-class web designs, liquid-glass aesthetics, and visual self-verification for high-converting landing pages.",
        "slashCommand": "/web-builder",
        "sourceRepo": "https://github.com/Motionsites-AI/claude-skill",
    },
    {
        "slug": "hormozi-marketing-team",
        "kind": "Skill",
        "category": "Marketing & Sales",
        "title": "Hormozi Marketing Team & Council (50+ Frameworks)",
        "priceUsd": 0,
        "creator": "Hormozi Skills / Andromeda",
        "desc": "Grand Slam Offers, pricing architecture, hooks, ads, and strategic council debates invocable in any bot.",
        "slashCommand": "/hormozi",
        "sourceRepo": "https://github.com/elkadrinaoufal1996/hormozi-marketing-ultimate",
    },
    {
        "slug": "reverse-api-engineer",
        "kind": "Plugin",
        "category": "Automation & APIs",
        "title": "Reverse API Engineer (Web → Typed API)",
        "priceUsd": 0,
        "creator": "kalil0321 / Andromeda",
        "desc": "Turns HTTP/XHR endpoints from any web app into typed API clients ready for your autonomous bots.",
        "slashCommand": "/reverse-api",
        "sourceRepo": "https://github.com/kalil0321/reverse-api-engineer",
    },
    {
        "slug": "sellbird-b2b-outreach",
        "kind": "Plugin",
        "category": "Marketing & Sales",
        "title": "Sellbird B2B Lead Finder & Outreach",
        "priceUsd": 0,
        "creator": "ethanplusai / Andromeda",
        "desc": "Discovers B2B leads by city and industry and builds human-in-the-loop outreach sequences.",
        "slashCommand": "/sellbird",
        "sourceRepo": "https://github.com/ethanplusai/sellbird",
    },
    {
        "slug": "blueprint-saas-b2b",
        "kind": "Super Company",
        "category": "Finance & Operations",
        "title": "SaaS B2B Autonomous Studio (8 Bots)",
        "priceUsd": 49,
        "creator": "Andromeda Core",
        "desc": "Complete org blueprint to launch, sell, and support a B2B SaaS with live ROI tracking.",
        "slashCommand": "/saas-b2b",
        "sourceRepo": "https://andromeda-os.com",
    },
    {
        "slug": "plugin-roi-cockpit",
        "kind": "Plugin",
        "category": "Finance & Operations",
        "title": "Andromeda Commerce & Licenses Cockpit",
        "priceUsd": 0,
        "creator": "Andromeda Labs",
        "desc": "Interactive cockpit connected to andromeda-web to monitor MRR and issue ANDR-... licenses.",
        "slashCommand": "/commerce",
        "sourceRepo": "https://andromeda-os.com",
    },
]

DEFAULT_CONFIG = {
    "latest_version": "2.1.8",
    "release_notes": "ANDROMEDA OS v2.1.8: Live Mission Control (GET /activity/live + async skill refresh with real-time progress, ETA & logs), instant 0ms sidebar bot-group accordion toggle & group-filtered Bulk Manager, Direct Cloud 24/7 URL+Token connect with latency test, -80% idle VPS CPU optimization, and full AppSec/UI/PWA audit hardening (anti-SSRF on Blood Browser & MCP, fail-closed MCP/OpenAI 401, Cyber Lab offensive policy gate, Mobile PWA fixes, local QR, bridgeFetch across 45 endpoints & unified dark scope).",
    "win_url": f"{GITHUB_RELEASES}/latest/download/ANDROMEDA-OS-Setup-2.1.8.exe",
    "linux_url": f"{GITHUB_RELEASES}/latest/download/ANDROMEDA-OS-2.1.8.AppImage",
    "mac_url": f"{GITHUB_RELEASES}/latest/download/ANDROMEDA-OS-2.1.8.dmg",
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
    "smtp_from": os.environ.get("SMTP_FROM", "ANDROMEDA OS <no-reply@andromeda-os.com>"),
    "smtp_use_tls": os.environ.get("SMTP_USE_TLS", "true"),
    "public_base_url": os.environ.get("PUBLIC_BASE_URL", "https://andromeda-os.com"),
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
        CREATE TABLE IF NOT EXISTS contact_inquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            topic TEXT NOT NULL,
            message TEXT NOT NULL,
            ip TEXT DEFAULT '',
            created_at TEXT NOT NULL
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
    try:
        ts_int = int(ts)
    except ValueError:
        return False
    if abs(time.time() - ts_int) > 300:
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
    pub = str(cfg.get("public_base_url") or "").strip().rstrip("/")
    if pub.startswith(("http://", "https://")):
        base_url = pub
    elif host_header:
        base_url = f"https://{host_header.split('://')[-1]}"
    else:
        base_url = "https://andromeda-os.com"
    data = urllib.parse.urlencode(
        {
            "mode": "subscription",
            "customer_email": email,
            "allow_promotion_codes": "true",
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
    except urllib.error.HTTPError as exc:
        err_txt = exc.read().decode("utf-8", "replace")[:300]
        return {"ok": False, "mode": "stripe_error", "error": f"Stripe Checkout error HTTP {exc.code}: {err_txt}"}
    except Exception as exc:
        return {"ok": False, "mode": "stripe_error", "error": f"Stripe Checkout error: {exc}"}


def _provision_paid_stripe_checkout(obj: dict[str, Any]) -> dict[str, Any]:
    """Idempotently provision a tenant from a completed Stripe Checkout session (webhook or /portal redirect)."""
    meta = obj.get("metadata") or {}
    sub_id = str(obj.get("subscription") or "").strip()
    cust_id = str(obj.get("customer") or "").strip()
    em_addr = str(
        obj.get("customer_email")
        or (obj.get("customer_details") or {}).get("email")
        or meta.get("email")
        or ""
    ).strip()
    name = str(
        meta.get("name")
        or (obj.get("customer_details") or {}).get("name")
        or "ANDROMEDA Customer"
    ).strip()
    plan = str(meta.get("plan") or "PRO").strip().upper()

    # Idempotency check: never create duplicate tenants or double-send welcome emails for same subscription
    if sub_id:
        with _db() as conn:
            existing = conn.execute(
                "SELECT * FROM tenants WHERE stripe_subscription_id = ?",
                (sub_id,),
            ).fetchone()
        if existing:
            return {
                "ok": True,
                "idempotent": True,
                "slug": existing["slug"],
                "plan": existing["plan"],
                "licenseKey": existing["license_key"],
                "accessToken": existing["access_token"],
                "portalUrl": f"/portal?token={existing['access_token']}",
                "cloudProvision": None,
            }

    res = upsert_tenant(
        name=name,
        email=em_addr or "cliente@stripe.local",
        plan=plan,
        stripe_customer_id=cust_id,
        stripe_subscription_id=sub_id,
    )
    cfg_now = get_config()
    base_pub = str(cfg_now.get("public_base_url") or "https://andromeda-os.com").rstrip("/")
    if "@" in em_addr:
        send_welcome_license_email(
            DB_PATH,
            cfg_now,
            name,
            em_addr,
            res["plan"],
            res["licenseKey"],
            f"{base_pub}/portal?token={res['accessToken']}",
            is_sub_license=False,
            email_kind="welcome",
        )
    provision_res = None
    if res["plan"] == "CLOUD":
        provision_res = _do_provision(res["slug"], "CLOUD", backend="local-systemd")
    res["idempotent"] = False
    res["cloudProvision"] = provision_res
    return res


def _resolve_stripe_session_token(session_id: str) -> str:
    """Verify a paid Stripe Checkout session_id on redirect and return the customer's portal access token."""
    sid = (session_id or "").strip()
    if not sid.startswith("cs_") or len(sid) > 128 or any(c.isspace() for c in sid):
        return ""
    sk = get_config().get("stripe_secret_key", "").strip()
    if not sk:
        return ""
    req = urllib.request.Request(
        f"https://api.stripe.com/v1/checkout/sessions/{urllib.parse.quote(sid)}",
        headers={"Authorization": f"Bearer {sk}"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            session = json.loads(resp.read().decode("utf-8"))
        if session.get("payment_status") in ("paid", "no_payment_required") or session.get("status") == "complete":
            prov = _provision_paid_stripe_checkout(session)
            return str(prov.get("accessToken") or "")
    except Exception:
        return ""
    return ""


def _send_marketplace_email(
    *,
    cfg: dict[str, str],
    to_email: str,
    subject: str,
    headline: str,
    body_html: str,
    text_body: str,
    ref_tag: str = "",
    plan_tag: str = "MARKETPLACE",
) -> dict[str, Any]:
    """Send a Marketplace transactional email via Resend/SMTP and persist to email_outbox."""
    version = (cfg.get("latest_version") or "2.1.8").strip()
    from_addr = (cfg.get("smtp_from") or "ANDROMEDA OS <no-reply@andromeda-os.com>").strip()
    full_html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#040711;color:#edf2ff;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
  <div style="max-width:600px;margin:0 auto;padding:32px 20px;">
    <div style="background:#0c1426;border:1px solid #1e3a5f;border-radius:18px;padding:28px;">
      <div style="font-size:12px;font-weight:700;letter-spacing:1.3px;color:#38bdf8;text-transform:uppercase;">ANDROMEDA OS MARKETPLACE &middot; v{html_lib.escape(version)}</div>
      <h1 style="margin:10px 0 10px;font-size:22px;color:#ffffff;">{html_lib.escape(headline)}</h1>
      <div style="color:#cbd5e1;font-size:14.5px;line-height:1.6;">{body_html}</div>
      <hr style="border:0;border-top:1px solid #1e293b;margin:20px 0;" />
      <p style="margin:0;color:#94a3b8;font-size:12px;">&copy; 2026 ANDROMEDA OS &middot; Certified Human &amp; A2A Marketplace (70/30)</p>
    </div>
  </div>
</body></html>"""

    resend_key = (cfg.get("resend_api_key") or "").strip()
    smtp_host = (cfg.get("smtp_host") or "").strip()
    smtp_port = int((cfg.get("smtp_port") or "587").strip() or "587")
    smtp_user = (cfg.get("smtp_user") or "").strip()
    smtp_pass = (cfg.get("smtp_pass") or "").strip()
    smtp_tls = (cfg.get("smtp_use_tls") or "true").strip().lower() not in ("0", "false", "no")

    provider = "none"
    status = "queued_no_provider"
    err = ""
    if resend_key:
        provider = "resend"
        ok, detail = _send_via_resend(resend_key, from_addr, to_email, subject, full_html, text_body)
        status = "sent" if ok else "failed"
        err = "" if ok else detail
    elif smtp_host:
        provider = "smtp"
        ok, detail = _send_via_smtp(
            smtp_host, smtp_port, smtp_user, smtp_pass, from_addr, smtp_tls, to_email, subject, full_html, text_body
        )
        status = "sent" if ok else "failed"
        err = "" if ok else detail

    try:
        with sqlite3.connect(str(DB_PATH)) as conn:
            ensure_outbox_table(conn)
            conn.execute(
                """
                INSERT INTO email_outbox (recipient, subject, license_key, plan, provider, status, error, html_body, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (to_email, subject, ref_tag[:120], plan_tag[:40], provider, status, err, full_html, _now_iso()),
            )
            conn.commit()
    except Exception:
        pass

    return {"ok": status in ("sent", "queued_no_provider"), "provider": provider, "status": status, "error": err, "recipient": to_email, "subject": subject}


def _public_base_url(host_header: str = "") -> str:
    cfg = get_config()
    pub = str(cfg.get("public_base_url") or "").strip().rstrip("/")
    if pub.startswith(("http://", "https://")):
        return pub
    if host_header:
        return f"https://{host_header.split('://')[-1].strip().rstrip('/')}"
    return "https://andromeda-os.com"


def _create_marketplace_stripe_checkout(
    asset: dict[str, Any],
    buyer_name: str,
    buyer_email: str,
    buyer_license_key: str,
    host_header: str,
) -> dict[str, Any]:
    cfg = get_config()
    sk = cfg.get("stripe_secret_key", "").strip()
    if not sk:
        return {"ok": False, "statusCode": 503, "error": "Stripe Live Checkout is not configured."}
    base_url = _public_base_url(host_header)
    slug = str(asset.get("slug") or "").strip()
    price_cents = int(asset.get("priceCents") or asset.get("price_cents") or 0)
    if not slug or price_cents <= 0:
        return {"ok": False, "statusCode": 400, "error": "Asset is not a paid certified asset."}
    title = str(asset.get("titleEn") or asset.get("title_en") or slug)[:110]
    tagline = str(asset.get("taglineEn") or asset.get("tagline_en") or "ANDROMEDA OS Certified Marketplace Asset")[:240]
    form_fields = {
        "mode": "payment",
        "customer_email": buyer_email,
        "allow_promotion_codes": "true",
        "line_items[0][price_data][currency]": "usd",
        "line_items[0][price_data][unit_amount]": str(price_cents),
        "line_items[0][price_data][product_data][name]": f"{title} (ANDROMEDA Certified)",
        "line_items[0][price_data][product_data][description]": tagline,
        "line_items[0][quantity]": "1",
        "success_url": f"{base_url}/marketplace/{urllib.parse.quote(slug)}?purchase=success&session_id={{CHECKOUT_SESSION_ID}}",
        "cancel_url": f"{base_url}/marketplace/{urllib.parse.quote(slug)}?purchase=cancel",
        "metadata[kind]": "marketplace_asset",
        "metadata[asset_id]": str(asset.get("id") or ""),
        "metadata[slug]": slug,
        "metadata[buyer_email]": buyer_email,
        "metadata[buyer_license_key]": buyer_license_key,
        "metadata[buyer_name]": buyer_name[:100],
    }
    data = urllib.parse.urlencode(form_fields).encode("utf-8")
    req = urllib.request.Request(
        "https://api.stripe.com/v1/checkout/sessions",
        data=data,
        headers={"Authorization": f"Bearer {sk}", "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            session = json.loads(resp.read().decode("utf-8"))
            return {
                "ok": True,
                "statusCode": 200,
                "mode": "stripe",
                "checkoutUrl": session.get("url"),
                "sessionId": session.get("id"),
                "slug": slug,
                "priceCents": price_cents,
            }
    except urllib.error.HTTPError as exc:
        err_txt = exc.read().decode("utf-8", "replace")[:300]
        return {"ok": False, "statusCode": 502, "error": f"Stripe Checkout error HTTP {exc.code}: {err_txt}"}
    except Exception as exc:
        return {"ok": False, "statusCode": 502, "error": f"Stripe Checkout error: {exc}"}


def _fulfill_marketplace_order_and_emails(obj: dict[str, Any]) -> dict[str, Any]:
    """Idempotently record a paid Marketplace Stripe Checkout order and queue buyer/developer emails."""
    meta = obj.get("metadata") or {}
    stripe_session_id = str(obj.get("id") or "").strip()
    payment_intent = str(obj.get("payment_intent") or "").strip()
    raw_asset_ref = meta.get("asset_id") or meta.get("slug") or ""
    asset_ref: int | str = int(raw_asset_ref) if str(raw_asset_ref).isdigit() else str(raw_asset_ref).strip()
    buyer_email = str(
        meta.get("buyer_email")
        or obj.get("customer_email")
        or (obj.get("customer_details") or {}).get("email")
        or ""
    ).strip().lower()
    buyer_license_key = str(meta.get("buyer_license_key") or "").strip()
    gross_cents = int(obj.get("amount_total") or obj.get("amount_subtotal") or 0)
    raw_fee = meta.get("stripe_fee_cents")
    stripe_fee_cents = int(raw_fee) if raw_fee not in (None, "") else None

    res = mp_engine.record_paid_marketplace_order(
        stripe_session_id=stripe_session_id,
        payment_intent=payment_intent,
        asset_id=asset_ref,
        buyer_email=buyer_email,
        buyer_license_key=buyer_license_key,
        gross_cents=gross_cents,
        stripe_fee_cents=stripe_fee_cents,
        db_path=DB_PATH,
    )
    if not res.get("ok"):
        return res

    if not res.get("idempotent"):
        cfg_now = get_config()
        base_pub = _public_base_url()
        slug = str(res.get("assetSlug") or meta.get("slug") or "")
        title = str(res.get("assetTitle") or slug)
        dl_tok = str(res.get("downloadToken") or "")
        slash_cmd = str(res.get("slashCommand") or f"/{slug}")
        at_trig = str(res.get("atTrigger") or f"@{slug}")
        asset_url = f"{base_pub}/marketplace/{urllib.parse.quote(slug)}"
        split = res.get("split") or {}
        if "@" in buyer_email:
            buyer_html = (
                f"<p>Thank you for purchasing <strong>{html_lib.escape(title)}</strong> on ANDROMEDA OS Certified Marketplace.</p>"
                f"<div style='background:#050811;border:1px solid #34d39966;border-radius:10px;padding:14px;margin:14px 0;'>"
                f"<div style='font-size:11px;color:#34d399;font-weight:700;'>YOUR DOWNLOAD TOKEN</div>"
                f"<code style='font-size:15px;color:#ffffff;word-break:break-all;'>{html_lib.escape(dl_tok)}</code></div>"
                f"<p><strong>1-Click Install:</strong> Open ANDROMEDA OS Desktop &rarr; Marketplace &rarr; enter your email or download token, "
                f"or visit <a href='{html_lib.escape(asset_url)}' style='color:#38bdf8;'>{html_lib.escape(asset_url)}</a>.</p>"
                f"<p><strong>Invoke anywhere:</strong> <code>{html_lib.escape(slash_cmd)}</code> or <code>{html_lib.escape(at_trig)}</code>.</p>"
            )
            buyer_text = (
                f"Your ANDROMEDA Certified Marketplace receipt\n\n"
                f"Asset: {title}\nDownload Token: {dl_tok}\n"
                f"Page & Guide: {asset_url}\nTriggers: {slash_cmd} / {at_trig}\n"
            )
            res["buyerEmail"] = _send_marketplace_email(
                cfg=cfg_now,
                to_email=buyer_email,
                subject=f"Receipt & Download Token: {title} — ANDROMEDA Marketplace",
                headline=f"Unlocked: {title}",
                body_html=buyer_html,
                text_body=buyer_text,
                ref_tag=dl_tok,
                plan_tag="MP_BUYER",
            )
        dev_email = str(res.get("developerEmail") or "").strip()
        dev_name = str(res.get("developerName") or "Creator").strip()
        if "@" in dev_email:
            g_usd = int(split.get("gross_cents") or gross_cents) / 100.0
            p_usd = int(split.get("platform_share_cents") or 0) / 100.0
            f_usd = int(split.get("stripe_fee_cents") or 0) / 100.0
            d_usd = int(split.get("developer_share_cents") or 0) / 100.0
            avail_at = str(res.get("availableAt") or "")[:10]
            dev_html = (
                f"<p>Hi <strong>{html_lib.escape(dev_name)}</strong>, you just made a certified sale of <strong>{html_lib.escape(title)}</strong>!</p>"
                f"<ul><li>Gross Sale: <strong>${g_usd:.2f}</strong></li>"
                f"<li>ANDROMEDA OS Share (30%): <strong>${p_usd:.2f}</strong></li>"
                f"<li>Stripe Processing Fee: <strong>${f_usd:.2f}</strong></li>"
                f"<li>Your Net Credit (70% minus Stripe fee): <strong style='color:#34d399;'>${d_usd:.2f}</strong></li></ul>"
                f"<p>Funds enter a standard 14-day anti-chargeback hold and become available for withdrawal on <strong>{html_lib.escape(avail_at)}</strong> in <a href='{html_lib.escape(base_pub)}/creator' style='color:#38bdf8;'>Creator Portal</a>.</p>"
            )
            dev_text = (
                f"New Marketplace Sale: {title}\nGross: ${g_usd:.2f} | Platform (30%): ${p_usd:.2f} | "
                f"Stripe Fee: ${f_usd:.2f} | Your Net Credit: ${d_usd:.2f}\nAvailable after 14-day hold: {avail_at}\n"
            )
            res["developerEmailResult"] = _send_marketplace_email(
                cfg=cfg_now,
                to_email=dev_email,
                subject=f"New Sale (+${d_usd:.2f}): {title} — ANDROMEDA Creator Wallet",
                headline="You Made a Certified Sale!",
                body_html=dev_html,
                text_body=dev_text,
                ref_tag=stripe_session_id,
                plan_tag="MP_SALE",
            )
    return res


def _resolve_marketplace_stripe_session(session_id: str) -> str:
    """Verify a paid Marketplace Stripe Checkout session_id and return its download token."""
    sid = (session_id or "").strip()
    if not sid.startswith("cs_") or len(sid) > 128 or any(c.isspace() for c in sid):
        return ""
    ents = mp_engine.get_buyer_entitlements(session_id=sid, db_path=DB_PATH)
    if ents:
        return str(ents[0].get("downloadToken") or "")
    sk = get_config().get("stripe_secret_key", "").strip()
    if not sk:
        return ""
    req = urllib.request.Request(
        f"https://api.stripe.com/v1/checkout/sessions/{urllib.parse.quote(sid)}",
        headers={"Authorization": f"Bearer {sk}"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            session = json.loads(resp.read().decode("utf-8"))
        meta = session.get("metadata") or {}
        if str(meta.get("kind") or "") == "marketplace_asset" and (
            session.get("payment_status") in ("paid", "no_payment_required") or session.get("status") == "complete"
        ):
            ful = _fulfill_marketplace_order_and_emails(session)
            return str(ful.get("downloadToken") or "")
    except Exception:
        return ""
    return ""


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
.logo{font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:19px;letter-spacing:1.1px;text-decoration:none;background:linear-gradient(90deg,var(--accent-2),var(--accent),#a5b4fc);-webkit-background-clip:text;-webkit-text-fill-color:transparent;white-space:nowrap;flex-shrink:0}
nav{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
nav a{color:#cbd5e1;text-decoration:none;font-size:13.5px;font-weight:600;white-space:nowrap;padding-bottom:3px;border-bottom:2px solid transparent;transition:color .15s ease,border-color .15s ease}
nav a:hover{color:var(--accent)}
nav a[aria-current="page"]{color:var(--accent);border-bottom-color:var(--accent)}
@media (min-width:960px){header{flex-wrap:nowrap}nav{flex-wrap:nowrap;gap:18px}}
@media (forced-colors:active){nav a[aria-current="page"]{border-bottom-color:Highlight}}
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
details.adv-disclosure{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:14px 18px}
details.adv-disclosure>summary{list-style:none;cursor:pointer;font-weight:700;font-size:13.5px;color:#cbd5e1;display:flex;align-items:center;gap:8px}
details.adv-disclosure>summary::-webkit-details-marker{display:none}
details.adv-disclosure>summary::before{content:"";inline-size:1em;block-size:1em;flex-shrink:0;background-color:currentColor;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.6' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E") no-repeat center/contain;rotate:-90deg}
details.adv-disclosure[open]>summary::before{rotate:0deg}
details.adv-disclosure::details-content{interpolate-size:allow-keywords;overflow:clip;contain:layout}
details.adv-disclosure:not([open])::details-content{block-size:0}
@media (prefers-reduced-motion: no-preference){
  details.adv-disclosure>summary::before{transition:rotate .2s ease}
  details.adv-disclosure::details-content{transition:block-size,content-visibility,display;transition-duration:.25s;transition-timing-function:ease-in-out;transition-behavior:allow-discrete}
}
.warn-box{background:rgba(120,53,15,.28);border:1px solid rgba(245,158,11,.45);border-radius:10px;padding:10px 14px;color:#fde68a;font-size:12.5px;line-height:1.5;margin:12px 0}
.skip-link:focus-visible{position:fixed;top:12px;left:12px;z-index:100;background:var(--accent);color:#041016;padding:10px 16px;border-radius:10px;font-weight:800;text-decoration:none;outline:2px solid #fff;outline-offset:2px}
.lang-switch{display:inline-flex;align-items:center;background:#0c1426;border:1px solid rgba(56,189,248,.28);border-radius:999px;padding:3px;gap:2px;flex-shrink:0}
.lang-btn{display:inline-flex;align-items:center;justify-content:center;min-width:34px;min-height:28px;padding:3px 9px;border-radius:999px;font-size:11.5px;font-weight:800;letter-spacing:.4px;color:#94a3b8;text-decoration:none;transition:background-color .15s ease,color .15s ease}
.lang-btn:hover{color:#fff}
.lang-btn.active{background:var(--accent);color:#041016}
.lang-btn:focus-visible{outline:2px solid #34d399;outline-offset:2px}
footer{text-align:center;padding:34px 20px;color:#64748b;font-size:13px;border-top:1px solid rgba(255,255,255,.06);margin-top:64px}
""" + ENTERPRISE_CSS


def _a11y_validation_js() -> str:
    return r"""
(function(){var e='support'+'\x40'+'andromeda-os.com';document.querySelectorAll('[data-support-email],#supportEmailLink').forEach(function(el){el.href='mailto:'+e;el.textContent=e;});})();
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


def _resolve_lang(qs: dict[str, list[str]], cookie_header: str) -> tuple[str, str | None]:
    explicit = ((qs.get("lang") or [""])[0] or "").strip().lower()
    if explicit in ("en", "es"):
        return explicit, explicit
    if cookie_header:
        for part in cookie_header.split(";"):
            k, sep, v = part.strip().partition("=")
            if sep and k.strip() == "andromeda_lang" and v.strip().lower() in ("en", "es"):
                return v.strip().lower(), None
    return "en", None


def _build_lang_href(current_path: str, lang_target: str, extra_qs: dict[str, str] | None = None) -> str:
    params: dict[str, str] = {}
    if extra_qs:
        for k, v in extra_qs.items():
            if k != "lang" and v:
                params[k] = v
    params["lang"] = lang_target
    return f"{current_path}?{urllib.parse.urlencode(params)}"


def _header(
    active: str = "",
    lang: str = "en",
    current_path: str = "/",
    extra_qs: dict[str, str] | None = None,
) -> str:
    def _ac(name: str) -> str:
        return ' aria-current="page"' if active == name else ""

    es = lang == "es"
    skip_txt = "Saltar al contenido principal" if es else "Skip to main content"
    nav_label = "Principal" if es else "Primary"
    lang_label = "Idioma" if es else "Language"
    en_href = html_lib.escape(_build_lang_href(current_path, "en", extra_qs))
    es_href = html_lib.escape(_build_lang_href(current_path, "es", extra_qs))
    en_cls = "lang-btn active" if not es else "lang-btn"
    es_cls = "lang-btn active" if es else "lang-btn"
    en_cur = ' aria-current="true"' if not es else ""
    es_cur = ' aria-current="true"' if es else ""

    labels = {
        "modules": "Módulos" if es else "Modules",
        "pricing": "Precios" if es else "Pricing",
        "mp": "Marketplace",
        "faq": "FAQ",
        "download": "Descargar App" if es else "Download App",
        "portal": "Mi Portal" if es else "My Portal",
    }
    return f"""<a href="#main-content" class="skip-link visually-hidden">{skip_txt}</a>
<header>
  <a class="logo" href="/">🌌 ANDROMEDA OS</a>
  <nav aria-label="{nav_label}">
    <a href="/#modules"{_ac("home")}>{labels["modules"]}</a>
    <a href="/#pricing">{labels["pricing"]}</a>
    <a href="/marketplace"{_ac("marketplace")}>{labels["mp"]}</a>
    <a href="/#faq">{labels["faq"]}</a>
    <a href="/download"{_ac("download")}>{labels["download"]}</a>
    <a href="/portal"{_ac("portal")}>{labels["portal"]}</a>
    <div class="lang-switch" role="group" aria-label="{lang_label}">
      <a href="{en_href}" lang="en" hreflang="en" class="{en_cls}"{en_cur}>EN</a>
      <a href="{es_href}" lang="es" hreflang="es" class="{es_cls}"{es_cur}>ES</a>
    </div>
  </nav>
</header>"""


def render_landing_html(nonce: str, lang: str = "en") -> str:
    es = lang == "es"
    cfg = get_config()
    cert_catalog = mp_engine.list_public_catalog(sort="featured", db_path=DB_PATH)
    featured_assets = cert_catalog[:8] if cert_catalog else []
    categories = sorted({str(m.get("category") or "General") for m in featured_assets})
    ver = html_lib.escape(cfg["latest_version"])
    plans = PLANS_ES if es else PLANS_EN
    per_unit = "/mes" if es else "/mo"
    popular_txt = "MÁS POPULAR" if es else "MOST POPULAR"
    free_txt = "GRATIS" if es else "FREE"
    by_txt = "Por" if es else "By"

    plan_cards = "".join(
        f"""
        <div class="card {'featured' if p['id']=='PRO' else ''}">
          <div style="display:flex;justify-content:space-between;align-items:center">
            <span class="badge">{html_lib.escape(p['id'])}</span>
            {f'<span style="font-size:10px;font-weight:800;background:#34d399;color:#041016;padding:3px 8px;border-radius:999px">{popular_txt}</span>' if p['id']=='PRO' else ''}
          </div>
          <h3 style="margin:2px 0 0;font-size:19px">{html_lib.escape(p['name'])}</h3>
          <div class="price" data-monthly="{p['priceUsd']}" data-annual="{p['annualUsd']}">${p['priceUsd']}<span>{per_unit}</span></div>
          <p style="font-size:13px;color:#94a3b8;margin:0">{html_lib.escape(p['tagline'])}</p>
          <ul style="list-style:none;padding:0;margin:6px 0 10px;display:flex;flex-direction:column;gap:7px;font-size:13px;color:#cbd5e1;flex:1">
            {''.join(f'<li>✓ {html_lib.escape(f)}</li>' for f in p['features'])}
          </ul>
          {
            f'<a class="btn btn-ghost" href="/download">{html_lib.escape(p["cta"])}</a>'
            if p['priceUsd'] == 0
            else f'<button type="button" class="btn {"btn-primary" if p["id"] in ("PRO","CLOUD") else "btn-ghost"} js-open-checkout" data-plan="{html_lib.escape(p["id"])}" data-price="{p["priceUsd"]}" data-annual="{p["annualUsd"]}" data-label="{html_lib.escape(p["name"])}">{html_lib.escape(p["cta"])}</button>'
          }
        </div>
        """
        for p in plans
    )

    cat_buttons = "".join(
        f'<button type="button" class="cat-pill js-cat-pill" data-cat="{html_lib.escape(c)}">{html_lib.escape(c)}</button>'
        for c in categories
    )

    mp_cards = "".join(
        f"""
        <div class="card mp-card" data-cat="{html_lib.escape(str(m.get('category') or ''))}" data-search="{html_lib.escape((str(m.get('titleEs' if es else 'titleEn') or '') + ' ' + str(m.get('taglineEs' if es else 'taglineEn') or '') + ' ' + str(m.get('category') or '') + ' ' + str(m.get('slashCommand') or '')).lower())}">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap">
            <span class="pill-ok">✓ {'Certificado' if es else 'Certified'} · SAST {int(m.get('securityScore') or 98)}/100</span>
            <span style="font-size:11px;font-weight:800;color:{'#34d399' if int(m.get('priceCents') or 0) <= 0 else '#38bdf8'}">{free_txt if int(m.get('priceCents') or 0) <= 0 else '$' + str(int(m.get('priceCents') or 0) // 100)}</span>
          </div>
          <h4 style="margin:2px 0 0;font-size:15.5px"><a href="/marketplace/{html_lib.escape(str(m.get('slug') or ''))}" style="color:#f8fafc;text-decoration:none">{html_lib.escape(str(m.get('titleEs' if es else 'titleEn') or m.get('slug') or ''))}</a></h4>
          <p style="font-size:13px;color:#94a3b8;margin:0;flex:1">{html_lib.escape(str(m.get('taglineEs' if es else 'taglineEn') or ''))}</p>
          <div style="display:flex;gap:6px;flex-wrap:wrap">
            <code>{html_lib.escape(str(m.get('slashCommand') or '/' + str(m.get('slug') or '')))}</code>
            <code>{html_lib.escape(str(m.get('atTrigger') or '@' + str(m.get('slug') or '')))}</code>
          </div>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:12px;color:#64748b;flex-wrap:wrap">
            <span>{by_txt} <a href="/dev/{html_lib.escape(str((m.get('developer') or {}).get('handle') or 'andromeda-labs'))}" style="color:#94a3b8;text-decoration:none">{html_lib.escape(str((m.get('developer') or {}).get('displayName') or 'ANDROMEDA Labs'))}</a> · 70/30</span>
            <a href="/marketplace/{html_lib.escape(str(m.get('slug') or ''))}" style="color:#34d399;font-weight:700;text-decoration:none">{'Ver Guía →' if es else 'View Guide →'}</a>
          </div>
        </div>
        """
        for m in featured_assets
    )

    i18n_js = {
        "perUnit": per_unit,
        "activatePrefix": "Activar " if es else "Activate ",
        "planPrefix": "Plan " if es else "Billing: ",
        "usdSuffix": " USD/mes · Emisión inmediata de licencia ANDR-..." if es else " USD/mo · Instant ANDR-... license issued",
        "processing": "Procesando..." if es else "Processing...",
        "submit": "Continuar al Portal" if es else "Continue to Portal",
        "activated": "Licencia activada" if es else "License activated",
        "keyLabel": "Clave: " if es else "License key: ",
        "openPortal": "Abrir Mi Portal & Descargar →" if es else "Open My Portal & Download →",
        "errorPrefix": "Error: ",
        "fallbackErr": "No se pudo completar" if es else "Could not complete request",
        "connErr": "Error de conexión: " if es else "Connection error: ",
    }

    if es:
        copy = {
            "title": "ANDROMEDA OS — Motor Autónomo de Empresas con IA",
            "hero_aria": "Presentación principal",
            "hero_pill": f"v{ver} · MOTOR RUST · 55 HERRAMIENTAS IA · CLOUD 24/7 + MÓVIL PWA POR VOZ",
            "hero_h1": "Construye, entrena y opera empresas autónomas con equipos de IA",
            "hero_p": "ANDROMEDA OS une escritorio nativo ligero, Super Empresas multilingües con auto-aprendizaje programado, Research Lab para cualquier disciplina, Cyber Lab autorizado con Ollama Uncensored, Hub de Plugins &amp; Skills (<code>/</code> y <code>@</code>), Cloud 24/7 aislado y control por voz desde tu celular.",
            "hero_dl": f"⬇ Descargar App v{ver} Gratis",
            "hero_pro": "🚀 Activar Plan Pro ($29/mes)",
            "hero_gh": "⭐ GitHub Open-Core",
            "prev_aria": "Vista previa interactiva de comandos",
            "prev_line1": "&gt; Usa /web-builder y @hormozi para mi SaaS",
            "prev_line2": "✓ Skill activa: MotionSites Cinematic Web Builder",
            "prev_line3": "✓ Research Lab: 4 regiones analizadas (ZH/EN/EU/AM)",
            "prev_line4": "&gt; @sellbird encuentra 25 clínicas en Madrid",
            "prev_line5": "✓ Auto-aprendizaje activo cada 12h + temporales limpiados",
            "prev_foot": "Tokens ahorrados: 84% (lean-ctx)",
            "m1": "Ahorro de tokens con lean-ctx Rust",
            "m2": "Herramientas IA + Hub (/ y @)",
            "m3": "Bóveda local cifrada + asientos",
            "m4": "Cloud aislado + Voz HTTPS en móvil",
            "mod_h2": "Todo lo que incluye la plataforma",
            "mod_p": "Un solo sistema operativo para fundadores, equipos e investigadores que necesitan automatización real.",
            "b1_b": "🚀 SUPER EMPRESAS MULTILINGÜES",
            "b1_h": "Un objetivo → un equipo de bots que aprende solo",
            "b1_p": "Investiga Web, Baidu, Blood Browser, YouTube y PDFs en múltiples idiomas en paralelo, traduce todo a tu idioma como <code>SKILL.md</code>, limpia temporales y programa auto-refresco periódico.",
            "b2_b": "🔬 RESEARCH &amp; INVESTIGATION LAB",
            "b2_h": "Cualquier tema o industria",
            "b2_p": "Consulta PubMed, arXiv, OpenAlex, Europe PMC y web global en China, Asia, Europa y América para producir dossiers citados y evolucionar hipótesis v1 → v2.",
            "b3_b": "🔌 PLUGINS &amp; SKILLS HUB",
            "b3_h": "Invoca con / o @",
            "b3_p": "Publica o descarga skills y plugins por categoría (Web, Marketing, APIs, Seguridad, Finanzas) y actívalos al instante en cualquier bot.",
            "b4_b": "🛡️ VAULT, APPSEC &amp; CYBER LAB",
            "b4_h": "Seguridad defensiva real",
            "b4_p": "Secretos cifrados AES-256-GCM, escáner OWASP y laboratorio autorizado con repos de GitHub analizados por Ollama Uncensored local.",
            "b5_b": "📱 VOZ MÓVIL PWA &amp; CLOUD 24/7",
            "b5_h": "Control desde tu teléfono",
            "b5_p": "Habla con Andromeda por voz (Whisper STT + Neural TTS) desde la PWA HTTPS instalable o usa tu instancia Cloud 24/7 con 1 clic.",
            "steps_h2": "Cómo funciona en 4 pasos",
            "s1_b": "PASO 1", "s1_h": "Descarga ligera", "s1_p": "Instalador nativo para Windows, Mac o Linux desde <code>/download</code> (sin clonar repositorios).",
            "s2_b": "PASO 2", "s2_h": "Elige tu plan", "s2_p": "Community gratis o Pro / Cloud / Agency con emisión instantánea de licencia <code>ANDR-...</code> y correo en inglés.",
            "s3_b": "PASO 3", "s3_h": "Activa y vincula", "s3_p": "Pega tu clave en la app (protección anti-piratería por asientos) o conecta tu Cloud 24/7 en 1 clic.",
            "s4_b": "PASO 4", "s4_h": "Actualizaciones continuas", "s4_p": "Recibe nuevas versiones verificadas desde GitHub Releases sin perder tus bots ni llaves.",
            "pr_h2": "Planes claros y escalables",
            "pr_p": "Empieza gratis o escala a Cloud 24/7 aislado (cgroups en Fase 1 → servidor Hetzner dedicado en Fase 2).",
            "bill_aria": "Periodicidad de facturación",
            "bill_m": "Mensual", "bill_a": "Anual (-17%)",
            "mp_p": "Sincronizado en vivo con el Harness. Filtra por categoría o busca por comando.",
            "mp_all": "Todas", "mp_ph": "Buscar skill o /comando...", "mp_aria": "Buscar en marketplace",
            "faq_h2": "Preguntas frecuentes",
            "f1_q": '1. Windows SmartScreen muestra "Windows protegió su PC" al abrir el .exe. ¿Es seguro?',
            "f1_a": "Sí. Es un aviso habitual de Windows para instaladores recientes descargados directamente. Asegúrate de bajarlo solo desde <a href=\"/download\" style=\"color:#38bdf8\">andromeda-os.com/download</a>, pulsa <strong>Más información</strong> y luego <strong>Ejecutar de todas formas</strong>.",
            "f2_q": "2. En macOS dice que no se puede verificar el desarrollador.",
            "f2_a": "Haz clic derecho en <strong>ANDROMEDA OS</strong> dentro de Aplicaciones → <strong>Abrir</strong> → <strong>Abrir</strong>. Si persiste, usa <em>Ajustes del Sistema → Privacidad y seguridad → Abrir de todos modos</em>.",
            "f3_q": "3. En Linux el .AppImage no abre al hacer doble clic.",
            "f3_a": "Ejecuta <code>chmod +x ANDROMEDA-OS-2.1.8.AppImage &amp;&amp; ./ANDROMEDA-OS-2.1.8.AppImage</code>. Si falta FUSE, instala <code>libfuse2t64</code> (Ubuntu 24.04) o ejecuta con <code>--appimage-extract-and-run</code>.",
            "f4_q": "4. No me llegó el correo con mi licencia ANDR-... o el Magic Link.",
            "f4_a": "Revisa carpetas de Spam, Promociones o Correo no deseado. También puedes ir a <a href=\"/portal\" style=\"color:#38bdf8\">andromeda-os.com/portal</a>, ingresar tu correo de compra y pedir un enlace mágico nuevo al instante.",
            "f5_q": '5. Dice "Device seat limit reached" al activar mi licencia.',
            "f5_a": "Cada plan tiene un límite de equipos simultáneos (Community: 1, Pro: 2, Cloud: 3, Agency: 5, sub-licencia CLIENT: 2). Entra a <a href=\"/portal\" style=\"color:#38bdf8\">andromeda-os.com/portal</a>, revoca el dispositivo que ya no uses y vuelve a pulsar <strong>Activar Licencia</strong>.",
            "f6_q": "6. ¿Qué pasa si mi instancia Cloud 24/7 aparece como sleeping?",
            "f6_a": "Es el comportamiento normal de ahorro <strong>Sandstorm Auto-Sleep</strong> tras 30 minutos sin tráfico. No perdiste ningún archivo ni memoria: en cuanto abras la app, la PWA móvil o envíes un mensaje a tu bot, <strong>Auto-Wake</strong> la despierta automáticamente. También puedes reiniciarla desde <code>/portal</code>.",
            "f7_q": "7. No tengo GPU dedicada ni mucha RAM. ¿Igual puedo usar ANDROMEDA OS?",
            "f7_a": "¡Sí! Selecciona <code>freellmapi/auto-free</code> (0 MB de descarga, $0) en <strong>OpenModel &amp; Ollama</strong>, o usa un modelo local ligero como <code>huihui_ai/qwen2.5-abliterate:3b</code> (2.0 GB, mínimo 4 GB RAM). Y el navegador <strong>Blood Browser</strong> consume solo ~29 MB RAM.",
            "f8_q": "8. Cyber Lab rechazó una solicitud con error HTTP 400.",
            "f8_a": "La compuerta ética bloquea solicitudes ofensivas sin autorización explícita. Reformula tu misión en alcance defensivo / AppSec / auditoría autorizada y marca <strong>Confirmo alcance autorizado</strong> al crear equipos.",
            "f9_q": "9. ¿Cómo revocar el acceso si conecté Cursor, n8n o Python al OpenAI Gateway?",
            "f9_a": "Ve a <strong>MCP &amp; APIs</strong>, revoca la API Key correspondiente y cualquier cliente que la intente usar recibirá <code>HTTP 401</code> de inmediato.",
            "f10_q": "10. ¿Dónde encuentro políticas legales, changelog, soporte y contacto?",
            "f10_a": "Todo está publicado en <a href=\"/\" style=\"color:#38bdf8\">andromeda-os.com</a>: <a href=\"/changelog\" style=\"color:#38bdf8\">/changelog</a>, <a href=\"/contact\" style=\"color:#38bdf8\">/contact</a>, <a href=\"/security\" style=\"color:#38bdf8\">/security</a>, <a href=\"/privacy\" style=\"color:#38bdf8\">/privacy</a>, <a href=\"/terms\" style=\"color:#38bdf8\">/terms</a>, <a href=\"/refunds\" style=\"color:#38bdf8\">/refunds</a>, <a href=\"/acceptable-use\" style=\"color:#38bdf8\">/acceptable-use</a>, <a href=\"/about\" style=\"color:#38bdf8\">/about</a> y <a href=\"/careers\" style=\"color:#38bdf8\">/careers</a>.",
            "co_badge": "ACTIVACIÓN INSTANTÁNEA", "co_title": "Activar Licencia", "co_close": "Cerrar ventana",
            "co_name_l": "Nombre o Empresa", "co_name_h": "Ej: Mi Agencia IA (mínimo 2 caracteres)",
            "co_name_e": "Escribe un nombre o empresa (mínimo 2 caracteres).",
            "co_email_l": "Correo electrónico", "co_email_h": "Te enviaremos tu licencia y enlace al portal",
            "co_email_e": "Ingresa un correo electrónico válido.",
            "co_cancel": "Cancelar", "co_submit": "Continuar al Portal",
            "footer": f"© 2026 ANDROMEDA OS · Plataforma Autónoma Multi-Agente · v{ver} · <a id='supportEmailLink' href='#support' style='color:#38bdf8;text-decoration:none'>Contact Support</a>",
        }
    else:
        copy = {
            "title": "ANDROMEDA OS — Autonomous AI Company & Research Operating System",
            "hero_aria": "Hero overview",
            "hero_pill": f"v{ver} · RUST ENGINE · 55 AI TOOLS · CLOUD 24/7 + VOICE MOBILE PWA",
            "hero_h1": "Build, train, and operate autonomous companies with AI agent teams",
            "hero_p": "ANDROMEDA OS combines a lightweight native desktop app, multilingual Super Companies with scheduled auto-learning, an any-discipline Research Lab, an authorized Cybersecurity Lab with local Ollama Uncensored, a Plugins &amp; Skills Hub (<code>/</code> &amp; <code>@</code>), isolated 24/7 Cloud, and HTTPS Voice control from your phone.",
            "hero_dl": f"⬇ Download v{ver} Free",
            "hero_pro": "🚀 Start Pro Plan ($29/mo)",
            "hero_gh": "⭐ GitHub Open-Core",
            "prev_aria": "Interactive command preview",
            "prev_line1": "&gt; Use /web-builder and @hormozi for my SaaS launch",
            "prev_line2": "✓ Active Skill: MotionSites Cinematic Web Builder",
            "prev_line3": "✓ Research Lab: 4 global regions analyzed (ZH/EN/EU/AM)",
            "prev_line4": "&gt; @sellbird find 25 dental clinics in Austin",
            "prev_line5": "✓ Auto-learning active every 12h + temp files wiped",
            "prev_foot": "Tokens saved: 84% (lean-ctx)",
            "m1": "Token savings via lean-ctx Rust",
            "m2": "Native AI tools + Hub (/ & @)",
            "m3": "Encrypted local vault + device seats",
            "m4": "Isolated Cloud + HTTPS Voice PWA",
            "mod_h2": "Everything built into one operating system",
            "mod_p": "Engineered for founders, researchers, and agencies who need reliable, verifiable autonomous execution.",
            "b1_b": "🚀 MULTILINGUAL SUPER COMPANIES",
            "b1_h": "One goal → a self-improving AI bot team",
            "b1_p": "Researches Web, Baidu, Blood Browser, YouTube, and PDFs across multiple languages in parallel, translates everything into your language as <code>SKILL.md</code>, wipes temp downloads, and runs scheduled auto-learning cycles.",
            "b2_b": "🔬 RESEARCH &amp; INVESTIGATION LAB",
            "b2_h": "Any topic, discipline, or industry",
            "b2_p": "Queries PubMed, arXiv, OpenAlex, Europe PMC, and global sources across China, Asia, Europe, and the Americas to generate cited dossiers and evolve findings v1 → v2.",
            "b3_b": "🔌 PLUGINS &amp; SKILLS HUB",
            "b3_h": "Invoke instantly with / or @",
            "b3_p": "Publish or download categorized skills and plugins (Web, Marketing, APIs, Security, Finance) and attach them to any bot in one click.",
            "b4_b": "🛡️ VAULT, APPSEC &amp; CYBER LAB",
            "b4_h": "Authorized defensive security",
            "b4_p": "AES-256-GCM encrypted secrets, OWASP static scanning, and an authorized lab that ingests GitHub security repos using local uncensored Ollama models.",
            "b5_b": "📱 VOICE MOBILE PWA &amp; CLOUD 24/7",
            "b5_h": "Command your agents from anywhere",
            "b5_p": "Talk to Andromeda using real Whisper STT + Neural TTS from the installable HTTPS mobile PWA, or switch to your isolated 24/7 Cloud node in 1 click.",
            "steps_h2": "How it works in 4 steps",
            "s1_b": "STEP 1", "s1_h": "Lightweight download", "s1_p": "Grab the native installer for Windows, macOS, or Linux from <code>/download</code> (no repo cloning required).",
            "s2_b": "STEP 2", "s2_h": "Pick your plan", "s2_p": "Free Community tier or Pro / Cloud / Agency with instant <code>ANDR-...</code> license delivery by email.",
            "s3_b": "STEP 3", "s3_h": "Activate &amp; bind seats", "s3_p": "Paste your key inside the app (hardware-bound anti-piracy seats) or connect Cloud 24/7 in 1 click.",
            "s4_b": "STEP 4", "s4_h": "Seamless updates", "s4_p": "Receive verified updates straight from GitHub Releases while preserving your bots, skills, and Vault keys.",
            "pr_h2": "Transparent, scalable pricing",
            "pr_p": "Start free locally or scale to dedicated isolated 24/7 Cloud (kernel cgroups → dedicated Hetzner nodes).",
            "bill_aria": "Billing frequency",
            "bill_m": "Monthly", "bill_a": "Annual (-17%)",
            "mp_p": "Synced live with the Harness. Filter by category or search by slash command.",
            "mp_all": "All", "mp_ph": "Search skill or /command...", "mp_aria": "Search marketplace",
            "faq_h2": "Frequently asked questions",
            "f1_q": '1. Windows SmartScreen shows "Windows protected your PC" when opening the .exe. Is it safe?',
            "f1_a": "Yes. This is standard Windows behavior for newly released direct-download installers. Make sure you download only from <a href=\"/download\" style=\"color:#38bdf8\">andromeda-os.com/download</a>, click <strong>More info</strong>, and then <strong>Run anyway</strong>.",
            "f2_q": "2. macOS says the developer cannot be verified.",
            "f2_a": "Right-click <strong>ANDROMEDA OS</strong> inside Applications → <strong>Open</strong> → <strong>Open</strong>. If it persists, go to <em>System Settings → Privacy &amp; Security → Open Anyway</em>.",
            "f3_q": "3. On Linux, the .AppImage does not open on double-click.",
            "f3_a": "Run <code>chmod +x ANDROMEDA-OS-2.1.8.AppImage &amp;&amp; ./ANDROMEDA-OS-2.1.8.AppImage</code>. If FUSE is missing, install <code>libfuse2t64</code> (Ubuntu 24.04) or launch with <code>--appimage-extract-and-run</code>.",
            "f4_q": "4. I did not receive the email with my ANDR-... license or Magic Link.",
            "f4_a": "Check Spam, Promotions, or Junk folders. You can also visit <a href=\"/portal\" style=\"color:#38bdf8\">andromeda-os.com/portal</a>, enter your purchase email, and request a fresh Magic Link instantly.",
            "f5_q": '5. It says "Device seat limit reached" when activating my license.',
            "f5_a": "Each tier enforces simultaneous device seats (Community: 1, Pro: 2, Cloud: 3, Agency: 5, CLIENT sub-license: 2). Open <a href=\"/portal\" style=\"color:#38bdf8\">andromeda-os.com/portal</a>, revoke an unused device, and click <strong>Activate License</strong> again.",
            "f6_q": "6. What happens if my 24/7 Cloud instance shows as sleeping?",
            "f6_a": "That is normal <strong>Sandstorm Auto-Sleep</strong> after 30 minutes without traffic. Zero files or memory are lost: the moment you open the desktop app, mobile PWA, or message your bot, <strong>Auto-Wake</strong> starts it automatically. You can also restart it from <code>/portal</code>.",
            "f7_q": "7. I do not have a dedicated GPU or lots of RAM. Can I still use ANDROMEDA OS?",
            "f7_a": "Yes! Pick <code>freellmapi/auto-free</code> (0 MB download, $0) in <strong>OpenModel &amp; Ollama</strong>, or use a compact local model like <code>huihui_ai/qwen2.5-abliterate:3b</code> (2.0 GB, 4 GB RAM min). <strong>Blood Browser</strong> uses only ~29 MB RAM.",
            "f8_q": "8. Cyber Lab rejected a request with HTTP 400.",
            "f8_a": "The ethical safety gate blocks unauthorized offensive requests. Reframe your mission around defensive security, AppSec, or authorized auditing and check <strong>Confirm authorized scope</strong> when creating teams.",
            "f9_q": "9. How do I revoke access if I connected Cursor, n8n, or Python to the OpenAI Gateway?",
            "f9_a": "Go to <strong>MCP &amp; APIs</strong>, revoke the corresponding API Key, and every external client attempting to use it immediately receives <code>HTTP 401</code>.",
            "f10_q": "10. Where can I find legal policies, changelog, support, and contact info?",
            "f10_a": "Everything is published at <a href=\"/\" style=\"color:#38bdf8\">andromeda-os.com</a>: <a href=\"/changelog\" style=\"color:#38bdf8\">/changelog</a>, <a href=\"/contact\" style=\"color:#38bdf8\">/contact</a>, <a href=\"/security\" style=\"color:#38bdf8\">/security</a>, <a href=\"/privacy\" style=\"color:#38bdf8\">/privacy</a>, <a href=\"/terms\" style=\"color:#38bdf8\">/terms</a>, <a href=\"/refunds\" style=\"color:#38bdf8\">/refunds</a>, <a href=\"/acceptable-use\" style=\"color:#38bdf8\">/acceptable-use</a>, <a href=\"/about\" style=\"color:#38bdf8\">/about</a>, and <a href=\"/careers\" style=\"color:#38bdf8\">/careers</a>.",
            "co_badge": "INSTANT ACTIVATION", "co_title": "Activate License", "co_close": "Close dialog",
            "co_name_l": "Full Name or Company", "co_name_h": "Example: Apex AI Studio (min 2 characters)",
            "co_name_e": "Enter your name or company (at least 2 characters).",
            "co_email_l": "Work Email", "co_email_h": "We will send your license key and portal link here",
            "co_email_e": "Enter a valid work email address.",
            "co_cancel": "Cancel", "co_submit": "Continue to Portal",
            "footer": f"© 2026 ANDROMEDA OS · Autonomous Multi-Agent Operating System · v{ver} · <a id='supportEmailLink' href='#support' style='color:#38bdf8;text-decoration:none'>Contact Support</a>",
        }

    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{copy['title']}</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
<style>
{_common_css()}
.hero{{max-width:1160px;margin:52px auto 28px;padding:0 20px;display:grid;grid-template-columns:1.15fr .85fr;gap:32px;align-items:center}}
@media(max-width:900px){{.hero{{grid-template-columns:1fr;text-align:center;margin-top:36px}}}}
.hero-pill{{display:inline-block;padding:6px 14px;border-radius:999px;background:rgba(56,189,248,.12);border:1px solid rgba(56,189,248,.32);color:#38bdf8;font-size:11.5px;font-weight:700;letter-spacing:.9px;margin-bottom:16px}}
.hero h1{{font-family:'Space Grotesk',sans-serif;font-size:clamp(34px,4.8vw,58px);line-height:1.05;margin:0 0 18px;background:linear-gradient(180deg,#fff 0%,#cbd5e1 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent}}
.hero p{{color:#94a3b8;font-size:17px;margin:0 0 26px;max-width:620px}}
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
{_header("home", lang=lang, current_path="/")}
<main>
  <section class="hero" aria-label="{copy['hero_aria']}">
    <div>
      <div class="hero-pill">{copy['hero_pill']}</div>
      <h1 id="main-content" tabindex="-1">{copy['hero_h1']}</h1>
      <p>{copy['hero_p']}</p>
      <div class="actions">
        <a class="btn btn-primary" href="/download">{copy['hero_dl']}</a>
        <button type="button" class="btn btn-ghost js-open-checkout" data-plan="PRO" data-price="29" data-annual="24" data-label="Pro (Desktop + Sync)">{copy['hero_pro']}</button>
        <a class="btn btn-ghost" href="{GITHUB_REPO}" target="_blank" rel="noreferrer">{copy['hero_gh']}</a>
      </div>
    </div>
    <div class="preview" aria-label="{copy['prev_aria']}">
      <div class="preview-dots">
        <span style="background:#ef4444"></span><span style="background:#f59e0b"></span><span style="background:#34d399"></span>
        <small style="color:#64748b;margin-left:8px">ANDROMEDA OS · Agent Console</small>
      </div>
      <div class="preview-line cmd">{copy['prev_line1']}</div>
      <div class="preview-line ok">{copy['prev_line2']}</div>
      <div class="preview-line ok">{copy['prev_line3']}</div>
      <div class="preview-line cmd">{copy['prev_line4']}</div>
      <div class="preview-line ok">{copy['prev_line5']}</div>
      <div style="display:flex;justify-content:space-between;margin-top:10px;color:#64748b;font-size:11px">
        <span>{copy['prev_foot']}</span><span>Vault: AES-256 🔒</span>
      </div>
    </div>
  </section>

  <div class="metrics">
    <div class="metric"><b>60–95%</b><span>{copy['m1']}</span></div>
    <div class="metric"><b>55+ MCP</b><span>{copy['m2']}</span></div>
    <div class="metric"><b>AES-256</b><span>{copy['m3']}</span></div>
    <div class="metric"><b>24/7 PWA</b><span>{copy['m4']}</span></div>
  </div>

  {render_trust_strip(lang)}
<section class="wrap" id="modules">
    <h2 style="font-family:'Space Grotesk',sans-serif;font-size:32px;margin:0 0 8px">{copy['mod_h2']}</h2>
    <p style="color:#94a3b8;margin:0 0 24px">{copy['mod_p']}</p>
    <div class="bento">
      <div class="card wide">
        <span class="badge">{copy['b1_b']}</span>
        <h3 style="margin:0">{copy['b1_h']}</h3>
        <p style="color:#94a3b8;margin:0;font-size:14px">{copy['b1_p']}</p>
      </div>
      <div class="card">
        <span class="badge">{copy['b2_b']}</span>
        <h3 style="margin:0">{copy['b2_h']}</h3>
        <p style="color:#94a3b8;margin:0;font-size:14px">{copy['b2_p']}</p>
      </div>
      <div class="card">
        <span class="badge">{copy['b3_b']}</span>
        <h3 style="margin:0">{copy['b3_h']}</h3>
        <p style="color:#94a3b8;margin:0;font-size:14px">{copy['b3_p']}</p>
      </div>
      <div class="card">
        <span class="badge">{copy['b4_b']}</span>
        <h3 style="margin:0">{copy['b4_h']}</h3>
        <p style="color:#94a3b8;margin:0;font-size:14px">{copy['b4_p']}</p>
      </div>
      <div class="card">
        <span class="badge">{copy['b5_b']}</span>
        <h3 style="margin:0">{copy['b5_h']}</h3>
        <p style="color:#94a3b8;margin:0;font-size:14px">{copy['b5_p']}</p>
      </div>
    </div>
  </section>

  <section class="wrap">
    <h2 style="font-family:'Space Grotesk',sans-serif;font-size:30px;margin:0 0 8px">{copy['steps_h2']}</h2>
    <div class="steps" style="margin-top:18px">
      <div class="card"><span class="badge">{copy['s1_b']}</span><strong>{copy['s1_h']}</strong><p style="color:#94a3b8;font-size:13px;margin:0">{copy['s1_p']}</p></div>
      <div class="card"><span class="badge">{copy['s2_b']}</span><strong>{copy['s2_h']}</strong><p style="color:#94a3b8;font-size:13px;margin:0">{copy['s2_p']}</p></div>
      <div class="card"><span class="badge">{copy['s3_b']}</span><strong>{copy['s3_h']}</strong><p style="color:#94a3b8;font-size:13px;margin:0">{copy['s3_p']}</p></div>
      <div class="card"><span class="badge">{copy['s4_b']}</span><strong>{copy['s4_h']}</strong><p style="color:#94a3b8;font-size:13px;margin:0">{copy['s4_p']}</p></div>
    </div>
  </section>

  <section class="wrap" id="benchmarks">
    <span class="badge">{'BENCHMARKS REALES &amp; COMPARATIVA' if es else 'VERIFIED BENCHMARKS &amp; COMPARISON'}</span>
    <h2 style="font-family:'Space Grotesk',sans-serif;font-size:32px;margin:6px 0 8px">{'Comparativa Benchmark: ANDROMEDA OS vs Grok Bot vs Meta Muse vs OpenClaw vs Orca vs Hermes' if es else 'Benchmark Comparison: ANDROMEDA OS vs Grok Bot vs Meta Muse vs OpenClaw vs Orca vs Hermes'}</h2>
    <p style="color:#94a3b8;max-width:780px;margin:0 0 22px">{'Métricas reales de infraestructura, costo y velocidad medidas sobre nuestra propia arquitectura (no puntajes sintéticos de LLMs).' if es else 'Real infrastructure, cost, and latency metrics measured on our own engine — never cherry-picked third-party LLM scores.'}</p>

    <div class="grid4" style="margin-bottom:24px">
      <div class="card">
        <span class="badge">{'MOTOR RUST LEAN-CTX' if es else 'RUST LEAN-CTX ENGINE'}</span>
        <div style="font-family:'Space Grotesk',sans-serif;font-size:34px;font-weight:700;color:#34d399;line-height:1.1">60–95%</div>
        <strong style="font-size:14px">{'Menos tokens en cada tarea' if es else 'Fewer tokens per task'}</strong>
        <p style="color:#94a3b8;font-size:12.5px;margin:0">{'Compresión nativa en Rust empaquetada en el instalador desde el primer arranque.' if es else 'Bundled native Rust context compression active out of the box.'}</p>
      </div>
      <div class="card">
        <span class="badge">{'CACHÉ + PREWARM OLLAMA' if es else 'CACHE + OLLAMA PREWARM'}</span>
        <div style="font-family:'Space Grotesk',sans-serif;font-size:34px;font-weight:700;color:#38bdf8;line-height:1.1">~30×</div>
        <strong style="font-size:14px">{'De ~5.8 s a ~180 ms' if es else '~5.8 s cold → ~180 ms repeat'}</strong>
        <p style="color:#94a3b8;font-size:12.5px;margin:0">{'Caché semántico SQLite WAL + keep_alive de 30 min para flujos recurrentes.' if es else 'Local SQLite WAL semantic cache plus 30-min keep_alive prewarming.'}</p>
      </div>
      <div class="card">
        <span class="badge">{'ZERO-TO-COMPANY' if es else 'ZERO-TO-COMPANY'}</span>
        <div style="font-family:'Space Grotesk',sans-serif;font-size:34px;font-weight:700;color:#a5b4fc;line-height:1.1">&lt; 3 min</div>
        <strong style="font-size:14px">{'Sin Node, Docker ni SSH' if es else 'Zero CLI, Docker, or SSH'}</strong>
        <p style="color:#94a3b8;font-size:12.5px;margin:0">{'Instalador nativo (.exe/.dmg/.AppImage) + Cloud 24/7 aislado en 1 clic.' if es else 'Native 3-OS installer plus 1-click isolated Cloud 24/7 provisioning.'}</p>
      </div>
      <div class="card">
        <span class="badge">{'COBERTURA GLOBAL' if es else 'GLOBAL COVERAGE'}</span>
        <div style="font-family:'Space Grotesk',sans-serif;font-size:34px;font-weight:700;color:#fbbf24;line-height:1.1">4+ / 55</div>
        <strong style="font-size:14px">{'Idiomas y 55 herramientas IA' if es else 'Languages &amp; 55 AI tools'}</strong>
        <p style="color:#94a3b8;font-size:12.5px;margin:0">{'PubMed, arXiv, OpenAlex, Europe PMC y Baidu traducidos a SKILL.md.' if es else 'PubMed, arXiv, OpenAlex, Europe PMC &amp; Baidu synthesized to SKILL.md.'}</p>
      </div>
    </div>

    <div class="card" style="padding:18px;overflow-x:auto">
      <table style="width:100%;min-width:980px;border-collapse:collapse;font-size:12.5px">
        <thead>
          <tr style="border-bottom:1px solid rgba(56,189,248,.3);text-align:left;color:#94a3b8">
            <th style="padding:10px 8px;min-width:190px">{'Capacidad' if es else 'Capability'}</th>
            <th style="padding:10px 8px;color:#34d399;background:rgba(16,185,129,.09)">ANDROMEDA OS</th>
            <th style="padding:10px 8px">Grok Bot (xAI)</th>
            <th style="padding:10px 8px">Meta Muse</th>
            <th style="padding:10px 8px">OpenClaw</th>
            <th style="padding:10px 8px">Orca</th>
            <th style="padding:10px 8px">Hermes</th>
          </tr>
        </thead>
        <tbody>
          {''.join(
              f'<tr style="border-bottom:1px solid rgba(255,255,255,.06)">'
              f'<td style="padding:8px;font-weight:600;color:#e2e8f0">{html_lib.escape(r[0])}</td>'
              f'<td style="padding:8px;color:#34d399;font-weight:700;background:rgba(16,185,129,.06)">{html_lib.escape(r[1])}</td>'
              f'<td style="padding:8px;color:#cbd5e1">{html_lib.escape(r[2])}</td>'
              f'<td style="padding:8px;color:#cbd5e1">{html_lib.escape(r[3])}</td>'
              f'<td style="padding:8px;color:#94a3b8">{html_lib.escape(r[4])}</td>'
              f'<td style="padding:8px;color:#94a3b8">{html_lib.escape(r[5])}</td>'
              f'<td style="padding:8px;color:#94a3b8">{html_lib.escape(r[6])}</td></tr>'
              for r in (
                  [
                      ("Arquitectura y Despliegue", "✓ App 3 SO + Cloud 24/7 1-clic + PWA", "◐ Cloud VM (sin app local)", "◐ VM en nube (Sentinel)", "✕ CLI / Docker / SSH", "◐ Desktop código", "✕ CLI / servidor"),
                      ("Enseñar Tarea Visual (1 clic → 24/7)", "✓ Popup + Móvil PWA → SKILL.md + HITL ($0 local)", "✓ Teach a Task (pool pago)", "◐ Flujos guiados nube", "✕ Scripts manuales", "✕ No incluido", "✕ Scripts CLI"),
                      ("Super Empresas + Enjambre 6 Etapas", "✓ 1,000 agentes + auto-mejora 24/7", "◐ Bots paralelos nube", "✕ Asistente individual", "✕ Agente individual", "◐ Worktrees código", "✕ Agente CLI"),
                      ("App Factory, QA Móvil, Ads MP4 & Outcomes", "✓ 22 fuentes + iOS/Expo/Flutter + MP4 + MRR", "✕ No incluido", "✕ No incluido", "✕ No incluido", "✕ Solo código", "✕ No incluido"),
                      ("Research Lab + Cyber Lab Autorizado", "✓ PubMed/arXiv/OpenAlex/Baidu + ético", "✕ No incluido", "✕ No incluido", "✕ No incluido", "✕ No incluido", "✕ No incluido"),
                      ("Modelos $0 Ollama + Uncensored + Consejo 3-LLM", "✓ Sin ataduras (local + BYOK)", "✕ Solo modelos xAI", "✕ Solo modelos Meta", "◐ BYOK/CLI manual", "✕ Suscripciones pagas", "◐ BYOK/CLI manual"),
                      ("Compresión Rust lean-ctx (60–95% tokens)", "✓ Binario nativo incluido", "✕ No incluido", "✕ No incluido", "✕ No incluido", "✕ No incluido", "✕ No incluido"),
                      ("Navegador Ligero & Estación Visual", "✓ Blood Browser (~29 MB) + noVNC + HITL", "✓ Navegador nube visual", "✓ Navegador VM segura", "◐ Playwright pesado", "✕ Solo IDE/terminal", "◐ Navegador CLI"),
                      ("Control Móvil PWA HTTPS con Voz", "✓ Voz ES/EN + Grabar Tarea + 55 tools", "◐ Chat/app X", "◐ WhatsApp / llamadas", "◐ Telegram texto", "◐ Aprobación PRs", "◐ Telegram texto"),
                      ("Memoria Episódica FTS5 + Export RL", "✓ Atropos / ShareGPT / OpenAI", "◐ Memoria nube cerrada", "◐ Memoria nube cerrada", "◐ Básica", "✕ No incluido", "✓ Atropos nativo"),
                      ("Git Worktrees Paralelos Multi-Agente", "✓ Merge seguro + Diff UI", "◐ Origin básico", "✕ No incluido", "✕ No nativo", "✓ Nativo excelente", "✕ No nativo"),
                      ("Marketplace Certificado 70/30 (Humano + A2A)", "✓ 14 activos + SAST 100/100", "✕ No incluido", "✕ No incluido", "◐ Plugins comunidad", "◐ Extensiones", "✕ No incluido"),
                      ("Bóveda AES-256 & Propiedad de Datos", "✓ 100% local/VPS + redacción", "◐ Nube xAI", "✓ Sentinel + nube Meta", "✓ Local (sin vault UI)", "✓ Local código", "✓ Local (sin vault UI)"),
                      ("Precio Entrada con Automatización 24/7", "✓ $0 local / $29 Pro / $79 Cloud", "✕ $30–$200/mes (pool)", "◐ $20–$100/mes (cuota)", "✓ $0 OSS (sin UI/Cloud)", "◐ Gratis + subs código", "✓ $0 OSS (sin UI/Cloud)"),
                  ]
                  if es else
                  [
                      ("Architecture & Runtime", "✓ 3-OS App + 1-Click Cloud 24/7 + PWA", "◐ Cloud VM (no local app)", "◐ Cloud Secure VM", "✕ CLI / Docker / SSH", "◐ Code Desktop", "✕ CLI / server"),
                      ("1-Click Teach a Task (Visual → 24/7)", "✓ Popup + Mobile PWA → SKILL.md + HITL ($0 local)", "✓ Teach a Task (paid pool)", "◐ Guided cloud flows", "✕ Manual scripts", "✕ Not included", "✕ CLI scripts"),
                      ("Super Companies + 6-Stage Swarm", "✓ 1,000-agent swarm + 24/7 learning", "◐ Parallel cloud bots", "✕ Personal assistant", "✕ Single agent", "◐ Code worktrees", "✕ Single CLI agent"),
                      ("App Factory, Mobile QA, MP4 Ads & Outcomes", "✓ 22 sources + iOS/Expo/Flutter + MP4 + MRR", "✕ Not included", "✕ Not included", "✕ Not included", "✕ Code repos only", "✕ Not included"),
                      ("Research Lab + Authorized Cyber Lab", "✓ PubMed/arXiv/OpenAlex/Baidu + ethical gate", "✕ Not included", "✕ Not included", "✕ Not included", "✕ Not included", "✕ Not included"),
                      ("$0 Local Ollama + Uncensored + 3-LLM Council", "✓ Zero lock-in (local + BYOK)", "✕ xAI models only", "✕ Meta models only", "◐ Manual CLI/BYOK", "✕ Paid coding subs", "◐ Manual CLI/BYOK"),
                      ("Rust lean-ctx Compression (60–95% tokens)", "✓ Bundled native binary", "✕ Not included", "✕ Not included", "✕ Not included", "✕ Not included", "✕ Not included"),
                      ("Lightweight Browser & Visual Workstation", "✓ Blood Browser (~29 MB) + noVNC + HITL", "✓ Visual cloud browser", "✓ Secure VM browser", "◐ Heavy Playwright", "✕ IDE/terminal only", "◐ CLI browser"),
                      ("HTTPS Voice Mobile PWA", "✓ Voice ES/EN + Teach Task + 55 tools", "◐ X app / chat", "◐ WhatsApp / calls", "◐ Telegram text", "◐ PR approvals", "◐ Telegram text"),
                      ("FTS5 Episodic Memory + RL Export", "✓ Atropos / ShareGPT / OpenAI", "◐ Closed cloud memory", "◐ Closed cloud memory", "◐ Basic", "✕ Not included", "✓ Native Atropos"),
                      ("Parallel Git Worktree Isolation", "✓ Conflict-safe merge + Diff UI", "◐ Basic Origin host", "✕ Not included", "✕ Not native", "✓ Native best-in-class", "✕ Not native"),
                      ("Certified 70/30 Marketplace (Human + A2A)", "✓ 14 assets + SAST 100/100", "✕ Not included", "✕ Not included", "◐ Community plugins", "◐ Extensions", "✕ Not included"),
                      ("AES-256 Vault & Data Ownership", "✓ 100% local/VPS + redaction", "◐ xAI cloud", "✓ Sentinel + Meta cloud", "✓ Local (no vault UI)", "✓ Local code", "✓ Local (no vault UI)"),
                      ("Entry Pricing w/ 24/7 Automation", "✓ $0 local / $29 Pro / $79 Cloud", "✕ $30–$200/mo (pool)", "◐ $20–$100/mo (quota)", "✓ $0 OSS (no UI/Cloud)", "◐ Free + paid subs", "✓ $0 OSS (no UI/Cloud)"),
                  ]
              )
          )}
        </tbody>
      </table>
      <p style="font-size:11px;color:#64748b;margin:10px 0 0">{'Nota: Los datos comparativos reflejan la arquitectura pública disponible en GitHub y páginas oficiales de precios/documentación a enero de 2027. Benchmarks de tokens y latencia medidos en entorno local/VPS con lean-ctx + caché semántico SQLite WAL.' if es else 'Note: Comparison reflects public GitHub architectures and official product/pricing docs as of January 2027. Token savings and repeat-latency metrics measured locally/VPS with bundled lean-ctx and SQLite WAL semantic caching.'}</p>
    </div>
  </section>

  <section class="wrap" id="pricing">
    <h2 style="font-family:'Space Grotesk',sans-serif;font-size:32px;margin:0 0 8px">{copy['pr_h2']}</h2>
    <p style="color:#94a3b8;margin:0 0 18px">{copy['pr_p']}</p>
    <div class="toggle" role="group" aria-label="{copy['bill_aria']}">
      <button type="button" id="billMonthly" class="active" aria-pressed="true">{copy['bill_m']}</button>
      <button type="button" id="billAnnual" aria-pressed="false">{copy['bill_a']}</button>
    </div>
    <div class="grid4">{plan_cards}</div>
  </section>

  <section class="wrap" id="marketplace">
    <div style="display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:14px;margin-bottom:16px">
      <div>
        <span class="badge">{'MARKETPLACE CERTIFICADO · HUMANOS + AGENTES A2A · 70/30' if es else 'CERTIFIED MARKETPLACE · HUMANS + A2A AGENTS · 70/30'}</span>
        <h2 style="font-family:'Space Grotesk',sans-serif;font-size:30px;margin:6px 0 6px">{'ANDROMEDA Certified Marketplace (' + str(len(cert_catalog)) + ' Activos)' if es else 'ANDROMEDA Certified Marketplace (' + str(len(cert_catalog)) + ' Assets)'}</h2>
        <p style="color:#94a3b8;margin:0">{copy['mp_p']}</p>
      </div>
      <div style="display:flex;gap:10px;flex-wrap:wrap">
        <a class="btn btn-primary btn-sm" href="/marketplace">{'Explorar Tienda Completa →' if es else 'Explore Full Marketplace →'}</a>
        <a class="btn btn-ghost btn-sm" href="/creator">{'Vende tus Herramientas (70%) →' if es else 'Sell Assets & Earn 70% →'}</a>
      </div>
    </div>
    <div class="cat-bar">
      <button type="button" class="cat-pill active js-cat-pill" data-cat="all">{copy['mp_all']}</button>
      {cat_buttons}
      <input type="search" id="mpSearch" placeholder="{copy['mp_ph']}" aria-label="{copy['mp_aria']}" style="margin-left:auto;min-width:220px;padding:7px 12px;font-size:12.5px">
    </div>
    <div class="grid4" id="mpGrid">{mp_cards}</div>
  </section>

  <section class="wrap" id="faq" style="max-width:860px">
    <h2 style="font-family:'Space Grotesk',sans-serif;font-size:30px;margin:0 0 18px">{copy['faq_h2']}</h2>
    <details class="faq-item"><summary>{copy['f1_q']}</summary><p>{copy['f1_a']}</p></details>
    <details class="faq-item"><summary>{copy['f2_q']}</summary><p>{copy['f2_a']}</p></details>
    <details class="faq-item"><summary>{copy['f3_q']}</summary><p>{copy['f3_a']}</p></details>
    <details class="faq-item"><summary>{copy['f4_q']}</summary><p>{copy['f4_a']}</p></details>
    <details class="faq-item"><summary>{copy['f5_q']}</summary><p>{copy['f5_a']}</p></details>
    <details class="faq-item"><summary>{copy['f6_q']}</summary><p>{copy['f6_a']}</p></details>
    <details class="faq-item"><summary>{copy['f7_q']}</summary><p>{copy['f7_a']}</p></details>
    <details class="faq-item"><summary>{copy['f8_q']}</summary><p>{copy['f8_a']}</p></details>
    <details class="faq-item"><summary>{copy['f9_q']}</summary><p>{copy['f9_a']}</p></details>
    <details class="faq-item"><summary>{copy['f10_q']}</summary><p>{copy['f10_a']}</p></details>
  </section>
</main>

<dialog id="checkoutDialog" class="andromeda-dialog" closedby="any" aria-labelledby="coTitle">
  <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px">
    <div>
      <span class="badge">{copy['co_badge']}</span>
      <h1 id="coTitle" style="margin:4px 0 6px;font-family:'Space Grotesk',sans-serif;font-size:22px">{copy['co_title']}</h1>
    </div>
    <button type="button" class="btn btn-ghost btn-sm" id="coCloseX" aria-label="{copy['co_close']}">✕</button>
  </div>
  <p id="coPrice" style="color:#94a3b8;font-size:13px;margin:0 0 16px"></p>
  <form id="checkoutForm" novalidate>
    <input type="hidden" id="coPlan" value="PRO" />
    <div class="field">
      <label for="coName">{copy['co_name_l']}</label>
      <span id="coNameHint" class="hint">{copy['co_name_h']}</span>
      <input id="coName" name="name" type="text" required minlength="2" maxlength="100" autocomplete="organization" aria-describedby="coNameHint" data-error="coNameErr" autofocus>
      <div id="coNameErr" class="error-msg"><span role="img" aria-label="Error">❌</span> {copy['co_name_e']}</div>
    </div>
    <div class="field">
      <label for="coEmail">{copy['co_email_l']}</label>
      <span id="coEmailHint" class="hint">{copy['co_email_h']}</span>
      <input id="coEmail" name="email" type="email" required autocomplete="email" aria-describedby="coEmailHint" data-error="coEmailErr">
      <div id="coEmailErr" class="error-msg"><span role="img" aria-label="Error">❌</span> {copy['co_email_e']}</div>
    </div>
    <div style="display:flex;gap:10px;justify-content:flex-end;margin-top:16px">
      <button type="button" class="btn btn-ghost" id="coCancel">{copy['co_cancel']}</button>
      <button type="submit" class="btn btn-primary" id="coBtn">{copy['co_submit']}</button>
    </div>
  </form>
  <div class="lic-box" id="coResult" role="status" aria-live="polite"></div>
</dialog>

{render_pre_footer_cta(lang, ver)}
{render_enterprise_footer(lang, ver)}
<script nonce="{nonce}">
{_a11y_validation_js()}
const T = {json.dumps(i18n_js, ensure_ascii=False)};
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
    sp.textContent = T.perUnit;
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
    document.getElementById('coTitle').textContent = T.activatePrefix + (btn.dataset.label || btn.dataset.plan);
    const chosenPrice = billingMode === 'annual' ? (btn.dataset.annual || btn.dataset.price || '24') : (btn.dataset.price || '29');
    document.getElementById('coPrice').textContent = T.planPrefix + billingMode + ': $' + chosenPrice + T.usdSuffix;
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
  coBtn.textContent = T.processing;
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
      strong.textContent = '✅ ' + T.activated + ' (' + d.plan + ')';
      const br1 = document.createElement('br');
      const lbl = document.createTextNode(T.keyLabel);
      const code = document.createElement('code');
      code.textContent = d.licenseKey;
      const br2 = document.createElement('br');
      const br3 = document.createElement('br');
      const link = document.createElement('a');
      link.className = 'btn btn-primary btn-sm';
      link.href = d.portalUrl;
      link.textContent = T.openPortal;
      coResult.append(strong, br1, lbl, code, br2, br3, link);
    }} else {{
      coResult.textContent = T.errorPrefix + (d.error || T.fallbackErr);
    }}
  }} catch (err) {{
    coResult.style.display = 'block';
    coResult.textContent = T.connErr + err;
  }} finally {{
    coBtn.disabled = false;
    coBtn.textContent = T.submit;
  }}
}});
</script></body></html>"""


def render_download_html(nonce: str, lang: str = "en") -> str:
    es = lang == "es"
    cfg = get_config()
    v = html_lib.escape(cfg["latest_version"])
    win_url = html_lib.escape(cfg["win_url"])
    linux_url = html_lib.escape(cfg["linux_url"])
    mac_url = html_lib.escape(cfg["mac_url"])
    notes = html_lib.escape(cfg["release_notes"])
    vps_cmd = f"git clone --depth 1 {GITHUB_REPO}.git ANDROMEDA-OS && cd ANDROMEDA-OS && sudo ./scripts/install-andromeda-vps.sh"
    copied_lbl = "¡Copiado! ✓" if es else "Copied! ✓"
    if es:
        c = {
            "title": f"Descargar ANDROMEDA OS v{v} — Desktop + Móvil PWA + VPS",
            "badge": f"CENTRO DE DESCARGAS · v{v}",
            "h1": "Descarga ligera de ANDROMEDA OS",
            "sub": f"Instaladores nativos empaquetados desde GitHub Releases (incluye Rust <code>lean-ctx</code> y Blood Browser). {notes}",
            "win_p": "Instalador de un clic con verificador automático de actualizaciones.",
            "win_b": "⬇ Descargar para Windows",
            "mac_p": "Arrastra a Aplicaciones y empieza en segundos.",
            "mac_b": "⬇ Descargar para macOS",
            "lin_p": "Ejecutable portable sin instalación compleja.",
            "lin_b": "⬇ Descargar para Linux",
            "mob_ba": "📱 ACCESO DESDE EL CELULAR (PWA)",
            "mob_h": "Controla y habla con tus bots desde tu teléfono",
            "mob_p": 'Abre este enlace en iOS o Android y pulsa <strong>"Agregar a pantalla de inicio"</strong> para usarlo como app nativa HTTPS.',
            "mob_note": "Para vincular tus bots privados y Cloud 24/7, escanea tu QR personal desde la App (<strong>Ajustes → Mobile</strong>) o en <strong>Mi Portal</strong>.",
            "mob_qr": "Código QR Móvil PWA",
            "mob_b": "Abrir Panel Móvil →",
            "cloud_ba": "☁️ CLOUD 24/7 (SIN SERVIDORES)",
            "cloud_h": "Mantén tus bots activos 24/7 sin tocar terminal",
            "cloud_p": "¿Ya instalaste la App en Windows, macOS o Linux y quieres que tus bots trabajen con tu PC apagado? Activa una instancia dedicada <strong>Cloud Hosted 24/7 ($79/mes)</strong> en 1 clic — sin VPS ni comandos.",
            "cloud_cta": "Lanzar Cloud 24/7 →",
            "cloud_portal": "Abrir Mi Portal",
            "vps_sum": "Avanzado / Desarrolladores: Auto-alojar en tu propio servidor Linux Ubuntu (solo SSH)",
            "vps_warn": "Solo para servidores Linux Ubuntu 22.04 / 24.04 vía SSH. No ejecutes este comando en Windows ni macOS — usa los instaladores de arriba o Cloud Hosted 24/7.",
            "vps_p": "Instala Ollama, Rust, 55 herramientas IA, Plugins &amp; Skills y tu puente privado en una VPS Ubuntu propia.",
            "vps_copy": "Copiar comando",
            "vps_gh": "Ver releases en GitHub →",
            "foot": "© 2026 ANDROMEDA OS · Actualizaciones verificadas vía <code>/api/releases/latest</code>",
        }
    else:
        c = {
            "title": f"Download ANDROMEDA OS v{v} — Desktop + Mobile PWA + Cloud 24/7",
            "badge": f"DOWNLOAD CENTER · v{v}",
            "h1": "Lightweight download for ANDROMEDA OS",
            "sub": f"Packaged native installers from GitHub Releases (bundled with Rust <code>lean-ctx</code> and Blood Browser). {notes}",
            "win_p": "One-click installer with automatic update checking.",
            "win_b": "⬇ Download for Windows",
            "mac_p": "Drag to Applications and launch in seconds.",
            "mac_b": "⬇ Download for macOS",
            "lin_p": "Portable executable ready to run on desktop Linux.",
            "lin_b": "⬇ Download for Linux",
            "mob_ba": "📱 MOBILE VOICE ACCESS (HTTPS PWA)",
            "mob_h": "Control and talk to your bots from your phone",
            "mob_p": 'Open this link on iOS or Android and tap <strong>"Add to Home Screen"</strong> to install as an app.',
            "mob_note": "To link your private bots and Cloud 24/7 workspace, scan your personal QR code inside the Desktop App (<strong>Settings → Mobile</strong>) or <strong>My Portal</strong>.",
            "mob_qr": "Mobile PWA QR Code",
            "mob_b": "Open Mobile App →",
            "cloud_ba": "☁️ CLOUD HOSTED 24/7 (ZERO SERVERS)",
            "cloud_h": "Keep your bots running 24/7 with zero terminal",
            "cloud_p": "Already installed the Desktop App on Windows, macOS, or Linux and want your bots working while your PC is off? Launch a dedicated <strong>Cloud Hosted 24/7 ($79/mo)</strong> instance in 1 click — zero VPS or setup commands.",
            "cloud_cta": "Launch Cloud 24/7 →",
            "cloud_portal": "Open My Portal",
            "vps_sum": "Advanced / Developers: Self-host on your own Ubuntu Linux VPS (SSH only)",
            "vps_warn": "For Ubuntu 22.04 / 24.04 Linux servers over SSH only. Do NOT run this command on Windows or macOS — use the Desktop installers above or Cloud Hosted 24/7.",
            "vps_p": "Installs Ollama, Rust, 55 AI tools, Plugins &amp; Skills, and your private bridge on your own Ubuntu VPS.",
            "vps_copy": "Copy command",
            "vps_gh": "View GitHub Releases →",
            "foot": "© 2026 ANDROMEDA OS · Verified updates via <code>/api/releases/latest</code>",
        }

    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{c['title']}</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
<style>{_common_css()}</style></head><body>
{_header("download", lang=lang, current_path="/download")}
<main class="wrap">
  <span class="badge">{c['badge']}</span>
  <h1 id="main-content" tabindex="-1" style="font-family:'Space Grotesk',sans-serif;font-size:clamp(30px,4vw,46px);margin:8px 0">{c['h1']}</h1>
  <p style="color:#94a3b8;max-width:760px;margin:0 0 28px">{c['sub']}</p>

  <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:18px;margin-bottom:28px">
    <div class="card" id="card-win">
      <span class="badge">WINDOWS 10 / 11 (x64)</span>
      <h3 style="margin:0">ANDROMEDA OS Setup (.exe)</h3>
      <p style="font-size:13px;color:#94a3b8;margin:0;flex:1">{c['win_p']}</p>
      <a class="btn btn-primary" href="{win_url}" target="_blank" rel="noreferrer">{c['win_b']}</a>
    </div>
    <div class="card" id="card-mac">
      <span class="badge">MACOS (APPLE SILICON / INTEL)</span>
      <h3 style="margin:0">ANDROMEDA OS (.dmg)</h3>
      <p style="font-size:13px;color:#94a3b8;margin:0;flex:1">{c['mac_p']}</p>
      <a class="btn btn-ghost" href="{mac_url}" target="_blank" rel="noreferrer">{c['mac_b']}</a>
    </div>
    <div class="card" id="card-linux">
      <span class="badge">LINUX (UBUNTU / DEBIAN / ARCH)</span>
      <h3 style="margin:0">ANDROMEDA OS (.AppImage)</h3>
      <p style="font-size:13px;color:#94a3b8;margin:0;flex:1">{c['lin_p']}</p>
      <a class="btn btn-ghost" href="{linux_url}" target="_blank" rel="noreferrer">{c['lin_b']}</a>
    </div>
  </div>

  <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px;margin-bottom:22px">
    <div class="card">
      <span class="badge">{c['mob_ba']}</span>
      <h3 style="margin:0">{c['mob_h']}</h3>
      <p style="font-size:13px;color:#94a3b8;margin:0">{c['mob_p']}</p>
      <p style="font-size:12.5px;color:#cbd5e1;margin:0">{c['mob_note']}</p>
      <div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap;margin-top:8px">
        <div style="background:#fff;padding:10px;border-radius:12px;display:inline-flex" role="img" aria-label="{c['mob_qr']}">
          <svg width="88" height="88" viewBox="0 0 21 21" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <rect width="21" height="21" fill="#fff"/>
            <path fill="#050811" d="M0 0h7v7H0zM1 1v5h5V1zM2 2h3v3H2zM14 0h7v7h-7zM15 1v5h5V1zM16 2h3v3h-3zM0 14h7v7H0zM1 15v5h5v-5zM2 16h3v3H2zM9 1h2v2H9zM10 4h2v2h-2zM9 8h4v2H9zM14 9h3v2h-3zM9 12h2v3H9zM12 11h3v2h-3zM16 12h2v4h-2zM19 14h2v3h-2zM11 16h4v2h-4zM14 19h5v2h-5zM18 9h2v2h-2zM8 18h2v3H8z"/>
          </svg>
        </div>
        <div style="flex:1;min-width:180px">
          <code style="display:block;word-break:break-all;margin-bottom:10px">{MOBILE_PWA_URL}</code>
          <a class="btn btn-primary btn-sm" href="{MOBILE_PWA_URL}" target="_blank" rel="noreferrer">{c['mob_b']}</a>
        </div>
      </div>
    </div>
    <div class="card" style="border-color:rgba(52,211,153,.35)">
      <span class="badge">{c['cloud_ba']}</span>
      <h3 style="margin:0">{c['cloud_h']}</h3>
      <p style="font-size:13.5px;color:#cbd5e1;margin:0;flex:1">{c['cloud_p']}</p>
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px">
        <a class="btn btn-primary btn-sm" href="/#pricing">{c['cloud_cta']}</a>
        <a class="btn btn-ghost btn-sm" href="/portal">{c['cloud_portal']}</a>
      </div>
    </div>
  </div>

  <details class="adv-disclosure" id="advVpsDetails">
    <summary>{c['vps_sum']}</summary>
    <div style="padding-top:10px">
      <div class="warn-box"><strong>⚠️ SSH Only:</strong> {c['vps_warn']}</div>
      <p style="font-size:13px;color:#94a3b8;margin:0 0 10px">{c['vps_p']}</p>
      <code id="vpsCmd" style="display:block;padding:12px;word-break:break-all;margin-bottom:10px">{html_lib.escape(vps_cmd)}</code>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <button type="button" class="btn btn-primary btn-sm" id="copyVpsBtn">{c['vps_copy']}</button>
        <a class="btn btn-ghost btn-sm" href="{GITHUB_RELEASES}" target="_blank" rel="noreferrer">{c['vps_gh']}</a>
      </div>
    </div>
  </details>
</main>
{render_enterprise_footer(lang, cfg["latest_version"])}
<script nonce="{nonce}">
{_a11y_validation_js()}
const ua = navigator.userAgent.toLowerCase();
const osId = ua.includes('win') ? 'card-win' : (ua.includes('mac') ? 'card-mac' : 'card-linux');
const osCard = document.getElementById(osId);
if (osCard) osCard.style.borderColor = '#34d399';
document.getElementById('copyVpsBtn')?.addEventListener('click', (e) => {{
  navigator.clipboard?.writeText(document.getElementById('vpsCmd').textContent);
  e.currentTarget.textContent = {json.dumps(copied_lbl, ensure_ascii=False)};
}});
</script></body></html>"""


def render_portal_html(nonce: str, lang: str = "en", token_param: str = "") -> str:
    es = lang == "es"
    extra_qs = {"token": token_param} if token_param else None
    t_js = {
        "sending": "Enviando..." if es else "Sending...",
        "resent": "Correo reenviado ✓" if es else "Email resent ✓",
        "queued": "Correo en cola — inténtalo de nuevo en unos minutos o contacta a soporte." if es else "Email queued — please try again shortly or contact support.",
        "linkSending": "Enviando enlace..." if es else "Sending link...",
        "linkSent": "Si existe una suscripción activa con ese correo, enviamos tu enlace personal del Portal. Revisa tu bandeja de entrada." if es else "If an active subscription matches that email, we have sent your personal portal link. Check your inbox.",
        "linkErr": "No pudimos procesar la solicitud. Intenta de nuevo." if es else "Could not process the request. Please try again.",
        "errPrefix": "Error: ",
        "loadDevErr": "No se pudieron cargar los dispositivos" if es else "Unable to load devices",
        "activeDev": "Dispositivos activos: " if es else "Active Devices: ",
        "seatsUsed": " asientos usados" if es else " seats used",
        "noDev": "Aún no hay dispositivos activados. Pega tu licencia en ANDROMEDA OS Desktop para vincular este asiento." if es else "No devices activated yet. Paste your license key in ANDROMEDA OS Desktop to bind this seat.",
        "active": "ACTIVO" if es else "ACTIVE",
        "revoked": "REVOCADO" if es else "REVOKED",
        "revoke": "Revocar" if es else "Revoke",
        "rotating": "Rotando..." if es else "Rotating...",
        "rotated": "Nueva clave emitida y clave anterior revocada ✓" if es else "New license key issued & old key revoked ✓",
        "rotateBtn": "Rotar clave filtrada" if es else "Rotate Leaked Key",
        "copied": "¡Copiada! ✓" if es else "Copied! ✓",
        "noSubs": "Sin sub-licencias aún (0/25)." if es else "No sub-licenses issued yet (0/25).",
        "used": "Usadas: " if es else "Used: ",
        "statusLbl": "Estado: " if es else "Status: ",
        "backendLbl": " · Backend: ",
        "ramLbl": " · Límite RAM: " if es else " · RAM Limit: ",
        "mobileLbl": " · Móvil PWA: " if es else " · Mobile PWA: ",
        "restartBtn": "Reiniciar instancia" if es else "Restart instance",
        "noCloud": "Aún no has provisionado tu instancia Cloud 24/7." if es else "Your dedicated 24/7 Cloud instance has not been provisioned yet.",
        "provBtn": "Provisionar mi Cloud 24/7 ahora" if es else "Provision Cloud 24/7 now",
        "proving": "Provisionando..." if es else "Provisioning...",
        "subErr": "Error creando sub-licencia" if es else "Error creating sub-license",
        "errLoadDev": "Error cargando dispositivos" if es else "Error loading devices",
    }
    if es:
        c = {
            "title": "Mi Portal — ANDROMEDA OS",
            "badge": "PORTAL DEL CLIENTE",
            "h1": "Tu Licencia, Descargas y Cloud 24/7",
            "login_h": "Recibe tu enlace personal del Portal",
            "login_p": "Ingresa el correo con el que activaste tu plan y te enviaremos un enlace seguro para abrir tu portal al instante.",
            "ml_l": "Correo de compra", "ml_ph": "Tu correo de compra",
            "ml_e": "Ingresa un correo válido.", "ml_b": "Enviar mi enlace del Portal",
            "tok_sum": "¿Ya tienes tu token de acceso?",
            "tok_l": "Token de acceso", "tok_ph": "Pega tu token de acceso",
            "tok_e": "Ingresa un token de acceso válido.", "tok_b": "Entrar a mi Portal",
            "prev1_t": "Licencia y Descargas", "prev1_d": "Clave ANDR-... copiable, reenvío de correo e instaladores Windows, macOS y Linux.",
            "prev2_t": "Control Anti-Piratería", "prev2_d": "Administra tus equipos activos, revoca dispositivos y rota claves filtradas en 1 clic.",
            "prev3_t": "Cloud 24/7 y Agency", "prev3_d": "Lanza o reinicia tu instancia dedicada, abre el Móvil PWA y emite sub-licencias de clientes.",
            "sub_b": "SUSCRIPCIÓN", "key_l": "Tu clave de licencia:",
            "copy_b": "Copiar licencia", "resend_b": "Reenviar correo",
            "dl_b": "DESCARGA &amp; ACTIVACIÓN", "dl_h": "Instala ANDROMEDA OS",
            "dl_p": "1. Descarga el instalador ligero.<br>2. Abre la app → <strong>Enterprise &amp; Plan</strong> → pega tu clave <code>ANDR-...</code>.",
            "dl_btn": "Descargar App", "mob_btn": "Abrir Móvil PWA",
            "dev_b": "ANTI-PIRATERÍA &amp; DISPOSITIVOS ACTIVOS",
            "dev_loading": "Cargando dispositivos activos...", "rotate_b": "Rotar clave filtrada",
            "cloud_b": "☁️ INSTANCIA CLOUD 24/7 DEDICADA",
            "ag_b": "🏢 AGENCY MULTI-TENANT (HASTA 25 SUB-LICENCIAS)",
            "ag_p": "Genera claves aisladas <code>ANDR-CLIENT-...</code> para tus clientes.",
            "ag_nl": "Nombre del cliente", "ag_np": "Cliente Studio", "ag_ne": "Requerido.",
            "ag_el": "Correo del cliente", "ag_ep": "Correo del cliente", "ag_ee": "Correo inválido.",
            "ag_btn": "Crear Sub-Licencia",
        }
    else:
        c = {
            "title": "My Portal — ANDROMEDA OS",
            "badge": "CUSTOMER PORTAL",
            "h1": "Your License, Downloads & Cloud 24/7",
            "login_h": "Get your personal Portal link",
            "login_p": "Enter the email used at checkout and we will send you a secure direct link to open your portal immediately.",
            "ml_l": "Purchase email", "ml_ph": "Your purchase email",
            "ml_e": "Enter a valid email address.", "ml_b": "Email me my Portal Link",
            "tok_sum": "Already have your access token?",
            "tok_l": "Access token", "tok_ph": "Paste your access token",
            "tok_e": "Enter a valid access token.", "tok_b": "Open My Portal",
            "prev1_t": "License &amp; Downloads", "prev1_d": "Copy your ANDR-... key, resend receipt emails, and download Windows, macOS &amp; Linux installers.",
            "prev2_t": "Anti-Piracy Seat Control", "prev2_d": "See bound devices, revoke individual seats, and rotate leaked keys in 1 click.",
            "prev3_t": "Cloud 24/7 &amp; Agency", "prev3_d": "Launch or restart your dedicated 24/7 instance, open Mobile PWA, and issue client sub-licenses.",
            "sub_b": "SUBSCRIPTION", "key_l": "Your license key:",
            "copy_b": "Copy license", "resend_b": "Resend email",
            "dl_b": "DOWNLOAD &amp; ACTIVATION", "dl_h": "Install ANDROMEDA OS",
            "dl_p": "1. Download the lightweight installer.<br>2. Open the app → <strong>Enterprise &amp; Plan</strong> → paste your <code>ANDR-...</code> key.",
            "dl_btn": "Download App", "mob_btn": "Open Mobile PWA",
            "dev_b": "ANTI-PIRACY &amp; ACTIVE DEVICES",
            "dev_loading": "Loading active devices...", "rotate_b": "Rotate Leaked Key",
            "cloud_b": "☁️ DEDICATED CLOUD 24/7 INSTANCE",
            "ag_b": "🏢 AGENCY MULTI-TENANT (UP TO 25 SUB-LICENSES)",
            "ag_p": "Issue isolated <code>ANDR-CLIENT-...</code> keys for your clients.",
            "ag_nl": "Client name", "ag_np": "Client Studio", "ag_ne": "Required.",
            "ag_el": "Client email", "ag_ep": "Client email address", "ag_ee": "Invalid email.",
            "ag_btn": "Issue Sub-License",
        }

    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{c['title']}</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
<style>{_common_css()}</style></head><body>
{_header("portal", lang=lang, current_path="/portal", extra_qs=extra_qs)}
<main class="wrap">
  <span class="badge">{c['badge']}</span>
  <h1 id="main-content" tabindex="-1" style="font-family:'Space Grotesk',sans-serif;margin:6px 0 18px">{c['h1']}</h1>

  <div class="card" id="loginCard" style="max-width:560px;display:none">
    <h3 style="margin:0">{c['login_h']}</h3>
    <p style="font-size:13.5px;color:#94a3b8;margin:0">{c['login_p']}</p>
    <form id="magicLinkForm" novalidate>
      <div class="field" style="margin-top:8px">
        <label for="portalEmail">{c['ml_l']}</label>
        <input id="portalEmail" name="email" type="email" required autocomplete="email" spellcheck="false" enterkeyhint="send" data-error="portalEmailErr" placeholder="{c['ml_ph']}">
        <div id="portalEmailErr" class="error-msg"><span role="img" aria-label="Error">❌</span> {c['ml_e']}</div>
      </div>
      <button type="submit" class="btn btn-primary btn-sm" id="magicLinkBtn">{c['ml_b']}</button>
      <div id="magicLinkMsg" role="status" aria-live="polite" style="font-size:13px;color:#34d399;margin-top:10px"></div>
    </form>
    <details class="adv-disclosure" style="margin-top:10px;padding:12px 14px">
      <summary>{c['tok_sum']}</summary>
      <form id="portalLoginForm" novalidate style="padding-top:8px">
        <div class="field" style="margin-top:4px">
          <label for="tokInput">{c['tok_l']}</label>
          <input id="tokInput" type="text" required minlength="6" autocomplete="off" spellcheck="false" enterkeyhint="go" data-error="tokErr" placeholder="{c['tok_ph']}">
          <div id="tokErr" class="error-msg"><span role="img" aria-label="Error">❌</span> {c['tok_e']}</div>
        </div>
        <button type="submit" class="btn btn-ghost btn-sm">{c['tok_b']}</button>
      </form>
    </details>
  </div>

  <div id="portalPreview" style="display:none;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin-top:20px">
    <div class="card"><span class="badge">01</span><h3 style="margin:0;font-size:15.5px">{c['prev1_t']}</h3><p style="margin:0;font-size:13px;color:#94a3b8">{c['prev1_d']}</p></div>
    <div class="card"><span class="badge">02</span><h3 style="margin:0;font-size:15.5px">{c['prev2_t']}</h3><p style="margin:0;font-size:13px;color:#94a3b8">{c['prev2_d']}</p></div>
    <div class="card"><span class="badge">03</span><h3 style="margin:0;font-size:15.5px">{c['prev3_t']}</h3><p style="margin:0;font-size:13px;color:#94a3b8">{c['prev3_d']}</p></div>
  </div>

  <div id="portalBody" style="display:none;flex-direction:column;gap:18px">
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px">
      <div class="card">
        <span class="badge">{c['sub_b']}</span>
        <h3 id="pName" style="margin:0"></h3>
        <div style="display:flex;gap:8px;align-items:center">
          <span class="pill-ok" id="pPlan"></span>
          <span id="pStatus" class="pill-ok"></span>
        </div>
        <div style="font-size:12px;color:#94a3b8;margin-top:4px">{c['key_l']}</div>
        <code id="pKey" style="padding:10px;display:block;word-break:break-all"></code>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button type="button" class="btn btn-ghost btn-sm" id="copyKeyBtn">{c['copy_b']}</button>
          <button type="button" class="btn btn-ghost btn-sm" id="resendEmailBtn">{c['resend_b']}</button>
        </div>
        <div id="resendMsg" role="status" aria-live="polite" style="font-size:12px;color:#34d399;margin-top:6px"></div>
      </div>
      <div class="card">
        <span class="badge">{c['dl_b']}</span>
        <h3 style="margin:0">{c['dl_h']}</h3>
        <p style="font-size:13px;color:#94a3b8;margin:0">{c['dl_p']}</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:6px">
          <a class="btn btn-primary btn-sm" href="/download">{c['dl_btn']}</a>
          <a class="btn btn-ghost btn-sm" href="{MOBILE_PWA_URL}" target="_blank" rel="noreferrer">{c['mob_btn']}</a>
        </div>
      </div>
    </div>

    <div class="card" id="devicesCard">
      <span class="badge">{c['dev_b']}</span>
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
        <div id="devQuota" style="font-size:13px;color:#cbd5e1">{c['dev_loading']}</div>
        <button type="button" class="btn btn-danger btn-sm" id="rotateKeyBtn">{c['rotate_b']}</button>
      </div>
      <div id="devList" style="display:flex;flex-direction:column;gap:8px;margin-top:6px;font-size:13px"></div>
    </div>

    <div class="card" id="cloudCard" style="display:none">
      <span class="badge">{c['cloud_b']}</span>
      <div id="cloudBody" style="font-size:13.5px;color:#cbd5e1"></div>
    </div>

    <div class="card" id="agencyCard" style="display:none">
      <span class="badge">{c['ag_b']}</span>
      <p style="font-size:13px;color:#94a3b8;margin:0">{c['ag_p']}</p>
      <form id="subForm" novalidate style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;align-items:end">
        <div class="field" style="margin:0">
          <label for="subName">{c['ag_nl']}</label>
          <input id="subName" required minlength="2" data-error="subNameErr" placeholder="{c['ag_np']}">
          <div id="subNameErr" class="error-msg"><span role="img" aria-label="Error">❌</span> {c['ag_ne']}</div>
        </div>
        <div class="field" style="margin:0">
          <label for="subEmail">{c['ag_el']}</label>
          <input id="subEmail" type="email" required data-error="subEmailErr" placeholder="{c['ag_ep']}">
          <div id="subEmailErr" class="error-msg"><span role="img" aria-label="Error">❌</span> {c['ag_ee']}</div>
        </div>
        <button type="submit" class="btn btn-primary btn-sm" style="height:40px">{c['ag_btn']}</button>
      </form>
      <div id="subList" style="margin-top:10px;font-size:13px"></div>
    </div>
  </div>
</main>
{render_enterprise_footer(lang, get_config()["latest_version"])}
<script nonce="{nonce}">
{_a11y_validation_js()}
const T = {json.dumps(t_js, ensure_ascii=False)};
const token = new URLSearchParams(location.search).get('token') || '';
const loginCard = document.getElementById('loginCard');
const portalPreview = document.getElementById('portalPreview');
const portalBody = document.getElementById('portalBody');
const cloudBody = document.getElementById('cloudBody');
const subList = document.getElementById('subList');

document.getElementById('magicLinkForm')?.addEventListener('submit', async (e) => {{
  e.preventDefault();
  const emInp = document.getElementById('portalEmail');
  const msgEl = document.getElementById('magicLinkMsg');
  const btn = document.getElementById('magicLinkBtn');
  if (!emInp.checkValidity()) {{ emInp.reportValidity(); return; }}
  btn.disabled = true;
  msgEl.style.color = '#94a3b8';
  msgEl.textContent = T.linkSending;
  try {{
    const rr = await fetch('/api/portal/request-link', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ email: emInp.value.trim() }})
    }});
    const rd = await rr.json();
    if (rr.ok && rd.ok) {{
      msgEl.style.color = '#34d399';
      msgEl.textContent = T.linkSent;
      emInp.value = '';
    }} else {{
      msgEl.style.color = '#fca5a5';
      msgEl.textContent = rd.error || T.linkErr;
    }}
  }} catch (_err) {{
    msgEl.style.color = '#fca5a5';
    msgEl.textContent = T.linkErr;
  }} finally {{
    btn.disabled = false;
  }}
}});

document.getElementById('portalLoginForm').addEventListener('submit', (e) => {{
  e.preventDefault();
  const val = document.getElementById('tokInput').value.trim();
  if (val.length < 6) return;
  location.href = '/portal?token=' + encodeURIComponent(val);
}});
document.getElementById('resendEmailBtn')?.addEventListener('click', async () => {{
  const msgEl = document.getElementById('resendMsg');
  msgEl.textContent = T.sending;
  const rr = await fetch('/api/portal/resend-email', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }}, body: JSON.stringify({{ token }}) }});
  const rd = await rr.json();
  const st = (rd.emailDelivery && rd.emailDelivery.status) || 'error';
  msgEl.textContent = st === 'sent' ? T.resent : (st === 'queued_no_provider' ? T.queued : T.errPrefix + ((rd.emailDelivery && rd.emailDelivery.error) || rd.error || st));
}});
async function loadPortalDevices() {{
  const devQuota = document.getElementById('devQuota');
  const devList = document.getElementById('devList');
  if (!devQuota || !devList || !token) return;
  try {{
    const r = await fetch('/api/portal/devices?token=' + encodeURIComponent(token));
    const d = await r.json();
    if (!d.ok) {{ devQuota.textContent = d.error || T.loadDevErr; return; }}
    devQuota.textContent = T.activeDev + d.activeDevices + ' / ' + d.maxDevices + T.seatsUsed;
    devList.replaceChildren();
    if (!d.devices || !d.devices.length) {{
      const empty = document.createElement('div');
      empty.style.color = '#94a3b8';
      empty.textContent = T.noDev;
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
      pill.textContent = dev.active ? T.active : T.revoked;
      info.append(strong, pill);
      row.appendChild(info);
      if (dev.active) {{
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'btn btn-danger btn-sm';
        btn.textContent = T.revoke;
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
  }} catch (_e) {{ devQuota.textContent = T.errLoadDev; }}
}}
document.getElementById('rotateKeyBtn')?.addEventListener('click', async () => {{
  const btn = document.getElementById('rotateKeyBtn');
  btn.disabled = true;
  btn.textContent = T.rotating;
  try {{
    const r = await fetch('/api/portal/license/rotate', {{
      method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ token }})
    }});
    const d = await r.json();
    if (d.ok && d.licenseKey) {{
      document.getElementById('pKey').textContent = d.licenseKey;
      document.getElementById('resendMsg').textContent = T.rotated;
      loadPortalDevices();
    }}
  }} finally {{
    btn.disabled = false;
    btn.textContent = T.rotateBtn;
  }}
}});
if (token) loadPortalDevices();
document.getElementById('copyKeyBtn').addEventListener('click', (e) => {{
  navigator.clipboard?.writeText(document.getElementById('pKey').textContent);
  e.currentTarget.textContent = T.copied;
}});

function renderSubs(list) {{
  subList.replaceChildren();
  if (!list.length) {{
    const sp = document.createElement('span');
    sp.style.color = '#94a3b8';
    sp.textContent = T.noSubs;
    subList.appendChild(sp);
    return;
  }}
  const hdr = document.createElement('div');
  hdr.textContent = T.used + list.length + '/25';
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
  if (!token) {{ loginCard.style.display = 'flex'; if (portalPreview) portalPreview.style.display = 'grid'; return; }}
  const r = await fetch('/api/portal?token=' + encodeURIComponent(token));
  const d = await r.json();
  if (!d.ok) {{ loginCard.style.display = 'flex'; if (portalPreview) portalPreview.style.display = 'grid'; return; }}
  loginCard.style.display = 'none';
  if (portalPreview) portalPreview.style.display = 'none';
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
      info.append(T.statusLbl, st, T.backendLbl, c1, T.ramLbl, c2);
      const links = document.createElement('div');
      links.style.margin = '12px 0';
      const a1 = document.createElement('a'); a1.href = inst.url + '/health'; a1.target = '_blank'; a1.rel = 'noreferrer'; a1.style.color = '#38bdf8'; a1.textContent = inst.url;
      const a2 = document.createElement('a'); a2.href = inst.mobileUrl; a2.target = '_blank'; a2.rel = 'noreferrer'; a2.style.color = '#34d399'; a2.textContent = inst.mobileUrl;
      links.append('API: ', a1, T.mobileLbl, a2);
      const rb = document.createElement('button');
      rb.type = 'button'; rb.className = 'btn btn-ghost btn-sm'; rb.textContent = T.restartBtn;
      rb.addEventListener('click', async () => {{
        rb.disabled = true;
        await fetch('/api/cloud/action', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }}, body: JSON.stringify({{ token, action: 'restart' }}) }});
        await loadPortal();
      }});
      cloudBody.append(info, links, rb);
    }} else {{
      const txt = document.createElement('p');
      txt.style.margin = '0 0 10px';
      txt.textContent = T.noCloud;
      const pb = document.createElement('button');
      pb.type = 'button'; pb.className = 'btn btn-primary btn-sm'; pb.textContent = T.provBtn;
      pb.addEventListener('click', async () => {{
        pb.disabled = true; pb.textContent = T.proving;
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
    alert(d.error || T.subErr);
  }} else {{
    document.getElementById('subName').value = '';
    document.getElementById('subEmail').value = '';
    await loadPortal();
  }}
}});

loadPortal();
</script></body></html>"""

def render_admin_html(nonce: str, lang: str = "en") -> str:
    es = lang == "es"
    cfg_pub = str((get_config().get("public_base_url") or "https://andromeda-os.com")).rstrip("/")
    if es:
        c = {
            "title": "Consola Admin — ANDROMEDA OS",
            "hdr": "Consola Admin",
            "logout": "Cerrar sesión",
            "gate_b": "ACCESO RESTRINGIDO",
            "gate_h": "Iniciar sesión en Admin",
            "gate_p": "Ingresa tu clave maestra de administración para gestionar clientes, licencias, instancias Cloud 24/7 y configuración comercial.",
            "key_l": "Admin Key",
            "key_ph": "Pega tu Admin Key",
            "show": "Mostrar",
            "hide": "Ocultar",
            "signin": "Entrar a la Consola Admin",
            "k_mrr": "MRR ACTIVO",
            "k_cli": "CLIENTES ACTIVOS",
            "k_cld": "INSTANCIAS CLOUD 24/7",
            "k_ver": "ÚLTIMA VERSIÓN",
            "tab_t": "Clientes &amp; Licencias",
            "tab_c": "Instancias Cloud 24/7",
            "tab_mp": "🏪 Marketplace, Developers &amp; Payouts",
            "tab_cfg": "Stripe, Hetzner &amp; Releases",
            "h_new_t": "Emitir Licencia / Crear Cliente",
            "t_name_ph": "Nombre del cliente",
            "t_email_ph": "Correo del cliente",
            "t_slug_ph": "SLUG",
            "t_btn": "Generar Licencia",
            "th_cli": "Cliente", "th_plan": "Plan", "th_st": "Estado", "th_mrr": "MRR", "th_lic": "Licencia", "th_act": "Acciones",
            "h_prov": "Provisionar Instancia Cloud 24/7",
            "c_slug_ph": "slug-cliente",
            "c_btn": "Provisionar",
            "th_slug": "Slug", "th_back": "Backend", "th_url": "URL", "th_ram": "RAM",
            "h_cfg": "Configuración Comercial y Releases (Auto-Updater)",
            "save_cfg": "Guardar Configuración",
            "empty_key": "Ingresa tu Admin Key para entrar.",
            "bad_key": "Clave inválida",
            "suspend": "Suspender", "reactivate": "Reactivar", "restart": "Reiniciar", "delete": "Eliminar",
            "no_inst": "Sin instancias provisionadas.", "saved": "Guardado ✓", "portal": "Portal",
            "signing_in": "Verificando...", "h1": "Centro de Control SaaS",
        }
    else:
        c = {
            "title": "Admin Console — ANDROMEDA OS",
            "hdr": "Admin Console",
            "logout": "Sign Out",
            "gate_b": "RESTRICTED ACCESS",
            "gate_h": "Sign In to Admin Console",
            "gate_p": "Enter your master administration key to manage customers, licenses, Cloud 24/7 instances, and billing settings.",
            "key_l": "Admin Key",
            "key_ph": "Paste your Admin Key",
            "show": "Show",
            "hide": "Hide",
            "signin": "Sign In to Admin Console",
            "k_mrr": "ACTIVE MRR",
            "k_cli": "ACTIVE CUSTOMERS",
            "k_cld": "CLOUD 24/7 INSTANCES",
            "k_ver": "LATEST RELEASE",
            "tab_t": "Customers &amp; Licenses",
            "tab_c": "Cloud 24/7 Instances",
            "tab_mp": "🏪 Marketplace, Developers &amp; Payouts",
            "tab_cfg": "Stripe, Hetzner &amp; Releases",
            "h_new_t": "Issue License / Create Customer",
            "t_name_ph": "Customer name",
            "t_email_ph": "Customer email",
            "t_slug_ph": "SLUG",
            "t_btn": "Generate License",
            "th_cli": "Customer", "th_plan": "Plan", "th_st": "Status", "th_mrr": "MRR", "th_lic": "License", "th_act": "Actions",
            "h_prov": "Provision Cloud 24/7 Instance",
            "c_slug_ph": "customer-slug",
            "c_btn": "Provision",
            "th_slug": "Slug", "th_back": "Backend", "th_url": "URL", "th_ram": "RAM",
            "h_cfg": "Commercial Config &amp; Releases (Auto-Updater)",
            "save_cfg": "Save Configuration",
            "empty_key": "Enter your Admin Key to sign in.",
            "bad_key": "Invalid Admin Key",
            "suspend": "Suspend", "reactivate": "Reactivate", "restart": "Restart", "delete": "Delete",
            "no_inst": "No provisioned instances yet.", "saved": "Saved ✓", "portal": "Portal",
            "signing_in": "Verifying...", "h1": "SaaS Control Center",
        }
    en_cls = "lang-btn active" if not es else "lang-btn"
    es_cls = "lang-btn active" if es else "lang-btn"
    js_t = {
        "emptyKey": c["empty_key"], "badKey": c["bad_key"], "suspend": c["suspend"],
        "reactivate": c["reactivate"], "restart": c["restart"], "delete": c["delete"],
        "noInst": c["no_inst"], "saved": c["saved"], "portal": c["portal"],
        "show": c["show"], "hide": c["hide"], "signin": c["signin"],
        "signingIn": c["signing_in"], "pubBase": cfg_pub,
    }
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>{c['title']}</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
<style>
{_common_css()}
.tabs{{display:flex;gap:8px;margin-bottom:18px;flex-wrap:wrap}}
.tabs button{{background:#0c1324;border:1px solid #1e293b;color:#cbd5e1;padding:9px 16px;border-radius:9px;font-weight:700;cursor:pointer}}
.tabs button.active{{border-color:#34d399;color:#34d399}}
table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{padding:9px 8px;border-bottom:1px solid #1e293b;text-align:left;vertical-align:middle}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px;margin-bottom:20px}}
.kpi b{{display:block;font-family:'Space Grotesk',sans-serif;font-size:28px;color:#34d399}}
.key-row{{display:flex;gap:8px;align-items:stretch}}
.key-row input{{flex:1;min-width:0}}
</style></head><body>
<header>
  <a class="logo" href="/">🌌 ANDROMEDA OS · {c['hdr']}</a>
  <nav aria-label="Admin">
    <div class="lang-switch" role="group" aria-label="Language">
      <a href="/?lang=en" lang="en" class="{en_cls}">EN</a>
      <a href="/?lang=es" lang="es" class="{es_cls}">ES</a>
    </div>
    <button type="button" class="btn btn-ghost btn-sm" id="adminLogoutBtn" style="display:none">{c['logout']}</button>
  </nav>
</header>
<main class="wrap">
  <section id="adminLoginGate" class="card" style="max-width:460px;margin:48px auto">
    <span class="badge">{c['gate_b']}</span>
    <h1 style="font-family:'Space Grotesk',sans-serif;margin:0;font-size:26px">🔐 {c['gate_h']}</h1>
    <p style="font-size:13.5px;color:#94a3b8;margin:0">{c['gate_p']}</p>
    <form id="adminLoginForm" novalidate style="margin-top:8px">
      <div class="field">
        <label for="akey">{c['key_l']}</label>
        <div class="key-row">
          <input id="akey" name="adminKey" type="password" autocomplete="current-password" enterkeyhint="done" required placeholder="{c['key_ph']}" />
          <button type="button" class="btn btn-ghost btn-sm" id="toggleKeyBtn" aria-pressed="false" aria-controls="akey">{c['show']}</button>
        </div>
      </div>
      <button type="submit" class="btn btn-primary" id="loadAdminBtn" style="width:100%">{c['signin']}</button>
    </form>
    <div id="adminMsg" style="font-size:13px;color:#fca5a5;min-height:18px" role="alert"></div>
  </section>

  <div id="adminWorkspace" style="display:none">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;margin-bottom:18px">
      <h1 style="font-family:'Space Grotesk',sans-serif;margin:0">{c['h1']}</h1>
      <button type="button" class="btn btn-ghost btn-sm" id="refreshAdminBtn">↻ Refresh</button>
    </div>

    <div class="kpis">
      <div class="card kpi"><span class="badge">{c['k_mrr']}</span><b id="kMrr">$0</b></div>
      <div class="card kpi"><span class="badge">{c['k_cli']}</span><b id="kClients">0</b></div>
      <div class="card kpi"><span class="badge">{c['k_cld']}</span><b id="kCloud">0</b></div>
      <div class="card kpi"><span class="badge">{c['k_ver']}</span><b id="kVer">-</b></div>
    </div>

    <div class="tabs" role="tablist">
      <button type="button" class="active js-tab" data-tab="tTenants" role="tab">{c['tab_t']}</button>
      <button type="button" class="js-tab" data-tab="tCloud" role="tab">{c['tab_c']}</button>
      <button type="button" class="js-tab" data-tab="tMarketplace" role="tab">{c['tab_mp']}</button>
      <button type="button" class="js-tab" data-tab="tConfig" role="tab">{c['tab_cfg']}</button>
    </div>

    <div id="tTenants" class="card">
      <h3 style="margin:0 0 8px">{c['h_new_t']}</h3>
      <form id="createTenantForm" style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px">
        <input id="tname" required placeholder="{c['t_name_ph']}" />
        <input id="temail" type="email" required placeholder="{c['t_email_ph']}" />
        <input id="tslug" placeholder="{c['t_slug_ph']}" />
        <select id="tplan"><option value="PRO">PRO ($29)</option><option value="CLOUD">CLOUD ($79)</option><option value="AGENCY">AGENCY ($199)</option></select>
        <button type="submit" class="btn btn-primary btn-sm">{c['t_btn']}</button>
      </form>
      <div style="overflow-x:auto">
        <table><thead><tr><th>{c['th_cli']}</th><th>{c['th_plan']}</th><th>{c['th_st']}</th><th>{c['th_mrr']}</th><th>{c['th_lic']}</th><th>{c['th_act']}</th></tr></thead><tbody id="tenantsBody"></tbody></table>
      </div>
    </div>

    <div id="tCloud" class="card" style="display:none">
      <h3 style="margin:0 0 8px">{c['h_prov']}</h3>
      <form id="provForm" style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px">
        <input id="cslug" required placeholder="{c['c_slug_ph']}" />
        <select id="cback"><option value="local-systemd">local-systemd (cgroups 1.5GB RAM)</option><option value="hetzner-api">hetzner-api (cx22 dedicated)</option></select>
        <button type="submit" class="btn btn-primary btn-sm">{c['c_btn']}</button>
      </form>
      <div style="overflow-x:auto">
        <table><thead><tr><th>{c['th_slug']}</th><th>{c['th_back']}</th><th>{c['th_url']}</th><th>{c['th_ram']}</th><th>{c['th_st']}</th><th>{c['th_act']}</th></tr></thead><tbody id="cloudBody"></tbody></table>
      </div>
    </div>

    <div id="tMarketplace" class="card" style="display:none;gap:18px">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px">
        <div>
          <span class="badge">CERTIFIED MARKETPLACE · 70/30 ECONOMY</span>
          <h3 style="margin:4px 0 0">🏪 Marketplace, Developers &amp; Payouts</h3>
        </div>
        <div id="mpAdminStatus" style="font-size:12.5px;color:#34d399"></div>
      </div>

      <div class="kpis" style="margin-bottom:4px">
        <div class="card kpi"><span class="badge">CERTIFIED ASSETS</span><b id="mpKAssets">0</b></div>
        <div class="card kpi"><span class="badge">VERIFIED DEVS</span><b id="mpKDevs">0</b></div>
        <div class="card kpi"><span class="badge">GROSS GMV</span><b id="mpKGmv">$0.00</b></div>
        <div class="card kpi"><span class="badge">PLATFORM 30% REV</span><b id="mpKPlat">$0.00</b></div>
        <div class="card kpi"><span class="badge">PENDING PAYOUTS</span><b id="mpKPay">0</b></div>
      </div>

      <div>
        <h4 style="margin:0 0 8px;color:#e2e8f0">Developers Certification Queue</h4>
        <div style="overflow-x:auto">
          <table><thead><tr><th>Handle</th><th>Name / Email</th><th>Status</th><th>Badge</th><th>Payout Method</th><th>Actions</th></tr></thead><tbody id="mpDevsBody"></tbody></table>
        </div>
      </div>

      <div>
        <h4 style="margin:0 0 8px;color:#e2e8f0">Marketplace Assets &amp; SAST Security Review</h4>
        <div style="overflow-x:auto">
          <table><thead><tr><th>Slug / Title</th><th>Developer</th><th>Type</th><th>Price</th><th>SAST</th><th>Status</th><th>Actions</th></tr></thead><tbody id="mpAssetsBody"></tbody></table>
        </div>
      </div>

      <div>
        <h4 style="margin:0 0 8px;color:#e2e8f0">Developer Payout Requests (&gt;= $50 USD)</h4>
        <div style="overflow-x:auto">
          <table><thead><tr><th>ID</th><th>Developer</th><th>Amount</th><th>Method</th><th>Destination</th><th>Status</th><th>Reference &amp; Actions</th></tr></thead><tbody id="mpPayoutsBody"></tbody></table>
        </div>
      </div>
    </div>

    <div id="tConfig" class="card" style="display:none">
      <h3 style="margin:0 0 8px">{c['h_cfg']}</h3>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px" id="cfgGrid"></div>
      <div style="margin-top:14px"><button type="button" class="btn btn-primary btn-sm" id="saveCfgBtn">{c['save_cfg']}</button> <span id="cfgMsg" style="margin-left:10px;font-size:12px;color:#34d399"></span></div>
    </div>
  </div>
</main>
<script nonce="{nonce}">
const T = {json.dumps(js_t, ensure_ascii=False)};
const akey = document.getElementById('akey');
const loginGate = document.getElementById('adminLoginGate');
const workspace = document.getElementById('adminWorkspace');
const logoutBtn = document.getElementById('adminLogoutBtn');
const loadBtn = document.getElementById('loadAdminBtn');
const toggleKeyBtn = document.getElementById('toggleKeyBtn');
const savedKey = sessionStorage.getItem('andromeda_admin_key');
if (savedKey) akey.value = savedKey;
const hdrs = () => ({{ 'Content-Type': 'application/json', 'X-Admin-Key': akey.value.trim() }});

toggleKeyBtn.addEventListener('click', () => {{
  const showing = akey.type === 'text';
  akey.type = showing ? 'password' : 'text';
  toggleKeyBtn.setAttribute('aria-pressed', String(!showing));
  toggleKeyBtn.textContent = showing ? T.show : T.hide;
}});

logoutBtn.addEventListener('click', () => {{
  sessionStorage.removeItem('andromeda_admin_key');
  akey.value = '';
  akey.type = 'password';
  toggleKeyBtn.setAttribute('aria-pressed', 'false');
  toggleKeyBtn.textContent = T.show;
  workspace.style.display = 'none';
  logoutBtn.style.display = 'none';
  loginGate.style.display = 'flex';
  document.getElementById('adminMsg').textContent = '';
}});

document.querySelectorAll('.js-tab').forEach((btn) => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('.js-tab').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    ['tTenants', 'tCloud', 'tMarketplace', 'tConfig'].forEach((id) => {{
      document.getElementById(id).style.display = id === btn.dataset.tab ? 'flex' : 'none';
    }});
    if (btn.dataset.tab === 'tMarketplace') loadMarketplaceAdmin();
  }});
}});

async function loadMarketplaceAdmin() {{
  const stEl = document.getElementById('mpAdminStatus');
  if (!stEl || !akey.value.trim()) return;
  try {{
    const r = await fetch('/api/admin/marketplace/overview', {{ headers: hdrs() }});
    const d = await r.json();
    if (!r.ok || !d.ok) return;
    const k = d.kpis || {{}};
    const fmtUsd = (c) => '$' + (Number(c || 0) / 100).toFixed(2);
    document.getElementById('mpKAssets').textContent = String(k.assetsApproved ?? k.assetsTotal ?? 0);
    document.getElementById('mpKDevs').textContent = String((Number(k.developersVerified || 0) + Number(k.developersCertified || 0)) || k.developersTotal || 0);
    document.getElementById('mpKGmv').textContent = fmtUsd(k.gmvCents ?? 0);
    document.getElementById('mpKPlat').textContent = fmtUsd(k.platformRevenueCents ?? 0);
    document.getElementById('mpKPay').textContent = String(k.payoutsOpenCount ?? 0);

    const db = document.getElementById('mpDevsBody');
    db.replaceChildren();
    (d.developers || []).forEach((dev) => {{
      const tr = document.createElement('tr');
      const td1 = document.createElement('td'); const cd = document.createElement('code'); cd.textContent = dev.handle || ''; td1.appendChild(cd);
      const td2 = document.createElement('td');
      const b = document.createElement('strong'); b.textContent = dev.displayName || dev.display_name || '';
      const br = document.createElement('br');
      const sm = document.createElement('span'); sm.style.cssText = 'color:#94a3b8;font-size:11.5px'; sm.textContent = dev.email || '';
      td2.append(b, br, sm);
      const td3 = document.createElement('td');
      const sp = document.createElement('span');
      const dst = (dev.status || 'pending').toLowerCase();
      sp.className = (dst === 'verified' || dst === 'certified') ? 'pill-ok' : (dst === 'suspended' ? 'pill-bad' : 'pill-warn');
      sp.textContent = dst;
      td3.appendChild(sp);
      const td4 = document.createElement('td'); td4.textContent = dev.badge || '';
      const td5 = document.createElement('td'); td5.textContent = (dev.payoutMethod || dev.payout_method || '-') + ' ' + (dev.payoutDestinationMasked || dev.payout_destination_masked || '');
      const td6 = document.createElement('td'); td6.style.cssText = 'display:flex;gap:5px;flex-wrap:wrap';
      [['verified', 'Approve Verified', 'btn-primary'], ['certified', 'Certify Partner', 'btn-ghost'], ['suspended', 'Suspend', 'btn-danger']].forEach(([newSt, lbl, cls]) => {{
        const btn = document.createElement('button');
        btn.type = 'button'; btn.className = 'btn btn-sm ' + cls; btn.textContent = lbl;
        btn.addEventListener('click', async () => {{
          await fetch('/api/admin/marketplace/developer-status', {{
            method: 'POST', headers: hdrs(),
            body: JSON.stringify({{ developer_id: dev.id, status: newSt, badge: newSt === 'certified' ? 'Certified Partner' : (newSt === 'verified' ? 'Verified Developer' : '') }})
          }});
          stEl.textContent = 'Updated ' + dev.handle + ' -> ' + newSt;
          await loadMarketplaceAdmin();
        }});
        td6.appendChild(btn);
      }});
      tr.append(td1, td2, td3, td4, td5, td6);
      db.appendChild(tr);
    }});

    const ab = document.getElementById('mpAssetsBody');
    ab.replaceChildren();
    (d.assets || []).forEach((a) => {{
      const tr = document.createElement('tr');
      const td1 = document.createElement('td');
      const cd = document.createElement('code'); cd.textContent = a.slug || '';
      const br = document.createElement('br');
      const tn = document.createElement('span'); tn.style.cssText = 'font-size:12px;color:#cbd5e1'; tn.textContent = a.titleEn || a.title_en || '';
      td1.append(cd, br, tn);
      const td2 = document.createElement('td'); td2.textContent = a.developerHandle || a.developer_handle || (a.developer && a.developer.handle) || String(a.developerId || a.developer_id || '');
      const td3 = document.createElement('td'); td3.textContent = a.assetType || a.asset_type || '';
      const td4 = document.createElement('td'); const pc = Number(a.priceCents ?? a.price_cents ?? 0); td4.textContent = pc > 0 ? fmtUsd(pc) : 'FREE';
      const td5 = document.createElement('td');
      const sc = Number(a.securityScore ?? a.security_score ?? 0);
      const spS = document.createElement('span'); spS.className = sc >= 80 ? 'pill-ok' : (sc >= 50 ? 'pill-warn' : 'pill-bad'); spS.textContent = sc + '/100';
      td5.appendChild(spS);
      const td6 = document.createElement('td');
      const rst = (a.reviewStatus || a.review_status || 'in_review').toLowerCase();
      const spR = document.createElement('span'); spR.className = rst === 'approved' ? 'pill-ok' : (rst === 'rejected' || rst === 'suspended' ? 'pill-bad' : 'pill-warn'); spR.textContent = rst;
      td6.appendChild(spR);
      const td7 = document.createElement('td'); td7.style.cssText = 'display:flex;gap:5px;flex-wrap:wrap';
      [['approve', 'Certify & Sign', 'btn-primary'], ['reject', 'Reject', 'btn-danger'], ['suspend', 'Suspend', 'btn-ghost']].forEach(([act, lbl, cls]) => {{
        const btn = document.createElement('button');
        btn.type = 'button'; btn.className = 'btn btn-sm ' + cls; btn.textContent = lbl;
        btn.addEventListener('click', async () => {{
          await fetch('/api/admin/marketplace/asset-review', {{
            method: 'POST', headers: hdrs(),
            body: JSON.stringify({{ asset_id: a.id, action: act, notes: 'Admin action: ' + act }})
          }});
          stEl.textContent = 'Asset ' + a.slug + ' -> ' + act;
          await loadMarketplaceAdmin();
        }});
        td7.appendChild(btn);
      }});
      tr.append(td1, td2, td3, td4, td5, td6, td7);
      ab.appendChild(tr);
    }});

    const pb = document.getElementById('mpPayoutsBody');
    pb.replaceChildren();
    const payouts = d.payouts || [];
    if (!payouts.length) {{
      const tr = document.createElement('tr'); const td = document.createElement('td');
      td.colSpan = 7; td.style.color = '#94a3b8'; td.textContent = 'No payout requests yet.';
      tr.appendChild(td); pb.appendChild(tr);
    }} else {{
      payouts.forEach((p) => {{
        const tr = document.createElement('tr');
        const td1 = document.createElement('td'); td1.textContent = '#' + p.id;
        const td2 = document.createElement('td'); td2.textContent = p.developerHandle || p.developer_handle || String(p.developerId || p.developer_id || '');
        const td3 = document.createElement('td'); td3.textContent = fmtUsd(p.amountCents ?? p.amount_cents ?? 0);
        const td4 = document.createElement('td'); td4.textContent = p.payoutMethod || p.payout_method || '';
        const td5 = document.createElement('td'); td5.textContent = p.payoutDestinationMasked || p.payout_destination_masked || '';
        const td6 = document.createElement('td');
        const pst = (p.status || 'requested').toLowerCase();
        const spP = document.createElement('span'); spP.className = pst === 'paid' ? 'pill-ok' : (pst === 'rejected' ? 'pill-bad' : 'pill-warn'); spP.textContent = pst;
        td6.appendChild(spP);
        const td7 = document.createElement('td'); td7.style.cssText = 'display:flex;gap:5px;flex-wrap:wrap;align-items:center';
        if (pst === 'requested' || pst === 'processing') {{
          const refInp = document.createElement('input'); refInp.placeholder = 'TX-REF-...'; refInp.style.cssText = 'padding:5px 8px;font-size:11.5px;width:120px';
          const paidBtn = document.createElement('button'); paidBtn.type = 'button'; paidBtn.className = 'btn btn-primary btn-sm'; paidBtn.textContent = 'Mark Paid';
          paidBtn.addEventListener('click', async () => {{
            await fetch('/api/admin/marketplace/payout-action', {{
              method: 'POST', headers: hdrs(),
              body: JSON.stringify({{ payout_id: p.id, action: 'paid', reference: refInp.value.trim() || ('TX-' + p.id), notes: 'Settled by admin' }})
            }});
            stEl.textContent = 'Payout #' + p.id + ' marked PAID';
            await loadMarketplaceAdmin();
          }});
          const rejBtn = document.createElement('button'); rejBtn.type = 'button'; rejBtn.className = 'btn btn-danger btn-sm'; rejBtn.textContent = 'Reject';
          rejBtn.addEventListener('click', async () => {{
            await fetch('/api/admin/marketplace/payout-action', {{
              method: 'POST', headers: hdrs(),
              body: JSON.stringify({{ payout_id: p.id, action: 'rejected', notes: 'Rejected by admin' }})
            }});
            stEl.textContent = 'Payout #' + p.id + ' rejected';
            await loadMarketplaceAdmin();
          }});
          td7.append(refInp, paidBtn, rejBtn);
        }} else {{
          td7.textContent = p.adminReference || p.admin_reference || p.adminNotes || p.admin_notes || '-';
        }}
        tr.append(td1, td2, td3, td4, td5, td6, td7);
        pb.appendChild(tr);
      }});
    }}
  }} catch (_e) {{}}
}}

async function loadAll() {{
  const msg = document.getElementById('adminMsg');
  msg.textContent = '';
  if (!akey.value.trim()) {{ msg.textContent = T.emptyKey; return; }}
  loadBtn.disabled = true;
  loadBtn.textContent = T.signingIn;
  try {{
    const r = await fetch('/api/admin/overview', {{ headers: hdrs() }});
    const d = await r.json();
    if (!r.ok || !d.ok) {{
      sessionStorage.removeItem('andromeda_admin_key');
      workspace.style.display = 'none';
      logoutBtn.style.display = 'none';
      loginGate.style.display = 'flex';
      msg.textContent = d.error || T.badKey;
      return;
    }}
    sessionStorage.setItem('andromeda_admin_key', akey.value.trim());
    loginGate.style.display = 'none';
    workspace.style.display = 'block';
    logoutBtn.style.display = 'inline-flex';

    document.getElementById('kMrr').textContent = '$' + d.totalMrrUsd;
    document.getElementById('kClients').textContent = String(d.activeClients);
    document.getElementById('kCloud').textContent = String(d.instances.length);
    document.getElementById('kVer').textContent = 'v' + (d.config.latest_version || '2.1.8');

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
      const plink = document.createElement('a'); plink.className = 'btn btn-ghost btn-sm'; plink.href = T.pubBase + '/portal?token=' + encodeURIComponent(t.accessToken); plink.target = '_blank'; plink.rel = 'noreferrer'; plink.textContent = T.portal;
      const sbtn = document.createElement('button');
      sbtn.type = 'button';
      sbtn.className = 'btn btn-sm ' + (t.status === 'active' ? 'btn-danger' : 'btn-primary');
      sbtn.textContent = t.status === 'active' ? T.suspend : T.reactivate;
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
      const td = document.createElement('td'); td.colSpan = 6; td.style.color = '#94a3b8'; td.textContent = T.noInst;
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
        const rb = document.createElement('button'); rb.type = 'button'; rb.className = 'btn btn-ghost btn-sm'; rb.textContent = T.restart;
        rb.addEventListener('click', async () => {{ await fetch('/api/cloud/action', {{ method: 'POST', headers: hdrs(), body: JSON.stringify({{ slug: i.slug, action: 'restart' }}) }}); await loadAll(); }});
        const db = document.createElement('button'); db.type = 'button'; db.className = 'btn btn-danger btn-sm'; db.textContent = T.delete;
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
    loadMarketplaceAdmin();
  }} finally {{
    loadBtn.disabled = false;
    loadBtn.textContent = T.signin;
  }}
}}

document.getElementById('adminLoginForm').addEventListener('submit', (e) => {{ e.preventDefault(); loadAll(); }});
document.getElementById('refreshAdminBtn').addEventListener('click', () => loadAll());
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
  document.getElementById('cfgMsg').textContent = T.saved;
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
        self.send_header("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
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

    def _send_html(
        self,
        code: int,
        html: str,
        nonce: str,
        set_lang_cookie: str | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        raw = html.encode("utf-8")
        self.send_response(code)
        self._add_security_headers(nonce=nonce, is_html=True)
        if extra_headers:
            for hk, hv in extra_headers.items():
                self.send_header(hk, hv)
        if set_lang_cookie in ("en", "es"):
            self.send_header("Set-Cookie", f"andromeda_lang={set_lang_cookie}; Path=/; Max-Age=31536000; SameSite=Lax")
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        if self.command != "HEAD":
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
        if self.command != "HEAD":
            self.wfile.write(raw)

    def _req_host(self) -> str:
        raw = (self.headers.get("X-Forwarded-Host") or self.headers.get("Host") or "").strip().lower()
        return raw.split(",")[0].strip().split(":")[0].strip()

    def _client_ip(self) -> str:
        cf_ip = (self.headers.get("CF-Connecting-IP") or "").strip()
        if cf_ip:
            return cf_ip
        xff = (self.headers.get("X-Forwarded-For") or "").strip()
        if xff:
            return xff.split(",")[0].strip()
        return str(self.client_address[0] if self.client_address else "unknown")

    def _is_admin_host(self) -> bool:
        return bool(ADMIN_HOST) and self._req_host() == ADMIN_HOST

    def _is_local_host(self) -> bool:
        return self._req_host() in ("127.0.0.1", "localhost")

    def _require_admin(self) -> bool:
        if not (self._is_admin_host() or self._is_local_host()):
            self._send_json(404, {"ok": False, "error": "Not found"})
            return False
        if not ADMIN_KEY:
            self._send_json(503, {"ok": False, "error": "Admin console not configured"})
            return False
        ip = self._client_ip()
        now = time.time()
        with _ADMIN_LOCK:
            recent = [ts for ts in _ADMIN_FAILS.get(ip, []) if now - ts < _RATE_WINDOW_SEC]
            if len(recent) >= _RATE_MAX_ATTEMPTS:
                _ADMIN_FAILS[ip] = recent
                self._send_json(429, {"ok": False, "error": "Too many failed attempts. Try again in 15 minutes."})
                return False
            provided = (self.headers.get("X-Admin-Key") or "").strip()
            if bool(provided) and hmac.compare_digest(provided, ADMIN_KEY):
                _ADMIN_FAILS.pop(ip, None)
                return True
            recent.append(now)
            _ADMIN_FAILS[ip] = recent
        self._send_json(401, {"ok": False, "error": "Invalid Admin Key"})
        return False

    def _check_admin(self) -> bool:
        if not (self._is_admin_host() or self._is_local_host()) or not ADMIN_KEY:
            return False
        provided = (self.headers.get("X-Admin-Key") or "").strip()
        return bool(provided) and hmac.compare_digest(provided, ADMIN_KEY)

    def _tenant_by_token(self, token: str) -> sqlite3.Row | None:
        tok = (token or "").strip()
        if not tok:
            return None
        with _db() as conn:
            return conn.execute("SELECT * FROM tenants WHERE access_token = ?", (tok,)).fetchone()

    def _extract_creator_token(
        self,
        qs: dict[str, list[str]] | None = None,
        body: dict[str, Any] | None = None,
    ) -> str:
        tok = (self.headers.get("X-Creator-Token") or "").strip()
        if tok:
            return tok
        auth = (self.headers.get("Authorization") or "").strip()
        if auth.lower().startswith("bearer "):
            return auth[7:].strip()
        if qs:
            qtok = ((qs.get("token") or qs.get("creator_token") or [""])[0] or "").strip()
            if qtok:
                return qtok
        if body:
            btok = str(body.get("token") or body.get("creatorToken") or body.get("creator_token") or "").strip()
            if btok:
                return btok
        return ""

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self._add_cors_if_allowed()
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Admin-Key, Authorization, X-Creator-Token")
        self.end_headers()

    def do_HEAD(self) -> None:  # noqa: N802
        self.do_GET()

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/api/health":
            self._send_json(200, {"ok": True, "service": "andromeda-web-saas", "version": get_config().get("latest_version", "2.0.0")})
            return
        if path == "/api/plans":
            p_lang, _ = _resolve_lang(qs, self.headers.get("Cookie", ""))
            self._send_json(
                200,
                {"ok": True, "lang": p_lang, "plans": PLANS_ES if p_lang == "es" else PLANS_EN, "marketplace": get_marketplace_items()},
                allow_cors=True,
            )
            return
        if path == "/api/marketplace":
            self._send_json(200, {"ok": True, "items": get_marketplace_items()}, allow_cors=True)
            return
        if path == "/.well-known/andromeda-marketplace.json":
            wk = mp_engine.build_a2a_well_known(_public_base_url(self.headers.get("Host", "")))
            self._send_json(200, wk, allow_cors=True)
            return
        if path == "/api/marketplace/catalog":
            items = mp_engine.list_public_catalog(
                asset_type=(qs.get("type") or qs.get("asset_type") or [""])[0],
                category=(qs.get("category") or [""])[0],
                pricing=(qs.get("pricing") or [""])[0],
                q=(qs.get("q") or [""])[0],
                dev_handle=(qs.get("developer") or qs.get("dev_handle") or qs.get("handle") or [""])[0],
                sort=(qs.get("sort") or ["featured"])[0],
                buyer_email=(qs.get("email") or qs.get("buyer_email") or [""])[0],
                license_key=(qs.get("license_key") or qs.get("licenseKey") or [""])[0],
                db_path=DB_PATH,
            )
            self._send_json(200, {"ok": True, "count": len(items), "items": items, "assets": items}, allow_cors=True)
            return
        if path.startswith("/api/marketplace/asset/"):
            slug = urllib.parse.unquote(path[len("/api/marketplace/asset/"):]).strip("/")
            asset = mp_engine.get_public_asset(
                slug,
                buyer_email=(qs.get("email") or qs.get("buyer_email") or [""])[0],
                license_key=(qs.get("license_key") or qs.get("licenseKey") or [""])[0],
                db_path=DB_PATH,
            )
            if not asset:
                self._send_json(404, {"ok": False, "error": "Marketplace asset not found"})
                return
            card = mp_engine.build_a2a_agent_card(_public_base_url(self.headers.get("Host", "")), slug)
            self._send_json(200, {"ok": True, "asset": asset, "a2aCard": card, **asset}, allow_cors=True)
            return
        if path == "/api/marketplace/a2a/discover":
            filters = {
                "asset_type": (qs.get("type") or qs.get("asset_type") or [""])[0],
                "category": (qs.get("category") or [""])[0],
                "pricing": (qs.get("pricing") or [""])[0],
                "q": (qs.get("q") or [""])[0],
                "capability": (qs.get("capability") or [""])[0],
                "sort": (qs.get("sort") or ["featured"])[0],
            }
            if qs.get("max_price_cents"):
                filters["max_price_cents"] = (qs.get("max_price_cents") or [""])[0]
            disc = mp_engine.build_a2a_discover(_public_base_url(self.headers.get("Host", "")), filters)
            self._send_json(200, {"ok": True, **disc}, allow_cors=True)
            return
        if path.startswith("/api/marketplace/a2a/agent-card/"):
            slug = urllib.parse.unquote(path[len("/api/marketplace/a2a/agent-card/"):]).strip("/")
            card = mp_engine.build_a2a_agent_card(_public_base_url(self.headers.get("Host", "")), slug)
            if not card:
                self._send_json(404, {"ok": False, "error": "Agent card not found"})
                return
            self._send_json(200, {"ok": True, **card}, allow_cors=True)
            return
        if path == "/api/marketplace/entitlements":
            em = (qs.get("email") or qs.get("buyer_email") or [""])[0]
            lkey = (qs.get("license_key") or qs.get("licenseKey") or [""])[0]
            sid = (qs.get("session_id") or qs.get("sessionId") or [""])[0]
            if sid:
                _resolve_marketplace_stripe_session(sid)
            ents = mp_engine.get_buyer_entitlements(buyer_email=em, license_key=lkey, session_id=sid, db_path=DB_PATH)
            self._send_json(200, {"ok": True, "count": len(ents), "entitlements": ents}, allow_cors=True)
            return
        if path.startswith("/api/marketplace/download/"):
            slug = urllib.parse.unquote(path[len("/api/marketplace/download/"):]).strip("/")
            dl_tok = (qs.get("download_token") or qs.get("token") or [self.headers.get("X-Download-Token", "")])[0]
            em = (qs.get("email") or qs.get("buyer_email") or [""])[0]
            lkey = (qs.get("license_key") or qs.get("licenseKey") or [self.headers.get("X-License-Key", "")])[0]
            res = mp_engine.get_authorized_download_bundle(
                slug,
                download_token=dl_tok,
                buyer_email=em,
                license_key=lkey,
                db_path=DB_PATH,
            )
            code = int(res.get("statusCode") or (200 if res.get("ok") else 403))
            if code == 403 and "checkoutPageUrl" not in res:
                res["checkoutPageUrl"] = f"{_public_base_url(self.headers.get('Host', ''))}/marketplace/{urllib.parse.quote(slug)}"
            self._send_json(code, res, allow_cors=True)
            return
        if path == "/api/creator/me":
            tok = self._extract_creator_token(qs=qs)
            dev = mp_engine.get_developer_by_token(tok, db_path=DB_PATH)
            if not dev:
                self._send_json(401, {"ok": False, "error": "Invalid or missing creator token"})
                return
            wallet = mp_engine.get_developer_wallet(dev["id"], db_path=DB_PATH)
            self._send_json(200, {"ok": True, "developer": dev, "assets": dev.get("assets") or [], "wallet": wallet})
            return
        if path == "/api/creator/wallet":
            tok = self._extract_creator_token(qs=qs)
            dev = mp_engine.get_developer_by_token(tok, db_path=DB_PATH)
            if not dev:
                self._send_json(401, {"ok": False, "error": "Invalid or missing creator token"})
                return
            wallet = mp_engine.get_developer_wallet(dev["id"], db_path=DB_PATH)
            self._send_json(200, {"ok": True, **wallet, "wallet": wallet})
            return
        if path == "/api/admin/marketplace/overview":
            if not self._require_admin():
                return
            self._send_json(
                200,
                {
                    "ok": True,
                    "kpis": mp_engine.get_marketplace_admin_kpis(db_path=DB_PATH),
                    "developers": mp_engine.admin_list_developers(db_path=DB_PATH),
                    "assets": mp_engine.admin_list_assets(db_path=DB_PATH),
                    "payouts": mp_engine.admin_list_payouts(db_path=DB_PATH),
                },
            )
            return
        if path == "/api/releases/latest":
            cfg = get_config()
            self._send_json(
                200,
                {
                    "ok": True,
                    "version": cfg.get("latest_version", "2.0.0"),
                    "releaseNotes": cfg.get("release_notes", ""),
                    "downloadUrl": f"{cfg.get('public_base_url', 'https://andromeda-os.com').rstrip('/')}/download",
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
            if not self._require_admin():
                return
            self._send_json(200, {"ok": True, "emails": list_outbox_emails(DB_PATH, 50)})
            return
        if path == "/api/admin/cloud/runtime":
            if not self._require_admin():
                return
            self._send_json(200, get_cloud_runtime_capabilities())
            return
        if path == "/api/cloud/instances":
            if not self._require_admin():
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
            if not self._require_admin():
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
        lang, set_lang_cookie = _resolve_lang(qs, self.headers.get("Cookie", ""))
        if self._is_admin_host():
            if path in ("/", "/admin", "/admin/"):
                self._send_html(
                    200,
                    render_admin_html(nonce, lang=lang),
                    nonce,
                    set_lang_cookie=set_lang_cookie,
                    extra_headers={"X-Robots-Tag": "noindex, nofollow"},
                )
                return
            if path.startswith(("/download", "/portal", "/marketplace", "/dev/", "/creator")) or path in ENTERPRISE_PAGE_SLUGS:
                pub_base = str((get_config().get("public_base_url") or "https://andromeda-os.com")).rstrip("/")
                dest = f"{pub_base}{path}" + (f"?{parsed.query}" if parsed.query else "")
                self.send_response(302)
                self.send_header("Location", dest)
                self.end_headers()
                return
            self._send_json(404, {"ok": False, "error": "Not found"})
            return

        if path == "/admin" or path.startswith("/admin/"):
            self._send_json(404, {"ok": False, "error": "Not found"})
            return
        if path in ("/marketplace", "/marketplace/"):
            ver_now = get_config().get("latest_version", "2.1.8")
            base_pub = _public_base_url(self.headers.get("Host", ""))
            cat_items = mp_engine.list_public_catalog(sort="featured", db_path=DB_PATH)
            hdr_html = _header(active="marketplace", lang=lang, current_path="/marketplace")
            self._send_html(
                200,
                render_marketplace_store_html(
                    nonce=nonce,
                    lang=lang,
                    ver=ver_now,
                    common_css=_common_css(),
                    header_html=hdr_html,
                    a11y_js=_a11y_validation_js(),
                    base_url=base_pub,
                    catalog_items=cat_items,
                ),
                nonce,
                set_lang_cookie=set_lang_cookie,
            )
            return
        if path.startswith("/marketplace/"):
            slug = urllib.parse.unquote(path[len("/marketplace/"):]).strip("/")
            ver_now = get_config().get("latest_version", "2.1.8")
            base_pub = _public_base_url(self.headers.get("Host", ""))
            hdr_html = _header(active="marketplace", lang=lang, current_path=f"/marketplace/{slug}")
            asset = mp_engine.get_public_asset(slug, db_path=DB_PATH)
            if not asset:
                self._send_html(
                    404,
                    render_marketplace_404_html(
                        nonce=nonce, lang=lang, ver=ver_now, common_css=_common_css(),
                        header_html=hdr_html, a11y_js=_a11y_validation_js(), base_url=base_pub, kind="asset"
                    ),
                    nonce,
                    set_lang_cookie=set_lang_cookie,
                )
                return
            purch_q = (qs.get("purchase") or [""])[0].strip().lower()
            sess_q = (qs.get("session_id") or [""])[0].strip()
            fulfilled_tok = _resolve_marketplace_stripe_session(sess_q) if (purch_q == "success" and sess_q) else ""
            a2a_card = mp_engine.build_a2a_agent_card(base_pub, slug)
            self._send_html(
                200,
                render_marketplace_asset_html(
                    nonce=nonce,
                    lang=lang,
                    ver=ver_now,
                    common_css=_common_css(),
                    header_html=hdr_html,
                    a11y_js=_a11y_validation_js(),
                    base_url=base_pub,
                    asset=asset,
                    a2a_card=a2a_card,
                    purchase_status=purch_q,
                    session_id=sess_q,
                    fulfilled_token=fulfilled_tok,
                ),
                nonce,
                set_lang_cookie=set_lang_cookie,
            )
            return
        if path.startswith("/dev/"):
            handle = urllib.parse.unquote(path[len("/dev/"):]).strip("/")
            ver_now = get_config().get("latest_version", "2.1.8")
            base_pub = _public_base_url(self.headers.get("Host", ""))
            hdr_html = _header(active="marketplace", lang=lang, current_path=f"/dev/{handle}")
            dev = mp_engine.get_developer_by_handle(handle, db_path=DB_PATH)
            if not dev or str(dev.get("status") or "").lower() == "suspended":
                self._send_html(
                    404,
                    render_marketplace_404_html(
                        nonce=nonce, lang=lang, ver=ver_now, common_css=_common_css(),
                        header_html=hdr_html, a11y_js=_a11y_validation_js(), base_url=base_pub, kind="developer"
                    ),
                    nonce,
                    set_lang_cookie=set_lang_cookie,
                )
                return
            self._send_html(
                200,
                render_developer_profile_html(
                    nonce=nonce,
                    lang=lang,
                    ver=ver_now,
                    common_css=_common_css(),
                    header_html=hdr_html,
                    a11y_js=_a11y_validation_js(),
                    base_url=base_pub,
                    developer=dev,
                    assets=dev.get("assets") or [],
                ),
                nonce,
                set_lang_cookie=set_lang_cookie,
            )
            return
        if path in ("/creator", "/creator/"):
            ver_now = get_config().get("latest_version", "2.1.8")
            base_pub = _public_base_url(self.headers.get("Host", ""))
            tok_q = (qs.get("token") or [""])[0].strip()
            hdr_html = _header(active="marketplace", lang=lang, current_path="/creator")
            self._send_html(
                200,
                render_creator_portal_html(
                    nonce=nonce,
                    lang=lang,
                    ver=ver_now,
                    common_css=_common_css(),
                    header_html=hdr_html,
                    a11y_js=_a11y_validation_js(),
                    base_url=base_pub,
                    initial_token=tok_q,
                ),
                nonce,
                set_lang_cookie=set_lang_cookie,
            )
            return
        if path.startswith("/download"):
            self._send_html(200, render_download_html(nonce, lang=lang), nonce, set_lang_cookie=set_lang_cookie)
            return
        if path.startswith("/portal"):
            tok_q = (qs.get("token") or [""])[0]
            sess_q = (qs.get("session_id") or [""])[0]
            if not tok_q and sess_q:
                resolved_tok = _resolve_stripe_session_token(sess_q)
                if resolved_tok:
                    self.send_response(302)
                    self.send_header("Location", f"/portal?token={urllib.parse.quote(resolved_tok)}")
                    self.end_headers()
                    return
            self._send_html(200, render_portal_html(nonce, lang=lang, token_param=tok_q), nonce, set_lang_cookie=set_lang_cookie)
            return
        if path in ENTERPRISE_PAGE_SLUGS:
            ver_now = get_config().get("latest_version", "2.1.8")
            hdr_html = _header(active="", lang=lang, current_path=path)
            self._send_html(
                200,
                render_enterprise_page(path, nonce, lang, ver_now, _common_css(), hdr_html, _a11y_validation_js()),
                nonce,
                set_lang_cookie=set_lang_cookie,
            )
            return
        self._send_html(200, render_landing_html(nonce, lang=lang), nonce, set_lang_cookie=set_lang_cookie)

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
            http_code = 403 if (vres.get("seatLimitReached") or vres.get("revoked") or (vres.get("status") and vres.get("status") != "active")) else (401 if not vres.get("valid") else 200)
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
                wake_tenant(inst["slug"])
                with _db() as conn:
                    conn.execute("UPDATE cloud_instances SET status='online' WHERE slug=?", (inst["slug"],))
            touch_tenant_activity(inst["slug"])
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
            if not self._require_admin():
                return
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
            if plan not in ("PRO", "CLOUD", "AGENCY"):
                self._send_json(400, {"ok": False, "error": f"Invalid plan: {plan}"})
                return
            cfg_co = get_config()
            if cfg_co.get("stripe_secret_key", "").strip():
                stripe_res = _create_stripe_checkout(name, email, plan, self.headers.get("Host", ""))
                if stripe_res and stripe_res.get("ok"):
                    self._send_json(200, stripe_res)
                    return
                self._send_json(502, stripe_res or {"ok": False, "error": f"Stripe price not configured for {plan}"})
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
                if str(meta.get("kind") or "").strip() == "marketplace_asset":
                    mp_res = _fulfill_marketplace_order_and_emails(obj)
                    code = int(mp_res.get("statusCode") or (200 if mp_res.get("ok") else 400))
                    self._send_json(
                        code,
                        {"ok": bool(mp_res.get("ok")), "handled": ev_type, "kind": "marketplace_asset", **mp_res},
                    )
                    return
                res = _provision_paid_stripe_checkout(obj)
                provision_res = res.get("cloudProvision")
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
            if ev_type in ("charge.refunded", "charge.dispute.created"):
                p_intent = str(obj.get("payment_intent") or "").strip()
                meta = obj.get("metadata") or {}
                s_id = str(meta.get("stripe_session_id") or obj.get("checkout_session") or "").strip()
                ref_res = mp_engine.record_marketplace_refund(
                    stripe_payment_intent=p_intent or None,
                    stripe_session_id=s_id or None,
                    reason="disputed" if "dispute" in ev_type else "refunded",
                    db_path=DB_PATH,
                )
                self._send_json(200, {"ok": True, "handled": ev_type, "refund": ref_res})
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
            if not is_admin and target_slug != str(tenant_row["slug"]).strip().lower():
                self._send_json(403, {"ok": False, "error": "No autorizado para gestionar otro tenant"})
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
            if not slug:
                self._send_json(400, {"ok": False, "error": "slug requerido"})
                return
            if not is_admin and slug != str(tenant_row["slug"]).strip().lower():
                self._send_json(403, {"ok": False, "error": "No autorizado para gestionar otro tenant"})
                return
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
                base_slug = "".join(c for c in c_name.upper() if c.isalnum())[:10] or f"SUB{cnt+1}"
                sub_slug = base_slug
                while conn.execute("SELECT 1 FROM agency_sub_licenses WHERE sub_slug = ?", (sub_slug,)).fetchone():
                    sub_slug = (base_slug[:6] or "SUB") + secrets.token_hex(2).upper()
                lic = issue_license("CLIENT", sub_slug)
                conn.execute(
                    """
                    INSERT INTO agency_sub_licenses (agency_slug, client_name, client_email, sub_slug, license_key, status, created_at)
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
            if not self._require_admin():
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
            if not self._require_admin():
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
            if not self._require_admin():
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

        if path == "/api/contact":
            ip = self._client_ip()
            now_ts = time.time()
            with _CONTACT_RL_LOCK:
                hist = [t for t in _CONTACT_RL.get(ip, []) if now_ts - t < 900]
                if len(hist) >= 5:
                    self._send_json(429, {"ok": False, "error": "Too many inquiries. Please try again later."})
                    return
                hist.append(now_ts)
                _CONTACT_RL[ip] = hist
            c_name = str(body.get("name") or "").strip()[:120]
            c_email = str(body.get("email") or "").strip()[:160]
            c_topic = str(body.get("topic") or "support").strip()[:40]
            c_msg = str(body.get("message") or "").strip()[:2000]
            if len(c_name) < 2 or "@" not in c_email or "." not in c_email.split("@", 1)[-1] or len(c_msg) < 10:
                self._send_json(400, {"ok": False, "error": "Invalid name, email, or message (min 10 chars)."})
                return
            with _db() as conn:
                cur = conn.execute(
                    "INSERT INTO contact_inquiries(name, email, topic, message, ip, created_at) VALUES (?,?,?,?,?,?)",
                    (c_name, c_email, c_topic, c_msg, ip, _now_iso()),
                )
                inq_id = cur.lastrowid
            self._send_json(200, {"ok": True, "inquiryId": inq_id})
            return

        if path in ("/api/portal/request-link", "/api/portal/magic-link"):
            em = str(body.get("email") or "").strip().lower()
            if not _SIMPLE_EMAIL_RE.match(em):
                self._send_json(400, {"ok": False, "error": "Enter a valid email address."})
                return
            ip = self._client_ip()
            now = time.time()
            with _PORTAL_REQ_LOCK:
                recent = [ts for ts in _PORTAL_LINK_REQS.get(ip, []) if now - ts < _RATE_WINDOW_SEC]
                if len(recent) >= _RATE_MAX_ATTEMPTS:
                    _PORTAL_LINK_REQS[ip] = recent
                    self._send_json(429, {"ok": False, "error": "Too many requests. Please wait 15 minutes and try again."})
                    return
                recent.append(now)
                _PORTAL_LINK_REQS[ip] = recent
            with _db() as conn:
                t_row = conn.execute(
                    "SELECT name, email, plan, access_token FROM tenants WHERE LOWER(email) = ? AND status = 'active' ORDER BY id DESC LIMIT 1",
                    (em,),
                ).fetchone()
            if t_row:
                cfg_now = get_config()
                base_pub = str(cfg_now.get("public_base_url") or "https://andromeda-os.com").rstrip("/")
                portal_full = f"{base_pub}/portal?token={t_row['access_token']}"
                try:
                    send_portal_access_email(
                        db_path=DB_PATH,
                        cfg=cfg_now,
                        to_email=str(t_row["email"]),
                        name=str(t_row["name"]),
                        plan=str(t_row["plan"]),
                        portal_url=portal_full,
                    )
                except Exception:
                    pass
            # Always return identical generic 200 to prevent account enumeration
            self._send_json(
                200,
                {"ok": True, "message": "If an active subscription matches that email, we have sent your personal portal link."},
            )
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
                DB_PATH, cfg_now, t["name"], t["email"], plan, new_key, f"{base_pub}/portal?token={t['access_token']}",
                is_sub_license=False, email_kind="rotated"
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
                DB_PATH, cfg_now, t["name"], t["email"], t["plan"], t["license_key"], portal_full,
                is_sub_license=False, email_kind="resend"
            )
            self._send_json(200, {"ok": em_res.get("ok", False), "emailDelivery": em_res})
            return

        if path == "/api/admin/cloud/sleep-idle":
            if not self._require_admin():
                return
            idle_min = float(body.get("idleMinutes", 30.0) or 30.0)
            sl_res = pause_idle_tenants(idle_minutes=idle_min)
            if sl_res.get("slept"):
                with _db() as conn:
                    for s_slug in sl_res["slept"]:
                        conn.execute("UPDATE cloud_instances SET status='sleeping' WHERE slug=?", (s_slug,))
            self._send_json(200, sl_res)
            return
        if path == "/api/admin/cloud/wake":
            if not self._require_admin():
                return
            w_slug = str(body.get("slug") or "").strip().lower()
            if not w_slug:
                self._send_json(400, {"ok": False, "error": "slug required"})
                return
            wk_res = wake_tenant(w_slug)
            if wk_res.get("ok"):
                with _db() as conn:
                    conn.execute("UPDATE cloud_instances SET status='online' WHERE slug=?", (w_slug,))
            self._send_json(200 if wk_res.get("ok") else 404, wk_res)
            return
        if path == "/api/admin/email/test":
            if not self._require_admin():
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

        if path == "/api/marketplace/checkout":
            slug = str(body.get("slug") or body.get("assetSlug") or "").strip().lower()
            buyer_email = str(body.get("buyer_email") or body.get("buyerEmail") or body.get("email") or "").strip().lower()
            buyer_name = str(body.get("buyer_name") or body.get("buyerName") or body.get("name") or "ANDROMEDA Buyer").strip()
            buyer_lic = str(body.get("buyer_license_key") or body.get("buyerLicenseKey") or body.get("license_key") or body.get("licenseKey") or "").strip()
            if not slug or not _SIMPLE_EMAIL_RE.match(buyer_email):
                self._send_json(400, {"ok": False, "error": "Valid slug and buyer_email are required."})
                return
            asset = mp_engine.get_public_asset(slug, db_path=DB_PATH)
            if not asset or int(asset.get("priceCents") or 0) <= 0:
                self._send_json(400, {"ok": False, "error": "Asset not found, not approved, or is free (no checkout required)."})
                return
            co_res = _create_marketplace_stripe_checkout(asset, buyer_name, buyer_email, buyer_lic, self.headers.get("Host", ""))
            self._send_json(int(co_res.get("statusCode") or (200 if co_res.get("ok") else 400)), co_res, allow_cors=True)
            return

        if path == "/api/marketplace/reviews":
            slug = str(body.get("slug") or "").strip().lower()
            buyer_email = str(body.get("buyer_email") or body.get("buyerEmail") or body.get("email") or "").strip().lower()
            reviewer_name = str(body.get("reviewer_name") or body.get("reviewerName") or body.get("name") or "").strip()
            try:
                rating = int(body.get("rating") or 0)
            except Exception:
                rating = 0
            comment = str(body.get("comment") or "").strip()
            res = mp_engine.add_asset_review(slug, buyer_email, reviewer_name, rating, comment, db_path=DB_PATH)
            self._send_json(int(res.get("statusCode") or (200 if res.get("ok") else 400)), res, allow_cors=True)
            return

        if path == "/api/creator/register":
            res = mp_engine.register_developer(
                handle=str(body.get("handle") or ""),
                email=str(body.get("email") or ""),
                display_name=str(body.get("display_name") or body.get("displayName") or body.get("name") or ""),
                bio=str(body.get("bio") or ""),
                website=str(body.get("website") or ""),
                github_url=str(body.get("github_url") or body.get("githubUrl") or ""),
                country=str(body.get("country") or ""),
                tax_name=str(body.get("tax_name") or body.get("taxName") or ""),
                payout_method=str(body.get("payout_method") or body.get("payoutMethod") or "paypal"),
                payout_destination=str(body.get("payout_destination") or body.get("payoutDestination") or body.get("destination") or ""),
                db_path=DB_PATH,
            )
            if res.get("ok") and res.get("creatorToken"):
                dev = res.get("developer") or {}
                em = str(dev.get("email") or body.get("email") or "").strip()
                if "@" in em:
                    cfg_now = get_config()
                    base_pub = _public_base_url(self.headers.get("Host", ""))
                    c_url = f"{base_pub}/creator?token={urllib.parse.quote(str(res['creatorToken']))}"
                    _send_marketplace_email(
                        cfg=cfg_now,
                        to_email=em,
                        subject="Welcome to ANDROMEDA OS Certified Developer Program (70/30)",
                        headline="Your Developer Application is Received",
                        body_html=(
                            f"<p>Hi <strong>{html_lib.escape(str(dev.get('displayName') or dev.get('handle') or 'Developer'))}</strong>, "
                            f"your profile <code>/dev/{html_lib.escape(str(dev.get('handle') or ''))}</code> is currently in <strong>Pending Review</strong>.</p>"
                            f"<p>Access your Creator Portal anytime: <a href='{html_lib.escape(c_url)}' style='color:#34d399;'>Open Creator Portal &rarr;</a></p>"
                        ),
                        text_body=f"Welcome to ANDROMEDA Certified Developers!\nCreator Portal: {c_url}\n",
                        ref_tag=str(dev.get("handle") or ""),
                        plan_tag="MP_CREATOR",
                    )
            self._send_json(int(res.get("statusCode") or (200 if res.get("ok") else 400)), res)
            return

        if path == "/api/creator/magic-link":
            em = str(body.get("email") or "").strip().lower()
            if not _SIMPLE_EMAIL_RE.match(em):
                self._send_json(400, {"ok": False, "error": "Enter a valid email address."})
                return
            ip = self._client_ip()
            now_ts = time.time()
            with _PORTAL_REQ_LOCK:
                recent = [ts for ts in _PORTAL_LINK_REQS.get(f"cr:{ip}", []) if now_ts - ts < _RATE_WINDOW_SEC]
                if len(recent) >= _RATE_MAX_ATTEMPTS:
                    _PORTAL_LINK_REQS[f"cr:{ip}"] = recent
                    self._send_json(429, {"ok": False, "error": "Too many requests. Please wait 15 minutes and try again."})
                    return
                recent.append(now_ts)
                _PORTAL_LINK_REQS[f"cr:{ip}"] = recent
            tok_res = mp_engine.issue_creator_token(em, db_path=DB_PATH)
            if tok_res.get("found") and tok_res.get("creatorToken"):
                dev = tok_res.get("developer") or {}
                cfg_now = get_config()
                base_pub = _public_base_url(self.headers.get("Host", ""))
                c_url = f"{base_pub}/creator?token={urllib.parse.quote(str(tok_res['creatorToken']))}"
                _send_marketplace_email(
                    cfg=cfg_now,
                    to_email=em,
                    subject="Your ANDROMEDA OS Creator Portal Magic Sign-In Link",
                    headline="Sign In to Your Creator Portal",
                    body_html=(
                        f"<p>Hi <strong>{html_lib.escape(str(dev.get('displayName') or 'Developer'))}</strong>, use your personal link below to open your 70/30 Creator Portal:</p>"
                        f"<p><a href='{html_lib.escape(c_url)}' style='display:inline-block;background:#34d399;color:#031016;font-weight:700;padding:11px 20px;border-radius:10px;text-decoration:none;'>Open Creator Portal &rarr;</a></p>"
                    ),
                    text_body=f"Sign in to ANDROMEDA Creator Portal: {c_url}\n",
                    ref_tag=str(dev.get("handle") or ""),
                    plan_tag="MP_MAGIC",
                )
            self._send_json(200, {"ok": True, "message": "If a developer account matches that email, we have sent your personal Creator Portal link."})
            return

        if path == "/api/creator/payout-settings":
            tok = self._extract_creator_token(body=body)
            dev = mp_engine.get_developer_by_token(tok, db_path=DB_PATH)
            if not dev:
                self._send_json(401, {"ok": False, "error": "Invalid or missing creator token"})
                return
            res = mp_engine.update_developer_payout(
                dev_id=dev["id"],
                payout_method=str(body.get("payout_method") or body.get("payoutMethod") or ""),
                destination=str(body.get("destination") or body.get("payout_destination") or body.get("payoutDestination") or ""),
                tax_name=body.get("tax_name") if "tax_name" in body else body.get("taxName"),
                country=body.get("country"),
                bio=body.get("bio"),
                website=body.get("website"),
                github_url=body.get("github_url") if "github_url" in body else body.get("githubUrl"),
                db_path=DB_PATH,
            )
            self._send_json(int(res.get("statusCode") or (200 if res.get("ok") else 400)), res)
            return

        if path == "/api/creator/assets":
            tok = self._extract_creator_token(body=body)
            dev = mp_engine.get_developer_by_token(tok, db_path=DB_PATH)
            if not dev:
                self._send_json(401, {"ok": False, "error": "Invalid or missing creator token"})
                return
            if str(dev.get("status") or "").lower() not in ("verified", "certified"):
                self._send_json(
                    403,
                    {
                        "ok": False,
                        "error": "Developer account must be verified or certified before submitting assets.",
                        "developerStatus": dev.get("status"),
                    },
                )
                return
            res = mp_engine.submit_developer_asset(dev["id"], body, db_path=DB_PATH)
            self._send_json(int(res.get("statusCode") or (200 if res.get("ok") else 400)), res)
            return

        if path == "/api/creator/payouts/request":
            tok = self._extract_creator_token(body=body)
            dev = mp_engine.get_developer_by_token(tok, db_path=DB_PATH)
            if not dev:
                self._send_json(401, {"ok": False, "error": "Invalid or missing creator token"})
                return
            raw_cents = body.get("amount_cents") if "amount_cents" in body else body.get("amountCents")
            if raw_cents is None and ("amount_usd" in body or "amountUsd" in body):
                try:
                    raw_cents = round(float(body.get("amount_usd") or body.get("amountUsd") or 0) * 100)
                except Exception:
                    raw_cents = 0
            try:
                amount_cents = int(raw_cents or 0)
            except Exception:
                amount_cents = 0
            method = str(body.get("payout_method") or body.get("payoutMethod") or dev.get("payoutMethod") or "").strip().lower()
            dest = str(body.get("destination") or body.get("payout_destination") or body.get("payoutDestination") or "").strip()
            res = mp_engine.request_developer_payout(dev["id"], amount_cents, method, destination=dest, db_path=DB_PATH)
            self._send_json(int(res.get("statusCode") or (200 if res.get("ok") else 400)), res)
            return

        if path == "/api/admin/marketplace/developer-status":
            if not self._require_admin():
                return
            target = body.get("developer_id") or body.get("developerId") or body.get("id") or body.get("handle") or ""
            status = str(body.get("status") or "").strip().lower()
            badge = str(body.get("badge") or "").strip()
            res = mp_engine.admin_set_developer_status(target, status, badge=badge, db_path=DB_PATH)
            self._send_json(int(res.get("statusCode") or (200 if res.get("ok") else 400)), res)
            return

        if path == "/api/admin/marketplace/asset-review":
            if not self._require_admin():
                return
            target = body.get("asset_id") or body.get("assetId") or body.get("id") or body.get("slug") or ""
            action = str(body.get("action") or "").strip().lower()
            notes = str(body.get("notes") or body.get("review_notes") or body.get("reviewNotes") or "").strip()
            featured = body.get("featured") if "featured" in body else None
            badge = body.get("badge") if "badge" in body else None
            res = mp_engine.admin_review_asset(target, action, notes=notes, featured=featured, badge=badge, db_path=DB_PATH)
            self._send_json(int(res.get("statusCode") or (200 if res.get("ok") else 400)), res)
            return

        if path == "/api/admin/marketplace/payout-action":
            if not self._require_admin():
                return
            try:
                payout_id = int(body.get("payout_id") or body.get("payoutId") or body.get("id") or 0)
            except Exception:
                payout_id = 0
            action = str(body.get("action") or "").strip().lower()
            ref = str(body.get("reference") or body.get("admin_reference") or body.get("adminReference") or "").strip()
            notes = str(body.get("notes") or body.get("admin_notes") or body.get("adminNotes") or "").strip()
            res = mp_engine.admin_process_payout(payout_id, action, reference=ref, notes=notes, db_path=DB_PATH)
            if res.get("ok") and action == "paid":
                dev_email = str(res.get("developerEmail") or "").strip()
                dev_name = str(res.get("developerName") or "Creator").strip()
                payout = res.get("payout") or {}
                if "@" in dev_email:
                    amt_usd = int(payout.get("amountCents") or 0) / 100.0
                    p_meth = str(payout.get("payoutMethod") or "")
                    p_dest = str(payout.get("payoutDestinationMasked") or "")
                    p_ref = str(payout.get("adminReference") or ref)
                    res["emailDelivery"] = _send_marketplace_email(
                        cfg=get_config(),
                        to_email=dev_email,
                        subject=f"Payout Sent (${amt_usd:.2f} USD) — ANDROMEDA Creator Wallet",
                        headline="Your Marketplace Payout Has Been Sent",
                        body_html=(
                            f"<p>Hi <strong>{html_lib.escape(dev_name)}</strong>, your creator payout of <strong style='color:#34d399;'>${amt_usd:.2f} USD</strong> has been processed.</p>"
                            f"<ul><li>Method: <strong>{html_lib.escape(p_meth)}</strong></li>"
                            f"<li>Destination: <code>{html_lib.escape(p_dest)}</code></li>"
                            f"<li>Transfer Reference: <code>{html_lib.escape(p_ref)}</code></li></ul>"
                        ),
                        text_body=f"Payout sent: ${amt_usd:.2f} USD via {p_meth} ({p_dest}). Reference: {p_ref}\n",
                        ref_tag=p_ref,
                        plan_tag="MP_PAYOUT",
                    )
            self._send_json(int(res.get("statusCode") or (200 if res.get("ok") else 400)), res)
            return

        self._send_json(404, {"ok": False, "error": "Not found"})

    def log_message(self, _fmt: str, *_args: Any) -> None:
        return


def main() -> None:
    _db().close()
    mp_engine.init_marketplace_db(DB_PATH)
    seed_official_marketplace(DB_PATH)
    host = os.environ.get("ANDROMEDA_WEB_HOST", "0.0.0.0")
    port = int(os.environ.get("ANDROMEDA_WEB_PORT", "4880"))
    server = ThreadingHTTPServer((host, port), AndromedaWebHandler)
    print(f"ANDROMEDA SaaS Web Portal listening on http://{host}:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
