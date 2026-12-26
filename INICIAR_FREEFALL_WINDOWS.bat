@echo off
title Freefall Windows Bridge (JP AI HARNESS - 127.0.0.1:4849)
cd /d "%~dp0services\freefall-windows"
set "PYTHONPATH=%~dp0services\freefall-windows\src"
set "FREEFALL_PROVIDER=deepseek:deepseek-flash"
echo ======================================================
echo   Freefall Windows Bridge — JP AI HARNESS (127.0.0.1:4849)
echo   - Modo Autonomo Completo + Skills + UIA + DeepSeek Flash
echo ======================================================
uv run python -m freefall.win_bridge_api
pause
