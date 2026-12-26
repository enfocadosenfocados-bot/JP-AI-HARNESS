# Security Policy — ANDROMEDA OS

## Reporting a Vulnerability

If you discover a security vulnerability in **ANDROMEDA OS**, please report it responsibly via GitHub Security Advisories on this repository rather than opening a public issue.

## Security Architecture

- **Andromeda Vault** encrypts project credentials locally using **AES-256-GCM** with `0600` key file permissions.
- **AppSec Auditor** provides built-in defensive static SAST scanning (OWASP Top 10, secret exposure, injection, IDOR patterns).
- **Canvas / Creator Mode** renders generated micro-plugins inside sandboxed `<iframe>` containers.
- **Setup Auto (HITL)** pauses on sensitive authentication, 2FA, payment, and CAPTCHA steps so credentials remain strictly under user control.
