# ANDROMEDA OS — 1-Click Complete Windows 10/11 Installer
# Installs Ollama + all 4 official local models, Python Bridge + Playwright + browser-use,
# Rust jp-rust-engine (if cargo present), and builds the Electron desktop app.

$ErrorActionPreference = "Continue"
$RepoDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Write-Host "🌌 Instalando ANDROMEDA OS Full Stack en Windows ($RepoDir)..." -ForegroundColor Cyan

# 1. Ollama + 4 Models
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
  Write-Host "🦙 Instalando Ollama vía winget..." -ForegroundColor Yellow
  winget install -e --id Ollama.Ollama --accept-package-agreements --accept-source-agreements
}
$ModelsFile = Join-Path $RepoDir "scripts\ollama-models.txt"
if (Get-Command ollama -ErrorAction SilentlyContinue) {
  Get-Content $ModelsFile | ForEach-Object {
    $m = $_.Trim()
    if ($m -and -not $m.StartsWith("#")) {
      Write-Host "📦 Descargando modelo Ollama: $m" -ForegroundColor Green
      ollama pull $m
    }
  }
}

# 2. Python Bridge + Playwright + browser-use + Voice (faster-whisper + edge-tts) + yt-dlp
Write-Host "🐍 Configurando puente Python + 35 MCP Tools + Voice Engine + Playwright + browser-use..." -ForegroundColor Cyan
Set-Location (Join-Path $RepoDir "services\freefall-windows")
if (Get-Command uv -ErrorAction SilentlyContinue) {
  uv sync
  uv pip install playwright browser-use yt-dlp cryptography httpx pypdf pillow faster-whisper edge-tts
  uv run playwright install chromium
}

# 2b. FreeLLMAPI Router (tashfeenahmed/freellmapi)
$ToolsDir = Join-Path $RepoDir "downloads\auto-tools"
New-Item -ItemType Directory -Force -Path $ToolsDir | Out-Null
$FreeLlmDir = Join-Path $ToolsDir "freellmapi"
if (-not (Test-Path $FreeLlmDir) -and (Get-Command git -ErrorAction SilentlyContinue)) {
  Write-Host "🆓 Clonando tashfeenahmed/freellmapi..." -ForegroundColor Cyan
  git clone --depth 1 https://github.com/tashfeenahmed/freellmapi $FreeLlmDir
}

# 3. Rust Engine + lean-ctx Token Saver (optional if cargo is installed)
if (Get-Command cargo -ErrorAction SilentlyContinue) {
  Write-Host "🦀 Compilando jp-rust-engine (--release)..." -ForegroundColor Cyan
  Set-Location (Join-Path $RepoDir "services\jp-rust-engine")
  cargo build --release
  Write-Host "⚡ Instalando lean-ctx (ahorro de 60-99% de tokens LLM)..." -ForegroundColor Cyan
  cargo install lean-ctx --locked
  lean-ctx setup
  lean-ctx wrap claude
  lean-ctx wrap codex
}

# 4. Node/Electron Build
Write-Host "⚡ Instalando dependencias y compilando ANDROMEDA OS..." -ForegroundColor Cyan
Set-Location $RepoDir
pnpm install
.\node_modules\.bin\electron-vite.cmd build --outDir out

Write-Host ""
Write-Host "✅ ANDROMEDA OS listo en Windows!" -ForegroundColor Green
Write-Host "   - Doble clic en INICIAR_JP_AI_HARNESS.bat para abrir Andromeda OS"
Write-Host "   - Doble clic en andromeda-web\INICIAR_ANDROMEDA_WEB.bat para abrir el Portal SaaS (:4880)"
