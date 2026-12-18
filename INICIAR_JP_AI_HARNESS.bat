@echo off
title JP AI HARNESS (Orca Desktop + Auto-Fallback + Freefall Windows)
cd /d "%~dp0"
set "PATH=%USERPROFILE%\.local\bin;%APPDATA%\npm;%LOCALAPPDATA%\agy\bin;%PATH%"
set "AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1"
set "FREEFALL_PROVIDER=openrouter:nvidia/nemotron-3.5-super-vl:free"
echo ======================================================
echo   Iniciando JP AI HARNESS (App Real de Escritorio Orca)
echo   - PATH priorizado: Codex CLI, OpenCode y Antigravity (agy)
echo   - Iniciando puente Freefall Windows (127.0.0.1:4849)...
echo   - Fallback automatico multi-cuenta y multi-proveedor
echo   - Cambio de modelo en vivo sin perder conversacion
echo ======================================================
start "Freefall Windows Bridge" /min cmd /c "cd /d "%~dp0services\freefall-windows" && set PYTHONPATH=%~dp0services\freefall-windows\src && uv run python -m freefall.win_bridge_api"
node config\scripts\development\launch\run-electron-vite-dev.mjs
pause
