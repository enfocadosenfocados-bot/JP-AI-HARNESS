# Contributing to ANDROMEDA OS

Thank you for your interest in contributing to **ANDROMEDA OS**!

## Development Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/enfocadosenfocados-bot/JP-AI-HARNESS.git
   cd JP-AI-HARNESS
   ```
2. Install dependencies:
   ```bash
   pnpm install
   ```
3. Build the Electron application:
   ```bash
   pnpm run build:electron-vite
   ```
4. Python Bridge & MCP services live in `services/freefall-windows/` (managed with `uv`).
5. Rust performance engine lives in `services/jp-rust-engine/` (built with `cargo build --release`).
6. Standalone SaaS web portal lives in `andromeda-web/`.

## Pull Request Guidelines

- Keep PRs focused and well-tested.
- Verify `electron-vite build` and Python imports pass before submitting.
- Never commit secrets, API keys, `.env` files, or local SQLite databases.
