#!/usr/bin/env bash
# ==============================================================================
# JP AI HARNESS — Instalador 1-Comando para VPS Contabo (Ubuntu 24.04 LTS)
# ==============================================================================
# Uso en tu VPS Contabo (como root o usuario con sudo):
#   curl -fsSL https://raw.githubusercontent.com/enfocadosenfocados-bot/JP-AI-HARNESS/main/deploy/vps-contabo-ubuntu/deploy_vps_ubuntu.sh | bash
# ==============================================================================

set -euo pipefail

APP_DIR="${APP_DIR:-$HOME/JP-AI-HARNESS}"
REPO_URL="${REPO_URL:-https://github.com/enfocadosenfocados-bot/JP-AI-HARNESS.git}"
BRIDGE_PORT="${BRIDGE_PORT:-4849}"
NOVNC_PORT="${NOVNC_PORT:-6080}"

echo "================================================================"
echo "  🚀 Instalando JP AI HARNESS 24/7 en Contabo Ubuntu 24.04"
echo "================================================================"

# 1. Dependencias base del sistema + escritorio virtual (Xvfb + noVNC)
sudo apt-get update -y
sudo apt-get install -y \
  git curl wget unzip ca-certificates gnupg build-essential \
  sqlite3 ffmpeg jq tmux ufw \
  xvfb fluxbox x11vnc novnc websockify xdotool scrot xfce4-terminal x11-xserver-utils \
  chromium-browser || sudo apt-get install -y chromium || true

# 2. Node.js 22 LTS + pnpm
if ! command -v node >/dev/null 2>&1; then
  curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
  sudo apt-get install -y nodejs
fi
sudo corepack enable || true

# 3. uv (Python 3.12 ultra rápido)
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
export PATH="$HOME/.local/bin:$PATH"

# 4. Tailscale (red privada segura entre tu VPS, tu PC y tu celular)
if ! command -v tailscale >/dev/null 2>&1; then
  curl -fsSL https://tailscale.com/install.sh | sh
fi

# 5. CLIs de agentes (Claude Code, OpenAI Codex, OpenCode) + Ollama ($0 local)
npm install -g @anthropic-ai/claude-code @openai/codex @clipy/cli || true
if ! command -v opencode >/dev/null 2>&1; then
  curl -fsSL https://opencode.ai/install | bash || true
fi
if ! command -v ollama >/dev/null 2>&1; then
  curl -fsSL https://ollama.com/install.sh | sh || true
fi
if command -v ollama >/dev/null 2>&1; then
  sudo systemctl enable --now ollama >/dev/null 2>&1 || true
  echo ">>> Descargando modelo local gratuito en Ollama (qwen2.5-coder:7b)..."
  ollama pull "${OLLAMA_DEFAULT_MODEL:-qwen2.5-coder:7b}" || true
fi

# 6. Clonar o actualizar JP AI HARNESS
if [ -d "$APP_DIR/.git" ]; then
  echo ">>> Actualizando JP AI HARNESS en $APP_DIR..."
  git -C "$APP_DIR" pull --ff-only
else
  echo ">>> Clonando JP AI HARNESS en $APP_DIR..."
  git clone --depth 1 "$REPO_URL" "$APP_DIR"
fi

# 7. Instalar entorno Python del puente JP AI HARNESS (Freefall + 11 tools + 8 módulos + MCP)
cd "$APP_DIR/services/freefall-windows"
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python \
  mcp uvicorn pillow mss yt-dlp openpyxl pypdf reportlab httpx beautifulsoup4 tabulate playwright
.venv/bin/playwright install chromium || true

# Clonar google/skills para tener las 250 skills oficiales listas en la VPS
mkdir -p "$APP_DIR/downloads"
if [ ! -d "$APP_DIR/downloads/google-skills" ]; then
  git clone --depth 1 https://github.com/google/skills.git "$APP_DIR/downloads/google-skills" || true
fi

# 8. Archivo de entorno .env editable (API Keys + Secret móvil)
ENV_FILE="$APP_DIR/.env.vps"
if [ ! -f "$ENV_FILE" ]; then
  cat > "$ENV_FILE" <<'EOF'
# Pega aquí tus API Keys y reinicia con: sudo systemctl restart jp-ai-harness-bridge
DEEPSEEK_API_KEY=
OPENROUTER_API_KEY=
FREEFALL_PROVIDER=deepseek:deepseek-flash
OLLAMA_DEFAULT_MODEL=qwen2.5-coder:7b
FREEFALL_WIN_HOST=0.0.0.0
FREEFALL_WIN_PORT=4849
DISPLAY=:99
EOF
  chmod 600 "$ENV_FILE"
fi

# 9. Servicio systemd: Escritorio Virtual Xvfb + Fluxbox + noVNC (puerto 6080)
sudo tee /etc/systemd/system/jp-ai-harness-desktop.service >/dev/null <<EOF
[Unit]
Description=JP AI HARNESS Virtual Desktop (Xvfb + Fluxbox + noVNC)
After=network.target

[Service]
Type=simple
User=$USER
Environment=DISPLAY=:99
ExecStart=/bin/bash -lc 'Xvfb :99 -screen 0 1280x800x24 & sleep 1; xsetroot -display :99 -solid "#1e293b" & fluxbox -display :99 & sleep 1; xfce4-terminal --display=:99 --title="JP AI HARNESS VPS" & x11vnc -display :99 -nopw -forever -shared -listen 127.0.0.1 & websockify --web=/usr/share/novnc/ 0.0.0.0:${NOVNC_PORT} 127.0.0.1:5900'
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

# 10. Servicio systemd: JP AI HARNESS Bridge 24/7 (Freefall, Consejo Multi-LLM, Org Swarm, Cron, Watchdog, RAG, Telegram, /mobile)
sudo tee /etc/systemd/system/jp-ai-harness-bridge.service >/dev/null <<EOF
[Unit]
Description=JP AI HARNESS Autonomous Power Bridge 24/7
After=network.target jp-ai-harness-desktop.service

[Service]
Type=simple
User=$USER
WorkingDirectory=$APP_DIR/services/freefall-windows
EnvironmentFile=$ENV_FILE
Environment=PYTHONPATH=$APP_DIR/services/freefall-windows/src
ExecStart=$APP_DIR/services/freefall-windows/.venv/bin/python -m freefall.win_bridge_api
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now jp-ai-harness-desktop.service
sudo systemctl enable --now jp-ai-harness-bridge.service

# 11. Firewall UFW seguro (SSH + solo red privada Tailscale para 4849 y 6080)
sudo ufw allow OpenSSH >/dev/null 2>&1 || true
sudo ufw allow in on tailscale0 to any port "$BRIDGE_PORT" >/dev/null 2>&1 || true
sudo ufw allow in on tailscale0 to any port "$NOVNC_PORT" >/dev/null 2>&1 || true
sudo ufw --force enable >/dev/null 2>&1 || true

echo ""
echo "================================================================"
echo "  ✅ JP AI HARNESS INSTALADO EN CONTABO UBUNTU 24.04"
echo "================================================================"
echo "1) Conecta Tailscale (red privada segura para tu PC y celular):"
echo "     sudo tailscale up"
echo "2) Pega tu DEEPSEEK_API_KEY en $ENV_FILE y reinicia el puente:"
echo "     nano $ENV_FILE"
echo "     sudo systemctl restart jp-ai-harness-bridge"
echo "3) Verifica salud:"
echo "     curl http://127.0.0.1:${BRIDGE_PORT}/health"
echo "4) Panel Móvil (desde tu cel vía Tailscale):"
echo "     http://<IP-TAILSCALE-VPS>:${BRIDGE_PORT}/mobile"
echo "5) Escritorio Visual noVNC (para logins/2FA HITL):"
echo "     http://<IP-TAILSCALE-VPS>:${NOVNC_PORT}/vnc.html"
echo "================================================================"
