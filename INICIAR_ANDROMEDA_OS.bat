@echo off
title ANDROMEDA OS — Autonomous Multi-Agent Company Engine
cd /d "%~dp0"
set "PATH=%USERPROFILE%\.local\bin;%APPDATA%\npm;%LOCALAPPDATA%\agy\bin;%PATH%"
set "AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1"
echo ======================================================
echo   Iniciando ANDROMEDA OS (Desktop + Bridge + Hub)
echo   - Puente local: http://127.0.0.1:4849
echo   - Dashboard Movil: http://127.0.0.1:4849/mobile
echo ======================================================
start "ANDROMEDA OS Bridge" /min cmd /c "cd /d "%~dp0services\freefall-windows" && set PYTHONPATH=%~dp0services\freefall-windows\src && uv run python -m freefall.win_bridge_api"
node config\scripts\development\launch\run-electron-vite-dev.mjs
pause
