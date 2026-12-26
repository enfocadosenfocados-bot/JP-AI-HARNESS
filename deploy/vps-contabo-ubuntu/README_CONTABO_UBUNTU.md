# 🚀 JP AI HARNESS en Contabo VPS (Ubuntu 24.04 LTS)

Guía paso a paso para alojar todo **JP AI HARNESS 24/7** en una VPS de **Contabo (Ubuntu 24.04)**, migrar tus bots desde Windows y controlarlo desde tu PC y celular.

## 1. Qué plan de Contabo contratar
- **Recomendado:** **Cloud VPS 20** (6 vCPU, 12 GB RAM, 100 GB NVMe — ~\$7–9 USD/mes) o **Cloud VPS 30** (8 vCPU, 24 GB RAM, 200 GB NVMe — ~\$13–15 USD/mes).
- **Sistema Operativo:** **Ubuntu 24.04 LTS**.
- **Región:** **US Central / US East** (menor latencia hacia APIs de Claude, OpenAI, DeepSeek y Google).

## 2. Instalación completa en 1 solo comando (por SSH)
Conéctate a tu VPS desde PowerShell en Windows:
```bash
ssh root@TU_IP_CONTABO
```
Y ejecuta:
```bash
curl -fsSL https://raw.githubusercontent.com/enfocadosenfocados-bot/JP-AI-HARNESS/main/deploy/vps-contabo-ubuntu/deploy_vps_ubuntu.sh | bash
```
Esto instala y deja corriendo 24/7 con `systemd`:
- `jp-ai-harness-bridge.service` (puerto `4849`): Freefall Autónomo, Consejo Multi-LLM (6 modos), Org & Swarm, Karpathy Loop, RAG por departamentos, Cron 24/7, Watchdog, Telegram Daemon, `/mobile` y 250 `google/skills`.
- `jp-ai-harness-desktop.service` (puerto `6080`): Escritorio virtual `Xvfb + Fluxbox + noVNC` para ver el navegador si necesitas aprobar algún Login/2FA HITL.
- **Claude Code**, **Codex CLI**, **OpenCode**, **Ollama (`qwen2.5-coder:7b` local costo \$0)**, **Node 22**, **uv (Python 3.12)** y **Tailscale**.
  - *(Opcional en VPS de 24 GB RAM: `ollama pull qwen3:30b-a3b` o `ollama pull deepseek-r1:8b` para sumar más modelos locales gratis).*

## 3. Activar red privada Tailscale + DeepSeek API Key
```bash
sudo tailscale up
nano ~/JP-AI-HARNESS/.env.vps   # Pega tu DEEPSEEK_API_KEY
sudo systemctl restart jp-ai-harness-bridge
```

## 4. Pasar tus 6 bots desde tu PC Windows a la VPS Contabo
1. En tu PC, abre Orca → botón **Freefall** → pestaña **Migrar / Cron / Remoto** → pulsa **`Exportar .zip`** (crea `downloads/orca-migrations/jp-orca-bundle-....jpbot.zip`).
2. Sube ese `.zip` a tu VPS desde PowerShell en Windows:
   ```powershell
   scp "C:\Users\Usuario\Desktop\WORKSPACE GEMINI PROYECTOS\JP AI HARNESS\downloads\orca-migrations\jp-orca-bundle-*.jpbot.zip" root@TU_IP_CONTABO:~/
   ```
3. En la VPS, impórtalo en 1 comando:
   ```bash
   bash ~/JP-AI-HARNESS/deploy/vps-contabo-ubuntu/import_bots_on_vps.sh ~/jp-orca-bundle-*.jpbot.zip
   ```

## 5. Cómo usarlo desde tu PC y celular 24/7
- **Desde tu celular:** abre `http://<IP-TAILSCALE-VPS>:4849/mobile` o escríbele a tu **Bot de Telegram** (`/status`, `/council ...`, `/org ...`, `/hitl`, o cualquier orden libre).
- **Desde el navegador (escritorio visual HITL):** `http://<IP-TAILSCALE-VPS>:6080/vnc.html`.
- **Conectar el Orca de tu PC a la VPS:** corre `orca serve` en la VPS y pega el código en tu Orca local (**Migrar / Cron / Remoto → Conectar**).
