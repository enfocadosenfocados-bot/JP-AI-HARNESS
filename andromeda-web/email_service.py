"""ANDROMEDA OS — Transactional Welcome & License Delivery Email Service.

Supports:
1. Resend API (when `resend_api_key` is configured in /admin or env)
2. Standard SMTP TLS/STARTTLS (when `smtp_host` is configured — Gmail, Brevo, Zoho, Hostinger, SES, or local test SMTP)
3. Safe Outbox Queue (when no provider is configured yet — checkout never fails; HTML stored in `email_outbox`)
"""

from __future__ import annotations

import html
import json
import smtplib
import sqlite3
import urllib.error
import urllib.request
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_outbox_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS email_outbox (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipient TEXT NOT NULL,
            subject TEXT NOT NULL,
            license_key TEXT NOT NULL DEFAULT '',
            plan TEXT NOT NULL DEFAULT '',
            provider TEXT NOT NULL DEFAULT 'none',
            status TEXT NOT NULL DEFAULT 'queued_no_provider',
            error TEXT NOT NULL DEFAULT '',
            html_body TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        )
        """
    )


def render_welcome_email(
    name: str,
    email: str,
    plan: str,
    license_key: str,
    portal_url: str,
    cfg: dict[str, Any],
    is_sub_license: bool = False,
) -> tuple[str, str, str]:
    safe_name = html.escape(name or "Cliente")
    safe_plan = html.escape(plan or "PRO")
    safe_key = html.escape(license_key or "")
    safe_portal = html.escape(portal_url or "")
    win_url = html.escape(str(cfg.get("win_url") or ""))
    mac_url = html.escape(str(cfg.get("mac_url") or ""))
    linux_url = html.escape(str(cfg.get("linux_url") or ""))
    base_url = str(cfg.get("public_base_url") or "http://77.216.162.95:4880").rstrip("/")
    mobile_url = html.escape(base_url.replace(":4880", ":4849") + "/mobile")
    ver = html.escape(str(cfg.get("latest_version") or "2.0.8"))

    if is_sub_license:
        subject = f"Tu acceso a ANDROMEDA OS ({plan}) — Clave de licencia lista"
        headline = f"¡Bienvenido a ANDROMEDA OS, {safe_name}!"
        intro = "Tu agencia ha emitido una sub-licencia dedicada para que empieces a operar hoy mismo."
    else:
        subject = f"Gracias por tu compra de ANDROMEDA OS ({plan}) — Tu licencia y descargas"
        headline = f"¡Gracias por tu compra, {safe_name}!"
        intro = f"Tu suscripción al plan <strong>{safe_plan}</strong> está activa. Aquí tienes tu clave personal, acceso al portal y descargas directas."

    plain_text = (
        f"ANDROMEDA OS v{ver}\n\n"
        f"{'Bienvenido' if is_sub_license else 'Gracias por tu compra'}, {name or 'Cliente'}!\n"
        f"Plan: {plan}\n"
        f"Correo: {email}\n"
        f"Clave de licencia: {license_key}\n\n"
        f"Portal del Cliente: {portal_url}\n\n"
        f"Descargas directas:\n"
        f"- Windows (.exe): {cfg.get('win_url', '')}\n"
        f"- macOS (.dmg): {cfg.get('mac_url', '')}\n"
        f"- Linux (.AppImage): {cfg.get('linux_url', '')}\n"
        f"- Panel Móvil PWA: {base_url.replace(':4880', ':4849')}/mobile\n\n"
        "Pasos rápidos:\n"
        "1. Descarga e instala ANDROMEDA OS para tu sistema operativo.\n"
        "2. Abre la pestaña Enterprise / Mi Plan y pega tu clave ANDR-...\n"
        "3. Abre la Mascota Flotante o el Guía Maestro para crear tu primera empresa, investigación o automatización.\n"
    )

    portal_block = (
        f'<a href="{safe_portal}" style="display:inline-block;background:linear-gradient(90deg,#06b6d4,#10b981);color:#041016;font-weight:700;text-decoration:none;padding:12px 24px;border-radius:10px;margin:14px 0;">Abrir Mi Portal de Cliente</a>'
        if portal_url
        else ""
    )

    html_body = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>{html.escape(subject)}</title></head>
<body style="margin:0;padding:24px;background:#050811;color:#e2e8f0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;">
  <div style="max-width:600px;margin:0 auto;background:#0b1120;border:1px solid #1e293b;border-radius:16px;padding:28px;">
    <div style="font-size:13px;font-weight:800;letter-spacing:2px;color:#38bdf8;margin-bottom:8px;">ANDROMEDA OS · v{ver}</div>
    <h1 style="margin:0 0 12px;font-size:24px;color:#f8fafc;">{headline}</h1>
    <p style="margin:0 0 18px;font-size:14px;line-height:1.6;color:#cbd5e1;">{intro}</p>

    <div style="background:#050a14;border:1px solid #0ea5e9;border-radius:12px;padding:16px;margin-bottom:18px;">
      <div style="font-size:11px;text-transform:uppercase;letter-spacing:1px;color:#7dd3fc;margin-bottom:6px;">Plan {safe_plan} · Tu Clave de Licencia</div>
      <div style="font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:15px;font-weight:700;color:#34d399;word-break:break-all;">{safe_key}</div>
    </div>

    {portal_block}

    <h2 style="font-size:15px;color:#f8fafc;margin:20px 0 8px;">Descargas directas</h2>
    <ul style="margin:0 0 18px;padding-left:18px;font-size:13px;line-height:1.8;color:#cbd5e1;">
      <li>Windows (x64): <a href="{win_url}" style="color:#38bdf8;">Descargar .exe</a></li>
      <li>macOS (Apple Silicon): <a href="{mac_url}" style="color:#38bdf8;">Descargar .dmg</a></li>
      <li>Linux (AppImage): <a href="{linux_url}" style="color:#38bdf8;">Descargar .AppImage</a></li>
      <li>Celular (PWA): <a href="{mobile_url}" style="color:#34d399;">Abrir Panel Móvil</a></li>
    </ul>

    <div style="border-top:1px solid #1e293b;padding-top:14px;font-size:12px;color:#94a3b8;line-height:1.6;">
      <strong style="color:#e2e8f0;">Inicio rápido en 3 pasos:</strong><br/>
      1. Instala ANDROMEDA OS en tu equipo.<br/>
      2. Ve a <strong>Mi Plan / Enterprise</strong> y pega tu clave <code>{safe_key}</code>.<br/>
      3. Pulsa la <strong>Mascota Flotante Andromeda</strong> en la esquina inferior derecha para construir todo con 1 mensaje.
    </div>
  </div>
</body></html>"""

    return subject, plain_text, html_body


def _save_outbox(
    db_path: Path,
    recipient: str,
    subject: str,
    license_key: str,
    plan: str,
    provider: str,
    status: str,
    error: str,
    html_body: str,
) -> int:
    conn = sqlite3.connect(str(db_path))
    try:
        ensure_outbox_table(conn)
        cur = conn.execute(
            """
            INSERT INTO email_outbox (recipient, subject, license_key, plan, provider, status, error, html_body, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (recipient[:180], subject[:240], license_key[:120], plan[:40], provider[:40], status[:40], error[:400], html_body, _now_iso()),
        )
        conn.commit()
        return int(cur.lastrowid or 0)
    finally:
        conn.close()


def _send_via_resend(cfg: dict[str, Any], recipient: str, subject: str, plain_text: str, html_body: str) -> None:
    api_key = str(cfg.get("resend_api_key") or "").strip()
    sender = str(cfg.get("smtp_from") or "ANDROMEDA OS <onboarding@resend.dev>").strip()
    payload = json.dumps(
        {
            "from": sender,
            "to": [recipient],
            "subject": subject,
            "text": plain_text,
            "html": html_body,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "ANDROMEDA-OS-Mailer/2.0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        if resp.status >= 400:
            raise RuntimeError(f"Resend HTTP {resp.status}")


def _send_via_smtp(cfg: dict[str, Any], recipient: str, subject: str, plain_text: str, html_body: str) -> None:
    host = str(cfg.get("smtp_host") or "").strip()
    port = int(str(cfg.get("smtp_port") or "587").strip() or "587")
    user = str(cfg.get("smtp_user") or "").strip()
    password = str(cfg.get("smtp_pass") or "").strip()
    sender = str(cfg.get("smtp_from") or user or "ANDROMEDA OS <no-reply@andromeda-os.local>").strip()
    use_tls = str(cfg.get("smtp_use_tls") or "true").strip().lower() in ("1", "true", "yes", "on")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient
    msg["X-Mailer"] = "ANDROMEDA-OS/2.0.8"
    msg.attach(MIMEText(plain_text, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    if port == 465 and use_tls:
        with smtplib.SMTP_SSL(host, port, timeout=15) as server:
            if user and password:
                server.login(user, password)
            server.sendmail(sender, [recipient], msg.as_string())
    else:
        with smtplib.SMTP(host, port, timeout=15) as server:
            server.ehlo()
            if use_tls and server.has_extn("starttls"):
                server.starttls()
                server.ehlo()
            if user and password:
                server.login(user, password)
            server.sendmail(sender, [recipient], msg.as_string())


def send_welcome_license_email(
    db_path: Path,
    cfg: dict[str, Any],
    name: str,
    email: str,
    plan: str,
    license_key: str,
    portal_url: str,
    is_sub_license: bool = False,
) -> dict[str, Any]:
    recipient = (email or "").strip()
    if not recipient or "@" not in recipient:
        return {"ok": False, "status": "invalid_email", "error": "Correo inválido"}

    subject, plain_text, html_body = render_welcome_email(
        name=name,
        email=recipient,
        plan=plan,
        license_key=license_key,
        portal_url=portal_url,
        cfg=cfg,
        is_sub_license=is_sub_license,
    )

    resend_key = str(cfg.get("resend_api_key") or "").strip()
    smtp_host = str(cfg.get("smtp_host") or "").strip()

    provider = "outbox-pending"
    status = "queued_no_provider"
    error_msg = ""

    if resend_key:
        provider = "resend"
        try:
            _send_via_resend(cfg, recipient, subject, plain_text, html_body)
            status = "sent"
        except Exception as exc:
            status = "error"
            error_msg = str(exc)
    elif smtp_host:
        provider = "smtp"
        try:
            _send_via_smtp(cfg, recipient, subject, plain_text, html_body)
            status = "sent"
        except Exception as exc:
            status = "error"
            error_msg = str(exc)

    outbox_id = _save_outbox(db_path, recipient, subject, license_key, plan, provider, status, error_msg, html_body)
    return {
        "ok": status in ("sent", "queued_no_provider"),
        "outboxId": outbox_id,
        "provider": provider,
        "status": status,
        "recipient": recipient,
        "subject": subject,
        "error": error_msg,
    }


def list_outbox_emails(db_path: Path, limit: int = 50) -> list[dict[str, Any]]:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        ensure_outbox_table(conn)
        rows = conn.execute(
            "SELECT id, recipient, subject, license_key, plan, provider, status, error, created_at FROM email_outbox ORDER BY id DESC LIMIT ?",
            (max(1, min(100, int(limit or 50))),),
        ).fetchall()
        return [
            {
                "id": r["id"],
                "recipient": r["recipient"],
                "subject": r["subject"],
                "licenseKey": r["license_key"],
                "plan": r["plan"],
                "provider": r["provider"],
                "status": r["status"],
                "error": r["error"],
                "createdAt": r["created_at"],
            }
            for r in rows
        ]
    finally:
        conn.close()
