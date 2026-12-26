<div align="center">
  <img src="resources/logo.svg" alt="ANDROMEDA OS" width="92" height="92" />
  <h1>ANDROMEDA OS</h1>
  <p><strong>Autonomous Multi-Agent Company Engine — Build, Train, Secure &amp; Operate AI Organizations</strong></p>

  <p>
    <a href="https://github.com/enfocadosenfocados-bot/JP-AI-HARNESS/stargazers"><img src="https://img.shields.io/github/stars/enfocadosenfocados-bot/JP-AI-HARNESS?style=for-the-badge&color=34d399" alt="GitHub Stars" /></a>
    <img src="https://img.shields.io/badge/Engine-Rust%20%2B%20Python%20%2B%20Electron-38bdf8?style=for-the-badge" alt="Rust + Python + Electron" />
    <img src="https://img.shields.io/badge/MCP%20Tools-30%20Native-818cf8?style=for-the-badge" alt="30 MCP Tools" />
    <img src="https://img.shields.io/badge/License-MIT-0ea5e9?style=for-the-badge" alt="MIT License" />
  </p>
  <p>
    📖 <strong>Official User Manuals (17 Modules &amp; 34 Live Examples):</strong>
    <a href="docs/MANUAL_ANDROMEDA_OS_ES.md">🇪🇸 Manual en Español</a> ·
    <a href="docs/MANUAL_ANDROMEDA_OS_EN.md">🇺🇸 English Manual</a>
  </p>
</div>

---

## What is ANDROMEDA OS?

**ANDROMEDA OS** is an open-core autonomous multi-agent operating system designed to let founders, engineers, and agencies spin up, train, secure, and run complete AI-powered teams and companies for **any industry or project**.

- **100% Dynamic & Project-Agnostic**: Adapts automatically to whatever business, app, agency, clinic, SaaS, media studio, or workflow you create.
- **Multi-LLM & Zero-Lock-In**: Orchestrate Claude, Codex, Antigravity, OpenCode, DeepSeek, OpenRouter, and local Ollama models (`$0` cost) with automatic cross-provider fallback.
- **Rust-Accelerated Core (`jp-rust-engine`)**: Multi-threaded web scraping, PDF/YouTube extraction, and instant temporary file cleanup so disk and RAM stay clean.

---

## Key Capabilities

| Module | What it does |
|---|---|
| **🚀 Creador Super Empresa** | Enter a single business goal. Andromeda researches Web, YouTube & PDFs in parallel with **Rust**, synthesizes reusable `SKILL.md` playbooks, designs a full specialist bot team (prompts up to 100k chars), auto-cleans temp downloads, shows live progress + ETA, and schedules periodic skill auto-refresh. |
| **⚙️ Automatización Setup (HITL)** | Generates a tailored technical onboarding checklist (accounts, APIs, CRM, hosting, payments, custom URLs) and drives a persistent browser step-by-step — pausing **only** at human gates (2FA/SMS, passwords, payments, CAPTCHAs) and auto-detecting completion to resume. |
| **🧠 Multi-LLM Council & Org Swarm** | Run 3-expert parallel debates across Monetization, Engineering, Research, Growth, Automation, and Red-Team presets, or let the Council drive an entire Bot Group collaboratively. |
| **🛡️ Seguridad AppSec (Defensive SAST)** | Static security scanner (OWASP Top 10, hardcoded secrets, SQLi, XSS, Command Injection, IDOR patterns, CORS/TLS) that scores projects out of 100 and delivers `SECURITY_AUDIT.md` directly to a bot or group's memory. |
| **🎨 Canvas / A2UI, Creator Mode & Slides** | Hot-generate and install interactive HTML/CSS/JS micro-plugins in a sandboxed live canvas without restarting, plus keyboard-navigable executive slide decks. |
| **🌐 Omnichannel Gateway & Hub** | Unified inbox for WhatsApp, Telegram, Discord, Slack, Signal, iMessage, Teams, and WebChat with strict `Idempotency-Key` deduplication + Andromeda Hub catalog. |
| **🏢 Enterprise Suite** | **Andromeda Vault** (AES-256-GCM encrypted local secrets), **Mission Control Financial** (real-time Revenue, Costs, Net Profit, Margin & ROI), **Shared Knowledge Graph** (episodic memory across bot groups), and **Audit Trail Replay**. |
| **🌍 Standalone SaaS Portal (`andromeda-web/`)** | Independent Landing Page, Open-Core Pricing, Andromeda Hub Marketplace (80/20 rev-share), and private `/admin` panel for Multi-Tenant management and cryptographic `ANDR-...` license issuance. |
| **🔌 30 Native MCP Tools** | Expose the entire Andromeda engine directly via stdio MCP (`jp_harness_mcp.py`) to any MCP-compatible agent or IDE. |

---

## Architecture

```text
ANDROMEDA OS
├── src/                        # Electron + React + TypeScript Desktop/VPS UI (Deep-Space Theme)
├── services/
│   ├── jp-rust-engine/         # High-speed Rust multi-threaded scraper, extractor & temp cleaner
│   └── freefall-windows/       # Python Bridge API (:4849), 30 MCP tools, Super Empresa, Setup Auto & Enterprise Vault/KG/Finance/Audit
└── andromeda-web/              # Independent SaaS Landing, Pricing, Marketplace & Private /admin Portal (:4880)
```

---

## Quick Start (1-Command Full Stack — Includes Ollama + 4 Local Models + Rust + 30 MCP Tools + SaaS Portal)

### Option A: Ubuntu 22.04 / 24.04 VPS (Complete 24/7 Production Stack)
```bash
git clone https://github.com/enfocadosenfocados-bot/JP-AI-HARNESS.git ANDROMEDA-OS
cd ANDROMEDA-OS
chmod +x scripts/install-andromeda-vps.sh
sudo ./scripts/install-andromeda-vps.sh
```
This single command automatically installs and starts:
- **Ollama + 4 local AI models** (`scripts/ollama-models.txt`):
  - `qwen2.5-coder:7b`
  - `huihui_ai/qwen2.5-abliterate:3b`
  - `huihui_ai/qwen2.5-abliterate:7b`
  - `dolphin-llama3:8b`
- **Rust Engine (`jp-rust-engine --release`)** for parallel multi-threaded scraping, extraction & temp cleanup
- **⚡ Token Saver (`lean-ctx` in Rust)** — Shell Hook + MCP Context Gateway cutting LLM token usage by **60–95%** (and up to **99%** on cached reads) across Claude Code, Codex, Antigravity & OpenCode
- **Python Bridge (`:4849`) + 30 MCP Tools + Playwright + `browser-use` + `yt-dlp` + `clipy`**
- **AI CLIs** (`opencode`, `claude`, `codex`) + `100x-engineer-skill` + `openwork`
- **ANDROMEDA OS Desktop** (`Xvfb :99` + `Fluxbox` + `noVNC :6080`)
- **Standalone SaaS Web Portal** (`andromeda-web/` on `:4880` with Landing, Pricing, Marketplace & `/admin`)
- **4 `systemd` services** (`andromeda-desktop`, `andromeda-bridge`, `andromeda-app`, `andromeda-web`)

### Option B: Windows 10 / 11 (1-Click Full Installer)
1. Clone or download this repository.
2. Double-click **`INSTALAR_TODO_ANDROMEDA.bat`** (automatically installs Ollama + all 4 models, Python Bridge + Playwright + `browser-use`, Rust engine, and builds Electron).
3. Launch **ANDROMEDA OS** with **`INICIAR_JP_AI_HARNESS.bat`** and the SaaS Portal with **`andromeda-web/INICIAR_ANDROMEDA_WEB.bat`**.

---

## Open-Core Editions

- **Community (Free / Open Source)**: Full local Andromeda OS harness, BYOK / local Ollama (`$0`), Rust Engine, Computer Use, Skills Learner, Canvas & 30 MCP Tools.
- **Pro / Cloud / Agency**: Unlimited Super Empresas with scheduled auto-refresh, Setup Auto HITL, Vault AES-256, Mission Control Financial, Shared Knowledge Graph, Audit Trail Replay & Multi-Tenant SaaS hosting.

---

## Security & Contributing

- Please review [.github/SECURITY.md](.github/SECURITY.md) for responsible disclosure.
- Contributions are welcome — see [.github/CONTRIBUTING.md](.github/CONTRIBUTING.md).

## License

MIT License — see [LICENSE](LICENSE).
