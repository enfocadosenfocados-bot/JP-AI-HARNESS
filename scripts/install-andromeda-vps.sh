#!/usr/bin/env bash
# ANDROMEDA OS — 1-Command Complete Ubuntu 22.04/24.04 VPS Installer
# Replicates 100% of the production stack:
# - Node.js 22 + pnpm + Electron build
# - Rust toolchain + jp-rust-engine (--release)
# - uv + Python Bridge (:4849) + 30 MCP Tools + Playwright + browser-use + yt-dlp + clipy
# - Ollama + all 4 local models (qwen2.5-coder:7b, huihui_ai/qwen2.5-abliterate:3b/7b, dolphin-llama3:8b)
# - AI Agent CLIs (opencode, claude, codex) + 100x-engineer-skill + openwork
# - Virtual Desktop (Xvfb :99 + Fluxbox + x11vnc + noVNC :6080)
# - Standalone SaaS Portal (andromeda-web :4880)
# - Systemd services (24/7 auto-restart)

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "🌌 Installing ANDROMEDA OS Full Stack from: $REPO_DIR"

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y \
  curl git build-essential pkg-config libssl-dev ca-certificates gnupg \
  xvfb fluxbox x11vnc novnc websockify xdotool \
  libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 \
  libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libasound2t64 \
  python3 python3-pip python3-venv ffmpeg ufw || \
apt-get install -y \
  curl git build-essential pkg-config libssl-dev ca-certificates gnupg \
  xvfb fluxbox x11vnc novnc websockify xdotool \
  libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 \
  libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libasound2 \
  python3 python3-pip python3-venv ffmpeg ufw

# 1. Node.js 22 + pnpm
if ! command -v node >/dev/null 2>&1; then
  curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
  apt-get install -y nodejs
fi
npm install -g pnpm @anthropic-ai/claude-code @openai/codex || true

# 2. OpenCode CLI
if ! command -v opencode >/dev/null 2>&1; then
  curl -fsSL https://opencode.ai/install | bash || true
fi

# 3. Rust + jp-rust-engine
if ! command -v cargo >/dev/null 2>&1; then
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
fi
export PATH="$HOME/.cargo/bin:$HOME/.opencode/bin:$HOME/.local/bin:/usr/local/bin:$PATH"

echo "🦀 Building jp-rust-engine (--release)..."
cd "$REPO_DIR/services/jp-rust-engine"
cargo build --release
cp target/release/jp-rust-engine /usr/local/bin/jp-rust-engine
chmod +x /usr/local/bin/jp-rust-engine

echo "⚡ Installing lean-ctx (60-99% LLM Token Saver Shell Hook + MCP)..."
if ! command -v lean-ctx >/dev/null 2>&1; then
  cargo install lean-ctx --locked || npm install -g lean-ctx || true
fi
lean-ctx setup 2>/dev/null || true
lean-ctx wrap claude 2>/dev/null || true
lean-ctx wrap codex 2>/dev/null || true

# 4. uv + Python Bridge + Playwright + browser-use + yt-dlp + clipy
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
export PATH="$HOME/.local/bin:$PATH"

echo "🐍 Installing Python Bridge, 35 MCP Tools, Playwright, browser-use, Voice (faster-whisper + edge-tts) & yt-dlp..."
cd "$REPO_DIR/services/freefall-windows"
uv sync || true
uv pip install playwright browser-use yt-dlp cryptography httpx pypdf pillow faster-whisper edge-tts || true
uv run playwright install chromium || true
uv run playwright install-deps chromium || true
pip3 install --break-system-packages clipy-cli yt-dlp edge-tts 2>/dev/null || true

# 6b. FreeLLMAPI Router (tashfeenahmed/freellmapi)
mkdir -p "$REPO_DIR/downloads/auto-tools"
if [ ! -d "$REPO_DIR/downloads/auto-tools/freellmapi" ]; then
  git clone --depth 1 https://github.com/tashfeenahmed/freellmapi "$REPO_DIR/downloads/auto-tools/freellmapi" || true
fi

# 5. Ollama + All 4 Local Models
if ! command -v ollama >/dev/null 2>&1; then
  echo "🦙 Installing Ollama..."
  curl -fsSL https://ollama.com/install.sh | sh
fi
systemctl enable ollama 2>/dev/null || true
systemctl start ollama 2>/dev/null || (nohup ollama serve >/tmp/ollama.log 2>&1 &)
sleep 4

echo "📦 Pulling all 4 official ANDROMEDA Ollama models..."
while IFS= read -r model; do
  [[ -z "$model" || "$model" == \#* ]] && continue
  echo "   -> ollama pull $model"
  ollama pull "$model" || true
done < "$REPO_DIR/scripts/ollama-models.txt"

# 6. Ecosystem Skills (100x-engineer-skill + OpenWork)
mkdir -p "$REPO_DIR/downloads/auto-tools" "$HOME/.agents/skills"
if [ ! -d "$REPO_DIR/downloads/auto-tools/100x-engineer-skill" ]; then
  git clone --depth 1 https://github.com/100x-ai/100x-engineer-skill "$REPO_DIR/downloads/auto-tools/100x-engineer-skill" || true
fi
if [ ! -d "$REPO_DIR/downloads/auto-tools/openwork" ]; then
  git clone --depth 1 https://github.com/different-ai/openwork "$REPO_DIR/downloads/auto-tools/openwork" || true
fi

# 7. Build ANDROMEDA OS Electron App
echo "⚡ Building ANDROMEDA OS Electron application..."
cd "$REPO_DIR"
pnpm install
./node_modules/.bin/electron-vite build --outDir out

# 8. Systemd Services (Desktop + Bridge + App + SaaS Web Portal)
cat >/etc/systemd/system/andromeda-desktop.service <<UNIT
[Unit]
Description=ANDROMEDA OS Virtual Desktop (Xvfb :99 + Fluxbox + x11vnc + noVNC :6080)
After=network.target

[Service]
Type=simple
ExecStart=/bin/bash -c 'Xvfb :99 -screen 0 1440x900x24 & sleep 2; DISPLAY=:99 fluxbox & sleep 1; x11vnc -display :99 -forever -nopw -localhost -rfbport 5900 & websockify --web=/usr/share/novnc/ 0.0.0.0:6080 127.0.0.1:5900'
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

cat >/etc/systemd/system/andromeda-bridge.service <<UNIT
[Unit]
Description=ANDROMEDA OS Python Bridge & 30 MCP Engine (:4849)
After=network.target ollama.service

[Service]
Type=simple
WorkingDirectory=$REPO_DIR/services/freefall-windows
Environment=FREEFALL_WIN_HOST=0.0.0.0
Environment=FREEFALL_WIN_PORT=4849
Environment=DISPLAY=:99
Environment=PYTHONPATH=$REPO_DIR/services/freefall-windows/src
ExecStart=$HOME/.local/bin/uv run python -m freefall.win_bridge_api
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

cat >/etc/systemd/system/andromeda-app.service <<UNIT
[Unit]
Description=ANDROMEDA OS Electron Desktop App (DISPLAY=:99, CDP :9497)
After=andromeda-desktop.service andromeda-bridge.service

[Service]
Type=simple
WorkingDirectory=$REPO_DIR
Environment=DISPLAY=:99
Environment=JP_HARNESS_ALLOW_FILE_SECRET_STORE=1
Environment=PATH=$HOME/.cargo/bin:$HOME/.opencode/bin:$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=$REPO_DIR/node_modules/.bin/electron $REPO_DIR --no-sandbox --disable-gpu --remote-debugging-port=9497
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT

cat >/etc/systemd/system/andromeda-web.service <<UNIT
[Unit]
Description=ANDROMEDA OS Standalone SaaS Portal, Marketplace & Admin (:4880)
After=network.target

[Service]
Type=simple
WorkingDirectory=$REPO_DIR/andromeda-web
Environment=ANDROMEDA_WEB_HOST=0.0.0.0
Environment=ANDROMEDA_WEB_PORT=4880
ExecStart=/usr/bin/python3 $REPO_DIR/andromeda-web/server.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable andromeda-desktop andromeda-bridge andromeda-app andromeda-web
systemctl restart andromeda-desktop andromeda-bridge andromeda-app andromeda-web

ufw allow 4880/tcp || true

echo ""
echo "✅ ANDROMEDA OS Full Stack installed and running!"
echo "   🖥️  Desktop (noVNC):  http://<SERVER_IP>:6080/vnc.html"
echo "   🔌 Bridge API:       http://127.0.0.1:4849/health"
echo "   🌍 SaaS Portal:      http://<SERVER_IP>:4880/"
echo "   🔑 SaaS Admin:       http://<SERVER_IP>:4880/admin"
echo "   🦙 Ollama Models:    ollama list"
