"""ANDROMEDA OS — Transactional Welcome & License Delivery Email Service.

Supports:
- Resend API (HTTPS POST https://api.resend.com/emails) — recommended free tier (3,000/mo)
- Standard SMTP (TLS/STARTTLS on port 587 or SSL on port 465)
- Safe SQLite `email_outbox` persistence so no welcome email is ever lost when unconfigured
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

SUPPORT_EMAIL = "support@andromeda-os.com"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _render_welcome_email(
    *,
    name: str,
    plan: str,
    license_key: str,
    portal_url: str,
    base_url: str,
    version: str,
    is_sub_license: bool = False,
    email_kind: str = "",
) -> tuple[str, str, str]:
    safe_name = html.escape(name or "there")
    safe_plan = html.escape(plan or "PRO")
    safe_key = html.escape(license_key)
    safe_portal = html.escape(portal_url)
    base = base_url.rstrip("/")
    download_url = html.escape(f"{base}/download")
    mobile_url = "https://app.andromeda-os.com/mobile" if "andromeda-os.com" in base else html.escape(base.replace(":4880", ":4849") + "/mobile")

    kind = (email_kind or ("sub_license" if is_sub_license else "welcome")).strip().lower()
    if kind == "rotated":
        subject = f"Security Notice: New ANDROMEDA OS ({plan}) License Key (Previous Key Revoked)"
        headline = "Your License Key Has Been Rotated"
        intro_html = (
            f"Hi <strong>{safe_name}</strong>, a new <strong>{safe_plan}</strong> license key has been issued from your Customer Portal."
        )
        notice_html = (
            '<div style="background:#3b1f07;border:1px solid #f59e0b88;border-radius:10px;padding:12px 14px;margin:14px 0;color:#fde68a;font-size:13px;line-height:1.5;">'
            "<strong>Security notice:</strong> Your previous license key has been <strong>permanently revoked</strong> and all previously bound device seats were cleared. "
            "Paste the new key below into ANDROMEDA OS Desktop to reactivate."
            "</div>"
        )
        text_intro = (
            f"Security Notice — ANDROMEDA OS ({plan}) License Rotated\n\n"
            f"Hi {name or 'there'},\n"
            f"Your previous license key has been permanently revoked and old device seats were cleared. Use your new key below:"
        )
    elif kind == "resend":
        subject = f"ANDROMEDA OS ({plan}) — Your License Key & Portal Access"
        headline = "Your License Key & Portal Access"
        intro_html = (
            f"Hi <strong>{safe_name}</strong>, here is the copy of your active <strong>{safe_plan}</strong> license key and Customer Portal link you requested."
        )
        notice_html = ""
        text_intro = (
            f"ANDROMEDA OS ({plan}) — License Key & Portal Access\n\n"
            f"Hi {name or 'there'},\n"
            f"Here are your active {plan} license details as requested:"
        )
    elif kind == "sub_license" or is_sub_license:
        subject = f"Your ANDROMEDA OS Client License ({plan}) is Ready"
        headline = "Your Client License is Ready"
        intro_html = (
            f"Hi <strong>{safe_name}</strong>, your agency has issued an isolated <strong>{safe_plan}</strong> ANDROMEDA OS license ready to use."
        )
        notice_html = ""
        text_intro = (
            f"Your ANDROMEDA OS Client License ({plan}) is Ready\n\n"
            f"Hi {name or 'there'},\n"
            f"Your isolated {plan} license is now active:"
        )
    else:
        subject = f"Welcome to ANDROMEDA OS ({plan}) — Your License Key & Download"
        headline = f"Welcome to ANDROMEDA OS {safe_plan}"
        intro_html = (
            f"Hi <strong>{safe_name}</strong>, thank you for choosing <strong>ANDROMEDA OS</strong>. Your <strong>{safe_plan}</strong> license is now active and ready to use across Desktop, Cloud 24/7, and Mobile PWA."
        )
        notice_html = ""
        text_intro = (
            f"Welcome to ANDROMEDA OS ({plan})!\n\n"
            f"Hi {name or 'there'},\n"
            f"Thank you for joining ANDROMEDA OS. Your {plan} license is active."
        )

    html_body = f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#040711;color:#edf2ff;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
  <div style="max-width:600px;margin:0 auto;padding:32px 20px;">
    <div style="background:#0c1426;border:1px solid #1e3a5f;border-radius:18px;padding:28px;">
      <div style="font-size:13px;font-weight:700;letter-spacing:1.4px;color:#38bdf8;text-transform:uppercase;">ANDROMEDA OS · v{html.escape(version)}</div>
      <h1 style="margin:10px 0 8px;font-size:24px;color:#ffffff;">{headline}</h1>
      <p style="margin:0 0 18px;color:#cbd5e1;font-size:15px;line-height:1.55;">
        {intro_html}
      </p>
      {notice_html}

      <div style="background:#050811;border:1px solid #34d39966;border-radius:12px;padding:16px;margin:18px 0;">
        <div style="font-size:11px;text-transform:uppercase;letter-spacing:1px;color:#34d399;font-weight:700;">Your License Key</div>
        <div style="margin-top:6px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:17px;font-weight:700;color:#ffffff;word-break:break-all;">{safe_key}</div>
      </div>

      <div style="margin:22px 0;">
        <a href="{safe_portal}" style="display:inline-block;background:linear-gradient(90deg,#34d399,#38bdf8);color:#031016;font-weight:700;text-decoration:none;padding:12px 22px;border-radius:10px;font-size:14px;">Open Customer Portal &rarr;</a>
        <a href="{download_url}" style="display:inline-block;margin-left:10px;background:#111c33;border:1px solid #38bdf855;color:#e2e8f0;font-weight:600;text-decoration:none;padding:12px 18px;border-radius:10px;font-size:14px;">Download App</a>
      </div>

      <h3 style="margin:22px 0 8px;font-size:14px;color:#38bdf8;">Quick Start (3 Steps)</h3>
      <ol style="margin:0 0 18px;padding-left:20px;color:#cbd5e1;font-size:14px;line-height:1.65;">
        <li>Download ANDROMEDA OS for Windows, macOS, or Linux at <a href="{download_url}" style="color:#34d399;">{download_url}</a>.</li>
        <li>Open the app &rarr; <strong>Enterprise &amp; Plan</strong> (or <strong>My Plan</strong>) and paste your license key <code>{safe_key}</code>.</li>
        <li>Pair your phone in 1 scan via <strong>Settings &rarr; Mobile</strong> or open <a href="{mobile_url}" style="color:#34d399;">{mobile_url}</a>.</li>
      </ol>

      <hr style="border:0;border-top:1px solid #1e293b;margin:20px 0;" />
      <p style="margin:0;color:#94a3b8;font-size:12px;line-height:1.5;">
        Need help? Simply reply to this email or contact us at <a href="mailto:{SUPPORT_EMAIL}" style="color:#38bdf8;">{SUPPORT_EMAIL}</a>.<br/>
        &copy; 2026 ANDROMEDA OS &middot; Autonomous Multi-Agent Operating System
      </p>
    </div>
  </div>
</body>
</html>"""

    text_body = (
        f"{text_intro}\n\n"
        f"License Key: {license_key}\n"
        f"Customer Portal: {portal_url}\n"
        f"Downloads (Windows / macOS / Linux): {base}/download\n"
        f"Mobile PWA: {mobile_url}\n\n"
        f"Need help? Reply to this email or write to {SUPPORT_EMAIL}.\n"
    )
    return subject, html_body, text_body


def _send_via_resend(api_key: str, from_addr: str, to_email: str, subject: str, html_body: str, text_body: str) -> tuple[bool, str]:
    payload = json.dumps(
        {
            "from": from_addr,
            "to": [to_email],
            "reply_to": SUPPORT_EMAIL,
            "subject": subject,
            "html": html_body,
            "text": text_body,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "andromeda-os-mailer/2.1",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return (200 <= resp.status < 300), resp.read().decode("utf-8", errors="ignore")[:240]
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")[:240]
        return False, f"Resend HTTP {exc.code}: {body}"
    except Exception as exc:
        return False, f"Resend error: {exc}"


def _send_via_smtp(
    host: str,
    port: int,
    user: str,
    password: str,
    from_addr: str,
    use_tls: bool,
    to_email: str,
    subject: str,
    html_body: str,
    text_body: str,
) -> tuple[bool, str]:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to_email
    msg["Reply-To"] = SUPPORT_EMAIL
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    try:
        if port == 465:
            server: smtplib.SMTP = smtplib.SMTP_SSL(host, port, timeout=15)
        else:
            server = smtplib.SMTP(host, port, timeout=15)
            server.ehlo()
            if use_tls:
                try:
                    server.starttls()
                    server.ehlo()
                except smtplib.SMTPNotSupportedError:
                    pass
        if user and password:
            server.login(user, password)
        server.sendmail(from_addr, [to_email], msg.as_string())
        server.quit()
        return True, "sent_smtp"
    except Exception as exc:
        return False, f"SMTP error: {exc}"


def send_welcome_email(
    *,
    db_path: Path,
    cfg: dict[str, str],
    to_email: str,
    name: str,
    plan: str,
    license_key: str,
    portal_url: str,
    is_sub_license: bool = False,
    email_kind: str = "",
) -> dict[str, Any]:
    base_url = (cfg.get("public_base_url") or "https://andromeda-os.com").strip().rstrip("/")
    version = (cfg.get("latest_version") or "2.1.0").strip()
    from_addr = (cfg.get("smtp_from") or "ANDROMEDA OS <no-reply@andromeda-os.com>").strip()
    subject, html_body, text_body = _render_welcome_email(
        name=name,
        plan=plan,
        license_key=license_key,
        portal_url=portal_url,
        base_url=base_url,
        version=version,
        is_sub_license=is_sub_license,
        email_kind=email_kind,
    )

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
        ok, detail = _send_via_resend(resend_key, from_addr, to_email, subject, html_body, text_body)
        status = "sent" if ok else "failed"
        err = "" if ok else detail
    elif smtp_host:
        provider = "smtp"
        ok, detail = _send_via_smtp(
            smtp_host, smtp_port, smtp_user, smtp_pass, from_addr, smtp_tls, to_email, subject, html_body, text_body
        )
        status = "sent" if ok else "failed"
        err = "" if ok else detail

    with sqlite3.connect(str(db_path)) as conn:
        conn.execute(
            """
            INSERT INTO email_outbox (recipient, subject, license_key, plan, provider, status, error, html_body, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (to_email, subject, license_key, plan, provider, status, err, html_body, _now_iso()),
        )
        conn.commit()

    return {
        "ok": status in ("sent", "queued_no_provider"),
        "provider": provider,
        "status": status,
        "error": err,
        "recipient": to_email,
        "subject": subject,
    }


def list_outbox_emails(db_path: Path, limit: int = 50) -> list[dict[str, Any]]:
    with sqlite3.connect(str(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, recipient, subject, license_key, plan, provider, status, error, created_at FROM email_outbox ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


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
        );
        """
    )
    conn.commit()


def send_welcome_license_email(
    db_path: Path,
    cfg: dict[str, str],
    name: str,
    to_email: str,
    plan: str,
    license_key: str,
    portal_url: str,
    is_sub_license: bool = False,
    email_kind: str = "",
) -> dict[str, Any]:
    return send_welcome_email(
        db_path=db_path,
        cfg=cfg,
        to_email=to_email,
        name=name,
        plan=plan,
        license_key=license_key,
        portal_url=portal_url,
        is_sub_license=is_sub_license,
        email_kind=email_kind,
    )


def send_portal_access_email(
    *,
    db_path: Path,
    cfg: dict[str, str],
    to_email: str,
    name: str,
    plan: str,
    portal_url: str,
) -> dict[str, Any]:
    """Send a magic portal access link email without exposing the raw license key in transit."""
    version = (cfg.get("latest_version") or "2.1.1").strip()
    from_addr = (cfg.get("smtp_from") or "ANDROMEDA OS <no-reply@andromeda-os.com>").strip()
    safe_name = html.escape(name or "there")
    safe_plan = html.escape(plan or "PRO")
    safe_portal = html.escape(portal_url)
    subject = "Your ANDROMEDA OS Customer Portal Access Link"

    html_body = f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#040711;color:#edf2ff;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
  <div style="max-width:600px;margin:0 auto;padding:32px 20px;">
    <div style="background:#0c1426;border:1px solid #1e3a5f;border-radius:18px;padding:28px;">
      <div style="font-size:13px;font-weight:700;letter-spacing:1.4px;color:#38bdf8;text-transform:uppercase;">ANDROMEDA OS &middot; v{html.escape(version)}</div>
      <h1 style="margin:10px 0 8px;font-size:24px;color:#ffffff;">Access Your Customer Portal</h1>
      <p style="margin:0 0 18px;color:#cbd5e1;font-size:15px;line-height:1.55;">
        Hi <strong>{safe_name}</strong>, click the button below to open your personal <strong>{safe_plan}</strong> Customer Portal. From there you can view your license key, manage active devices, download Desktop installers, and launch Cloud 24/7.
      </p>
      <div style="margin:22px 0;">
        <a href="{safe_portal}" style="display:inline-block;background:linear-gradient(90deg,#34d399,#38bdf8);color:#031016;font-weight:700;text-decoration:none;padding:12px 24px;border-radius:10px;font-size:14px;">Open My Portal &rarr;</a>
      </div>
      <p style="margin:0 0 14px;color:#94a3b8;font-size:13px;line-height:1.55;">
        Or copy and paste this link into your browser:<br/>
        <a href="{safe_portal}" style="color:#38bdf8;word-break:break-all;">{safe_portal}</a>
      </p>
      <div style="background:#050811;border:1px solid #1e293b;border-radius:10px;padding:12px 14px;color:#94a3b8;font-size:12.5px;line-height:1.5;">
        Didn't request this link? You can safely ignore this email — your account and license remain secure.
      </div>
      <hr style="border:0;border-top:1px solid #1e293b;margin:20px 0;" />
      <p style="margin:0;color:#94a3b8;font-size:12px;line-height:1.5;">
        Need help? Reply to this email or contact <a href="mailto:{SUPPORT_EMAIL}" style="color:#38bdf8;">{SUPPORT_EMAIL}</a>.<br/>
        &copy; 2026 ANDROMEDA OS &middot; Autonomous Multi-Agent Operating System
      </p>
    </div>
  </div>
</body>
</html>"""

    text_body = (
        f"Access Your ANDROMEDA OS Customer Portal\n\n"
        f"Hi {name or 'there'},\n"
        f"Use the personal link below to access your {plan} Customer Portal:\n"
        f"{portal_url}\n\n"
        f"If you did not request this email, you can safely ignore it.\n"
        f"Need help? Reply to this email or write to {SUPPORT_EMAIL}.\n"
    )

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
        ok, detail = _send_via_resend(resend_key, from_addr, to_email, subject, html_body, text_body)
        status = "sent" if ok else "failed"
        err = "" if ok else detail
    elif smtp_host:
        provider = "smtp"
        ok, detail = _send_via_smtp(
            smtp_host, smtp_port, smtp_user, smtp_pass, from_addr, smtp_tls, to_email, subject, html_body, text_body
        )
        status = "sent" if ok else "failed"
        err = "" if ok else detail

    with sqlite3.connect(str(db_path)) as conn:
        conn.execute(
            """
            INSERT INTO email_outbox (recipient, subject, license_key, plan, provider, status, error, html_body, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (to_email, subject, "", plan, provider, status, err, html_body, _now_iso()),
        )
        conn.commit()

    return {
        "ok": status in ("sent", "queued_no_provider"),
        "provider": provider,
        "status": status,
        "error": err,
        "recipient": to_email,
        "subject": subject,
    }
