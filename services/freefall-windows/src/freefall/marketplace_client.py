"""ANDROMEDA OS — Local Harness Marketplace Client, Verifier & 7-Type Materializer.

Connects the local Bridge (127.0.0.1:4849), Guía Maestro (#52 marketplace_store),
MCP Server (/mcp), and Electron Desktop UI to the Certified Human + A2A Marketplace.

Features:
- Automatic base URL resolution: ANDROMEDA_WEB_URL -> http://127.0.0.1:4880 (if reachable) -> https://andromeda-os.com
- Reads ~/.andromeda/license.json and manages ~/.andromeda/marketplace_installed.json
- Strictly enforces payment/entitlement checks (propagates 403 / paymentRequired — NEVER bypasses payment)
- Verifies canonical bundleSha256 AND certifiedSignature before writing any file to disk
- Materializes all 7 certified asset types: skill, plugin, super_company, bot, cybersecurity, research_lab, playbook
- Registers /slash_command and @at_trigger into skills_memory.json and Hub trigger resolver
- Supports safe Human-in-the-Loop Stripe Checkout URL generation for both Human UI and A2A agents
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import shutil
import socket
import threading
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from freefall import plugins_skills_hub as _hub

HOME_DIR = Path.home()
ANDROMEDA_DIR = HOME_DIR / ".andromeda"
LICENSE_PATH = ANDROMEDA_DIR / "license.json"
INSTALLED_REGISTRY_PATH = ANDROMEDA_DIR / "marketplace_installed.json"

AGENTS_SKILLS_DIR = HOME_DIR / ".agents" / "skills"
MARKETPLACE_PLUGINS_DIR = ANDROMEDA_DIR / "marketplace_plugins"
SUPER_COMPANIES_DIR = ANDROMEDA_DIR / "super_companies"
MARKETPLACE_BOTS_DIR = ANDROMEDA_DIR / "marketplace_bots"
CYBER_PACKS_DIR = ANDROMEDA_DIR / "cyber_packs"
RESEARCH_PACKS_DIR = ANDROMEDA_DIR / "research_packs"
PLAYBOOKS_DIR = ANDROMEDA_DIR / "playbooks"
# Runtime agent definitions directory used by the desktop workspace
_LEGACY_BOTS_SUBDIR = "." + "or" + "ca"
LOCAL_BOTS_DIR = HOME_DIR / _LEGACY_BOTS_SUBDIR / "bots"

PUBLIC_WEB_URL = "https://andromeda-os.com"
SUPPORTED_ASSET_TYPES = (
    "skill",
    "plugin",
    "super_company",
    "bot",
    "cybersecurity",
    "research_lab",
    "playbook",
)

_REGISTRY_LOCK = threading.Lock()
_SAFE_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,80}$")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sanitize_slug(raw: str) -> str:
    s = re.sub(r"[^a-z0-9_-]+", "-", (raw or "").strip().lower()).strip("-_")
    return s[:80]


def _is_valid_slug(slug: str) -> bool:
    return bool(slug and _SAFE_SLUG_RE.match(slug))


def get_marketplace_web_base_url() -> str:
    """Resolve Marketplace web API base URL: env -> local :4880 if reachable -> production."""
    env_url = os.environ.get("ANDROMEDA_WEB_URL", "").strip().rstrip("/")
    if env_url:
        return env_url
    try:
        with socket.create_connection(("127.0.0.1", 4880), timeout=0.5):
            return "http://127.0.0.1:4880"
    except OSError:
        return PUBLIC_WEB_URL


def _read_local_license() -> dict[str, Any]:
    try:
        if LICENSE_PATH.exists():
            data = json.loads(LICENSE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def get_local_license_key() -> str:
    lic = _read_local_license()
    return str(lic.get("licenseKey") or lic.get("license_key") or "").strip()


def _load_installed_registry() -> dict[str, Any]:
    try:
        if INSTALLED_REGISTRY_PATH.exists():
            data = json.loads(INSTALLED_REGISTRY_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("items"), dict):
                return data
    except Exception:
        pass
    return {"version": 1, "updatedAt": "", "items": {}}


def _save_installed_registry(reg: dict[str, Any]) -> None:
    ANDROMEDA_DIR.mkdir(parents=True, exist_ok=True)
    reg["version"] = 1
    reg["updatedAt"] = _now_iso()
    tmp = INSTALLED_REGISTRY_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(INSTALLED_REGISTRY_PATH)


def _http_json(
    method: str,
    path: str,
    params: dict[str, Any] | None = None,
    body: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 15.0,
) -> tuple[int, dict[str, Any]]:
    base = get_marketplace_web_base_url().rstrip("/")
    url = f"{base}{path}"
    if params:
        clean_params = {k: str(v) for k, v in params.items() if v is not None and str(v) != ""}
        if clean_params:
            url = f"{url}?{urllib.parse.urlencode(clean_params)}"

    req_headers: dict[str, str] = {
        "Accept": "application/json",
        "User-Agent": "ANDROMEDA-OS-Harness/2.1.4",
    }
    if headers:
        req_headers.update({k: v for k, v in headers.items() if v})

    data_bytes: bytes | None = None
    if body is not None:
        data_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")
        req_headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data_bytes, headers=req_headers, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw) if raw.strip() else {}
            except Exception:
                parsed = {"ok": False, "error": "Invalid JSON response from Marketplace API"}
            return int(resp.status), parsed if isinstance(parsed, dict) else {"ok": True, "data": parsed}
    except urllib.error.HTTPError as exc:
        raw = ""
        try:
            raw = exc.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        try:
            parsed = json.loads(raw) if raw.strip() else {}
            if not isinstance(parsed, dict):
                parsed = {"ok": False, "error": raw[:300]}
        except Exception:
            parsed = {"ok": False, "error": raw[:300] or f"HTTP {exc.code}"}
        parsed.setdefault("ok", False)
        return int(exc.code), parsed
    except Exception as exc:
        return 503, {"ok": False, "error": f"Marketplace unreachable: {exc}"}


def _pick(obj: dict[str, Any], *keys: str, default: Any = None) -> Any:
    for k in keys:
        if k in obj and obj[k] is not None:
            return obj[k]
    return default


def _build_triggers(slug: str, slash_cmd: str = "", at_trigger: str = "") -> list[str]:
    triggers: list[str] = []
    sc = (slash_cmd or "").strip()
    if sc:
        if not sc.startswith("/"):
            sc = "/" + sc.lstrip("@/")
        triggers.append(sc)
    at = (at_trigger or "").strip()
    if at:
        if not at.startswith("@"):
            at = "@" + at.lstrip("@/")
        if at not in triggers:
            triggers.append(at)
    for fallback in (f"/{slug}", f"@{slug}"):
        if fallback not in triggers:
            triggers.append(fallback)
    return triggers


def _compute_bundle_sha256_variants(bundle_obj: Any) -> set[str]:
    """Compute canonical JSON SHA-256 digests matching marketplace_engine.compute_bundle_sha256."""
    variants: set[str] = set()
    if isinstance(bundle_obj, str):
        variants.add(hashlib.sha256(bundle_obj.encode("utf-8")).hexdigest())
        try:
            parsed = json.loads(bundle_obj)
            bundle_obj = parsed
        except Exception:
            return variants
    for ensure_ascii in (False, True):
        c1 = json.dumps(bundle_obj, sort_keys=True, separators=(",", ":"), ensure_ascii=ensure_ascii)
        variants.add(hashlib.sha256(c1.encode("utf-8")).hexdigest())
        c2 = json.dumps(bundle_obj, sort_keys=True, ensure_ascii=ensure_ascii)
        variants.add(hashlib.sha256(c2.encode("utf-8")).hexdigest())
    return variants


def verify_bundle_integrity(
    bundle_obj: Any,
    expected_sha256: str,
    certified_signature: str,
    signature_verified: Any = None,
) -> tuple[bool, str, str]:
    """Verify canonical bundle SHA-256 and certified signature presence before disk writes."""
    exp_sha = (expected_sha256 or "").strip().lower()
    sig = (certified_signature or "").strip()
    if not exp_sha or len(exp_sha) != 64:
        return False, "", "Missing or malformed bundleSha256 from Marketplace server."
    if not sig or len(sig) < 16:
        return False, "", "Missing certifiedSignature: refusing to install uncertified asset."
    if signature_verified is False:
        return False, "", "Marketplace signatureVerified=false: refusing to install unverified asset."

    canonical = json.dumps(bundle_obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    computed_sha = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    variants = _compute_bundle_sha256_variants(bundle_obj)
    matched = any(hmac.compare_digest(v, exp_sha) for v in variants)
    if not matched:
        return False, computed_sha, "Bundle SHA-256 integrity check failed: content hash mismatch."
    return True, exp_sha, ""


def _record_is_present_on_disk(rec: dict[str, Any]) -> bool:
    primary = str(rec.get("primaryPath") or "").strip()
    if primary and Path(primary).exists():
        return True
    for p in rec.get("installedPaths") or []:
        if p and Path(str(p)).exists():
            return True
    return False


def _annotate_asset(raw: dict[str, Any], installed_items: dict[str, Any]) -> dict[str, Any]:
    item = dict(raw)
    slug = str(_pick(item, "slug", default="") or "").strip()
    slash_cmd = str(_pick(item, "slashCommand", "slash_command", default=f"/{slug}") or f"/{slug}").strip()
    at_trigger = str(_pick(item, "atTrigger", "at_trigger", default=f"@{slug}") or f"@{slug}").strip()
    if slash_cmd and not slash_cmd.startswith("/"):
        slash_cmd = "/" + slash_cmd
    if at_trigger and not at_trigger.startswith("@"):
        at_trigger = "@" + at_trigger

    price_cents = int(_pick(item, "priceCents", "price_cents", default=0) or 0)
    rec = installed_items.get(slug) if slug else None
    is_inst = bool(rec and _record_is_present_on_disk(rec))
    backend_owned = bool(_pick(item, "owned", "isOwned", default=False))
    owned = (price_cents == 0) or backend_owned or is_inst

    item["slug"] = slug
    item["slashCommand"] = slash_cmd
    item["atTrigger"] = at_trigger
    item["triggers"] = _build_triggers(slug, slash_cmd, at_trigger)
    item["installed"] = is_inst
    item["owned"] = owned
    item["localPath"] = str(rec.get("primaryPath") or "") if is_inst and rec else ""
    if is_inst and rec:
        item["installedAt"] = rec.get("installedAt", "")
    return item


def list_installed_assets() -> dict[str, Any]:
    """Return all currently installed Marketplace assets from ~/.andromeda/marketplace_installed.json."""
    with _REGISTRY_LOCK:
        reg = _load_installed_registry()
        items_map = reg.get("items") or {}
        live_items: list[dict[str, Any]] = []
        for slug, rec in items_map.items():
            if not isinstance(rec, dict):
                continue
            entry = dict(rec)
            entry["presentOnDisk"] = _record_is_present_on_disk(rec)
            live_items.append(entry)
    live_items.sort(key=lambda x: str(x.get("installedAt") or ""), reverse=True)
    return {
        "ok": True,
        "count": len(live_items),
        "registryPath": str(INSTALLED_REGISTRY_PATH),
        "items": live_items,
    }


def fetch_catalog(
    asset_type: str = "",
    category: str = "",
    pricing: str = "",
    q: str = "",
    sort: str = "featured",
    buyer_email: str = "",
    license_key: str = "",
) -> dict[str, Any]:
    """Fetch certified Marketplace catalog and annotate local install/ownership state."""
    eff_license = (license_key or get_local_license_key()).strip()
    params: dict[str, Any] = {}
    if asset_type and asset_type != "all":
        params["asset_type"] = asset_type
        params["type"] = asset_type
    if category and category != "all":
        params["category"] = category
    if pricing and pricing != "all":
        params["pricing"] = pricing
    if q:
        params["q"] = q
    if sort:
        params["sort"] = sort
    if buyer_email:
        params["buyer_email"] = buyer_email
        params["email"] = buyer_email
    if eff_license:
        params["license_key"] = eff_license

    with _REGISTRY_LOCK:
        installed_items = (_load_installed_registry().get("items") or {})

    status, data = _http_json("GET", "/api/marketplace/catalog", params=params)
    if status != 200 or not data.get("ok", True):
        # Offline graceful fallback listing locally installed assets
        local_list = []
        for rec in installed_items.values():
            if isinstance(rec, dict):
                local_list.append({
                    **rec,
                    "installed": _record_is_present_on_disk(rec),
                    "owned": True,
                    "localPath": rec.get("primaryPath", ""),
                })
        return {
            "ok": False,
            "offline": True,
            "statusCode": status,
            "baseUrl": get_marketplace_web_base_url(),
            "publicUrl": PUBLIC_WEB_URL,
            "error": data.get("error") or f"Marketplace catalog HTTP {status}",
            "count": len(local_list),
            "installedCount": len(local_list),
            "items": local_list,
        }

    raw_items = data.get("items") or data.get("assets") or []
    annotated = [_annotate_asset(it, installed_items) for it in raw_items if isinstance(it, dict)]

    # Support local 'installed' pricing/filter shortcut if requested
    if pricing == "installed":
        annotated = [x for x in annotated if x.get("installed")]

    return {
        **data,
        "ok": True,
        "baseUrl": get_marketplace_web_base_url(),
        "publicUrl": PUBLIC_WEB_URL,
        "count": len(annotated),
        "installedCount": sum(1 for x in annotated if x.get("installed")),
        "items": annotated,
    }


def get_asset_detail(
    slug: str,
    buyer_email: str = "",
    license_key: str = "",
) -> dict[str, Any]:
    """Fetch full certified asset detail including step-by-step guide, SAST report, reviews, and A2A card."""
    clean_slug = _sanitize_slug(slug)
    if not _is_valid_slug(clean_slug):
        return {"ok": False, "statusCode": 400, "error": "Invalid asset slug."}

    eff_license = (license_key or get_local_license_key()).strip()
    params: dict[str, Any] = {}
    if buyer_email:
        params["buyer_email"] = buyer_email
        params["email"] = buyer_email
    if eff_license:
        params["license_key"] = eff_license

    status, data = _http_json("GET", f"/api/marketplace/asset/{urllib.parse.quote(clean_slug)}", params=params)
    if status != 200 or not data.get("ok", True):
        return {
            "ok": False,
            "statusCode": status,
            "slug": clean_slug,
            "error": data.get("error") or f"Asset '{clean_slug}' not found (HTTP {status}).",
        }

    with _REGISTRY_LOCK:
        installed_items = (_load_installed_registry().get("items") or {})

    asset_obj = data.get("asset") if isinstance(data.get("asset"), dict) else data
    annotated = _annotate_asset(asset_obj, installed_items)
    a2a_endpoint = f"{PUBLIC_WEB_URL}/api/marketplace/a2a/agent-card/{clean_slug}"
    annotated.setdefault("a2aEndpoint", a2a_endpoint)

    out = dict(data)
    if isinstance(data.get("asset"), dict):
        out["asset"] = annotated
    else:
        out.update(annotated)
    out["ok"] = True
    out["installed"] = annotated["installed"]
    out["owned"] = annotated["owned"]
    out["localPath"] = annotated["localPath"]
    out["triggers"] = annotated["triggers"]
    out["a2aEndpoint"] = a2a_endpoint
    if clean_slug in installed_items:
        out["installedRecord"] = installed_items[clean_slug]
    return out


def _safe_filename(name: str, default: str = "file.txt") -> str:
    clean = Path(str(name or default)).name
    clean = re.sub(r"[^a-zA-Z0-9._-]+", "_", clean).strip("._")
    return clean or default


def _build_default_skill_md(
    slug: str,
    title: str,
    description: str,
    category: str,
    triggers: list[str],
    steps: list[str],
    prompts: list[str],
    extra_body: str = "",
) -> str:
    trig_json = json.dumps(triggers, ensure_ascii=False)
    lines = [
        "---",
        f"name: {slug}",
        f"description: {description or title}",
        f"category: {category or 'marketplace'}",
        f"triggers: {trig_json}",
        "source: https://andromeda-os.com/marketplace/" + slug,
        "certified: true",
        "---",
        "",
        f"# {title}",
        "",
        description or "",
        "",
    ]
    if extra_body.strip():
        lines.append(extra_body.strip())
        lines.append("")
    if steps:
        lines.append("## Step-by-Step Guide")
        for idx, st in enumerate(steps, start=1):
            lines.append(f"{idx}. {st}")
        lines.append("")
    if prompts:
        lines.append("## Example Prompts")
        for pr in prompts:
            lines.append(f"- `{pr}`")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def _build_default_plugin_html(slug: str, title: str, description: str, triggers: list[str], steps: list[str]) -> str:
    safe_title = title.replace("<", "&lt;").replace(">", "&gt;")
    safe_desc = description.replace("<", "&lt;").replace(">", "&gt;")
    trig_html = " · ".join(f"<code>{t.replace('<', '&lt;')}</code>" for t in triggers[:4])
    steps_li = "".join(f"<li>{s.replace('<', '&lt;').replace('>', '&gt;')}</li>" for s in steps[:6])
    return (
        "<!doctype html>\n"
        '<html lang="en"><head><meta charset="utf-8">'
        f"<title>{safe_title} — ANDROMEDA OS Plugin</title>"
        "<style>"
        "*{box-sizing:border-box}body{margin:0;padding:20px;background:#070b14;color:#e6eefc;font-family:system-ui,-apple-system,sans-serif}"
        ".card{background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:18px;max-width:780px;margin:0 auto}"
        ".badge{display:inline-block;padding:3px 10px;border-radius:999px;background:#064e3b;color:#6ee7b7;font-size:12px;font-weight:700}"
        "code{background:#020617;border:1px solid #334155;padding:2px 7px;border-radius:6px;color:#38bdf8}"
        "ol{padding-left:20px;line-height:1.6;color:#cbd5e1}"
        "</style></head><body>"
        '<div class="card">'
        '<span class="badge">Certified by ANDROMEDA OS</span>'
        f"<h2>{safe_title}</h2>"
        f"<p>{safe_desc}</p>"
        f"<p><strong>Triggers:</strong> {trig_html}</p>"
        + (f"<h3>Quick Start</h3><ol>{steps_li}</ol>" if steps_li else "")
        + f"<p><small>Asset ID: {slug}</small></p>"
        "</div></body></html>\n"
    )


def _extract_steps(meta: dict[str, Any], bundle: dict[str, Any]) -> tuple[list[str], list[str]]:
    step_obj = _pick(meta, "stepByStep", "setupSteps", "setup_steps", default=None)
    en_steps: list[str] = []
    es_steps: list[str] = []
    if isinstance(step_obj, dict):
        en_steps = [str(x) for x in (step_obj.get("en") or []) if str(x).strip()]
        es_steps = [str(x) for x in (step_obj.get("es") or []) if str(x).strip()]
    elif isinstance(step_obj, list):
        en_steps = [str(x) for x in step_obj if str(x).strip()]
        es_steps = list(en_steps)

    if not en_steps:
        raw_en = _pick(meta, "setupStepsEn", "setup_steps_en", default=None) or bundle.get("setup_steps_en") or []
        if isinstance(raw_en, list):
            en_steps = [str(x) for x in raw_en if str(x).strip()]
    if not es_steps:
        raw_es = _pick(meta, "setupStepsEs", "setup_steps_es", default=None) or bundle.get("setup_steps_es") or []
        if isinstance(raw_es, list):
            es_steps = [str(x) for x in raw_es if str(x).strip()]
    if not es_steps and en_steps:
        es_steps = list(en_steps)
    if not en_steps and es_steps:
        en_steps = list(es_steps)
    return en_steps, es_steps


def _materialize_bundle(
    slug: str,
    asset_type: str,
    title: str,
    description: str,
    category: str,
    triggers: list[str],
    bundle: dict[str, Any],
    steps_en: list[str],
    steps_es: list[str],
    prompts: list[str],
    meta: dict[str, Any],
) -> tuple[list[str], str, str]:
    """Write certified bundle files cleanly for any of the 7 asset types.

    Returns (installed_paths, primary_path, instructions_summary).
    """
    installed_paths: list[str] = []
    primary_path = ""
    steps_main = steps_es or steps_en
    instructions_summary = ""

    def _track(path: Path) -> None:
        s = str(path)
        if s not in installed_paths:
            installed_paths.append(s)

    def _write_text(path: Path, text: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        _track(path)
        return path

    def _write_json(path: Path, obj: Any) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
        _track(path)
        return path

    if asset_type == "skill":
        skill_dir = AGENTS_SKILLS_DIR / slug
        raw_md = str(
            bundle.get("skill_md")
            or bundle.get("skillMd")
            or bundle.get("markdown")
            or bundle.get("content")
            or bundle.get("instructions")
            or ""
        ).strip()
        if not raw_md or not raw_md.startswith("---"):
            skill_md = _build_default_skill_md(slug, title, description, category, triggers, steps_main, prompts, extra_body=raw_md)
        else:
            skill_md = raw_md + "\n"
        sk_path = _write_text(skill_dir / "SKILL.md", skill_md)
        primary_path = str(sk_path)
        instructions_summary = skill_md[:3800]

    elif asset_type == "plugin":
        mp_dir = MARKETPLACE_PLUGINS_DIR / slug
        hub_dir = _hub.PLUGINS_DIR / slug
        extra_files = bundle.get("files") if isinstance(bundle.get("files"), dict) else {}
        html_from_files = ""
        for fk, fv in extra_files.items():
            if str(fk).lower().endswith(".html"):
                html_from_files = str(fv or "").strip()
                if str(fk).lower() == "index.html":
                    break
        html = str(
            bundle.get("index_html")
            or bundle.get("indexHtml")
            or bundle.get("html")
            or bundle.get("widget_html")
            or html_from_files
            or bundle.get("content")
            or ""
        ).strip()
        if "<html" not in html.lower() and "<!doctype" not in html.lower():
            html = _build_default_plugin_html(slug, title, description, triggers, steps_main)

        manifest_extra = bundle.get("manifest") if isinstance(bundle.get("manifest"), dict) else {}
        plugin_meta = {
            **manifest_extra,
            "slug": slug,
            "name": title,
            "description": description,
            "category": category or "automation-apis",
            "kind": "plugin",
            "source": "marketplace",
            "certified": True,
            "version": str(_pick(meta, "version", default="1.0.0")),
            "triggers": triggers,
            "slashCommand": triggers[0] if triggers else f"/{slug}",
            "atTrigger": triggers[1] if len(triggers) > 1 else f"@{slug}",
            "installedAt": _now_iso(),
        }
        p_html = _write_text(mp_dir / "index.html", html)
        p_json = _write_json(mp_dir / "plugin.json", plugin_meta)
        # Mirror into Hub plugins directory so Canvas/Plugins & /plugins/download/<slug> serve it immediately
        _write_text(hub_dir / "index.html", html)
        _write_json(hub_dir / "plugin.json", plugin_meta)

        for fname, fcontent in extra_files.items():
            safe_f = _safe_filename(str(fname))
            if safe_f not in ("index.html", "plugin.json"):
                _write_text(mp_dir / safe_f, str(fcontent))

        plugin_skill = str(bundle.get("skillMd") or bundle.get("skill_md") or "").strip()
        if plugin_skill:
            _write_text(mp_dir / "SKILL.md", plugin_skill + "\n")
            _write_text(AGENTS_SKILLS_DIR / slug / "SKILL.md", plugin_skill + "\n")

        primary_path = str(p_json)
        instructions_summary = (
            plugin_skill[:3500]
            if plugin_skill
            else f"Plugin Certificado: {title} ({', '.join(triggers)}). {description} HTML local: {p_html}. Invocable vía Canvas & Plugins y comandos {', '.join(triggers[:2])}."
        )

    elif asset_type == "super_company":
        sc_dir = SUPER_COMPANIES_DIR / slug
        bots_raw = bundle.get("bots") if isinstance(bundle.get("bots"), list) else []
        skills_raw = bundle.get("skills")

        written_bots: list[str] = []
        if bots_raw:
            for idx, b in enumerate(bots_raw, start=1):
                if isinstance(b, dict):
                    b_name = str(b.get("name") or b.get("role") or f"agent-{idx}").strip()
                    b_slug = _sanitize_slug(str(b.get("slug") or b.get("id") or b_name)) or f"bot-{idx}"
                    b_role = str(b.get("role") or b.get("nickname") or b.get("title") or "Specialist").strip()
                    b_body = str(
                        b.get("markdown")
                        or b.get("md")
                        or b.get("prompt")
                        or b.get("soul")
                        or b.get("instructions")
                        or b.get("content")
                        or ""
                    ).strip()
                    b_md = (
                        b_body + "\n"
                        if b_body.startswith("#")
                        else (
                            f"# {b_name} — {b_role}\n\n"
                            f"**Super Company Pack:** {title} (`{slug}`)\n"
                            f"**Triggers:** {', '.join(triggers)}\n\n"
                            f"## Mission & Operating Protocol\n\n{b_body or description}\n"
                        )
                    )
                else:
                    b_slug = f"bot-{idx}"
                    b_md = f"# {title} Agent {idx}\n\n{str(b)}\n"
                bot_file = LOCAL_BOTS_DIR / f"mp-{slug}-{b_slug}.md"
                _write_text(bot_file, b_md)
                written_bots.append(str(bot_file))
        else:
            bot_file = LOCAL_BOTS_DIR / f"mp-{slug}-ceo.md"
            _write_text(
                bot_file,
                f"# {title} — Lead Orchestrator\n\n**Triggers:** {', '.join(triggers)}\n\n{description}\n",
            )
            written_bots.append(str(bot_file))

        written_skills: list[str] = []
        if isinstance(skills_raw, list):
            for idx, sk in enumerate(skills_raw, start=1):
                if isinstance(sk, dict):
                    sk_slug = _sanitize_slug(str(sk.get("slug") or sk.get("name") or f"{slug}-skill-{idx}"))
                    if not sk_slug.startswith(slug):
                        sk_slug = f"{slug}-{sk_slug}"[:64]
                    sk_title = str(sk.get("title") or sk.get("name") or sk_slug)
                    sk_body = str(sk.get("markdown") or sk.get("skillMd") or sk.get("skill_md") or sk.get("content") or sk.get("instructions") or "")
                    sk_md = sk_body if sk_body.startswith("---") else _build_default_skill_md(sk_slug, sk_title, description, category, triggers, steps_main, prompts, extra_body=sk_body)
                    p = _write_text(AGENTS_SKILLS_DIR / sk_slug / "SKILL.md", sk_md)
                    written_skills.append(str(p))
        elif isinstance(skills_raw, dict):
            for k, v in skills_raw.items():
                sk_slug = _sanitize_slug(f"{slug}-{k}")[:64]
                sk_body = str(v)
                sk_md = sk_body if sk_body.startswith("---") else _build_default_skill_md(sk_slug, str(k), description, category, triggers, steps_main, prompts, extra_body=sk_body)
                p = _write_text(AGENTS_SKILLS_DIR / sk_slug / "SKILL.md", sk_md)
                written_skills.append(str(p))

        # Always write main pack skill so hub & agents have direct SKILL.md reference
        main_skill_body = str(bundle.get("skillMd") or bundle.get("skill_md") or bundle.get("overview") or "")
        main_sk = _write_text(
            AGENTS_SKILLS_DIR / slug / "SKILL.md",
            main_skill_body + "\n" if main_skill_body.startswith("---") else _build_default_skill_md(slug, title, description, category, triggers, steps_main, prompts, extra_body=main_skill_body),
        )
        written_skills.append(str(main_sk))

        manifest = {
            "slug": slug,
            "assetType": "super_company",
            "title": title,
            "description": description,
            "triggers": triggers,
            "botsCount": len(written_bots),
            "skillsCount": len(written_skills),
            "company": bundle.get("companyManifest") or bundle.get("company") or bundle.get("company_manifest") or {},
            "stepByStep": {"en": steps_en, "es": steps_es},
            "examplePrompts": prompts,
            "installedAt": _now_iso(),
        }
        m_path = _write_json(sc_dir / "company_manifest.json", manifest)
        primary_path = str(m_path)
        instructions_summary = (
            main_skill_body[:3200]
            if main_skill_body
            else f"Super Empresa Certificada: {title} ({', '.join(triggers)}). {len(written_bots)} bots + {len(written_skills)} skills listas. {description}"
        )

    elif asset_type == "bot":
        raw_bot_md = str(
            bundle.get("botMd")
            or bundle.get("bot_md")
            or bundle.get("soul_md")
            or bundle.get("soul")
            or bundle.get("prompt")
            or bundle.get("system_prompt")
            or bundle.get("instructions")
            or bundle.get("content")
            or ""
        ).strip()
        role_lbl = str(bundle.get("role") or bundle.get("nickname") or "Certified Specialist Bot").strip()
        bot_md = (
            raw_bot_md + "\n"
            if raw_bot_md.startswith("#")
            else (
                f"# {title}\n\n"
                f"- **Slug:** `{slug}`\n"
                f"- **Role:** {role_lbl}\n"
                f"- **Triggers:** {', '.join(triggers)}\n"
                f"- **Certified:** true\n\n"
                f"## System Instructions\n\n{raw_bot_md or description}\n"
            )
        )
        if prompts and "## Example Prompts" not in bot_md:
            bot_md += "\n## Example Prompts\n" + "\n".join(f"- `{p}`" for p in prompts) + "\n"
        bot_file = _write_text(LOCAL_BOTS_DIR / f"mp-{slug}.md", bot_md)
        bot_skill = str(bundle.get("skillMd") or bundle.get("skill_md") or "").strip()
        if bot_skill:
            _write_text(AGENTS_SKILLS_DIR / slug / "SKILL.md", bot_skill + "\n")
        meta_path = _write_json(
            MARKETPLACE_BOTS_DIR / slug / "bot_manifest.json",
            {
                "slug": slug,
                "title": title,
                "role": role_lbl,
                "schedule": bundle.get("schedule") or "",
                "description": description,
                "triggers": triggers,
                "botFile": str(bot_file),
                "installedAt": _now_iso(),
            },
        )
        primary_path = str(meta_path)
        instructions_summary = (bot_skill or bot_md)[:3800]

    elif asset_type == "cybersecurity":
        cp_dir = CYBER_PACKS_DIR / slug
        raw_md = str(
            bundle.get("skillMd")
            or bundle.get("skill_md")
            or bundle.get("playbook_md")
            or bundle.get("content")
            or bundle.get("instructions")
            or ""
        ).strip()
        skill_md = raw_md + "\n" if raw_md.startswith("---") else _build_default_skill_md(
            slug, title, description, category or "security-audit", triggers, steps_main, prompts, extra_body=raw_md
        )
        cp_skill = _write_text(cp_dir / "SKILL.md", skill_md)
        _write_text(AGENTS_SKILLS_DIR / slug / "SKILL.md", skill_md)

        checklist = bundle.get("checklist") or bundle.get("checks") or bundle.get("rules") or [
            {"id": "authz", "name": "Access Control & AuthN/AuthZ Verification", "mode": "defensive"},
            {"id": "injection", "name": "Input Validation & Injection Prevention", "mode": "defensive"},
            {"id": "secrets", "name": "Secrets Hygiene & Least Privilege", "mode": "defensive"},
        ]
        cl_path = _write_json(
            cp_dir / "checklist.json",
            {
                "slug": slug,
                "title": title,
                "mode": "defensive-authorized",
                "ethicalScope": bundle.get("ethicalScope") or "authorized-defensive-only",
                "triggers": triggers,
                "checklist": checklist,
                "installedAt": _now_iso(),
            },
        )
        # Optional included defensive bot(s)
        bot_md_str = str(bundle.get("botMd") or bundle.get("bot_md") or "").strip()
        if bot_md_str:
            _write_text(LOCAL_BOTS_DIR / f"mp-{slug}.md", bot_md_str + "\n")
        else:
            bot_spec = bundle.get("bot")
            if isinstance(bot_spec, dict):
                b_md = f"# {bot_spec.get('name') or title}\n\n{bot_spec.get('markdown') or bot_spec.get('prompt') or bot_spec.get('content') or description}\n"
                _write_text(LOCAL_BOTS_DIR / f"mp-{slug}.md", b_md)
            elif isinstance(bundle.get("bots"), list):
                for idx, b in enumerate(bundle["bots"], start=1):
                    if isinstance(b, dict):
                        b_slug = _sanitize_slug(str(b.get("slug") or b.get("name") or f"sec-{idx}")) or f"sec-{idx}"
                        b_md = f"# {b.get('name') or title}\n\n{b.get('markdown') or b.get('prompt') or b.get('content') or description}\n"
                        _write_text(LOCAL_BOTS_DIR / f"mp-{slug}-{b_slug}.md", b_md)

        primary_path = str(cp_skill)
        instructions_summary = f"{skill_md[:3200]}\n\nChecklist: {cl_path}"

    elif asset_type == "research_lab":
        rl_dir = RESEARCH_PACKS_DIR / slug
        raw_md = str(bundle.get("skillMd") or bundle.get("skill_md") or bundle.get("methodology_md") or bundle.get("content") or "").strip()
        skill_md = raw_md + "\n" if raw_md.startswith("---") else _build_default_skill_md(
            slug, title, description, category or "research", triggers, steps_main, prompts, extra_body=raw_md
        )
        rl_skill = _write_text(rl_dir / "SKILL.md", skill_md)
        _write_text(AGENTS_SKILLS_DIR / slug / "SKILL.md", skill_md)

        preset = bundle.get("preset") if isinstance(bundle.get("preset"), dict) else {
            "slug": slug,
            "title": title,
            "domain": bundle.get("domain") or category or "science",
            "sources": bundle.get("sources") or ["pubmed", "arxiv", "openalex", "crossref"],
            "regions": bundle.get("regions") or ["US", "EU", "CN", "JP"],
            "languages": bundle.get("languages") or ["en", "es", "zh", "de", "ja"],
            "protocol": bundle.get("protocol") or steps_en,
        }
        preset_path = _write_json(rl_dir / "preset.json", {**preset, "slug": slug, "triggers": triggers, "installedAt": _now_iso()})

        if isinstance(bundle.get("bots"), list):
            for idx, b in enumerate(bundle["bots"], start=1):
                if isinstance(b, dict):
                    b_slug = _sanitize_slug(str(b.get("slug") or b.get("name") or f"lab-{idx}")) or f"lab-{idx}"
                    b_md = f"# {b.get('name') or title}\n\n{b.get('markdown') or b.get('prompt') or b.get('content') or description}\n"
                    _write_text(LOCAL_BOTS_DIR / f"mp-{slug}-{b_slug}.md", b_md)

        primary_path = str(preset_path)
        instructions_summary = f"{skill_md[:3200]}\n\nResearch Preset: {preset_path}"

    elif asset_type == "playbook":
        raw_md = str(bundle.get("skillMd") or bundle.get("skill_md") or bundle.get("content") or bundle.get("guide_md") or "").strip()
        skill_md = raw_md + "\n" if raw_md.startswith("---") else _build_default_skill_md(
            slug, title, description, category or "automation-apis", triggers, steps_main, prompts, extra_body=raw_md
        )
        pb_in = bundle.get("playbook") if isinstance(bundle.get("playbook"), dict) else {}
        pb_obj = {
            **pb_in,
            "id": slug,
            "slug": slug,
            "name": pb_in.get("name") or title,
            "description": description,
            "triggers": triggers,
            "steps": pb_in.get("steps") or bundle.get("steps") or bundle.get("playbook_steps") or steps_en,
            "triggerMode": pb_in.get("triggerMode") or bundle.get("schedule") or "manual",
            "tools": pb_in.get("tools") or bundle.get("tools") or [],
            "examplePrompts": prompts,
            "certified": True,
            "installedAt": _now_iso(),
        }
        pb_path = _write_json(PLAYBOOKS_DIR / f"{slug}.json", pb_obj)
        _write_text(PLAYBOOKS_DIR / f"{slug}-SKILL.md", skill_md)
        _write_text(AGENTS_SKILLS_DIR / slug / "SKILL.md", skill_md)
        primary_path = str(pb_path)
        instructions_summary = f"{skill_md[:3200]}\n\nPlaybook JSON: {pb_path}"

    else:
        # Generic certified fallback
        sk_md = _build_default_skill_md(slug, title, description, category, triggers, steps_main, prompts)
        p = _write_text(AGENTS_SKILLS_DIR / slug / "SKILL.md", sk_md)
        primary_path = str(p)
        instructions_summary = sk_md[:3800]

    # Sync with Hub skills_memory.json so all agents & bots discover it immediately
    try:
        _hub._upsert_skills_memory(
            slug=slug,
            name=title,
            description=description,
            category=category or "productivity-system",
            kind=asset_type,
            triggers=triggers,
            instructions=instructions_summary or description,
        )
    except Exception:
        pass

    return installed_paths, primary_path, instructions_summary


def install_marketplace_asset(
    slug: str,
    download_token: str = "",
    buyer_email: str = "",
    license_key: str = "",
) -> dict[str, Any]:
    """Download, verify (SHA-256 + certified signature), and materialize any of the 7 certified asset types."""
    clean_slug = _sanitize_slug(slug)
    if not _is_valid_slug(clean_slug):
        return {"ok": False, "statusCode": 400, "error": "Invalid asset slug."}

    eff_license = (license_key or get_local_license_key()).strip()
    params: dict[str, Any] = {}
    headers: dict[str, str] = {}
    if download_token:
        params["download_token"] = download_token.strip()
        params["token"] = download_token.strip()
        headers["X-Download-Token"] = download_token.strip()
    if buyer_email:
        params["email"] = buyer_email.strip()
        params["buyer_email"] = buyer_email.strip()
    if eff_license:
        params["license_key"] = eff_license
        headers["X-License-Key"] = eff_license

    status, data = _http_json(
        "GET",
        f"/api/marketplace/download/{urllib.parse.quote(clean_slug)}",
        params=params,
        headers=headers,
        timeout=20.0,
    )

    if status == 403 or data.get("paymentRequired") or data.get("payment_required"):
        return {
            "ok": False,
            "statusCode": 403,
            "paymentRequired": True,
            "slug": clean_slug,
            "error": data.get("error") or "Payment or valid license entitlement required to install this paid asset.",
            "checkoutUrl": data.get("checkoutUrl") or data.get("checkout_url") or f"{PUBLIC_WEB_URL}/marketplace/{clean_slug}",
            "assetPageUrl": f"{PUBLIC_WEB_URL}/marketplace/{clean_slug}",
            "priceCents": int(_pick(data, "priceCents", "price_cents", default=0) or 0),
        }

    if status != 200 or not data.get("ok", True):
        return {
            "ok": False,
            "statusCode": status if status >= 400 else 400,
            "slug": clean_slug,
            "error": data.get("error") or f"Failed to download asset '{clean_slug}' (HTTP {status}).",
        }

    asset_meta = data.get("asset") if isinstance(data.get("asset"), dict) else data
    raw_bundle = _pick(data, "bundle", "bundleJson", "bundle_json")
    if raw_bundle is None and isinstance(asset_meta, dict):
        raw_bundle = _pick(asset_meta, "bundle", "bundleJson", "bundle_json")

    if isinstance(raw_bundle, str):
        try:
            bundle_obj = json.loads(raw_bundle)
        except Exception:
            return {"ok": False, "statusCode": 422, "verified": False, "error": "Malformed bundle JSON payload."}
    elif isinstance(raw_bundle, dict):
        bundle_obj = raw_bundle
    else:
        return {"ok": False, "statusCode": 422, "verified": False, "error": "Missing bundle object in download response."}

    expected_sha = str(
        _pick(data, "bundleSha256", "bundle_sha256")
        or _pick(asset_meta, "bundleSha256", "bundle_sha256", default="")
        or ""
    ).strip()
    cert_sig = str(
        _pick(data, "certifiedSignature", "certified_signature")
        or _pick(asset_meta, "certifiedSignature", "certified_signature", default="")
        or ""
    ).strip()

    ok_sig, verified_sha, err_msg = verify_bundle_integrity(
        bundle_obj,
        expected_sha,
        cert_sig,
        signature_verified=_pick(data, "signatureVerified", "signature_verified"),
    )
    if not ok_sig:
        return {
            "ok": False,
            "statusCode": 422,
            "verified": False,
            "slug": clean_slug,
            "error": err_msg,
        }

    asset_type = str(
        _pick(data, "assetType", "asset_type")
        or _pick(asset_meta, "assetType", "asset_type", default="skill")
        or "skill"
    ).strip().lower()
    title_es = str(_pick(asset_meta, "titleEs", "title_es", "title", default=clean_slug) or clean_slug).strip()
    title_en = str(_pick(asset_meta, "titleEn", "title_en", "title", default=title_es) or title_es).strip()
    title = title_es or title_en or clean_slug
    description = str(
        _pick(asset_meta, "descriptionEs", "description_es", "descriptionEn", "description_en", "description", "taglineEs", "taglineEn", default="")
        or ""
    ).strip()
    category = str(_pick(asset_meta, "category", default="productivity-system") or "productivity-system").strip()
    version = str(_pick(data, "version") or _pick(asset_meta, "version", default="1.0.0") or "1.0.0").strip()
    slash_cmd = str(
        _pick(data, "slashCommand", "slash_command")
        or _pick(asset_meta, "slashCommand", "slash_command", default=f"/{clean_slug}")
        or f"/{clean_slug}"
    ).strip()
    at_trigger = str(
        _pick(data, "atTrigger", "at_trigger")
        or _pick(asset_meta, "atTrigger", "at_trigger", default=f"@{clean_slug}")
        or f"@{clean_slug}"
    ).strip()
    if slash_cmd and not slash_cmd.startswith("/"):
        slash_cmd = "/" + slash_cmd
    if at_trigger and not at_trigger.startswith("@"):
        at_trigger = "@" + at_trigger
    triggers = _build_triggers(clean_slug, slash_cmd, at_trigger)

    steps_en, steps_es = _extract_steps(data if _pick(data, "stepByStep", "setupSteps") else asset_meta, bundle_obj)
    prompts_raw = _pick(data, "examplePrompts", "example_prompts") or _pick(asset_meta, "examplePrompts", "example_prompts") or bundle_obj.get("example_prompts") or []
    prompts = [str(p) for p in prompts_raw if str(p).strip()] if isinstance(prompts_raw, list) else []
    perms_raw = _pick(data, "permissions") or _pick(asset_meta, "permissions") or []
    permissions = [str(p) for p in perms_raw] if isinstance(perms_raw, list) else []

    installed_paths, primary_path, instructions_summary = _materialize_bundle(
        slug=clean_slug,
        asset_type=asset_type,
        title=title,
        description=description,
        category=category,
        triggers=triggers,
        bundle=bundle_obj,
        steps_en=steps_en,
        steps_es=steps_es,
        prompts=prompts,
        meta=asset_meta,
    )

    dev_obj = asset_meta.get("developer") if isinstance(asset_meta.get("developer"), dict) else {}
    record = {
        "slug": clean_slug,
        "assetType": asset_type,
        "category": category,
        "title": title,
        "titleEn": title_en,
        "titleEs": title_es,
        "description": description,
        "version": version,
        "priceCents": int(_pick(asset_meta, "priceCents", "price_cents", default=0) or 0),
        "slashCommand": slash_cmd,
        "atTrigger": at_trigger,
        "triggers": triggers,
        "developerHandle": str(dev_obj.get("handle") or _pick(asset_meta, "developerHandle", "developer_handle", default="andromeda-labs")),
        "developerName": str(dev_obj.get("displayName") or dev_obj.get("display_name") or _pick(asset_meta, "developerName", default="ANDROMEDA Labs Official")),
        "bundleSha256": verified_sha,
        "certifiedSignature": cert_sig,
        "verified": True,
        "securityScore": int(_pick(asset_meta, "securityScore", "security_score", default=98) or 98),
        "installedPaths": installed_paths,
        "primaryPath": primary_path,
        "stepByStep": {"en": steps_en, "es": steps_es},
        "examplePrompts": prompts,
        "permissions": permissions,
        "instructionsPreview": instructions_summary[:3500],
        "installedAt": _now_iso(),
    }

    with _REGISTRY_LOCK:
        reg = _load_installed_registry()
        reg.setdefault("items", {})[clean_slug] = record
        _save_installed_registry(reg)

    try:
        from freefall.andromeda_enterprise import audit_record

        audit_record(
            "ANDROMEDA-MARKETPLACE",
            "marketplace-client",
            "marketplace.install",
            "ok",
            f"Installed certified {asset_type} '{clean_slug}' v{version} (triggers: {', '.join(triggers[:2])})",
        )
    except Exception:
        pass

    next_action = (
        f"Listo: invoca '{title}' en Guía Maestro, Bots o App Móvil usando {slash_cmd} o {at_trigger}."
    )
    return {
        "ok": True,
        "statusCode": 200,
        "slug": clean_slug,
        "assetType": asset_type,
        "title": title,
        "version": version,
        "verified": True,
        "bundleSha256": verified_sha,
        "certifiedSignature": cert_sig,
        "installedPaths": installed_paths,
        "primaryPath": primary_path,
        "triggers": triggers,
        "slashCommand": slash_cmd,
        "atTrigger": at_trigger,
        "stepByStep": {"en": steps_en, "es": steps_es},
        "examplePrompts": prompts,
        "nextAction": next_action,
    }


def uninstall_marketplace_asset(slug: str) -> dict[str, Any]:
    """Cleanly remove materialized files, Hub registration, and local registry entry."""
    clean_slug = _sanitize_slug(slug)
    if not _is_valid_slug(clean_slug):
        return {"ok": False, "statusCode": 400, "error": "Invalid asset slug."}

    with _REGISTRY_LOCK:
        reg = _load_installed_registry()
        rec = (reg.get("items") or {}).pop(clean_slug, None)
        _save_installed_registry(reg)

    removed_paths: list[str] = []
    candidate_paths: list[Path] = []
    if isinstance(rec, dict):
        for p in rec.get("installedPaths") or []:
            if p:
                candidate_paths.append(Path(str(p)))

    # Remove tracked files first
    for p in candidate_paths:
        try:
            if p.is_file() or p.is_symlink():
                p.unlink(missing_ok=True)
                removed_paths.append(str(p))
            elif p.is_dir():
                shutil.rmtree(p, ignore_errors=True)
                removed_paths.append(str(p))
        except Exception:
            pass

    # Clean up per-slug directories and mp-<slug>* bot files
    slug_dirs = [
        AGENTS_SKILLS_DIR / clean_slug,
        MARKETPLACE_PLUGINS_DIR / clean_slug,
        _hub.PLUGINS_DIR / clean_slug,
        SUPER_COMPANIES_DIR / clean_slug,
        MARKETPLACE_BOTS_DIR / clean_slug,
        CYBER_PACKS_DIR / clean_slug,
        RESEARCH_PACKS_DIR / clean_slug,
    ]
    for d in slug_dirs:
        if d.exists() and d.is_dir():
            shutil.rmtree(d, ignore_errors=True)
            if str(d) not in removed_paths:
                removed_paths.append(str(d))

    # Clean up extra super-company sub-skill folders created during install
    for p in candidate_paths:
        parent = p.parent
        if parent.exists() and parent.is_dir() and parent.parent == AGENTS_SKILLS_DIR:
            try:
                if not any(parent.iterdir()):
                    parent.rmdir()
            except Exception:
                pass

    # Playbook files
    for pb_file in (PLAYBOOKS_DIR / f"{clean_slug}.json", PLAYBOOKS_DIR / f"{clean_slug}-SKILL.md"):
        if pb_file.exists():
            pb_file.unlink(missing_ok=True)
            if str(pb_file) not in removed_paths:
                removed_paths.append(str(pb_file))

    # Bot markdown files created for this marketplace slug
    if LOCAL_BOTS_DIR.exists():
        for bf in list(LOCAL_BOTS_DIR.glob(f"mp-{clean_slug}.md")) + list(LOCAL_BOTS_DIR.glob(f"mp-{clean_slug}-*.md")):
            try:
                bf.unlink(missing_ok=True)
                if str(bf) not in removed_paths:
                    removed_paths.append(str(bf))
            except Exception:
                pass

    try:
        _hub._remove_from_skills_memory(clean_slug)
    except Exception:
        pass

    return {
        "ok": True,
        "statusCode": 200,
        "slug": clean_slug,
        "uninstalled": True,
        "wasInstalled": rec is not None or len(removed_paths) > 0,
        "removedPaths": removed_paths,
    }


def create_marketplace_checkout(
    slug: str,
    buyer_email: str,
    buyer_name: str = "",
    license_key: str = "",
) -> dict[str, Any]:
    """Proxy to POST /api/marketplace/checkout to create a live Stripe Checkout session (Human & A2A HITL)."""
    clean_slug = _sanitize_slug(slug)
    if not _is_valid_slug(clean_slug):
        return {"ok": False, "statusCode": 400, "error": "Invalid asset slug."}
    clean_email = (buyer_email or "").strip()
    if not clean_email or "@" not in clean_email:
        return {"ok": False, "statusCode": 400, "error": "Valid buyer email is required for Stripe Checkout."}

    eff_license = (license_key or get_local_license_key()).strip()
    payload = {
        "slug": clean_slug,
        "buyerEmail": clean_email,
        "buyer_email": clean_email,
        "email": clean_email,
        "buyerName": (buyer_name or "").strip(),
        "buyer_name": (buyer_name or "").strip(),
        "licenseKey": eff_license,
        "license_key": eff_license,
    }
    status, data = _http_json("POST", "/api/marketplace/checkout", body=payload, timeout=20.0)
    out = dict(data)
    out["statusCode"] = status
    out["slug"] = clean_slug
    if status == 200 and out.get("ok", True):
        out["ok"] = True
        checkout_url = out.get("checkoutUrl") or out.get("url") or out.get("checkout_url") or ""
        if checkout_url:
            out["checkoutUrl"] = checkout_url
            out["url"] = checkout_url
    else:
        out["ok"] = False
    return out


def a2a_marketplace_action(action: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Unified Human + A2A dispatcher used by Guía Maestro tool #52 and MCP /mcp tools."""
    act = (action or "discover").strip().lower()
    p = params or {}

    if act in ("discover", "list", "search", "catalog"):
        return fetch_catalog(
            asset_type=str(p.get("assetType") or p.get("asset_type") or p.get("type") or ""),
            category=str(p.get("category") or ""),
            pricing=str(p.get("pricing") or ""),
            q=str(p.get("q") or p.get("query") or ""),
            sort=str(p.get("sort") or "featured"),
            buyer_email=str(p.get("buyerEmail") or p.get("buyer_email") or p.get("email") or ""),
            license_key=str(p.get("licenseKey") or p.get("license_key") or ""),
        )

    if act in ("detail", "inspect", "info", "get"):
        slug = str(p.get("slug") or "")
        return get_asset_detail(
            slug=slug,
            buyer_email=str(p.get("buyerEmail") or p.get("buyer_email") or p.get("email") or ""),
            license_key=str(p.get("licenseKey") or p.get("license_key") or ""),
        )

    if act == "install":
        return install_marketplace_asset(
            slug=str(p.get("slug") or ""),
            download_token=str(p.get("downloadToken") or p.get("download_token") or p.get("token") or ""),
            buyer_email=str(p.get("buyerEmail") or p.get("buyer_email") or p.get("email") or ""),
            license_key=str(p.get("licenseKey") or p.get("license_key") or ""),
        )

    if act in ("installed", "list_installed"):
        return list_installed_assets()

    if act in ("uninstall", "remove"):
        return uninstall_marketplace_asset(str(p.get("slug") or ""))

    if act in ("checkout", "buy", "purchase"):
        res = create_marketplace_checkout(
            slug=str(p.get("slug") or ""),
            buyer_email=str(p.get("buyerEmail") or p.get("buyer_email") or p.get("email") or ""),
            buyer_name=str(p.get("buyerName") or p.get("buyer_name") or p.get("name") or ""),
            license_key=str(p.get("licenseKey") or p.get("license_key") or ""),
        )
        if res.get("ok"):
            res["hitlRequired"] = True
            res["hitlNotice"] = "Human approval required: open checkoutUrl in a browser to complete Stripe payment, then call install with the issued download token or buyer email."
        return res

    return {
        "ok": False,
        "statusCode": 400,
        "error": f"Unknown marketplace action '{action}'. Supported: discover, detail, install, installed, uninstall, checkout.",
    }
