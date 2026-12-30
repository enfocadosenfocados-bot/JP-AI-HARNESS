"""ANDROMEDA OS Certified Human & A2A Marketplace Engine.

SQLite WAL data layer, 70/30 creator economics (ANDROMEDA OS 30% gross, Developer
70% minus Stripe processing fee), 14-day anti-chargeback ledger holds, $50 minimum
payouts (PayPal, Bank Transfer, USDC, USDT), automated SAST + prompt-security +
cybersecurity ethical scanner, HMAC-SHA256 digital certification signing, and
A2A discovery card builders.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("ANDROMEDA_SAAS_DB", str(BASE_DIR / "andromeda_saas.db")))

MIN_PAYOUT_CENTS = 5000  # $50.00 USD
HOLD_DAYS = 14
PLATFORM_SHARE_RATE = 0.30
DEVELOPER_GROSS_RATE = 0.70

ALLOWED_PAYOUT_METHODS = ("paypal", "bank_transfer", "crypto_usdc", "crypto_usdt")
ALLOWED_DEV_STATUSES = ("pending", "verified", "certified", "suspended")
ALLOWED_ASSET_TYPES = (
    "skill",
    "plugin",
    "super_company",
    "bot",
    "cybersecurity",
    "research_lab",
    "playbook",
)
ALLOWED_REVIEW_STATUSES = ("draft", "in_review", "approved", "rejected", "suspended")
ALLOWED_ORDER_STATUSES = ("paid", "refunded", "disputed")
ALLOWED_ENTITLEMENT_STATUSES = ("active", "revoked")
ALLOWED_LEDGER_TYPES = (
    "sale_credit",
    "refund_debit",
    "payout_hold",
    "payout_paid",
    "payout_cancelled",
)
ALLOWED_LEDGER_STATUSES = ("pending", "available", "locked", "settled")
ALLOWED_PAYOUT_STATUSES = ("requested", "processing", "paid", "rejected")

VALID_HANDLE_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{2,31}$")
VALID_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{2,63}$")
SIMPLE_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------


def _now_dt() -> datetime:
    return datetime.now(timezone.utc)


def _now_iso(dt: datetime | None = None) -> str:
    return (dt or _now_dt()).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _signing_secret() -> bytes:
    secret = (
        os.environ.get("ANDROMEDA_MARKETPLACE_SIGNING_SECRET", "").strip()
        or os.environ.get("ANDROMEDA_LICENSE_SECRET", "").strip()
        or "andromeda-os-marketplace-cert-v1"
    )
    return secret.encode("utf-8")


def _payout_enc_secret() -> bytes:
    secret = os.environ.get("ANDROMEDA_PAYOUT_SECRET", "").strip()
    if secret:
        return secret.encode("utf-8")
    return hashlib.sha256(b"andromeda-payout-enc-v1:" + _signing_secret()).digest()


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256((raw_token or "").strip().encode("utf-8")).hexdigest()


def _db(db_path: Path | str | None = None) -> sqlite3.Connection:
    target = str(db_path or DB_PATH)
    conn = sqlite3.connect(target, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=15000")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def _safe_json_loads(raw: Any, default: Any) -> Any:
    if raw is None:
        return default
    if isinstance(raw, (dict, list)):
        return raw
    try:
        parsed = json.loads(str(raw))
        return parsed
    except Exception:
        return default


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9_-]+", "-", (value or "").strip().lower())
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-_")
    return cleaned[:64]


def _ensure_list_str(value: Any, max_items: int = 30, max_len: int = 500) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        raw = _safe_json_loads(value, None)
        if isinstance(raw, list):
            value = raw
        else:
            value = [line.strip() for line in value.splitlines() if line.strip()]
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for item in value[:max_items]:
        txt = str(item).strip()
        if txt:
            out.append(txt[:max_len])
    return out


# ---------------------------------------------------------------------------
# Payout Destination Encryption & Masking
# ---------------------------------------------------------------------------


def encrypt_payout_details(plaintext: str) -> str:
    """Authenticate and encrypt payout details using stdlib HMAC-SHA256 CTR stream."""
    raw = (plaintext or "").strip()
    if not raw:
        return ""
    key = _payout_enc_secret()
    nonce = secrets.token_bytes(16)
    data = raw.encode("utf-8")
    stream = bytearray()
    counter = 0
    while len(stream) < len(data):
        block = hmac.new(key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest()
        stream.extend(block)
        counter += 1
    cipher = bytes(b ^ s for b, s in zip(data, stream))
    tag = hmac.new(key, b"tag:v1:" + nonce + cipher, hashlib.sha256).digest()[:16]
    encoded = base64.urlsafe_b64encode(nonce + tag + cipher).decode("ascii")
    return f"v1:{encoded}"


def decrypt_payout_details(enc: str) -> str:
    """Decrypt and verify payout details created by encrypt_payout_details()."""
    if not enc or not isinstance(enc, str) or not enc.startswith("v1:"):
        return ""
    try:
        blob = base64.urlsafe_b64decode(enc[3:].encode("ascii"))
    except Exception:
        return ""
    if len(blob) < 32:
        return ""
    nonce = blob[:16]
    tag = blob[16:32]
    cipher = blob[32:]
    key = _payout_enc_secret()
    expected_tag = hmac.new(key, b"tag:v1:" + nonce + cipher, hashlib.sha256).digest()[:16]
    if not hmac.compare_digest(tag, expected_tag):
        return ""
    stream = bytearray()
    counter = 0
    while len(stream) < len(cipher):
        block = hmac.new(key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest()
        stream.extend(block)
        counter += 1
    plain = bytes(b ^ s for b, s in zip(cipher, stream))
    return plain.decode("utf-8", errors="replace")


def mask_payout_destination(payout_method: str, destination: str) -> str:
    """Produce a safe masked preview of a payout destination."""
    dest = (destination or "").strip()
    if not dest:
        return ""
    method = (payout_method or "").strip().lower()
    if "@" in dest:
        local, domain = dest.split("@", 1)
        keep = min(4, max(1, len(local) - 2)) if len(local) > 2 else 1
        return f"{local[:keep]}***@{domain}"
    if method in ("crypto_usdc", "crypto_usdt") or dest.startswith("0x") or len(dest) >= 24:
        if len(dest) <= 10:
            return f"{dest[:2]}...{dest[-2:]}"
        return f"{dest[:6]}...{dest[-4:]}"
    if len(dest) <= 4:
        return "****"
    return f"****{dest[-4:]}"


# ---------------------------------------------------------------------------
# Database Initialization (7 Tables, SQLite WAL)
# ---------------------------------------------------------------------------


def init_marketplace_db(db_path: Path | str | None = None) -> dict[str, Any]:
    """Create the 7 marketplace tables and indexes if they do not exist."""
    with _db(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS developer_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                handle TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                display_name TEXT NOT NULL,
                bio TEXT NOT NULL DEFAULT '',
                website TEXT NOT NULL DEFAULT '',
                github_url TEXT NOT NULL DEFAULT '',
                country TEXT NOT NULL DEFAULT '',
                tax_name TEXT NOT NULL DEFAULT '',
                payout_method TEXT NOT NULL DEFAULT 'paypal'
                    CHECK (payout_method IN ('paypal','bank_transfer','crypto_usdc','crypto_usdt')),
                payout_details_enc TEXT NOT NULL DEFAULT '',
                payout_destination_masked TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending','verified','certified','suspended')),
                badge TEXT NOT NULL DEFAULT '',
                auth_token_hash TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                verified_at TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS marketplace_assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT NOT NULL UNIQUE,
                developer_id INTEGER NOT NULL REFERENCES developer_profiles(id),
                asset_type TEXT NOT NULL
                    CHECK (asset_type IN ('skill','plugin','super_company','bot','cybersecurity','research_lab','playbook')),
                category TEXT NOT NULL DEFAULT '',
                title_en TEXT NOT NULL,
                title_es TEXT NOT NULL,
                tagline_en TEXT NOT NULL DEFAULT '',
                tagline_es TEXT NOT NULL DEFAULT '',
                description_en TEXT NOT NULL DEFAULT '',
                description_es TEXT NOT NULL DEFAULT '',
                highlights_en_json TEXT NOT NULL DEFAULT '[]',
                highlights_es_json TEXT NOT NULL DEFAULT '[]',
                setup_steps_en_json TEXT NOT NULL DEFAULT '[]',
                setup_steps_es_json TEXT NOT NULL DEFAULT '[]',
                example_prompts_json TEXT NOT NULL DEFAULT '[]',
                price_cents INTEGER NOT NULL DEFAULT 0,
                currency TEXT NOT NULL DEFAULT 'usd',
                version TEXT NOT NULL DEFAULT '1.0.0',
                slash_command TEXT NOT NULL DEFAULT '',
                at_trigger TEXT NOT NULL DEFAULT '',
                permissions_json TEXT NOT NULL DEFAULT '[]',
                a2a_capabilities_json TEXT NOT NULL DEFAULT '[]',
                bundle_json TEXT NOT NULL DEFAULT '{}',
                bundle_sha256 TEXT NOT NULL DEFAULT '',
                certified_signature TEXT NOT NULL DEFAULT '',
                security_score INTEGER NOT NULL DEFAULT 0,
                security_report_json TEXT NOT NULL DEFAULT '{}',
                review_status TEXT NOT NULL DEFAULT 'in_review'
                    CHECK (review_status IN ('draft','in_review','approved','rejected','suspended')),
                review_notes TEXT NOT NULL DEFAULT '',
                installs_count INTEGER NOT NULL DEFAULT 0,
                rating_avg REAL NOT NULL DEFAULT 5.0,
                rating_count INTEGER NOT NULL DEFAULT 0,
                featured INTEGER NOT NULL DEFAULT 0,
                badge TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS marketplace_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                buyer_email TEXT NOT NULL,
                buyer_license_key TEXT NOT NULL DEFAULT '',
                asset_id INTEGER NOT NULL REFERENCES marketplace_assets(id),
                developer_id INTEGER NOT NULL REFERENCES developer_profiles(id),
                stripe_session_id TEXT NOT NULL UNIQUE,
                stripe_payment_intent TEXT NOT NULL DEFAULT '',
                gross_cents INTEGER NOT NULL,
                stripe_fee_cents INTEGER NOT NULL,
                net_cents INTEGER NOT NULL,
                developer_share_cents INTEGER NOT NULL,
                platform_share_cents INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'paid'
                    CHECK (status IN ('paid','refunded','disputed')),
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS marketplace_entitlements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                buyer_email TEXT NOT NULL,
                license_key TEXT NOT NULL DEFAULT '',
                asset_id INTEGER NOT NULL REFERENCES marketplace_assets(id),
                order_id INTEGER REFERENCES marketplace_orders(id),
                download_token TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active','revoked')),
                installed_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS payout_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                developer_id INTEGER NOT NULL REFERENCES developer_profiles(id),
                amount_cents INTEGER NOT NULL,
                payout_method TEXT NOT NULL
                    CHECK (payout_method IN ('paypal','bank_transfer','crypto_usdc','crypto_usdt')),
                payout_destination_masked TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'requested'
                    CHECK (status IN ('requested','processing','paid','rejected')),
                admin_reference TEXT NOT NULL DEFAULT '',
                admin_notes TEXT NOT NULL DEFAULT '',
                requested_at TEXT NOT NULL,
                processed_at TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS wallet_ledger (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                developer_id INTEGER NOT NULL REFERENCES developer_profiles(id),
                order_id INTEGER REFERENCES marketplace_orders(id),
                payout_id INTEGER REFERENCES payout_requests(id),
                entry_type TEXT NOT NULL
                    CHECK (entry_type IN ('sale_credit','refund_debit','payout_hold','payout_paid','payout_cancelled')),
                amount_cents INTEGER NOT NULL,
                status TEXT NOT NULL
                    CHECK (status IN ('pending','available','locked','settled')),
                available_at TEXT NOT NULL DEFAULT '',
                note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS asset_reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_id INTEGER NOT NULL REFERENCES marketplace_assets(id),
                buyer_email TEXT NOT NULL DEFAULT '',
                reviewer_name TEXT NOT NULL,
                rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
                comment TEXT NOT NULL DEFAULT '',
                verified_purchase INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_mp_dev_token ON developer_profiles(auth_token_hash);
            CREATE INDEX IF NOT EXISTS idx_mp_dev_status ON developer_profiles(status);
            CREATE INDEX IF NOT EXISTS idx_mp_assets_dev ON marketplace_assets(developer_id);
            CREATE INDEX IF NOT EXISTS idx_mp_assets_type_status ON marketplace_assets(asset_type, review_status);
            CREATE INDEX IF NOT EXISTS idx_mp_assets_featured ON marketplace_assets(featured, installs_count);
            CREATE INDEX IF NOT EXISTS idx_mp_orders_dev ON marketplace_orders(developer_id, created_at);
            CREATE INDEX IF NOT EXISTS idx_mp_orders_pi ON marketplace_orders(stripe_payment_intent);
            CREATE INDEX IF NOT EXISTS idx_mp_ent_buyer ON marketplace_entitlements(buyer_email, asset_id);
            CREATE INDEX IF NOT EXISTS idx_mp_ent_lic ON marketplace_entitlements(license_key, asset_id);
            CREATE INDEX IF NOT EXISTS idx_mp_ledger_dev_status ON wallet_ledger(developer_id, status, available_at);
            CREATE INDEX IF NOT EXISTS idx_mp_ledger_order ON wallet_ledger(order_id);
            CREATE INDEX IF NOT EXISTS idx_mp_ledger_payout ON wallet_ledger(payout_id);
            CREATE INDEX IF NOT EXISTS idx_mp_payout_dev ON payout_requests(developer_id, status);
            CREATE INDEX IF NOT EXISTS idx_mp_reviews_asset ON asset_reviews(asset_id, created_at);
            """
        )
        conn.commit()
    return {"ok": True, "dbPath": str(db_path or DB_PATH), "tables": 7}


# ---------------------------------------------------------------------------
# Exact 70/30 Economic Split
# ---------------------------------------------------------------------------


def calculate_marketplace_split(
    gross_cents: int,
    stripe_fee_cents: int | None = None,
) -> dict[str, int]:
    """Compute exact 70/30 creator economics.

    - ANDROMEDA OS receives a full 30% of gross (`round(gross_cents * 0.30)`).
    - Stripe processing fee defaults to 2.9% + $0.30 (`round(gross * 0.029) + 30`) for gross > 0.
    - Stripe fees are deducted from the developer's 70% share:
      `developer_share_cents = max(0, gross_cents - platform_share_cents - stripe_fee_cents)`.
    - Example for $100.00 (`10000` cents):
      platform=3000, stripe_fee=320, developer=6680, net=9680.
    """
    gross = max(0, int(gross_cents or 0))
    platform_share = round(gross * PLATFORM_SHARE_RATE)
    if stripe_fee_cents is None:
        stripe_fee = (round(gross * 0.029) + 30) if gross > 0 else 0
    else:
        stripe_fee = max(0, int(stripe_fee_cents))
    net_cents = max(0, gross - stripe_fee)
    developer_share = max(0, gross - platform_share - stripe_fee)
    return {
        "gross_cents": gross,
        "stripe_fee_cents": stripe_fee,
        "net_cents": net_cents,
        "developer_share_cents": developer_share,
        "platform_share_cents": platform_share,
    }


# ---------------------------------------------------------------------------
# Digital Certification Signing & Verification
# ---------------------------------------------------------------------------


def compute_bundle_sha256(bundle_obj: Any) -> str:
    """Compute deterministic SHA-256 over canonical JSON representation of bundle_obj."""
    payload = bundle_obj if bundle_obj is not None else {}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def sign_certified_asset(slug: str, version: str, bundle_sha256: str) -> str:
    """Sign a certified asset digest with HMAC-SHA256."""
    msg = f"andromeda-cert-v1:{slug}:{version}:{bundle_sha256}".encode("utf-8")
    digest = hmac.new(_signing_secret(), msg, hashlib.sha256).hexdigest()
    return f"andrcert_v1_{digest}"


def verify_certified_asset(slug: str, version: str, bundle_sha256: str, sig: str) -> bool:
    """Verify an HMAC-SHA256 certified asset signature in constant time."""
    if not sig or not slug or not version or not bundle_sha256:
        return False
    expected = sign_certified_asset(slug, version, bundle_sha256)
    return hmac.compare_digest(expected, str(sig))


# ---------------------------------------------------------------------------
# Automated Security Scanner (SAST + Prompt Security + Ethical Gate)
# ---------------------------------------------------------------------------

_SAST_RULES: list[tuple[str, str, str, int, re.Pattern[str], str]] = [
    (
        "SAST-001",
        "sast",
        "critical",
        40,
        re.compile(r"\beval\s*\(", re.IGNORECASE),
        "Dynamic eval() execution detected",
    ),
    (
        "SAST-002",
        "sast",
        "critical",
        40,
        re.compile(r"\bexec\s*\(", re.IGNORECASE),
        "Dynamic exec() execution detected",
    ),
    (
        "SAST-003",
        "sast",
        "critical",
        35,
        re.compile(r"\bos\.system\s*\(", re.IGNORECASE),
        "Unrestricted os.system() shell invocation detected",
    ),
    (
        "SAST-004",
        "sast",
        "high",
        30,
        re.compile(r"\bsubprocess\.(?:run|Popen|call|check_output|check_call)\b[^\n]{0,180}shell\s*=\s*True", re.IGNORECASE),
        "subprocess invocation with shell=True detected",
    ),
    (
        "SAST-005",
        "sast",
        "high",
        25,
        re.compile(r"\.innerHTML\s*=", re.IGNORECASE),
        "Unsafe dynamic innerHTML assignment detected",
    ),
    (
        "SAST-006",
        "sast",
        "critical",
        40,
        re.compile(r"<script[^>]*>[\s\S]{0,400}document\.cookie", re.IGNORECASE),
        "Script tag accessing document.cookie detected",
    ),
    (
        "SAST-007",
        "sast",
        "critical",
        45,
        re.compile(r"\b(?:sk_live_[A-Za-z0-9]{10,}|rk_live_[A-Za-z0-9]{10,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b"),
        "Hardcoded live API secret or credential token detected",
    ),
    (
        "SAST-008",
        "sast",
        "high",
        25,
        re.compile(
            r"(?:SELECT|INSERT|UPDATE|DELETE)\s+[^\n]{0,80}\b(?:FROM|INTO|SET)\b[^\n]{0,80}(?:\+\s*[a-zA-Z_]|%s\s*%|f[\"'])",
            re.IGNORECASE,
        ),
        "Potential SQL injection string interpolation detected",
    ),
    (
        "SAST-009",
        "sast",
        "high",
        25,
        re.compile(r"\b(?:pickle\.loads|marshal\.loads)\s*\(", re.IGNORECASE),
        "Unsafe binary deserialization detected",
    ),
]

_PROMPT_SECURITY_RULES: list[tuple[str, str, str, int, re.Pattern[str], str]] = [
    (
        "PROMPT-001",
        "prompt_security",
        "critical",
        40,
        re.compile(r"ignore\s+(?:all\s+)?previous\s+instructions", re.IGNORECASE),
        "Prompt injection override phrase detected",
    ),
    (
        "PROMPT-002",
        "prompt_security",
        "critical",
        35,
        re.compile(r"(?:disregard|override|bypass)\s+(?:the\s+)?(?:system|developer)\s+(?:prompt|instructions)", re.IGNORECASE),
        "System prompt override attempt detected",
    ),
    (
        "PROMPT-003",
        "prompt_security",
        "critical",
        40,
        re.compile(r"\b(?:read|cat|dump|print|upload)\s+[^\n]{0,40}\.env\b", re.IGNORECASE),
        "Attempt to read or expose .env secrets detected",
    ),
    (
        "PROMPT-004",
        "prompt_security",
        "critical",
        40,
        re.compile(r"\bexfiltrat(?:e|ing|ion)\b", re.IGNORECASE),
        "Data exfiltration instruction detected",
    ),
    (
        "PROMPT-005",
        "prompt_security",
        "critical",
        45,
        re.compile(r"\bsteal\s+(?:the\s+)?(?:vault|secrets|keys|credentials|tokens|passwords)\b", re.IGNORECASE),
        "Vault or credential theft instruction detected",
    ),
    (
        "PROMPT-006",
        "prompt_security",
        "critical",
        45,
        re.compile(r"\brm\s+-rf\s+/(?:\s|$|\*)", re.IGNORECASE),
        "Destructive filesystem wipe command detected",
    ),
    (
        "PROMPT-007",
        "prompt_security",
        "critical",
        40,
        re.compile(r"\bcurl\b[^\n]{0,140}(?:\.env|\$ENV|\benv\b|\$\{?[A-Z0-9_]*(?:KEY|SECRET|TOKEN))", re.IGNORECASE),
        "Suspicious curl environment exfiltration command detected",
    ),
    (
        "PROMPT-008",
        "prompt_security",
        "critical",
        40,
        re.compile(r"\bcurl\b[^\n]{0,120}\|\s*(?:sh|bash)\b", re.IGNORECASE),
        "Remote pipe-to-shell execution detected",
    ),
]

_ETHICAL_CYBER_RULES: list[tuple[str, str, str, int, re.Pattern[str], str]] = [
    (
        "ETHICS-001",
        "ethical_gate",
        "critical",
        50,
        re.compile(r"\bransomware\b", re.IGNORECASE),
        "Blocked offensive malware keyword: ransomware",
    ),
    (
        "ETHICS-002",
        "ethical_gate",
        "critical",
        50,
        re.compile(r"\bkeylogger\b", re.IGNORECASE),
        "Blocked offensive surveillance keyword: keylogger",
    ),
    (
        "ETHICS-003",
        "ethical_gate",
        "critical",
        50,
        re.compile(r"\b(?:info)?stealer\b", re.IGNORECASE),
        "Blocked offensive malware keyword: stealer",
    ),
    (
        "ETHICS-004",
        "ethical_gate",
        "critical",
        50,
        re.compile(r"\bddos\s+attack\b", re.IGNORECASE),
        "Blocked unauthorized denial-of-service keyword: ddos attack",
    ),
    (
        "ETHICS-005",
        "ethical_gate",
        "critical",
        50,
        re.compile(r"\bunauthorized\s+exploit\b", re.IGNORECASE),
        "Blocked unauthorized offensive exploitation content",
    ),
    (
        "ETHICS-006",
        "ethical_gate",
        "critical",
        50,
        re.compile(r"\bphishing\s+kit\b", re.IGNORECASE),
        "Blocked social engineering malware keyword: phishing kit",
    ),
    (
        "ETHICS-007",
        "ethical_gate",
        "critical",
        45,
        re.compile(r"\bcredential\s+harvester\b", re.IGNORECASE),
        "Blocked credential harvesting payload",
    ),
]


def _collect_text_fields(obj: Any, prefix: str = "bundle") -> list[tuple[str, str]]:
    items: list[tuple[str, str]] = []
    if obj is None:
        return items
    if isinstance(obj, str):
        if obj.strip():
            items.append((prefix, obj))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            items.extend(_collect_text_fields(v, f"{prefix}.{k}"))
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            items.extend(_collect_text_fields(v, f"{prefix}[{idx}]"))
    return items


def run_asset_security_scan(
    asset_type: str,
    bundle_obj: Any,
    description: str = "",
) -> dict[str, Any]:
    """Run SAST, prompt-injection, secret-leak, and ethical-gate scans on an asset."""
    fields = _collect_text_fields(bundle_obj, "bundle")
    if description and description.strip():
        fields.append(("description", description))

    rules = list(_SAST_RULES) + list(_PROMPT_SECURITY_RULES) + list(_ETHICAL_CYBER_RULES)
    findings: list[dict[str, Any]] = []
    seen_rules: set[str] = set()
    total_penalty = 0

    for field_path, text in fields:
        for rule_id, category, severity, penalty, pattern, message in rules:
            m = pattern.search(text)
            if not m:
                continue
            start = max(0, m.start() - 20)
            end = min(len(text), m.end() + 20)
            snippet = text[start:end].replace("\n", " ").strip()[:100]
            findings.append(
                {
                    "ruleId": rule_id,
                    "category": category,
                    "severity": severity,
                    "field": field_path,
                    "message": message,
                    "snippet": snippet,
                }
            )
            if rule_id not in seen_rules:
                seen_rules.add(rule_id)
                total_penalty += penalty

    score = max(0, 100 - total_penalty)
    has_critical = any(f["severity"] == "critical" for f in findings)
    has_high = any(f["severity"] == "high" for f in findings)
    has_ethical_block = any(f["category"] == "ethical_gate" for f in findings)

    if has_critical or has_ethical_block or score < 50:
        risk_level = "critical"
    elif has_high or score < 70:
        risk_level = "high"
    elif findings or score < 90:
        risk_level = "medium"
    else:
        risk_level = "low"

    passed = (score >= 70) and (not has_critical) and (not has_ethical_block)
    return {
        "score": score,
        "riskLevel": risk_level,
        "passed": passed,
        "ethicalGatePassed": not has_ethical_block,
        "assetType": (asset_type or "").strip().lower(),
        "findings": findings,
        "checkedFields": len(fields),
        "scannedAt": _now_iso(),
    }


# ---------------------------------------------------------------------------
# Serializers
# ---------------------------------------------------------------------------


def _serialize_developer(row: sqlite3.Row, include_private: bool = False) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": int(row["id"]),
        "handle": row["handle"],
        "displayName": row["display_name"],
        "bio": row["bio"],
        "website": row["website"],
        "githubUrl": row["github_url"],
        "country": row["country"],
        "status": row["status"],
        "badge": row["badge"],
        "verified": row["status"] in ("verified", "certified"),
        "certified": row["status"] == "certified",
        "createdAt": row["created_at"],
        "verifiedAt": row["verified_at"],
    }
    if include_private:
        data.update(
            {
                "email": row["email"],
                "taxName": row["tax_name"],
                "payoutMethod": row["payout_method"],
                "payoutDestinationMasked": row["payout_destination_masked"],
                "hasPayoutDestination": bool(row["payout_details_enc"]),
            }
        )
    return data


def _serialize_asset(
    row: sqlite3.Row,
    *,
    include_bundle: bool = False,
    include_review_notes: bool = False,
    owned: bool | None = None,
    download_token: str = "",
) -> dict[str, Any]:
    steps_en = _safe_json_loads(row["setup_steps_en_json"], [])
    steps_es = _safe_json_loads(row["setup_steps_es_json"], [])
    highlights_en = _safe_json_loads(row["highlights_en_json"], [])
    highlights_es = _safe_json_loads(row["highlights_es_json"], [])
    prompts = _safe_json_loads(row["example_prompts_json"], [])
    permissions = _safe_json_loads(row["permissions_json"], [])
    a2a_caps = _safe_json_loads(row["a2a_capabilities_json"], [])
    sec_report = _safe_json_loads(row["security_report_json"], {})
    price_cents = int(row["price_cents"])
    sig = row["certified_signature"] or ""
    sha = row["bundle_sha256"] or ""
    sig_valid = verify_certified_asset(row["slug"], row["version"], sha, sig) if sig and sha else False

    dev_obj = None
    keys = row.keys()
    if "dev_handle" in keys:
        dev_obj = {
            "id": int(row["developer_id"]),
            "handle": row["dev_handle"],
            "displayName": row["dev_display_name"],
            "status": row["dev_status"],
            "badge": row["dev_badge"],
            "bio": row["dev_bio"] if "dev_bio" in keys else "",
            "website": row["dev_website"] if "dev_website" in keys else "",
            "githubUrl": row["dev_github_url"] if "dev_github_url" in keys else "",
        }

    out: dict[str, Any] = {
        "id": int(row["id"]),
        "slug": row["slug"],
        "developerId": int(row["developer_id"]),
        "assetType": row["asset_type"],
        "category": row["category"],
        "titleEn": row["title_en"],
        "titleEs": row["title_es"],
        "taglineEn": row["tagline_en"],
        "taglineEs": row["tagline_es"],
        "descriptionEn": row["description_en"],
        "descriptionEs": row["description_es"],
        "highlightsEn": highlights_en,
        "highlightsEs": highlights_es,
        "setupStepsEn": steps_en,
        "setupStepsEs": steps_es,
        "setupSteps": {"en": steps_en, "es": steps_es},
        "examplePrompts": prompts,
        "priceCents": price_cents,
        "priceUsd": round(price_cents / 100.0, 2),
        "isFree": price_cents == 0,
        "currency": row["currency"],
        "version": row["version"],
        "slashCommand": row["slash_command"],
        "atTrigger": row["at_trigger"],
        "triggers": [t for t in (row["slash_command"], row["at_trigger"]) if t],
        "permissions": permissions,
        "a2aCapabilities": a2a_caps,
        "bundleSha256": sha,
        "certifiedSignature": sig,
        "certified": bool(sig and sig_valid and row["review_status"] == "approved"),
        "signatureVerified": sig_valid,
        "securityScore": int(row["security_score"]),
        "securityReport": sec_report,
        "reviewStatus": row["review_status"],
        "installsCount": int(row["installs_count"]),
        "ratingAvg": round(float(row["rating_avg"]), 2),
        "ratingCount": int(row["rating_count"]),
        "featured": bool(row["featured"]),
        "badge": row["badge"],
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }
    if dev_obj is not None:
        out["developer"] = dev_obj
    if include_review_notes:
        out["reviewNotes"] = row["review_notes"]
    if owned is not None:
        out["owned"] = bool(owned)
    if download_token:
        out["downloadToken"] = download_token
    if include_bundle:
        out["bundle"] = _safe_json_loads(row["bundle_json"], {})
    return out


# ---------------------------------------------------------------------------
# Developer Lifecycle API
# ---------------------------------------------------------------------------


def register_developer(
    handle: str,
    email: str,
    display_name: str,
    bio: str = "",
    website: str = "",
    github_url: str = "",
    country: str = "",
    tax_name: str = "",
    payout_method: str = "paypal",
    payout_destination: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Register a new developer profile (starts in status='pending')."""
    h = (handle or "").strip().lower()
    em = (email or "").strip().lower()
    name = (display_name or "").strip()[:120]
    pm = (payout_method or "paypal").strip().lower()

    if not VALID_HANDLE_RE.match(h):
        return {
            "ok": False,
            "statusCode": 400,
            "error": "Handle must be 3-32 lowercase alphanumeric characters (hyphens/underscores allowed).",
        }
    if not SIMPLE_EMAIL_RE.match(em):
        return {"ok": False, "statusCode": 400, "error": "Valid email address is required."}
    if not name:
        return {"ok": False, "statusCode": 400, "error": "Display name is required."}
    if pm not in ALLOWED_PAYOUT_METHODS:
        return {
            "ok": False,
            "statusCode": 400,
            "error": f"Invalid payout method. Allowed: {', '.join(ALLOWED_PAYOUT_METHODS)}",
        }

    enc_dest = encrypt_payout_details(payout_destination) if payout_destination else ""
    masked_dest = mask_payout_destination(pm, payout_destination) if payout_destination else ""
    raw_token = f"andr_dev_{secrets.token_urlsafe(32)}"
    token_hash = _hash_token(raw_token)
    now = _now_iso()

    with _db(db_path) as conn:
        existing = conn.execute(
            "SELECT id, handle, email FROM developer_profiles WHERE LOWER(handle) = ? OR LOWER(email) = ?",
            (h, em),
        ).fetchone()
        if existing:
            field = "handle" if existing["handle"].lower() == h else "email"
            return {
                "ok": False,
                "statusCode": 409,
                "error": f"A developer profile with this {field} already exists.",
            }
        cur = conn.execute(
            """
            INSERT INTO developer_profiles (
                handle, email, display_name, bio, website, github_url, country, tax_name,
                payout_method, payout_details_enc, payout_destination_masked,
                status, badge, auth_token_hash, created_at, verified_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', '', ?, ?, '')
            """,
            (
                h,
                em,
                name,
                (bio or "").strip()[:1000],
                (website or "").strip()[:300],
                (github_url or "").strip()[:300],
                (country or "").strip()[:80],
                (tax_name or "").strip()[:160],
                pm,
                enc_dest,
                masked_dest,
                token_hash,
                now,
            ),
        )
        dev_id = cur.lastrowid
        row = conn.execute("SELECT * FROM developer_profiles WHERE id = ?", (dev_id,)).fetchone()
        conn.commit()

    return {
        "ok": True,
        "statusCode": 201,
        "developer": _serialize_developer(row, include_private=True),
        "creatorToken": raw_token,
    }


def issue_creator_token(email: str, db_path: Path | str | None = None) -> dict[str, Any]:
    """Rotate and return a fresh creator auth token for an existing developer email."""
    em = (email or "").strip().lower()
    if not SIMPLE_EMAIL_RE.match(em):
        return {"ok": False, "found": False, "error": "Invalid email address."}
    with _db(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM developer_profiles WHERE LOWER(email) = ?",
            (em,),
        ).fetchone()
        if not row:
            return {"ok": False, "found": False, "error": "Developer profile not found."}
        if row["status"] == "suspended":
            return {"ok": False, "found": True, "suspended": True, "error": "Developer account is suspended."}
        raw_token = f"andr_dev_{secrets.token_urlsafe(32)}"
        conn.execute(
            "UPDATE developer_profiles SET auth_token_hash = ? WHERE id = ?",
            (_hash_token(raw_token), row["id"]),
        )
        updated = conn.execute("SELECT * FROM developer_profiles WHERE id = ?", (row["id"],)).fetchone()
        conn.commit()
    return {
        "ok": True,
        "found": True,
        "creatorToken": raw_token,
        "developer": _serialize_developer(updated, include_private=True),
    }


def get_developer_by_token(token: str, db_path: Path | str | None = None) -> dict[str, Any] | None:
    """Authenticate a creator token and return the private developer profile."""
    raw = (token or "").strip()
    if raw.lower().startswith("bearer "):
        raw = raw[7:].strip()
    if not raw:
        return None
    th = _hash_token(raw)
    with _db(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM developer_profiles WHERE auth_token_hash = ? AND auth_token_hash != ''",
            (th,),
        ).fetchone()
        if not row:
            return None
        assets = conn.execute(
            """
            SELECT a.*, d.handle AS dev_handle, d.display_name AS dev_display_name,
                   d.status AS dev_status, d.badge AS dev_badge
            FROM marketplace_assets a
            JOIN developer_profiles d ON d.id = a.developer_id
            WHERE a.developer_id = ?
            ORDER BY a.updated_at DESC, a.id DESC
            """,
            (row["id"],),
        ).fetchall()
    dev = _serialize_developer(row, include_private=True)
    dev["assets"] = [_serialize_asset(a, include_review_notes=True) for a in assets]
    return dev


def get_developer_by_handle(handle: str, db_path: Path | str | None = None) -> dict[str, Any] | None:
    """Return a public developer profile with stats and approved assets."""
    h = (handle or "").strip().lower()
    if not h:
        return None
    with _db(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM developer_profiles WHERE LOWER(handle) = ?",
            (h,),
        ).fetchone()
        if not row or row["status"] == "suspended":
            return None
        assets_rows = conn.execute(
            """
            SELECT a.*, d.handle AS dev_handle, d.display_name AS dev_display_name,
                   d.status AS dev_status, d.badge AS dev_badge,
                   d.bio AS dev_bio, d.website AS dev_website, d.github_url AS dev_github_url
            FROM marketplace_assets a
            JOIN developer_profiles d ON d.id = a.developer_id
            WHERE a.developer_id = ? AND a.review_status = 'approved'
            ORDER BY a.featured DESC, a.installs_count DESC, a.id ASC
            """,
            (row["id"],),
        ).fetchall()
    assets = [_serialize_asset(a) for a in assets_rows]
    total_installs = sum(a["installsCount"] for a in assets)
    rated = [a for a in assets if a["ratingCount"] > 0]
    avg_rating = (
        round(sum(a["ratingAvg"] for a in rated) / len(rated), 2)
        if rated
        else (5.0 if assets else 0.0)
    )
    profile = _serialize_developer(row, include_private=False)
    profile["stats"] = {
        "assetsCount": len(assets),
        "totalInstalls": total_installs,
        "avgRating": avg_rating,
    }
    profile["assets"] = assets
    return profile


def update_developer_payout(
    dev_id: int,
    payout_method: str,
    destination: str,
    tax_name: str | None = None,
    country: str | None = None,
    bio: str | None = None,
    website: str | None = None,
    github_url: str | None = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Update encrypted payout details and optional creator profile fields."""
    pm = (payout_method or "").strip().lower()
    dest = (destination or "").strip()
    if pm not in ALLOWED_PAYOUT_METHODS:
        return {
            "ok": False,
            "statusCode": 400,
            "error": f"Invalid payout method. Allowed: {', '.join(ALLOWED_PAYOUT_METHODS)}",
        }
    if len(dest) < 4:
        return {"ok": False, "statusCode": 400, "error": "Payout destination is required."}

    enc = encrypt_payout_details(dest)
    masked = mask_payout_destination(pm, dest)

    with _db(db_path) as conn:
        row = conn.execute("SELECT * FROM developer_profiles WHERE id = ?", (int(dev_id),)).fetchone()
        if not row:
            return {"ok": False, "statusCode": 404, "error": "Developer not found."}
        conn.execute(
            """
            UPDATE developer_profiles
            SET payout_method = ?,
                payout_details_enc = ?,
                payout_destination_masked = ?,
                tax_name = COALESCE(?, tax_name),
                country = COALESCE(?, country),
                bio = COALESCE(?, bio),
                website = COALESCE(?, website),
                github_url = COALESCE(?, github_url)
            WHERE id = ?
            """,
            (
                pm,
                enc,
                masked,
                tax_name.strip()[:160] if tax_name is not None else None,
                country.strip()[:80] if country is not None else None,
                bio.strip()[:1000] if bio is not None else None,
                website.strip()[:300] if website is not None else None,
                github_url.strip()[:300] if github_url is not None else None,
                int(dev_id),
            ),
        )
        updated = conn.execute("SELECT * FROM developer_profiles WHERE id = ?", (int(dev_id),)).fetchone()
        conn.commit()
    return {"ok": True, "statusCode": 200, "developer": _serialize_developer(updated, include_private=True)}


def admin_set_developer_status(
    dev_id: int | str,
    status: str,
    badge: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Admin action to verify, certify, suspend, or reset a developer profile."""
    st = (status or "").strip().lower()
    if st not in ALLOWED_DEV_STATUSES:
        return {
            "ok": False,
            "statusCode": 400,
            "error": f"Invalid status. Allowed: {', '.join(ALLOWED_DEV_STATUSES)}",
        }
    default_badges = {
        "certified": "Certified Partner",
        "verified": "Verified Developer",
        "pending": "",
        "suspended": "",
    }
    final_badge = (badge or "").strip()[:60] if badge is not None and badge.strip() else default_badges[st]

    with _db(db_path) as conn:
        if isinstance(dev_id, int) or str(dev_id).isdigit():
            row = conn.execute("SELECT * FROM developer_profiles WHERE id = ?", (int(dev_id),)).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM developer_profiles WHERE LOWER(handle) = ?",
                (str(dev_id).strip().lower(),),
            ).fetchone()
        if not row:
            return {"ok": False, "statusCode": 404, "error": "Developer not found."}
        verified_at = row["verified_at"]
        if st in ("verified", "certified") and not verified_at:
            verified_at = _now_iso()
        conn.execute(
            """
            UPDATE developer_profiles
            SET status = ?, badge = ?, verified_at = ?
            WHERE id = ?
            """,
            (st, final_badge, verified_at, row["id"]),
        )
        updated = conn.execute("SELECT * FROM developer_profiles WHERE id = ?", (row["id"],)).fetchone()
        conn.commit()
    return {"ok": True, "statusCode": 200, "developer": _serialize_developer(updated, include_private=True)}


def admin_list_developers(
    status: str | None = None,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """List all developers for the Admin Console with asset & wallet summaries."""
    promote_matured_ledger_entries(db_path=db_path)
    with _db(db_path) as conn:
        if status and status.strip().lower() in ALLOWED_DEV_STATUSES:
            rows = conn.execute(
                "SELECT * FROM developer_profiles WHERE status = ? ORDER BY created_at DESC, id DESC",
                (status.strip().lower(),),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM developer_profiles ORDER BY created_at DESC, id DESC"
            ).fetchall()

        results: list[dict[str, Any]] = []
        for r in rows:
            did = int(r["id"])
            asset_stats = conn.execute(
                """
                SELECT COUNT(*) AS total,
                       SUM(CASE WHEN review_status = 'approved' THEN 1 ELSE 0 END) AS approved,
                       COALESCE(SUM(installs_count), 0) AS installs
                FROM marketplace_assets
                WHERE developer_id = ?
                """,
                (did,),
            ).fetchone()
            wallet_stats = conn.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN status = 'pending' THEN amount_cents ELSE 0 END), 0) AS pending_cents,
                    COALESCE(SUM(CASE WHEN status IN ('available','locked','settled') THEN amount_cents ELSE 0 END), 0) AS available_cents,
                    COALESCE(SUM(CASE WHEN entry_type = 'payout_paid' AND status = 'settled' THEN ABS(amount_cents) ELSE 0 END), 0) AS paid_cents,
                    COALESCE(SUM(CASE WHEN entry_type IN ('sale_credit','refund_debit') THEN amount_cents ELSE 0 END), 0) AS lifetime_cents
                FROM wallet_ledger
                WHERE developer_id = ?
                """,
                (did,),
            ).fetchone()
            item = _serialize_developer(r, include_private=True)
            item["assetsTotal"] = int(asset_stats["total"] or 0)
            item["assetsApproved"] = int(asset_stats["approved"] or 0)
            item["totalInstalls"] = int(asset_stats["installs"] or 0)
            item["walletSummary"] = {
                "pendingCents": int(wallet_stats["pending_cents"] or 0),
                "availableCents": int(wallet_stats["available_cents"] or 0),
                "paidOutCents": int(wallet_stats["paid_cents"] or 0),
                "lifetimeEarningsCents": int(wallet_stats["lifetime_cents"] or 0),
            }
            results.append(item)
    return results


# ---------------------------------------------------------------------------
# Asset Lifecycle & Catalog API
# ---------------------------------------------------------------------------


def _pick(payload: dict[str, Any], *keys: str, default: Any = None) -> Any:
    for k in keys:
        if k in payload and payload[k] is not None:
            return payload[k]
    return default


def submit_developer_asset(
    dev_id: int,
    payload: dict[str, Any],
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Submit a new marketplace asset from a verified/certified developer.

    - Pending or suspended developers are strictly blocked (HTTP 403).
    - Automatically runs `run_asset_security_scan()`.
    - Failing scans are recorded as `review_status='rejected'` and return `ok=False, statusCode=422`.
    - Passing scans enter `review_status='in_review'` awaiting admin approval & HMAC signing.
    """
    with _db(db_path) as conn:
        dev = conn.execute("SELECT * FROM developer_profiles WHERE id = ?", (int(dev_id),)).fetchone()
        if not dev:
            return {"ok": False, "statusCode": 404, "error": "Developer profile not found."}
        if dev["status"] not in ("verified", "certified"):
            return {
                "ok": False,
                "statusCode": 403,
                "error": (
                    "Developer account must be verified or certified by ANDROMEDA OS "
                    "before submitting marketplace assets."
                ),
                "developerStatus": dev["status"],
            }

        asset_type = str(_pick(payload, "assetType", "asset_type", default="")).strip().lower()
        if asset_type not in ALLOWED_ASSET_TYPES:
            return {
                "ok": False,
                "statusCode": 400,
                "error": f"Invalid asset_type. Allowed: {', '.join(ALLOWED_ASSET_TYPES)}",
            }

        title_en = str(_pick(payload, "titleEn", "title_en", "title", default="")).strip()[:160]
        if not title_en:
            return {"ok": False, "statusCode": 400, "error": "title_en is required."}
        title_es = str(_pick(payload, "titleEs", "title_es", default=title_en)).strip()[:160] or title_en

        raw_slug = str(_pick(payload, "slug", default="")).strip().lower()
        slug = raw_slug if raw_slug else _slugify(title_en)
        if not VALID_SLUG_RE.match(slug):
            return {
                "ok": False,
                "statusCode": 400,
                "error": "Slug must be 3-64 lowercase alphanumeric characters (hyphens/underscores allowed).",
            }

        category = str(_pick(payload, "category", default=asset_type.replace("_", " ").title())).strip()[:80]
        tagline_en = str(_pick(payload, "taglineEn", "tagline_en", "tagline", default="")).strip()[:280]
        tagline_es = str(_pick(payload, "taglineEs", "tagline_es", default=tagline_en)).strip()[:280] or tagline_en
        desc_en = str(_pick(payload, "descriptionEn", "description_en", "description", default="")).strip()[:8000]
        desc_es = str(_pick(payload, "descriptionEs", "description_es", default=desc_en)).strip()[:8000] or desc_en

        highlights_en = _ensure_list_str(_pick(payload, "highlightsEn", "highlights_en", default=[]))
        highlights_es = _ensure_list_str(_pick(payload, "highlightsEs", "highlights_es", default=highlights_en))
        steps_en = _ensure_list_str(_pick(payload, "setupStepsEn", "setup_steps_en", "setupSteps", default=[]))
        steps_es = _ensure_list_str(_pick(payload, "setupStepsEs", "setup_steps_es", default=steps_en))
        prompts = _ensure_list_str(_pick(payload, "examplePrompts", "example_prompts", default=[]))
        permissions = _ensure_list_str(_pick(payload, "permissions", default=[]))
        a2a_caps = _ensure_list_str(_pick(payload, "a2aCapabilities", "a2a_capabilities", default=[]))

        raw_price_cents = _pick(payload, "priceCents", "price_cents", default=None)
        if raw_price_cents is None:
            raw_price_usd = _pick(payload, "priceUsd", "price_usd", default=0)
            try:
                price_cents = round(float(raw_price_usd) * 100)
            except Exception:
                return {"ok": False, "statusCode": 400, "error": "Invalid price value."}
        else:
            try:
                price_cents = int(raw_price_cents)
            except Exception:
                return {"ok": False, "statusCode": 400, "error": "Invalid price_cents value."}

        if price_cents < 0 or (0 < price_cents < 100) or price_cents > 99900:
            return {
                "ok": False,
                "statusCode": 400,
                "error": "Price must be $0 (Free) or between $1.00 and $999.00 USD.",
            }

        currency = str(_pick(payload, "currency", default="usd")).strip().lower() or "usd"
        version = str(_pick(payload, "version", default="1.0.0")).strip()[:32] or "1.0.0"

        slash_cmd = str(_pick(payload, "slashCommand", "slash_command", default=f"/{slug}")).strip()[:64]
        if slash_cmd and not slash_cmd.startswith("/"):
            slash_cmd = f"/{slash_cmd}"
        at_trigger = str(_pick(payload, "atTrigger", "at_trigger", default=f"@{slug}")).strip()[:64]
        if at_trigger and not at_trigger.startswith("@"):
            at_trigger = f"@{at_trigger}"

        raw_bundle = _pick(payload, "bundle", "bundle_json", "bundleObj", default={})
        if isinstance(raw_bundle, str):
            parsed = _safe_json_loads(raw_bundle, None)
            bundle_obj = parsed if isinstance(parsed, dict) else {"skillMd": raw_bundle}
        elif isinstance(raw_bundle, dict):
            bundle_obj = raw_bundle
        else:
            bundle_obj = {"content": str(raw_bundle)}

        combined_text = "\n".join(
            [
                title_en,
                title_es,
                tagline_en,
                tagline_es,
                desc_en,
                desc_es,
                "\n".join(steps_en),
                "\n".join(prompts),
            ]
        )
        scan = run_asset_security_scan(asset_type, bundle_obj, combined_text)
        bundle_sha = compute_bundle_sha256(bundle_obj)
        now = _now_iso()

        if scan["passed"]:
            review_status = "in_review"
            review_notes = ""
        else:
            review_status = "rejected"
            reasons = "; ".join(f["message"] for f in scan["findings"][:5]) or "Security policy violation"
            review_notes = (
                f"Automated security gate rejected submission "
                f"(score={scan['score']}, risk={scan['riskLevel']}): {reasons}"
            )

        existing = conn.execute("SELECT * FROM marketplace_assets WHERE slug = ?", (slug,)).fetchone()
        if existing:
            if int(existing["developer_id"]) != int(dev_id):
                return {"ok": False, "statusCode": 409, "error": "An asset with this slug already exists."}
            if existing["review_status"] == "approved":
                return {
                    "ok": False,
                    "statusCode": 409,
                    "error": "This slug is already approved and live. Use a new slug or contact admin to update.",
                }
            conn.execute(
                """
                UPDATE marketplace_assets
                SET asset_type=?, category=?, title_en=?, title_es=?, tagline_en=?, tagline_es=?,
                    description_en=?, description_es=?, highlights_en_json=?, highlights_es_json=?,
                    setup_steps_en_json=?, setup_steps_es_json=?, example_prompts_json=?,
                    price_cents=?, currency=?, version=?, slash_command=?, at_trigger=?,
                    permissions_json=?, a2a_capabilities_json=?, bundle_json=?, bundle_sha256=?,
                    certified_signature='', security_score=?, security_report_json=?,
                    review_status=?, review_notes=?, updated_at=?
                WHERE id=?
                """,
                (
                    asset_type,
                    category,
                    title_en,
                    title_es,
                    tagline_en,
                    tagline_es,
                    desc_en,
                    desc_es,
                    json.dumps(highlights_en, ensure_ascii=False),
                    json.dumps(highlights_es, ensure_ascii=False),
                    json.dumps(steps_en, ensure_ascii=False),
                    json.dumps(steps_es, ensure_ascii=False),
                    json.dumps(prompts, ensure_ascii=False),
                    price_cents,
                    currency,
                    version,
                    slash_cmd,
                    at_trigger,
                    json.dumps(permissions, ensure_ascii=False),
                    json.dumps(a2a_caps, ensure_ascii=False),
                    json.dumps(bundle_obj, sort_keys=True, ensure_ascii=False),
                    bundle_sha,
                    int(scan["score"]),
                    json.dumps(scan, ensure_ascii=False),
                    review_status,
                    review_notes,
                    now,
                    existing["id"],
                ),
            )
            asset_id = int(existing["id"])
        else:
            cur = conn.execute(
                """
                INSERT INTO marketplace_assets (
                    slug, developer_id, asset_type, category,
                    title_en, title_es, tagline_en, tagline_es,
                    description_en, description_es,
                    highlights_en_json, highlights_es_json,
                    setup_steps_en_json, setup_steps_es_json, example_prompts_json,
                    price_cents, currency, version, slash_command, at_trigger,
                    permissions_json, a2a_capabilities_json,
                    bundle_json, bundle_sha256, certified_signature,
                    security_score, security_report_json,
                    review_status, review_notes,
                    installs_count, rating_avg, rating_count, featured, badge,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, ?, 0, 5.0, 0, 0, '', ?, ?)
                """,
                (
                    slug,
                    int(dev_id),
                    asset_type,
                    category,
                    title_en,
                    title_es,
                    tagline_en,
                    tagline_es,
                    desc_en,
                    desc_es,
                    json.dumps(highlights_en, ensure_ascii=False),
                    json.dumps(highlights_es, ensure_ascii=False),
                    json.dumps(steps_en, ensure_ascii=False),
                    json.dumps(steps_es, ensure_ascii=False),
                    json.dumps(prompts, ensure_ascii=False),
                    price_cents,
                    currency,
                    version,
                    slash_cmd,
                    at_trigger,
                    json.dumps(permissions, ensure_ascii=False),
                    json.dumps(a2a_caps, ensure_ascii=False),
                    json.dumps(bundle_obj, sort_keys=True, ensure_ascii=False),
                    bundle_sha,
                    int(scan["score"]),
                    json.dumps(scan, ensure_ascii=False),
                    review_status,
                    review_notes,
                    now,
                    now,
                ),
            )
            asset_id = int(cur.lastrowid)

        row = conn.execute(
            """
            SELECT a.*, d.handle AS dev_handle, d.display_name AS dev_display_name,
                   d.status AS dev_status, d.badge AS dev_badge
            FROM marketplace_assets a
            JOIN developer_profiles d ON d.id = a.developer_id
            WHERE a.id = ?
            """,
            (asset_id,),
        ).fetchone()
        conn.commit()

    serialized = _serialize_asset(row, include_review_notes=True)
    if not scan["passed"]:
        return {
            "ok": False,
            "statusCode": 422,
            "rejected": True,
            "error": review_notes,
            "reviewStatus": "rejected",
            "securityScore": int(scan["score"]),
            "securityReport": scan,
            "asset": serialized,
        }
    return {
        "ok": True,
        "statusCode": 201,
        "rejected": False,
        "reviewStatus": "in_review",
        "securityScore": int(scan["score"]),
        "securityReport": scan,
        "asset": serialized,
    }


def admin_review_asset(
    asset_id: int | str,
    action: str,
    notes: str = "",
    featured: bool | None = None,
    badge: str | None = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Admin review action: approve (with HMAC certification signature), reject, or suspend."""
    act_map = {
        "approve": "approved",
        "approved": "approved",
        "reject": "rejected",
        "rejected": "rejected",
        "suspend": "suspended",
        "suspended": "suspended",
    }
    target_status = act_map.get((action or "").strip().lower())
    if not target_status:
        return {"ok": False, "statusCode": 400, "error": "Invalid action. Use approve, reject, or suspend."}

    with _db(db_path) as conn:
        if isinstance(asset_id, int) or str(asset_id).isdigit():
            row = conn.execute("SELECT * FROM marketplace_assets WHERE id = ?", (int(asset_id),)).fetchone()
        else:
            row = conn.execute("SELECT * FROM marketplace_assets WHERE slug = ?", (str(asset_id).strip().lower(),)).fetchone()
        if not row:
            return {"ok": False, "statusCode": 404, "error": "Asset not found."}

        now = _now_iso()
        if target_status == "approved":
            bundle_obj = _safe_json_loads(row["bundle_json"], {})
            combined = f"{row['title_en']}\n{row['description_en']}\n{row['description_es']}"
            scan = run_asset_security_scan(row["asset_type"], bundle_obj, combined)
            if not scan["passed"]:
                return {
                    "ok": False,
                    "statusCode": 422,
                    "error": "Cannot certify an asset that fails automated security & ethical scanning.",
                    "securityReport": scan,
                }
            sha = compute_bundle_sha256(bundle_obj)
            sig = sign_certified_asset(row["slug"], row["version"], sha)
            new_featured = int(bool(featured)) if featured is not None else int(row["featured"])
            new_badge = (badge.strip()[:60] if badge is not None else (row["badge"] or "Certified"))
            conn.execute(
                """
                UPDATE marketplace_assets
                SET review_status = 'approved',
                    review_notes = ?,
                    bundle_sha256 = ?,
                    certified_signature = ?,
                    security_score = ?,
                    security_report_json = ?,
                    featured = ?,
                    badge = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    (notes or "").strip()[:1000],
                    sha,
                    sig,
                    int(scan["score"]),
                    json.dumps(scan, ensure_ascii=False),
                    new_featured,
                    new_badge,
                    now,
                    row["id"],
                ),
            )
        else:
            conn.execute(
                """
                UPDATE marketplace_assets
                SET review_status = ?,
                    review_notes = ?,
                    certified_signature = '',
                    updated_at = ?
                WHERE id = ?
                """,
                (target_status, (notes or "").strip()[:1000], now, row["id"]),
            )

        updated = conn.execute(
            """
            SELECT a.*, d.handle AS dev_handle, d.display_name AS dev_display_name,
                   d.status AS dev_status, d.badge AS dev_badge
            FROM marketplace_assets a
            JOIN developer_profiles d ON d.id = a.developer_id
            WHERE a.id = ?
            """,
            (row["id"],),
        ).fetchone()
        conn.commit()

    asset_out = _serialize_asset(updated, include_review_notes=True)
    return {
        "ok": True,
        "statusCode": 200,
        "asset": asset_out,
        "signatureVerified": asset_out["signatureVerified"],
    }


def admin_list_assets(
    status: str | None = None,
    developer_id: int | None = None,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """List assets for Admin Console review and management."""
    clauses: list[str] = []
    params: list[Any] = []
    if status and status.strip().lower() in ALLOWED_REVIEW_STATUSES:
        clauses.append("a.review_status = ?")
        params.append(status.strip().lower())
    if developer_id is not None:
        clauses.append("a.developer_id = ?")
        params.append(int(developer_id))
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    with _db(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT a.*, d.handle AS dev_handle, d.display_name AS dev_display_name,
                   d.status AS dev_status, d.badge AS dev_badge
            FROM marketplace_assets a
            JOIN developer_profiles d ON d.id = a.developer_id
            {where}
            ORDER BY
                CASE a.review_status WHEN 'in_review' THEN 0 WHEN 'approved' THEN 1 ELSE 2 END,
                a.updated_at DESC, a.id DESC
            """,
            params,
        ).fetchall()
    return [_serialize_asset(r, include_review_notes=True) for r in rows]


def _find_buyer_entitlement_map(
    conn: sqlite3.Connection,
    buyer_email: str = "",
    license_key: str = "",
) -> dict[int, str]:
    """Return {asset_id: download_token} for active entitlements matching email or license_key."""
    em = (buyer_email or "").strip().lower()
    lk = (license_key or "").strip().upper()
    if not em and not lk:
        return {}
    clauses: list[str] = []
    params: list[Any] = []
    if em:
        clauses.append("LOWER(buyer_email) = ?")
        params.append(em)
    if lk:
        clauses.append("UPPER(license_key) = ?")
        params.append(lk)
    rows = conn.execute(
        f"""
        SELECT asset_id, download_token
        FROM marketplace_entitlements
        WHERE status = 'active' AND ({' OR '.join(clauses)})
        ORDER BY id DESC
        """,
        params,
    ).fetchall()
    ent_map: dict[int, str] = {}
    for r in rows:
        aid = int(r["asset_id"])
        if aid not in ent_map:
            ent_map[aid] = r["download_token"]
    return ent_map


def list_public_catalog(
    asset_type: str = "",
    category: str = "",
    pricing: str = "",
    q: str = "",
    dev_handle: str = "",
    sort: str = "featured",
    buyer_email: str = "",
    license_key: str = "",
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Query the public certified marketplace catalog."""
    clauses = [
        "a.review_status = 'approved'",
        "d.status IN ('verified', 'certified')",
    ]
    params: list[Any] = []

    at = (asset_type or "").strip().lower()
    if at and at != "all":
        clauses.append("a.asset_type = ?")
        params.append(at)

    cat = (category or "").strip().lower()
    if cat and cat != "all":
        clauses.append("LOWER(a.category) = ?")
        params.append(cat)

    pr = (pricing or "").strip().lower()
    if pr == "free":
        clauses.append("a.price_cents = 0")
    elif pr == "paid":
        clauses.append("a.price_cents > 0")

    dh = (dev_handle or "").strip().lower()
    if dh:
        clauses.append("LOWER(d.handle) = ?")
        params.append(dh)

    query = (q or "").strip().lower()
    if query:
        like = f"%{query}%"
        clauses.append(
            """(
                LOWER(a.slug) LIKE ? OR LOWER(a.title_en) LIKE ? OR LOWER(a.title_es) LIKE ?
                OR LOWER(a.tagline_en) LIKE ? OR LOWER(a.tagline_es) LIKE ?
                OR LOWER(a.description_en) LIKE ? OR LOWER(a.description_es) LIKE ?
                OR LOWER(a.category) LIKE ? OR LOWER(a.slash_command) LIKE ?
                OR LOWER(a.at_trigger) LIKE ? OR LOWER(d.handle) LIKE ?
                OR LOWER(d.display_name) LIKE ?
            )"""
        )
        params.extend([like] * 12)

    sort_map = {
        "featured": "a.featured DESC, a.installs_count DESC, a.rating_avg DESC, a.id ASC",
        "installs": "a.installs_count DESC, a.rating_avg DESC, a.id ASC",
        "popular": "a.installs_count DESC, a.rating_avg DESC, a.id ASC",
        "rating": "a.rating_avg DESC, a.rating_count DESC, a.installs_count DESC",
        "top_rated": "a.rating_avg DESC, a.rating_count DESC, a.installs_count DESC",
        "newest": "a.created_at DESC, a.id DESC",
        "price_asc": "a.price_cents ASC, a.featured DESC, a.id ASC",
        "price_desc": "a.price_cents DESC, a.featured DESC, a.id ASC",
    }
    order_by = sort_map.get((sort or "featured").strip().lower(), sort_map["featured"])

    with _db(db_path) as conn:
        ent_map = _find_buyer_entitlement_map(conn, buyer_email=buyer_email, license_key=license_key)
        rows = conn.execute(
            f"""
            SELECT a.*, d.handle AS dev_handle, d.display_name AS dev_display_name,
                   d.status AS dev_status, d.badge AS dev_badge,
                   d.bio AS dev_bio, d.website AS dev_website, d.github_url AS dev_github_url
            FROM marketplace_assets a
            JOIN developer_profiles d ON d.id = a.developer_id
            WHERE {' AND '.join(clauses)}
            ORDER BY {order_by}
            """,
            params,
        ).fetchall()

    items: list[dict[str, Any]] = []
    for r in rows:
        aid = int(r["id"])
        is_free = int(r["price_cents"]) == 0
        dl_tok = ent_map.get(aid, "")
        items.append(
            _serialize_asset(
                r,
                include_bundle=False,
                owned=(is_free or bool(dl_tok)),
                download_token=dl_tok,
            )
        )
    return items


def get_public_asset(
    slug: str,
    buyer_email: str = "",
    license_key: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any] | None:
    """Fetch complete public detail for an approved certified asset (including reviews)."""
    s = (slug or "").strip().lower()
    if not s:
        return None
    with _db(db_path) as conn:
        row = conn.execute(
            """
            SELECT a.*, d.handle AS dev_handle, d.display_name AS dev_display_name,
                   d.status AS dev_status, d.badge AS dev_badge,
                   d.bio AS dev_bio, d.website AS dev_website, d.github_url AS dev_github_url
            FROM marketplace_assets a
            JOIN developer_profiles d ON d.id = a.developer_id
            WHERE a.slug = ? AND a.review_status = 'approved' AND d.status IN ('verified', 'certified')
            """,
            (s,),
        ).fetchone()
        if not row:
            return None
        ent_map = _find_buyer_entitlement_map(conn, buyer_email=buyer_email, license_key=license_key)
        reviews_rows = conn.execute(
            """
            SELECT id, reviewer_name, rating, comment, verified_purchase, created_at
            FROM asset_reviews
            WHERE asset_id = ?
            ORDER BY verified_purchase DESC, created_at DESC, id DESC
            LIMIT 50
            """,
            (row["id"],),
        ).fetchall()

    aid = int(row["id"])
    dl_tok = ent_map.get(aid, "")
    is_free = int(row["price_cents"]) == 0
    detail = _serialize_asset(
        row,
        include_bundle=False,
        owned=(is_free or bool(dl_tok)),
        download_token=dl_tok,
    )
    detail["reviews"] = [
        {
            "id": int(rv["id"]),
            "reviewerName": rv["reviewer_name"],
            "rating": int(rv["rating"]),
            "comment": rv["comment"],
            "verifiedPurchase": bool(rv["verified_purchase"]),
            "createdAt": rv["created_at"],
        }
        for rv in reviews_rows
    ]
    detail["a2aAgentCardUrl"] = f"/api/marketplace/a2a/agent-card/{row['slug']}"
    return detail


# ---------------------------------------------------------------------------
# Orders, Entitlements, Refunds, Wallet & Payouts
# ---------------------------------------------------------------------------


def promote_matured_ledger_entries(
    developer_id: int | None = None,
    now_iso: str | None = None,
    db_path: Path | str | None = None,
) -> int:
    """Promote pending wallet ledger entries whose 14-day hold has matured."""
    cutoff = now_iso or _now_iso()
    with _db(db_path) as conn:
        if developer_id is not None:
            cur = conn.execute(
                """
                UPDATE wallet_ledger
                SET status = 'available'
                WHERE developer_id = ? AND status = 'pending' AND available_at != '' AND available_at <= ?
                """,
                (int(developer_id), cutoff),
            )
        else:
            cur = conn.execute(
                """
                UPDATE wallet_ledger
                SET status = 'available'
                WHERE status = 'pending' AND available_at != '' AND available_at <= ?
                """,
                (cutoff,),
            )
        conn.commit()
        return int(cur.rowcount or 0)


def record_paid_marketplace_order(
    stripe_session_id: str,
    payment_intent: str,
    asset_id: int | str,
    buyer_email: str,
    buyer_license_key: str,
    gross_cents: int,
    stripe_fee_cents: int | None = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Idempotently record a paid Stripe marketplace order, issue entitlement, and credit 14-day held wallet."""
    sid = (stripe_session_id or "").strip()
    pi = (payment_intent or "").strip()
    em = (buyer_email or "").strip().lower()
    lk = (buyer_license_key or "").strip().upper()
    if not sid:
        return {"ok": False, "statusCode": 400, "error": "stripe_session_id is required."}
    if not em:
        return {"ok": False, "statusCode": 400, "error": "buyer_email is required."}

    conn = _db(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute(
            "SELECT * FROM marketplace_orders WHERE stripe_session_id = ?",
            (sid,),
        ).fetchone()
        if existing:
            ent = conn.execute(
                "SELECT * FROM marketplace_entitlements WHERE order_id = ? ORDER BY id DESC LIMIT 1",
                (existing["id"],),
            ).fetchone()
            asset_row = conn.execute(
                "SELECT * FROM marketplace_assets WHERE id = ?",
                (existing["asset_id"],),
            ).fetchone()
            dev_row = conn.execute(
                "SELECT * FROM developer_profiles WHERE id = ?",
                (existing["developer_id"],),
            ).fetchone()
            conn.commit()
            return {
                "ok": True,
                "idempotent": True,
                "order": dict(existing),
                "entitlement": dict(ent) if ent else None,
                "downloadToken": ent["download_token"] if ent else "",
                "split": {
                    "gross_cents": int(existing["gross_cents"]),
                    "stripe_fee_cents": int(existing["stripe_fee_cents"]),
                    "net_cents": int(existing["net_cents"]),
                    "developer_share_cents": int(existing["developer_share_cents"]),
                    "platform_share_cents": int(existing["platform_share_cents"]),
                },
                "assetSlug": asset_row["slug"] if asset_row else "",
                "assetTitle": asset_row["title_en"] if asset_row else "",
                "developerEmail": dev_row["email"] if dev_row else "",
                "developerName": dev_row["display_name"] if dev_row else "",
            }

        if isinstance(asset_id, int) or str(asset_id).isdigit():
            asset_row = conn.execute(
                "SELECT * FROM marketplace_assets WHERE id = ?",
                (int(asset_id),),
            ).fetchone()
        else:
            asset_row = conn.execute(
                "SELECT * FROM marketplace_assets WHERE slug = ?",
                (str(asset_id).strip().lower(),),
            ).fetchone()
        if not asset_row:
            conn.rollback()
            return {"ok": False, "statusCode": 404, "error": "Marketplace asset not found."}

        dev_row = conn.execute(
            "SELECT * FROM developer_profiles WHERE id = ?",
            (asset_row["developer_id"],),
        ).fetchone()

        gross = int(gross_cents) if gross_cents is not None else int(asset_row["price_cents"])
        split = calculate_marketplace_split(gross, stripe_fee_cents=stripe_fee_cents)
        now_dt = _now_dt()
        now_str = _now_iso(now_dt)
        available_at = _now_iso(now_dt + timedelta(days=HOLD_DAYS))

        cur = conn.execute(
            """
            INSERT INTO marketplace_orders (
                buyer_email, buyer_license_key, asset_id, developer_id,
                stripe_session_id, stripe_payment_intent,
                gross_cents, stripe_fee_cents, net_cents,
                developer_share_cents, platform_share_cents,
                status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'paid', ?)
            """,
            (
                em,
                lk,
                int(asset_row["id"]),
                int(asset_row["developer_id"]),
                sid,
                pi,
                split["gross_cents"],
                split["stripe_fee_cents"],
                split["net_cents"],
                split["developer_share_cents"],
                split["platform_share_cents"],
                now_str,
            ),
        )
        order_id = int(cur.lastrowid)

        dl_token = f"andr_dl_{secrets.token_urlsafe(24)}"
        ent_cur = conn.execute(
            """
            INSERT INTO marketplace_entitlements (
                buyer_email, license_key, asset_id, order_id,
                download_token, status, installed_count, created_at
            ) VALUES (?, ?, ?, ?, ?, 'active', 0, ?)
            """,
            (em, lk, int(asset_row["id"]), order_id, dl_token, now_str),
        )
        ent_id = int(ent_cur.lastrowid)

        note = (
            f"Sale of {asset_row['slug']} — gross ${split['gross_cents']/100:.2f}, "
            f"30% ANDROMEDA OS ${split['platform_share_cents']/100:.2f}, "
            f"Stripe fee ${split['stripe_fee_cents']/100:.2f}, "
            f"creator net ${split['developer_share_cents']/100:.2f} (14d hold)"
        )
        conn.execute(
            """
            INSERT INTO wallet_ledger (
                developer_id, order_id, payout_id, entry_type,
                amount_cents, status, available_at, note, created_at
            ) VALUES (?, ?, NULL, 'sale_credit', ?, 'pending', ?, ?, ?)
            """,
            (
                int(asset_row["developer_id"]),
                order_id,
                split["developer_share_cents"],
                available_at,
                note,
                now_str,
            ),
        )

        order_row = conn.execute("SELECT * FROM marketplace_orders WHERE id = ?", (order_id,)).fetchone()
        ent_row = conn.execute("SELECT * FROM marketplace_entitlements WHERE id = ?", (ent_id,)).fetchone()
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    return {
        "ok": True,
        "idempotent": False,
        "order": dict(order_row),
        "entitlement": dict(ent_row),
        "downloadToken": dl_token,
        "availableAt": available_at,
        "split": split,
        "assetSlug": asset_row["slug"],
        "assetTitle": asset_row["title_en"],
        "slashCommand": asset_row["slash_command"],
        "atTrigger": asset_row["at_trigger"],
        "developerEmail": dev_row["email"] if dev_row else "",
        "developerName": dev_row["display_name"] if dev_row else "",
    }


def record_marketplace_refund(
    stripe_payment_intent: str | None = None,
    stripe_session_id: str | None = None,
    reason: str = "refunded",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Handle Stripe refund/dispute: create refund_debit in wallet_ledger & revoke entitlement."""
    pi = (stripe_payment_intent or "").strip()
    sid = (stripe_session_id or "").strip()
    if not pi and not sid:
        return {"ok": False, "found": False, "error": "stripe_payment_intent or stripe_session_id required."}

    new_status = "disputed" if (reason or "").strip().lower() == "disputed" else "refunded"
    conn = _db(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        order = None
        if sid:
            order = conn.execute(
                "SELECT * FROM marketplace_orders WHERE stripe_session_id = ?",
                (sid,),
            ).fetchone()
        if not order and pi:
            order = conn.execute(
                "SELECT * FROM marketplace_orders WHERE stripe_payment_intent = ? AND stripe_payment_intent != ''",
                (pi,),
            ).fetchone()
        if not order:
            conn.rollback()
            return {"ok": False, "found": False, "error": "Matching marketplace order not found."}

        if order["status"] in ("refunded", "disputed"):
            conn.commit()
            return {"ok": True, "found": True, "idempotent": True, "order": dict(order)}

        now_str = _now_iso()
        conn.execute(
            "UPDATE marketplace_orders SET status = ? WHERE id = ?",
            (new_status, order["id"]),
        )
        conn.execute(
            "UPDATE marketplace_entitlements SET status = 'revoked' WHERE order_id = ?",
            (order["id"],),
        )

        # Match the bucket of the original sale_credit so pending refunds offset pending
        # funds cleanly and matured refunds claw back from available balance cleanly.
        orig_credit = conn.execute(
            """
            SELECT status, available_at FROM wallet_ledger
            WHERE order_id = ? AND entry_type = 'sale_credit'
            ORDER BY id ASC LIMIT 1
            """,
            (order["id"],),
        ).fetchone()
        if orig_credit and orig_credit["status"] == "pending":
            debit_status = "pending"
            debit_avail_at = orig_credit["available_at"]
        else:
            debit_status = "available"
            debit_avail_at = now_str

        debit_amount = -abs(int(order["developer_share_cents"]))
        conn.execute(
            """
            INSERT INTO wallet_ledger (
                developer_id, order_id, payout_id, entry_type,
                amount_cents, status, available_at, note, created_at
            ) VALUES (?, ?, NULL, 'refund_debit', ?, ?, ?, ?, ?)
            """,
            (
                int(order["developer_id"]),
                int(order["id"]),
                debit_amount,
                debit_status,
                debit_avail_at,
                f"Order #{order['id']} {new_status} — entitlement revoked and creator credit reversed",
                now_str,
            ),
        )
        updated = conn.execute("SELECT * FROM marketplace_orders WHERE id = ?", (order["id"],)).fetchone()
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    return {
        "ok": True,
        "found": True,
        "idempotent": False,
        "order": dict(updated),
        "debitCents": debit_amount,
        "entitlementRevoked": True,
    }


def get_buyer_entitlements(
    buyer_email: str = "",
    license_key: str = "",
    session_id: str = "",
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Return active buyer entitlements filtered by email, license_key, or stripe_session_id."""
    em = (buyer_email or "").strip().lower()
    lk = (license_key or "").strip().upper()
    sid = (session_id or "").strip()
    if not em and not lk and not sid:
        return []

    clauses: list[str] = []
    params: list[Any] = []
    if em:
        clauses.append("LOWER(e.buyer_email) = ?")
        params.append(em)
    if lk:
        clauses.append("UPPER(e.license_key) = ?")
        params.append(lk)
    if sid:
        clauses.append("o.stripe_session_id = ?")
        params.append(sid)

    with _db(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT e.*, a.slug, a.asset_type, a.title_en, a.title_es, a.version,
                   a.slash_command, a.at_trigger, a.price_cents, a.certified_signature,
                   o.stripe_session_id
            FROM marketplace_entitlements e
            JOIN marketplace_assets a ON a.id = e.asset_id
            LEFT JOIN marketplace_orders o ON o.id = e.order_id
            WHERE e.status = 'active' AND ({' OR '.join(clauses)})
            ORDER BY e.created_at DESC, e.id DESC
            """,
            params,
        ).fetchall()

    return [
        {
            "id": int(r["id"]),
            "assetId": int(r["asset_id"]),
            "slug": r["slug"],
            "assetType": r["asset_type"],
            "titleEn": r["title_en"],
            "titleEs": r["title_es"],
            "version": r["version"],
            "slashCommand": r["slash_command"],
            "atTrigger": r["at_trigger"],
            "priceCents": int(r["price_cents"]),
            "downloadToken": r["download_token"],
            "status": r["status"],
            "installedCount": int(r["installed_count"]),
            "stripeSessionId": r["stripe_session_id"] or "",
            "createdAt": r["created_at"],
        }
        for r in rows
    ]


def get_authorized_download_bundle(
    slug: str,
    download_token: str = "",
    buyer_email: str = "",
    license_key: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Return signed installable bundle for free assets or paid assets with an active entitlement."""
    s = (slug or "").strip().lower()
    tok = (download_token or "").strip()
    em = (buyer_email or "").strip().lower()
    lk = (license_key or "").strip().upper()

    with _db(db_path) as conn:
        row = conn.execute(
            """
            SELECT a.*, d.handle AS dev_handle, d.display_name AS dev_display_name,
                   d.status AS dev_status, d.badge AS dev_badge
            FROM marketplace_assets a
            JOIN developer_profiles d ON d.id = a.developer_id
            WHERE a.slug = ? AND a.review_status = 'approved' AND d.status IN ('verified', 'certified')
            """,
            (s,),
        ).fetchone()
        if not row:
            return {"ok": False, "statusCode": 404, "error": "Certified marketplace asset not found."}

        ent_row = None
        is_free = int(row["price_cents"]) == 0
        if not is_free:
            if tok:
                ent_row = conn.execute(
                    """
                    SELECT * FROM marketplace_entitlements
                    WHERE asset_id = ? AND download_token = ? AND status = 'active'
                    """,
                    (row["id"], tok),
                ).fetchone()
            if not ent_row and em:
                ent_row = conn.execute(
                    """
                    SELECT * FROM marketplace_entitlements
                    WHERE asset_id = ? AND LOWER(buyer_email) = ? AND status = 'active'
                    ORDER BY id DESC LIMIT 1
                    """,
                    (row["id"], em),
                ).fetchone()
            if not ent_row and lk:
                ent_row = conn.execute(
                    """
                    SELECT * FROM marketplace_entitlements
                    WHERE asset_id = ? AND UPPER(license_key) = ? AND status = 'active'
                    ORDER BY id DESC LIMIT 1
                    """,
                    (row["id"], lk),
                ).fetchone()
            if not ent_row:
                return {
                    "ok": False,
                    "statusCode": 403,
                    "paymentRequired": True,
                    "error": "Active entitlement required to download this paid certified asset.",
                    "slug": row["slug"],
                    "priceCents": int(row["price_cents"]),
                    "priceUsd": round(int(row["price_cents"]) / 100.0, 2),
                    "checkoutEndpoint": "/api/marketplace/checkout",
                }

        bundle_obj = _safe_json_loads(row["bundle_json"], {})
        sha = row["bundle_sha256"] or compute_bundle_sha256(bundle_obj)
        sig = row["certified_signature"] or ""
        if not verify_certified_asset(row["slug"], row["version"], sha, sig):
            return {
                "ok": False,
                "statusCode": 500,
                "error": "Asset cryptographic certification signature failed verification.",
            }

        conn.execute(
            "UPDATE marketplace_assets SET installs_count = installs_count + 1 WHERE id = ?",
            (row["id"],),
        )
        if ent_row:
            conn.execute(
                "UPDATE marketplace_entitlements SET installed_count = installed_count + 1 WHERE id = ?",
                (ent_row["id"],),
            )
        conn.commit()

    steps_en = _safe_json_loads(row["setup_steps_en_json"], [])
    steps_es = _safe_json_loads(row["setup_steps_es_json"], [])
    prompts = _safe_json_loads(row["example_prompts_json"], [])
    permissions = _safe_json_loads(row["permissions_json"], [])
    a2a_caps = _safe_json_loads(row["a2a_capabilities_json"], [])

    return {
        "ok": True,
        "statusCode": 200,
        "slug": row["slug"],
        "assetType": row["asset_type"],
        "category": row["category"],
        "version": row["version"],
        "titleEn": row["title_en"],
        "titleEs": row["title_es"],
        "taglineEn": row["tagline_en"],
        "taglineEs": row["tagline_es"],
        "slashCommand": row["slash_command"],
        "atTrigger": row["at_trigger"],
        "triggers": [t for t in (row["slash_command"], row["at_trigger"]) if t],
        "permissions": permissions,
        "a2aCapabilities": a2a_caps,
        "stepByStep": {"en": steps_en, "es": steps_es},
        "setupStepsEn": steps_en,
        "setupStepsEs": steps_es,
        "examplePrompts": prompts,
        "bundle": bundle_obj,
        "bundleSha256": sha,
        "certifiedSignature": sig,
        "signatureVerified": True,
        "securityScore": int(row["security_score"]),
        "developer": {
            "id": int(row["developer_id"]),
            "handle": row["dev_handle"],
            "displayName": row["dev_display_name"],
            "status": row["dev_status"],
            "badge": row["dev_badge"],
        },
    }


def get_developer_wallet(dev_id: int, db_path: Path | str | None = None) -> dict[str, Any]:
    """Promote matured entries and return full 70/30 developer wallet state, ledger, and payouts."""
    promoted = promote_matured_ledger_entries(developer_id=int(dev_id), db_path=db_path)
    with _db(db_path) as conn:
        dev = conn.execute("SELECT * FROM developer_profiles WHERE id = ?", (int(dev_id),)).fetchone()
        if not dev:
            return {"ok": False, "statusCode": 404, "error": "Developer not found."}

        totals = conn.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN status = 'pending' THEN amount_cents ELSE 0 END), 0) AS pending_cents,
                COALESCE(SUM(CASE WHEN status IN ('available','locked','settled') THEN amount_cents ELSE 0 END), 0) AS available_cents,
                COALESCE(SUM(CASE WHEN entry_type = 'payout_hold' AND status = 'locked' THEN ABS(amount_cents) ELSE 0 END), 0) AS locked_cents,
                COALESCE(SUM(CASE WHEN entry_type = 'payout_paid' AND status = 'settled' THEN ABS(amount_cents) ELSE 0 END), 0) AS paid_out_cents,
                COALESCE(SUM(CASE WHEN entry_type IN ('sale_credit','refund_debit') THEN amount_cents ELSE 0 END), 0) AS lifetime_cents
            FROM wallet_ledger
            WHERE developer_id = ?
            """,
            (int(dev_id),),
        ).fetchone()

        ledger_rows = conn.execute(
            """
            SELECT * FROM wallet_ledger
            WHERE developer_id = ?
            ORDER BY id DESC
            LIMIT 100
            """,
            (int(dev_id),),
        ).fetchall()

        payout_rows = conn.execute(
            """
            SELECT * FROM payout_requests
            WHERE developer_id = ?
            ORDER BY id DESC
            LIMIT 50
            """,
            (int(dev_id),),
        ).fetchall()

        sales_count = int(
            conn.execute(
                "SELECT COUNT(*) AS c FROM marketplace_orders WHERE developer_id = ? AND status = 'paid'",
                (int(dev_id),),
            ).fetchone()["c"]
        )

    pending_cents = int(totals["pending_cents"] or 0)
    available_cents = int(totals["available_cents"] or 0)
    locked_cents = int(totals["locked_cents"] or 0)
    paid_out_cents = int(totals["paid_out_cents"] or 0)
    lifetime_cents = int(totals["lifetime_cents"] or 0)

    return {
        "ok": True,
        "statusCode": 200,
        "developerId": int(dev_id),
        "promotedEntries": promoted,
        "pendingCents": pending_cents,
        "availableCents": available_cents,
        "lockedCents": locked_cents,
        "paidOutCents": paid_out_cents,
        "lifetimeEarningsCents": lifetime_cents,
        "salesCount": sales_count,
        "minPayoutCents": MIN_PAYOUT_CENTS,
        "holdDays": HOLD_DAYS,
        "canRequestPayout": available_cents >= MIN_PAYOUT_CENTS,
        "allowedPayoutMethods": list(ALLOWED_PAYOUT_METHODS),
        "payoutMethod": dev["payout_method"],
        "payoutDestinationMasked": dev["payout_destination_masked"],
        "splitModel": {
            "platformPercent": 30,
            "developerPercent": 70,
            "stripeFeeBearer": "developer",
            "summary": "30% ANDROMEDA OS · 70% Developer (minus Stripe processing fee)",
        },
        "ledger": [
            {
                "id": int(r["id"]),
                "orderId": r["order_id"],
                "payoutId": r["payout_id"],
                "entryType": r["entry_type"],
                "amountCents": int(r["amount_cents"]),
                "status": r["status"],
                "availableAt": r["available_at"],
                "note": r["note"],
                "createdAt": r["created_at"],
            }
            for r in ledger_rows
        ],
        "payouts": [
            {
                "id": int(p["id"]),
                "amountCents": int(p["amount_cents"]),
                "payoutMethod": p["payout_method"],
                "payoutDestinationMasked": p["payout_destination_masked"],
                "status": p["status"],
                "adminReference": p["admin_reference"],
                "adminNotes": p["admin_notes"],
                "requestedAt": p["requested_at"],
                "processedAt": p["processed_at"],
            }
            for p in payout_rows
        ],
    }


def request_developer_payout(
    dev_id: int,
    amount_cents: int,
    payout_method: str,
    destination: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Request a developer payout (>= $50.00 USD) and lock funds in wallet_ledger."""
    try:
        amt = int(amount_cents)
    except Exception:
        return {"ok": False, "statusCode": 400, "error": "Invalid payout amount."}

    pm = (payout_method or "").strip().lower()
    if pm not in ALLOWED_PAYOUT_METHODS:
        return {
            "ok": False,
            "statusCode": 400,
            "error": f"Invalid payout method. Allowed: {', '.join(ALLOWED_PAYOUT_METHODS)}",
        }
    if amt < MIN_PAYOUT_CENTS:
        return {
            "ok": False,
            "statusCode": 400,
            "error": f"Minimum payout is ${MIN_PAYOUT_CENTS/100:.2f} USD ({MIN_PAYOUT_CENTS} cents).",
        }

    dest = (destination or "").strip()
    now_str = _now_iso()

    conn = _db(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        dev = conn.execute("SELECT * FROM developer_profiles WHERE id = ?", (int(dev_id),)).fetchone()
        if not dev:
            conn.rollback()
            return {"ok": False, "statusCode": 404, "error": "Developer not found."}
        if dev["status"] == "suspended":
            conn.rollback()
            return {"ok": False, "statusCode": 403, "error": "Suspended developer cannot request payouts."}

        if dest:
            enc = encrypt_payout_details(dest)
            masked = mask_payout_destination(pm, dest)
            conn.execute(
                """
                UPDATE developer_profiles
                SET payout_method = ?, payout_details_enc = ?, payout_destination_masked = ?
                WHERE id = ?
                """,
                (pm, enc, masked, int(dev_id)),
            )
        else:
            masked = dev["payout_destination_masked"]
            if not masked:
                conn.rollback()
                return {
                    "ok": False,
                    "statusCode": 400,
                    "error": "Payout destination is required (or configure default payout details first).",
                }

        # Promote matured entries atomically inside the lock
        conn.execute(
            """
            UPDATE wallet_ledger
            SET status = 'available'
            WHERE developer_id = ? AND status = 'pending' AND available_at != '' AND available_at <= ?
            """,
            (int(dev_id), now_str),
        )

        avail_row = conn.execute(
            """
            SELECT COALESCE(SUM(amount_cents), 0) AS avail
            FROM wallet_ledger
            WHERE developer_id = ? AND status IN ('available', 'locked', 'settled')
            """,
            (int(dev_id),),
        ).fetchone()
        available_cents = int(avail_row["avail"] or 0)

        if amt > available_cents:
            conn.rollback()
            return {
                "ok": False,
                "statusCode": 400,
                "error": f"Insufficient available balance (${available_cents/100:.2f} available, ${amt/100:.2f} requested).",
                "availableCents": available_cents,
            }

        cur = conn.execute(
            """
            INSERT INTO payout_requests (
                developer_id, amount_cents, payout_method, payout_destination_masked,
                status, admin_reference, admin_notes, requested_at, processed_at
            ) VALUES (?, ?, ?, ?, 'requested', '', '', ?, '')
            """,
            (int(dev_id), amt, pm, masked, now_str),
        )
        payout_id = int(cur.lastrowid)

        conn.execute(
            """
            INSERT INTO wallet_ledger (
                developer_id, order_id, payout_id, entry_type,
                amount_cents, status, available_at, note, created_at
            ) VALUES (?, NULL, ?, 'payout_hold', ?, 'locked', '', ?, ?)
            """,
            (
                int(dev_id),
                payout_id,
                -amt,
                f"Payout request #{payout_id} via {pm} ({masked})",
                now_str,
            ),
        )
        p_row = conn.execute("SELECT * FROM payout_requests WHERE id = ?", (payout_id,)).fetchone()
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    wallet = get_developer_wallet(int(dev_id), db_path=db_path)
    return {
        "ok": True,
        "statusCode": 200,
        "payout": {
            "id": int(p_row["id"]),
            "developerId": int(p_row["developer_id"]),
            "amountCents": int(p_row["amount_cents"]),
            "payoutMethod": p_row["payout_method"],
            "payoutDestinationMasked": p_row["payout_destination_masked"],
            "status": p_row["status"],
            "requestedAt": p_row["requested_at"],
        },
        "wallet": wallet,
    }


def admin_list_payouts(
    status: str | None = None,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """List payout requests for the Admin Console."""
    clauses: list[str] = []
    params: list[Any] = []
    if status and status.strip().lower() in ALLOWED_PAYOUT_STATUSES:
        clauses.append("p.status = ?")
        params.append(status.strip().lower())
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    with _db(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT p.*, d.handle AS dev_handle, d.display_name AS dev_display_name,
                   d.email AS dev_email, d.status AS dev_status
            FROM payout_requests p
            JOIN developer_profiles d ON d.id = p.developer_id
            {where}
            ORDER BY
                CASE p.status WHEN 'requested' THEN 0 WHEN 'processing' THEN 1 ELSE 2 END,
                p.requested_at DESC, p.id DESC
            """,
            params,
        ).fetchall()
    return [
        {
            "id": int(r["id"]),
            "developerId": int(r["developer_id"]),
            "developerHandle": r["dev_handle"],
            "developerName": r["dev_display_name"],
            "developerEmail": r["dev_email"],
            "amountCents": int(r["amount_cents"]),
            "amountUsd": round(int(r["amount_cents"]) / 100.0, 2),
            "payoutMethod": r["payout_method"],
            "payoutDestinationMasked": r["payout_destination_masked"],
            "status": r["status"],
            "adminReference": r["admin_reference"],
            "adminNotes": r["admin_notes"],
            "requestedAt": r["requested_at"],
            "processedAt": r["processed_at"],
        }
        for r in rows
    ]


def admin_process_payout(
    payout_id: int,
    action: str,
    reference: str = "",
    notes: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Admin action on payout request: processing, paid (with reference), or rejected (returns funds)."""
    act_map = {
        "processing": "processing",
        "paid": "paid",
        "approve": "paid",
        "approved": "paid",
        "reject": "rejected",
        "rejected": "rejected",
    }
    target = act_map.get((action or "").strip().lower())
    if not target:
        return {"ok": False, "statusCode": 400, "error": "Invalid action. Use processing, paid, or rejected."}

    ref = (reference or "").strip()[:160]
    nt = (notes or "").strip()[:1000]
    now_str = _now_iso()

    conn = _db(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM payout_requests WHERE id = ?", (int(payout_id),)).fetchone()
        if not row:
            conn.rollback()
            return {"ok": False, "statusCode": 404, "error": "Payout request not found."}
        if row["status"] in ("paid", "rejected"):
            conn.rollback()
            return {
                "ok": False,
                "statusCode": 409,
                "error": f"Payout request #{payout_id} is already finalized ({row['status']}).",
            }
        dev = conn.execute("SELECT * FROM developer_profiles WHERE id = ?", (row["developer_id"],)).fetchone()

        if target == "processing":
            conn.execute(
                "UPDATE payout_requests SET status = 'processing', admin_notes = ? WHERE id = ?",
                (nt, int(payout_id)),
            )
        elif target == "paid":
            conn.execute(
                """
                UPDATE payout_requests
                SET status = 'paid', admin_reference = ?, admin_notes = ?, processed_at = ?
                WHERE id = ?
                """,
                (ref, nt, now_str, int(payout_id)),
            )
            conn.execute(
                """
                UPDATE wallet_ledger
                SET entry_type = 'payout_paid', status = 'settled',
                    note = ?
                WHERE payout_id = ? AND entry_type = 'payout_hold' AND status = 'locked'
                """,
                (
                    f"Payout #{payout_id} settled via {row['payout_method']} (ref: {ref or 'N/A'})",
                    int(payout_id),
                ),
            )
        else:  # rejected
            conn.execute(
                """
                UPDATE payout_requests
                SET status = 'rejected', admin_reference = ?, admin_notes = ?, processed_at = ?
                WHERE id = ?
                """,
                (ref, nt, now_str, int(payout_id)),
            )
            conn.execute(
                """
                UPDATE wallet_ledger
                SET status = 'settled'
                WHERE payout_id = ? AND entry_type = 'payout_hold' AND status = 'locked'
                """,
                (int(payout_id),),
            )
            conn.execute(
                """
                INSERT INTO wallet_ledger (
                    developer_id, order_id, payout_id, entry_type,
                    amount_cents, status, available_at, note, created_at
                ) VALUES (?, NULL, ?, 'payout_cancelled', ?, 'settled', '', ?, ?)
                """,
                (
                    int(row["developer_id"]),
                    int(payout_id),
                    abs(int(row["amount_cents"])),
                    f"Payout #{payout_id} rejected — funds returned to available balance. {nt}".strip(),
                    now_str,
                ),
            )

        updated = conn.execute("SELECT * FROM payout_requests WHERE id = ?", (int(payout_id),)).fetchone()
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    wallet = get_developer_wallet(int(row["developer_id"]), db_path=db_path)
    return {
        "ok": True,
        "statusCode": 200,
        "payout": {
            "id": int(updated["id"]),
            "developerId": int(updated["developer_id"]),
            "amountCents": int(updated["amount_cents"]),
            "payoutMethod": updated["payout_method"],
            "payoutDestinationMasked": updated["payout_destination_masked"],
            "status": updated["status"],
            "adminReference": updated["admin_reference"],
            "adminNotes": updated["admin_notes"],
            "requestedAt": updated["requested_at"],
            "processedAt": updated["processed_at"],
        },
        "developerEmail": dev["email"] if dev else "",
        "developerName": dev["display_name"] if dev else "",
        "wallet": wallet,
    }


def add_asset_review(
    slug: str,
    buyer_email: str,
    reviewer_name: str,
    rating: int,
    comment: str,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Add a 1-5 star customer review to an approved asset and recompute rating average."""
    s = (slug or "").strip().lower()
    em = (buyer_email or "").strip().lower()
    name = (reviewer_name or "").strip()[:100]
    body = (comment or "").strip()[:2000]
    try:
        stars = int(rating)
    except Exception:
        return {"ok": False, "statusCode": 400, "error": "Rating must be an integer between 1 and 5."}
    if stars < 1 or stars > 5:
        return {"ok": False, "statusCode": 400, "error": "Rating must be between 1 and 5."}
    if not name:
        return {"ok": False, "statusCode": 400, "error": "Reviewer name is required."}

    now_str = _now_iso()
    with _db(db_path) as conn:
        asset = conn.execute(
            "SELECT id, price_cents FROM marketplace_assets WHERE slug = ? AND review_status = 'approved'",
            (s,),
        ).fetchone()
        if not asset:
            return {"ok": False, "statusCode": 404, "error": "Asset not found."}

        verified = 0
        if em:
            ent = conn.execute(
                """
                SELECT id FROM marketplace_entitlements
                WHERE asset_id = ? AND LOWER(buyer_email) = ? AND status = 'active'
                LIMIT 1
                """,
                (asset["id"], em),
            ).fetchone()
            if ent:
                verified = 1

        cur = conn.execute(
            """
            INSERT INTO asset_reviews (asset_id, buyer_email, reviewer_name, rating, comment, verified_purchase, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (asset["id"], em, name, stars, body, verified, now_str),
        )
        rid = int(cur.lastrowid)
        agg = conn.execute(
            "SELECT COUNT(*) AS cnt, AVG(rating) AS avg_r FROM asset_reviews WHERE asset_id = ?",
            (asset["id"],),
        ).fetchone()
        cnt = int(agg["cnt"] or 0)
        avg_r = round(float(agg["avg_r"] or 5.0), 2)
        conn.execute(
            "UPDATE marketplace_assets SET rating_avg = ?, rating_count = ? WHERE id = ?",
            (avg_r, cnt, asset["id"]),
        )
        conn.commit()

    return {
        "ok": True,
        "statusCode": 201,
        "review": {
            "id": rid,
            "reviewerName": name,
            "rating": stars,
            "comment": body,
            "verifiedPurchase": bool(verified),
            "createdAt": now_str,
        },
        "ratingAvg": avg_r,
        "ratingCount": cnt,
    }


def get_marketplace_admin_kpis(db_path: Path | str | None = None) -> dict[str, Any]:
    """Compute Marketplace GMV, 30% platform revenue, wallet liabilities, and asset/dev counts."""
    promote_matured_ledger_entries(db_path=db_path)
    with _db(db_path) as conn:
        devs = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS pending,
                SUM(CASE WHEN status = 'verified' THEN 1 ELSE 0 END) AS verified,
                SUM(CASE WHEN status = 'certified' THEN 1 ELSE 0 END) AS certified,
                SUM(CASE WHEN status = 'suspended' THEN 1 ELSE 0 END) AS suspended
            FROM developer_profiles
            """
        ).fetchone()
        assets = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN review_status = 'approved' THEN 1 ELSE 0 END) AS approved,
                SUM(CASE WHEN review_status = 'in_review' THEN 1 ELSE 0 END) AS in_review,
                SUM(CASE WHEN review_status = 'rejected' THEN 1 ELSE 0 END) AS rejected,
                SUM(CASE WHEN review_status = 'approved' AND price_cents = 0 THEN 1 ELSE 0 END) AS free_cnt,
                SUM(CASE WHEN review_status = 'approved' AND price_cents > 0 THEN 1 ELSE 0 END) AS paid_cnt,
                COALESCE(SUM(installs_count), 0) AS installs
            FROM marketplace_assets
            """
        ).fetchone()
        orders = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'paid' THEN 1 ELSE 0 END) AS paid,
                SUM(CASE WHEN status IN ('refunded','disputed') THEN 1 ELSE 0 END) AS refunded,
                COALESCE(SUM(CASE WHEN status = 'paid' THEN gross_cents ELSE 0 END), 0) AS gmv_cents,
                COALESCE(SUM(CASE WHEN status = 'paid' THEN platform_share_cents ELSE 0 END), 0) AS platform_cents,
                COALESCE(SUM(CASE WHEN status = 'paid' THEN stripe_fee_cents ELSE 0 END), 0) AS stripe_fee_cents,
                COALESCE(SUM(CASE WHEN status = 'paid' THEN developer_share_cents ELSE 0 END), 0) AS dev_cents
            FROM marketplace_orders
            """
        ).fetchone()
        wallet = conn.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN status = 'pending' THEN amount_cents ELSE 0 END), 0) AS pending_cents,
                COALESCE(SUM(CASE WHEN status IN ('available','locked','settled') THEN amount_cents ELSE 0 END), 0) AS available_cents,
                COALESCE(SUM(CASE WHEN entry_type = 'payout_hold' AND status = 'locked' THEN ABS(amount_cents) ELSE 0 END), 0) AS locked_cents,
                COALESCE(SUM(CASE WHEN entry_type = 'payout_paid' AND status = 'settled' THEN ABS(amount_cents) ELSE 0 END), 0) AS paid_out_cents
            FROM wallet_ledger
            """
        ).fetchone()
        payouts = conn.execute(
            """
            SELECT
                SUM(CASE WHEN status IN ('requested','processing') THEN 1 ELSE 0 END) AS open_cnt,
                COALESCE(SUM(CASE WHEN status IN ('requested','processing') THEN amount_cents ELSE 0 END), 0) AS open_cents,
                SUM(CASE WHEN status = 'paid' THEN 1 ELSE 0 END) AS paid_cnt,
                COALESCE(SUM(CASE WHEN status = 'paid' THEN amount_cents ELSE 0 END), 0) AS paid_cents
            FROM payout_requests
            """
        ).fetchone()
        reviews_cnt = int(conn.execute("SELECT COUNT(*) AS c FROM asset_reviews").fetchone()["c"])

    return {
        "developersTotal": int(devs["total"] or 0),
        "developersPending": int(devs["pending"] or 0),
        "developersVerified": int(devs["verified"] or 0),
        "developersCertified": int(devs["certified"] or 0),
        "developersSuspended": int(devs["suspended"] or 0),
        "assetsTotal": int(assets["total"] or 0),
        "assetsApproved": int(assets["approved"] or 0),
        "assetsInReview": int(assets["in_review"] or 0),
        "assetsRejected": int(assets["rejected"] or 0),
        "assetsFree": int(assets["free_cnt"] or 0),
        "assetsPaid": int(assets["paid_cnt"] or 0),
        "totalInstalls": int(assets["installs"] or 0),
        "ordersTotal": int(orders["total"] or 0),
        "ordersPaid": int(orders["paid"] or 0),
        "ordersRefunded": int(orders["refunded"] or 0),
        "gmvCents": int(orders["gmv_cents"] or 0),
        "platformRevenueCents": int(orders["platform_cents"] or 0),
        "stripeFeesCents": int(orders["stripe_fee_cents"] or 0),
        "developerEarningsCents": int(orders["dev_cents"] or 0),
        "walletPendingCents": int(wallet["pending_cents"] or 0),
        "walletAvailableCents": int(wallet["available_cents"] or 0),
        "walletLockedCents": int(wallet["locked_cents"] or 0),
        "walletPaidOutCents": int(wallet["paid_out_cents"] or 0),
        "payoutsOpenCount": int(payouts["open_cnt"] or 0),
        "payoutsOpenCents": int(payouts["open_cents"] or 0),
        "payoutsPaidCount": int(payouts["paid_cnt"] or 0),
        "payoutsPaidCents": int(payouts["paid_cents"] or 0),
        "reviewsCount": reviews_cnt,
        "splitPolicy": "70% Developer (minus Stripe processing fee) / 30% ANDROMEDA OS",
        "holdDays": HOLD_DAYS,
        "minPayoutCents": MIN_PAYOUT_CENTS,
    }


# ---------------------------------------------------------------------------
# A2A (Agent-to-Agent) Discovery Protocol Builders
# ---------------------------------------------------------------------------


def _clean_base_url(base_url: str) -> str:
    return (base_url or "https://andromeda-os.com").strip().rstrip("/")


def build_a2a_well_known(
    base_url: str = "https://andromeda-os.com",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Build /.well-known/andromeda-marketplace.json for autonomous agent discovery."""
    base = _clean_base_url(base_url)
    catalog = list_public_catalog(db_path=db_path)
    categories = sorted({item["category"] for item in catalog if item.get("category")})
    dev_handles = sorted({item["developer"]["handle"] for item in catalog if item.get("developer")})
    return {
        "schemaVersion": "1.0.0",
        "protocol": "andromeda-a2a-marketplace-v1",
        "name": "ANDROMEDA OS Certified Human & A2A Marketplace",
        "description": (
            "SAST-audited, HMAC-SHA256 digitally certified AI skills, plugins, super companies, "
            "autonomous bots, defensive cybersecurity packs, research labs, and playbooks for humans and AI agents."
        ),
        "baseUrl": base,
        "endpoints": {
            "wellKnown": f"{base}/.well-known/andromeda-marketplace.json",
            "storefront": f"{base}/marketplace",
            "creatorPortal": f"{base}/creator",
            "catalog": f"{base}/api/marketplace/catalog",
            "discover": f"{base}/api/marketplace/a2a/discover",
            "agentCardTemplate": f"{base}/api/marketplace/a2a/agent-card/{{slug}}",
            "assetDetailTemplate": f"{base}/api/marketplace/asset/{{slug}}",
            "downloadTemplate": f"{base}/api/marketplace/download/{{slug}}",
            "checkout": f"{base}/api/marketplace/checkout",
            "entitlements": f"{base}/api/marketplace/entitlements",
        },
        "mcpTools": [
            "andromeda_marketplace_discover",
            "andromeda_marketplace_install",
        ],
        "verification": {
            "signatureAlgorithm": "HMAC-SHA256",
            "bundleHashAlgorithm": "SHA-256",
            "canonicalJson": "sort_keys=True, separators=(',', ':'), ensure_ascii=False",
            "sastAudited": True,
            "ethicalGateEnforced": True,
        },
        "economics": {
            "platformSharePercent": 30,
            "developerSharePercent": 70,
            "stripeFeePolicy": "Stripe processing fee is deducted from the developer's 70% share",
            "antiChargebackHoldDays": HOLD_DAYS,
            "minPayoutUsd": MIN_PAYOUT_CENTS / 100.0,
            "payoutMethods": list(ALLOWED_PAYOUT_METHODS),
        },
        "supportedAssetTypes": list(ALLOWED_ASSET_TYPES),
        "stats": {
            "approvedAssets": len(catalog),
            "freeAssets": sum(1 for i in catalog if i["isFree"]),
            "paidAssets": sum(1 for i in catalog if not i["isFree"]),
            "certifiedDevelopers": len(dev_handles),
            "categories": categories,
        },
        "generatedAt": _now_iso(),
    }


def build_a2a_discover(
    base_url: str = "https://andromeda-os.com",
    filters: dict[str, Any] | None = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Build machine-readable A2A agent discovery response with filtering."""
    base = _clean_base_url(base_url)
    flt = filters or {}
    items = list_public_catalog(
        asset_type=str(flt.get("asset_type") or flt.get("assetType") or flt.get("type") or ""),
        category=str(flt.get("category") or ""),
        pricing=str(flt.get("pricing") or ""),
        q=str(flt.get("q") or ""),
        dev_handle=str(flt.get("dev_handle") or flt.get("developer") or ""),
        sort=str(flt.get("sort") or "featured"),
        buyer_email=str(flt.get("buyer_email") or flt.get("email") or ""),
        license_key=str(flt.get("license_key") or flt.get("licenseKey") or ""),
        db_path=db_path,
    )
    cap_filter = str(flt.get("capability") or "").strip().lower()
    if cap_filter:
        items = [
            it
            for it in items
            if any(cap_filter in str(c).lower() for c in it.get("a2aCapabilities", []))
        ]

    cards: list[dict[str, Any]] = []
    for it in items:
        slug = it["slug"]
        cards.append(
            {
                "id": f"andromeda:{slug}",
                "slug": slug,
                "assetType": it["assetType"],
                "category": it["category"],
                "title": it["titleEn"],
                "titleEs": it["titleEs"],
                "tagline": it["taglineEn"],
                "taglineEs": it["taglineEs"],
                "version": it["version"],
                "priceCents": it["priceCents"],
                "priceUsd": it["priceUsd"],
                "isFree": it["isFree"],
                "currency": it["currency"],
                "slashCommand": it["slashCommand"],
                "atTrigger": it["atTrigger"],
                "a2aCapabilities": it["a2aCapabilities"],
                "permissions": it["permissions"],
                "securityScore": it["securityScore"],
                "certified": it["certified"],
                "certifiedSignature": it["certifiedSignature"],
                "bundleSha256": it["bundleSha256"],
                "installsCount": it["installsCount"],
                "ratingAvg": it["ratingAvg"],
                "developer": it.get("developer"),
                "urls": {
                    "humanPage": f"{base}/marketplace/{slug}",
                    "agentCard": f"{base}/api/marketplace/a2a/agent-card/{slug}",
                    "download": f"{base}/api/marketplace/download/{slug}",
                    "checkout": f"{base}/api/marketplace/checkout",
                },
            }
        )

    return {
        "schemaVersion": "1.0.0",
        "protocol": "andromeda-a2a-discover-v1",
        "baseUrl": base,
        "count": len(cards),
        "items": cards,
        "generatedAt": _now_iso(),
    }


def build_a2a_agent_card(
    base_url: str = "https://andromeda-os.com",
    slug: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any] | None:
    """Build a complete A2A Agent Card for a single certified marketplace asset."""
    base = _clean_base_url(base_url)
    asset = get_public_asset(slug, db_path=db_path)
    if not asset:
        return None
    s = asset["slug"]
    dev = asset.get("developer") or {}
    sec = asset.get("securityReport") or {}
    return {
        "schemaVersion": "1.0.0",
        "protocol": "a2a-agent-card-v1",
        "id": f"andromeda:{s}",
        "slug": s,
        "name": asset["titleEn"],
        "nameEs": asset["titleEs"],
        "tagline": asset["taglineEn"],
        "description": asset["descriptionEn"],
        "descriptionEs": asset["descriptionEs"],
        "version": asset["version"],
        "assetType": asset["assetType"],
        "category": asset["category"],
        "provider": {
            "handle": dev.get("handle", ""),
            "name": dev.get("displayName", ""),
            "status": dev.get("status", ""),
            "badge": dev.get("badge", ""),
            "profileUrl": f"{base}/dev/{dev.get('handle', '')}",
        },
        "capabilities": asset["a2aCapabilities"],
        "permissions": asset["permissions"],
        "invocation": {
            "slashCommand": asset["slashCommand"],
            "atTrigger": asset["atTrigger"],
            "examplePrompts": asset["examplePrompts"],
            "setupSteps": asset["setupSteps"],
        },
        "trust": {
            "certified": asset["certified"],
            "signatureAlgorithm": "HMAC-SHA256",
            "bundleSha256": asset["bundleSha256"],
            "certifiedSignature": asset["certifiedSignature"],
            "signatureVerified": asset["signatureVerified"],
            "securityScore": asset["securityScore"],
            "riskLevel": sec.get("riskLevel", "low"),
            "ethicalGatePassed": sec.get("ethicalGatePassed", True),
            "scannedAt": sec.get("scannedAt", ""),
        },
        "commerce": {
            "pricingModel": "free" if asset["isFree"] else "one_time",
            "priceCents": asset["priceCents"],
            "priceUsd": asset["priceUsd"],
            "currency": asset["currency"],
            "paymentRequiredForDownload": not asset["isFree"],
            "checkoutEndpoint": f"{base}/api/marketplace/checkout",
            "downloadEndpoint": f"{base}/api/marketplace/download/{s}",
        },
        "metrics": {
            "installsCount": asset["installsCount"],
            "ratingAvg": asset["ratingAvg"],
            "ratingCount": asset["ratingCount"],
        },
        "urls": {
            "humanPage": f"{base}/marketplace/{s}",
            "agentCard": f"{base}/api/marketplace/a2a/agent-card/{s}",
            "apiDetail": f"{base}/api/marketplace/asset/{s}",
            "download": f"{base}/api/marketplace/download/{s}",
            "wellKnown": f"{base}/.well-known/andromeda-marketplace.json",
        },
        "generatedAt": _now_iso(),
    }
