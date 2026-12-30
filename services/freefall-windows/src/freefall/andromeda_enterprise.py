from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ANDROMEDA_HOME = Path.home() / ".andromeda"
ENTERPRISE_DB = ANDROMEDA_HOME / "andromeda_enterprise.db"
VAULT_KEY_PATH = ANDROMEDA_HOME / "vault.key"
LICENSE_PATH = ANDROMEDA_HOME / "license.json"

LICENSE_SIGNING_SECRET = os.environ.get("ANDROMEDA_LICENSE_SECRET", "andromeda-os-hmac-v1-signing-secret")

PLAN_FEATURES: dict[str, dict[str, Any]] = {
    "COMMUNITY": {
        "priceUsd": 0,
        "maxWorkspaces": 1,
        "maxSuperCompanies": 1,
        "features": ["Local Harness (BYOK/Ollama)", "Freefall Computer Use", "Rust Web Research", "20+ MCP Tools"],
    },
    "PRO": {
        "priceUsd": 29,
        "maxWorkspaces": 5,
        "maxSuperCompanies": 999,
        "features": ["Super Empresas Ilimitadas", "Auto-Mejora Periódica", "Setup Auto HITL", "Vault AES-256", "Finanzas ROI & P&L", "Knowledge Graph", "AppSec"],
    },
    "CLIENT": {
        "priceUsd": 0,
        "maxWorkspaces": 3,
        "maxSuperCompanies": 5,
        "features": ["Sub-licencia Agency", "Super Empresas", "Setup Auto HITL", "Vault AES-256", "AppSec"],
    },
    "CLOUD": {
        "priceUsd": 79,
        "maxWorkspaces": 10,
        "maxSuperCompanies": 999,
        "features": ["Todo lo de Pro", "Instancia Cloud 24/7 1-Clic", "Gateway Omnicanal 24/7", "Acceso PC + Móvil"],
    },
    "AGENCY": {
        "priceUsd": 199,
        "maxWorkspaces": 25,
        "maxSuperCompanies": 999,
        "features": ["Todo lo de Cloud", "Multi-Tenant (25 Clientes)", "Audit Trail Replay Exportable", "White-Label", "RBAC"],
    },
    "ENTERPRISE": {
        "priceUsd": 999,
        "maxWorkspaces": 999,
        "maxSuperCompanies": 999,
        "features": ["Todo lo de Agency", "Despliegue VPC/On-Prem", "SSO/SAML", "SLA 99.9%"],
    },
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _db() -> sqlite3.Connection:
    ANDROMEDA_HOME.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(ENTERPRISE_DB))
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS vault_secrets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            workspace TEXT NOT NULL,
            service TEXT NOT NULL,
            key_name TEXT NOT NULL,
            nonce_b64 TEXT NOT NULL,
            cipher_b64 TEXT NOT NULL,
            algo TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE(workspace, service, key_name)
        );
        CREATE TABLE IF NOT EXISTS finance_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            workspace TEXT NOT NULL,
            category TEXT NOT NULL,
            amount_usd REAL NOT NULL,
            actor TEXT NOT NULL,
            note TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS kg_nodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            workspace TEXT NOT NULL,
            author_bot TEXT NOT NULL,
            kind TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            tags TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS audit_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            workspace TEXT NOT NULL,
            actor TEXT NOT NULL,
            action TEXT NOT NULL,
            status TEXT NOT NULL,
            summary TEXT NOT NULL,
            evidence_path TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )
    return conn


# ---------------------------------------------------------------------------
# 1. Andromeda Vault — AES-256-GCM Local Encrypted Secrets
# ---------------------------------------------------------------------------
def _get_master_key() -> bytes:
    ANDROMEDA_HOME.mkdir(parents=True, exist_ok=True)
    if VAULT_KEY_PATH.exists():
        raw = base64.b64decode(VAULT_KEY_PATH.read_text(encoding="utf-8").strip())
        if len(raw) == 32:
            return raw
    key = secrets.token_bytes(32)
    VAULT_KEY_PATH.write_text(base64.b64encode(key).decode("ascii"), encoding="utf-8")
    try:
        os.chmod(VAULT_KEY_PATH, 0o600)
    except Exception:
        pass
    return key


def _encrypt_secret(plaintext: str) -> tuple[str, str, str]:
    key = _get_master_key()
    nonce = secrets.token_bytes(12)
    data = plaintext.encode("utf-8")
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # type: ignore

        ct = AESGCM(key).encrypt(nonce, data, None)
        return (
            base64.b64encode(nonce).decode("ascii"),
            base64.b64encode(ct).decode("ascii"),
            "AES-256-GCM",
        )
    except Exception:
        # Authenticated stream cipher fallback using SHA-256 keystream + HMAC tag (zero external deps)
        stream = b""
        counter = 0
        while len(stream) < len(data):
            stream += hashlib.sha256(key + nonce + counter.to_bytes(4, "big")).digest()
            counter += 1
        xored = bytes(a ^ b for a, b in zip(data, stream))
        tag = hmac.new(key, nonce + xored, hashlib.sha256).digest()
        return (
            base64.b64encode(nonce).decode("ascii"),
            base64.b64encode(xored + tag).decode("ascii"),
            "SHA256-CTR-HMAC",
        )


def _decrypt_secret(nonce_b64: str, cipher_b64: str, algo: str) -> str:
    key = _get_master_key()
    nonce = base64.b64decode(nonce_b64)
    raw = base64.b64decode(cipher_b64)
    if algo == "AES-256-GCM":
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # type: ignore

        return AESGCM(key).decrypt(nonce, raw, None).decode("utf-8")
    xored, tag = raw[:-32], raw[-32:]
    expected = hmac.new(key, nonce + xored, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected):
        raise ValueError("Vault integrity check failed")
    stream = b""
    counter = 0
    while len(stream) < len(xored):
        stream += hashlib.sha256(key + nonce + counter.to_bytes(4, "big")).digest()
        counter += 1
    return bytes(a ^ b for a, b in zip(xored, stream)).decode("utf-8")


def _mask(val: str) -> str:
    if len(val) <= 6:
        return "••••••"
    return f"{val[:3]}••••{val[-4:]}"


def vault_set_secret(workspace: str, service: str, key_name: str, value: str) -> dict[str, Any]:
    ws = (workspace or "default").strip()
    svc = (service or "custom").strip()
    kn = (key_name or "API_KEY").strip()
    if not value.strip():
        return {"ok": False, "error": "El valor del secreto no puede estar vacío."}
    nonce_b64, cipher_b64, algo = _encrypt_secret(value.strip())
    with _db() as conn:
        conn.execute(
            """
            INSERT INTO vault_secrets (workspace, service, key_name, nonce_b64, cipher_b64, algo, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(workspace, service, key_name)
            DO UPDATE SET nonce_b64=excluded.nonce_b64, cipher_b64=excluded.cipher_b64, algo=excluded.algo, updated_at=excluded.updated_at
            """,
            (ws, svc, kn, nonce_b64, cipher_b64, algo, _now_iso()),
        )
    audit_record(ws, "user", "vault.set", "ok", f"Secreto guardado en Vault ({svc}/{kn}) cifrado con {algo}")
    return {"ok": True, "workspace": ws, "service": svc, "keyName": kn, "masked": _mask(value.strip()), "algo": algo}


def vault_list_secrets(workspace: str = "") -> dict[str, Any]:
    with _db() as conn:
        if workspace.strip():
            rows = conn.execute(
                "SELECT id, workspace, service, key_name, nonce_b64, cipher_b64, algo, updated_at FROM vault_secrets WHERE workspace=? ORDER BY updated_at DESC",
                (workspace.strip(),),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, workspace, service, key_name, nonce_b64, cipher_b64, algo, updated_at FROM vault_secrets ORDER BY updated_at DESC"
            ).fetchall()
    out = []
    for r in rows:
        try:
            masked = _mask(_decrypt_secret(r["nonce_b64"], r["cipher_b64"], r["algo"]))
        except Exception:
            masked = "••••(locked)"
        out.append({
            "id": r["id"],
            "workspace": r["workspace"],
            "service": r["service"],
            "keyName": r["key_name"],
            "masked": masked,
            "algo": r["algo"],
            "updatedAt": r["updated_at"],
        })
    return {"ok": True, "count": len(out), "secrets": out}


def vault_delete_secret(secret_id: int) -> dict[str, Any]:
    with _db() as conn:
        conn.execute("DELETE FROM vault_secrets WHERE id=?", (int(secret_id),))
    audit_record("system", "user", "vault.delete", "ok", f"Secreto #{secret_id} eliminado del Vault")
    return {"ok": True, "deletedId": int(secret_id)}


# ---------------------------------------------------------------------------
# 2. Mission Control Financiero — ROI & P&L por Proyecto/Empresa
# ---------------------------------------------------------------------------
def finance_log_entry(workspace: str, category: str, amount_usd: float, actor: str = "user", note: str = "") -> dict[str, Any]:
    ws = (workspace or "default").strip()
    cat = (category or "revenue").strip().lower()
    if cat not in ("revenue", "marketing", "ops", "llm_tokens", "refund"):
        cat = "ops"
    amt = float(amount_usd)
    with _db() as conn:
        conn.execute(
            "INSERT INTO finance_entries (workspace, category, amount_usd, actor, note, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (ws, cat, amt, (actor or "user").strip(), (note or "").strip(), _now_iso()),
        )
    audit_record(ws, actor, "finance.entry", "ok", f"Movimiento financiero [{cat}] ${amt:.2f}: {note[:80]}")
    return {"ok": True, "workspace": ws, "category": cat, "amountUsd": amt}


def finance_summary(workspace: str = "") -> dict[str, Any]:
    with _db() as conn:
        if workspace.strip():
            rows = conn.execute(
                "SELECT * FROM finance_entries WHERE workspace=? ORDER BY id DESC LIMIT 100",
                (workspace.strip(),),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM finance_entries ORDER BY id DESC LIMIT 100").fetchall()

    revenue = 0.0
    marketing = 0.0
    ops = 0.0
    llm_tokens = 0.0
    refunds = 0.0
    entries = []
    for r in rows:
        amt = float(r["amount_usd"])
        cat = r["category"]
        if cat == "revenue":
            revenue += amt
        elif cat == "marketing":
            marketing += amt
        elif cat == "ops":
            ops += amt
        elif cat == "llm_tokens":
            llm_tokens += amt
        elif cat == "refund":
            refunds += amt
        entries.append({
            "id": r["id"],
            "workspace": r["workspace"],
            "category": cat,
            "amountUsd": amt,
            "actor": r["actor"],
            "note": r["note"],
            "createdAt": r["created_at"],
        })

    total_costs = marketing + ops + llm_tokens + refunds
    net_profit = revenue - total_costs
    margin_pct = round((net_profit / revenue) * 100.0, 2) if revenue > 0 else 0.0
    roi_pct = round((net_profit / total_costs) * 100.0, 2) if total_costs > 0 else 0.0
    return {
        "ok": True,
        "workspace": workspace or "ALL",
        "revenueUsd": round(revenue, 2),
        "marketingUsd": round(marketing, 2),
        "opsUsd": round(ops, 2),
        "llmTokensUsd": round(llm_tokens, 2),
        "refundsUsd": round(refunds, 2),
        "totalCostsUsd": round(total_costs, 2),
        "netProfitUsd": round(net_profit, 2),
        "marginPct": margin_pct,
        "roiPct": roi_pct,
        "entries": entries[:30],
    }


# ---------------------------------------------------------------------------
# 3. Shared Knowledge Graph (Memoria Episódica Compartida por Grupo)
# ---------------------------------------------------------------------------
def kg_add_node(workspace: str, author_bot: str, kind: str, title: str, content: str, tags: list[str] | None = None) -> dict[str, Any]:
    ws = (workspace or "default").strip()
    if not title.strip() or not content.strip():
        return {"ok": False, "error": "Título y contenido son obligatorios."}
    k = (kind or "lesson").strip().lower()
    if k not in ("fact", "decision", "lesson", "error", "sop"):
        k = "lesson"
    tag_str = ",".join(t.strip() for t in (tags or []) if t.strip())
    with _db() as conn:
        cur = conn.execute(
            "INSERT INTO kg_nodes (workspace, author_bot, kind, title, content, tags, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (ws, (author_bot or "system").strip(), k, title.strip(), content.strip(), tag_str, _now_iso()),
        )
        node_id = cur.lastrowid
    audit_record(ws, author_bot, "kg.publish", "ok", f"Memoria [{k}] publicada: {title[:70]}")
    return {"ok": True, "id": node_id, "workspace": ws, "kind": k, "title": title.strip()}


def kg_query(query: str = "", workspace: str = "", limit: int = 20) -> dict[str, Any]:
    q = (query or "").strip()
    ws = (workspace or "").strip()
    with _db() as conn:
        sql = "SELECT * FROM kg_nodes WHERE 1=1"
        params: list[Any] = []
        if ws:
            sql += " AND workspace=?"
            params.append(ws)
        if q:
            sql += " AND (title LIKE ? OR content LIKE ? OR tags LIKE ? OR author_bot LIKE ?)"
            like = f"%{q}%"
            params.extend([like, like, like, like])
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(max(1, min(100, int(limit or 20))))
        rows = conn.execute(sql, params).fetchall()
    nodes = [
        {
            "id": r["id"],
            "workspace": r["workspace"],
            "authorBot": r["author_bot"],
            "kind": r["kind"],
            "title": r["title"],
            "content": r["content"],
            "tags": [t for t in r["tags"].split(",") if t],
            "createdAt": r["created_at"],
        }
        for r in rows
    ]
    return {"ok": True, "count": len(nodes), "nodes": nodes}


# ---------------------------------------------------------------------------
# 4. Audit Trail Replay (Registro Inmutable de Acciones Críticas)
# ---------------------------------------------------------------------------
def audit_record(
    workspace: str,
    actor: str,
    action: str,
    status: str = "ok",
    summary: str = "",
    evidence_path: str = "",
) -> dict[str, Any]:
    with _db() as conn:
        cur = conn.execute(
            "INSERT INTO audit_events (workspace, actor, action, status, summary, evidence_path, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                (workspace or "default").strip(),
                (actor or "system").strip(),
                (action or "event").strip(),
                (status or "ok").strip(),
                (summary or "").strip(),
                (evidence_path or "").strip(),
                _now_iso(),
            ),
        )
        eid = cur.lastrowid
    return {"ok": True, "id": eid}


def audit_list(workspace: str = "", limit: int = 50) -> dict[str, Any]:
    ws = (workspace or "").strip()
    with _db() as conn:
        if ws:
            rows = conn.execute(
                "SELECT * FROM audit_events WHERE workspace=? ORDER BY id DESC LIMIT ?",
                (ws, max(1, min(200, int(limit or 50)))),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM audit_events ORDER BY id DESC LIMIT ?",
                (max(1, min(200, int(limit or 50))),),
            ).fetchall()
    events = [
        {
            "id": r["id"],
            "workspace": r["workspace"],
            "actor": r["actor"],
            "action": r["action"],
            "status": r["status"],
            "summary": r["summary"],
            "evidencePath": r["evidence_path"],
            "createdAt": r["created_at"],
        }
        for r in rows
    ]
    return {"ok": True, "count": len(events), "events": events}


# ---------------------------------------------------------------------------
# 5. License Verification (Client-side in Harness; Issued by andromeda-web /admin)
# ---------------------------------------------------------------------------
def issue_license_key(plan: str, tenant_slug: str) -> str:
    p = (plan or "PRO").strip().upper()
    if p not in PLAN_FEATURES:
        p = "PRO"
    t = "".join(c for c in (tenant_slug or "USER").upper() if c.isalnum())[:10] or "USER"
    payload = f"ANDR-{p}-{t}"
    sig = hmac.new(LICENSE_SIGNING_SECRET.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:10].upper()
    return f"{payload}-{sig}"


def verify_license_key(license_key: str) -> dict[str, Any]:
    raw = (license_key or "").strip().upper()
    parts = raw.split("-")
    if len(parts) != 4 or parts[0] != "ANDR":
        return {"ok": False, "valid": False, "error": "Formato inválido. Debe ser ANDR-PLAN-TENANT-FIRMA."}
    _, plan, tenant, sig = parts
    if plan not in PLAN_FEATURES:
        return {"ok": False, "valid": False, "error": f"Plan desconocido: {plan}"}
    expected = hmac.new(
        LICENSE_SIGNING_SECRET.encode("utf-8"),
        f"ANDR-{plan}-{tenant}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:10].upper()
    if not hmac.compare_digest(sig, expected):
        return {"ok": False, "valid": False, "error": "Firma criptográfica inválida."}
    return {
        "ok": True,
        "valid": True,
        "plan": plan,
        "tenant": tenant,
        "entitlements": PLAN_FEATURES[plan],
    }



ANDROMEDA_WEB_URL = os.environ.get("ANDROMEDA_WEB_URL", "http://127.0.0.1:4880").rstrip("/")


def get_hardware_device_id() -> str:
    """Stable anonymized SHA-256 hardware fingerprint for anti-piracy seat binding."""
    import platform as _plat
    import socket as _sock
    import uuid as _uuid

    parts = [_plat.system(), _plat.machine(), _sock.gethostname()]
    mid_path = Path("/etc/machine-id")
    if mid_path.exists():
        try:
            parts.append(mid_path.read_text(encoding="utf-8").strip())
        except Exception:
            parts.append(str(_uuid.getnode()))
    else:
        parts.append(str(_uuid.getnode()))
    raw = "|".join(parts).encode("utf-8", errors="ignore")
    return "dev_" + hashlib.sha256(raw).hexdigest()[:24]


def get_device_metadata() -> dict[str, str]:
    import platform as _plat
    import socket as _sock

    return {
        "deviceId": get_hardware_device_id(),
        "deviceName": _sock.gethostname()[:80],
        "platform": f"{_plat.system()} {_plat.machine()}"[:60],
    }


def _verify_license_online(
    license_key: str,
    device_id: str | None = None,
    device_name: str | None = None,
) -> dict[str, Any] | None:
    """Ask andromeda-web if this license is active and within device seat limits.
    Strictly propagates HTTP 401/403 (revoked / seatLimitReached) without falling back to offline mode.
    Returns None ONLY if the web server is unreachable.
    """
    import urllib.error
    import urllib.request

    meta = get_device_metadata()
    try:
        payload = json.dumps(
            {
                "licenseKey": license_key.strip().upper(),
                "deviceId": (device_id or meta["deviceId"]).strip(),
                "deviceName": (device_name or meta["deviceName"]).strip(),
                "platform": meta["platform"],
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{ANDROMEDA_WEB_URL}/api/license/verify",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            if resp.status == 200:
                return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            err_body = json.loads(exc.read().decode("utf-8"))
            if isinstance(err_body, dict):
                err_body.setdefault("valid", False)
                err_body.setdefault("ok", False)
                return err_body
        except Exception:
            return {"ok": False, "valid": False, "error": f"License server HTTP {exc.code}"}
    except Exception:
        return None
    return None


def _detect_repo_version() -> str:
    try:
        pkg = Path(__file__).resolve().parents[4] / "package.json"
        if pkg.exists():
            v = str(json.loads(pkg.read_text(encoding="utf-8")).get("version") or "").strip()
            if v:
                return v
    except Exception:
        pass
    return "2.0.3"


def check_app_updates(current_version: str | None = None) -> dict[str, Any]:
    if not current_version:
        current_version = _detect_repo_version()
    """Query andromeda-web /api/releases/latest for app updates."""
    import urllib.request

    def _ver_tuple(v: str) -> tuple[int, ...]:
        nums = []
        for part in (v or "0").lstrip("vV").split("."):
            digits = "".join(ch for ch in part if ch.isdigit())
            nums.append(int(digits) if digits else 0)
        return tuple(nums) or (0,)

    try:
        with urllib.request.urlopen(f"{ANDROMEDA_WEB_URL}/api/releases/latest", timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            latest = str(data.get("version") or current_version)
            return {
                "ok": True,
                "currentVersion": current_version,
                "latestVersion": latest,
                "updateAvailable": _ver_tuple(latest) > _ver_tuple(current_version),
                "downloadUrl": str(data.get("downloadUrl") or f"{ANDROMEDA_WEB_URL}/download"),
                "releaseNotes": str(data.get("releaseNotes") or ""),
                "assets": data.get("assets") or {},
            }
    except Exception as exc:
        return {
            "ok": False,
            "currentVersion": current_version,
            "latestVersion": current_version,
            "updateAvailable": False,
            "downloadUrl": f"{ANDROMEDA_WEB_URL}/download",
            "releaseNotes": "",
            "error": str(exc),
        }


def activate_license(
    license_key: str,
    device_id: str | None = None,
    device_name: str | None = None,
) -> dict[str, Any]:
    res = verify_license_key(license_key)
    if not res.get("valid"):
        return res
    meta = get_device_metadata()
    eff_device_id = (device_id or meta["deviceId"]).strip()
    eff_device_name = (device_name or meta["deviceName"]).strip()
    online = _verify_license_online(license_key, device_id=eff_device_id, device_name=eff_device_name)
    verification_mode = "offline-hmac"
    active_devices = 1
    max_devices = 2
    if online is not None:
        if not online.get("valid"):
            return {
                "ok": False,
                "valid": False,
                "seatLimitReached": bool(online.get("seatLimitReached")),
                "revoked": bool(online.get("revoked")),
                "activeDevices": online.get("activeDevices"),
                "maxDevices": online.get("maxDevices"),
                "error": online.get("error") or "License suspended, revoked, or device seat limit reached.",
                "verificationMode": "online",
            }
        verification_mode = "online"
        active_devices = int(online.get("activeDevices") or 1)
        max_devices = int(online.get("maxDevices") or 2)
    ANDROMEDA_HOME.mkdir(parents=True, exist_ok=True)
    record = {
        "licenseKey": license_key.strip().upper(),
        "plan": res["plan"],
        "tenant": res["tenant"],
        "deviceId": eff_device_id,
        "activeDevices": active_devices,
        "maxDevices": max_devices,
        "activatedAt": _now_iso(),
        "verificationMode": verification_mode,
    }
    LICENSE_PATH.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    audit_record(res["tenant"], "user", "license.activate", "ok", f"License {res['plan']} activated for {res['tenant']} ({verification_mode}, seats {active_devices}/{max_devices})")
    return {"ok": True, **record, "entitlements": res["entitlements"]}


def get_license_status() -> dict[str, Any]:
    if LICENSE_PATH.exists():
        try:
            rec = json.loads(LICENSE_PATH.read_text(encoding="utf-8"))
            key = rec.get("licenseKey", "")
            v = verify_license_key(key)
            if v.get("valid"):
                online = _verify_license_online(
                    key,
                    device_id=str(rec.get("deviceId") or "") or None,
                    device_name=str(rec.get("deviceName") or "") or None,
                )
                if online is not None and not online.get("valid"):
                    return {
                        "ok": True,
                        "active": False,
                        "suspended": True,
                        "plan": "COMMUNITY",
                        "tenant": v["tenant"],
                        "licenseKeyMasked": _mask(key),
                        "verificationMode": "online",
                        "error": online.get("error") or "Licencia suspendida o revocada.",
                        "entitlements": PLAN_FEATURES["COMMUNITY"],
                    }
                return {
                    "ok": True,
                    "active": True,
                    "plan": v["plan"],
                    "tenant": v["tenant"],
                    "licenseKeyMasked": _mask(key),
                    "activatedAt": rec.get("activatedAt"),
                    "verificationMode": "online" if online is not None else "offline-hmac",
                    "entitlements": v["entitlements"],
                }
        except Exception:
            pass
    return {
        "ok": True,
        "active": False,
        "plan": "COMMUNITY",
        "tenant": "LOCAL",
        "verificationMode": "none",
        "entitlements": PLAN_FEATURES["COMMUNITY"],
    }


# ---------------------------------------------------------------------------
# 6. Token Saver (lean-ctx Rust Context Gateway — 60-99% Token Reduction)
# ---------------------------------------------------------------------------
def get_token_saver_status() -> dict[str, Any]:
    import shutil
    import subprocess

    bundled_dirs = [
        Path(__file__).resolve().parents[4] / "resources" / "bin",
        Path.cwd() / "resources" / "bin",
    ]
    extra_paths = [str(d) for d in bundled_dirs] + [
        str(Path.home() / ".cargo" / "bin"),
        "/usr/local/bin",
        str(Path.home() / ".local" / "bin"),
    ]
    env_path = os.pathsep.join(extra_paths + [os.environ.get("PATH", "")])
    bin_path = shutil.which("lean-ctx", path=env_path) or shutil.which("lean-ctx.exe", path=env_path)
    is_bundled = bool(bin_path and any(str(d) in str(Path(bin_path).resolve()) for d in bundled_dirs if d.exists()))
    if not bin_path:
        return {
            "ok": True,
            "installed": False,
            "engine": "lean-ctx",
            "version": "",
            "statusText": "No instalado aún. Ejecuta: cargo install lean-ctx && lean-ctx setup",
        }
    ver = ""
    st_text = ""
    try:
        p = subprocess.run([bin_path, "--version"], capture_output=True, text=True, timeout=6)
        ver = (p.stdout or p.stderr or "").strip()
    except Exception:
        pass
    try:
        p2 = subprocess.run([bin_path, "status"], capture_output=True, text=True, timeout=8)
        st_text = ((p2.stdout or "") + "\n" + (p2.stderr or "")).strip()[:1200]
    except Exception:
        pass
    return {
        "ok": True,
        "installed": True,
        "engine": "lean-ctx",
        "binaryPath": bin_path,
        "bundled": is_bundled,
        "version": ver,
        "statusText": st_text or "lean-ctx activo (compresión AST + Shell Hook + caché MCP).",
    }
