from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from freefall.skill_learner import BOT_GROUPS_DIR, ORCA_BOTS_DIR, REPO_ROOT, _slugify


SCAN_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".php", ".go", ".rb", ".sql", ".env", ".json", ".yml", ".yaml"}
SKIP_DIRS = {"node_modules", ".git", ".venv", "dist", "out", "target", "__pycache__", ".next", "build"}

# 100% defensive static SAST rules (OWASP Top 10, Secrets, IDOR risk patterns)
RULES: list[dict[str, str]] = [
    {
        "id": "SECRET-001",
        "severity": "CRITICAL",
        "category": "Hardcoded Secret",
        "pattern": r"(?:sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{25,}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----)",
        "fix": "Mover el secreto inmediatamente a variables de entorno (.env fuera de Git) y rotar la credencial.",
    },
    {
        "id": "INJ-001",
        "severity": "CRITICAL",
        "category": "Command Injection / Code Eval",
        "pattern": r"(?:\beval\s*\(|\bexec\s*\(|subprocess\.[a-zA-Z_]+\([^)]*shell\s*=\s*True)",
        "fix": "Evitar eval/exec/shell=True con entradas dinámicas; usar listas de argumentos y parsers seguros.",
    },
    {
        "id": "SQLI-001",
        "severity": "HIGH",
        "category": "SQL Injection Risk",
        "pattern": r"""(?:SELECT|INSERT|UPDATE|DELETE)\s+.{0,80}(?:\+\s*[a-zA-Z_]|%s|\{[a-zA-Z_][a-zA-Z0-9_]*\})""",
        "fix": "Usar consultas parametrizadas (prepared statements / ORM) en lugar de concatenar o interpolar variables en SQL.",
    },
    {
        "id": "XSS-001",
        "severity": "HIGH",
        "category": "Cross-Site Scripting (XSS)",
        "pattern": r"(?:dangerouslySetInnerHTML|\.innerHTML\s*=|document\.write\s*\()",
        "fix": "Sanitizar HTML con DOMPurify o renderizar texto plano seguro de React.",
    },
    {
        "id": "IDOR-001",
        "severity": "HIGH",
        "category": "Potential IDOR (Direct Object Reference)",
        "pattern": r"""(?:app\.(?:get|post|put|delete)|router\.(?:get|post|put|delete))\s*\(\s*['"][^'"]*:(?:id|userId|orderId|invoiceId)[^'"]*['"]\s*,\s*(?:async\s*)?\(\s*req""",
        "fix": "Agregar middleware de autenticación y validar que el recurso pertenezca al usuario autenticado (owner check) antes de responder.",
    },
    {
        "id": "CORS-001",
        "severity": "HIGH",
        "category": "Insecure CORS Wildcard",
        "pattern": r"""Access-Control-Allow-Origin['"]?\s*[:=,]\s*['"]\*['"]""",
        "fix": "Restringir Access-Control-Allow-Origin a dominios confiables explícitos en producción.",
    },
    {
        "id": "TLS-001",
        "severity": "MEDIUM",
        "category": "TLS Verification Disabled",
        "pattern": r"(?:verify\s*=\s*False|rejectUnauthorized\s*:\s*false)",
        "fix": "Mantener verificación SSL/TLS habilitada en todas las conexiones HTTP/HTTPS.",
    },
    {
        "id": "CRYPTO-001",
        "severity": "MEDIUM",
        "category": "Weak Hash Algorithm",
        "pattern": r"(?:hashlib\.md5\(|hashlib\.sha1\(|createHash\(\s*['\"](?:md5|sha1)['\"])",
        "fix": "Usar SHA-256 para integridad y Argon2/bcrypt/scrypt para contraseñas.",
    },
]


def _resolve_target_path(target_path: str) -> Path:
    raw = (target_path or "").strip()
    if not raw:
        return REPO_ROOT / "services" / "freefall-windows" / "src"
    p = Path(raw)
    if p.exists():
        return p
    rel = REPO_ROOT / raw
    if rel.exists():
        return rel
    bot_p = ORCA_BOTS_DIR / _slugify(raw)
    if bot_p.exists():
        return bot_p
    return p


def audit_project_security(
    target_path: str,
    send_to_group: str = "",
    max_files: int = 300,
) -> dict[str, Any]:
    """Defensive AppSec/SAST static code audit for user/client/bot projects (OWASP Top 10, secrets, IDOR risk)."""
    root = _resolve_target_path(target_path)
    if not root.exists():
        return {"ok": False, "error": f"Ruta no encontrada: {target_path}"}

    files_to_scan: list[Path] = []
    if root.is_file():
        files_to_scan.append(root)
    else:
        for p in root.rglob("*"):
            if len(files_to_scan) >= max_files:
                break
            if any(part in SKIP_DIRS for part in p.parts):
                continue
            if p.is_file() and p.suffix.lower() in SCAN_EXTS:
                files_to_scan.append(p)

    findings: list[dict[str, Any]] = []
    compiled = [(r, re.compile(r["pattern"])) for r in RULES]

    for fp in files_to_scan:
        try:
            lines = fp.read_text(encoding="utf-8", errors="ignore").splitlines()
        except Exception:
            continue
        for idx, line in enumerate(lines, start=1):
            if len(line) > 500:
                continue
            for rule, rx in compiled:
                if rx.search(line):
                    findings.append({
                        "ruleId": rule["id"],
                        "severity": rule["severity"],
                        "category": rule["category"],
                        "file": str(fp),
                        "line": idx,
                        "snippet": line.strip()[:140],
                        "fix": rule["fix"],
                    })
                    if len(findings) >= 120:
                        break
            if len(findings) >= 120:
                break

    counts = {
        "CRITICAL": sum(1 for f in findings if f["severity"] == "CRITICAL"),
        "HIGH": sum(1 for f in findings if f["severity"] == "HIGH"),
        "MEDIUM": sum(1 for f in findings if f["severity"] == "MEDIUM"),
    }
    penalty = counts["CRITICAL"] * 25 + counts["HIGH"] * 10 + counts["MEDIUM"] * 4
    score = max(0, 100 - penalty)

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    md_lines = [
        f"# 🛡️ Andromeda AppSec — Reporte de Auditoría Defensiva ({now_iso})",
        f"- **Objetivo auditado:** `{root}`",
        f"- **Archivos analizados:** {len(files_to_scan)}",
        f"- **Puntaje de seguridad:** **{score}/100**",
        f"- **Hallazgos:** 🔴 Críticos: {counts['CRITICAL']} · 🟠 Altos: {counts['HIGH']} · 🟡 Medios: {counts['MEDIUM']}",
        "",
        "## Hallazgos y Remediaciones",
    ]
    if not findings:
        md_lines.append("✅ No se detectaron patrones críticos/altos en el escaneo estático SAST.")
    else:
        for f in findings[:40]:
            md_lines.append(
                f"- **[{f['severity']}] {f['ruleId']} — {f['category']}** en `{Path(f['file']).name}:{f['line']}`\n"
                f"  - Código: `{f['snippet']}`\n"
                f"  - Parche recomendado: {f['fix']}"
            )
    report_md = "\n".join(md_lines)

    notified_bots: list[str] = []
    if send_to_group.strip():
        g_slug = _slugify(send_to_group)
        manifest = BOT_GROUPS_DIR / f"{g_slug}.json"
        folders: list[str] = []
        if manifest.exists():
            try:
                data = json.loads(manifest.read_text(encoding="utf-8"))
                folders = [m["folder"] for m in data.get("members", []) if m.get("folder")]
            except Exception:
                pass
        elif (ORCA_BOTS_DIR / g_slug).exists():
            folders = [g_slug]

        for fld in folders:
            mem_dir = ORCA_BOTS_DIR / fld / "memory"
            if mem_dir.exists():
                (mem_dir / "SECURITY_AUDIT.md").write_text(report_md, encoding="utf-8")
                notified_bots.append(fld)

    return {
        "ok": True,
        "target": str(root),
        "filesScanned": len(files_to_scan),
        "score": score,
        "counts": counts,
        "findings": findings[:50],
        "reportMarkdown": report_md,
        "notifiedBots": notified_bots,
    }
