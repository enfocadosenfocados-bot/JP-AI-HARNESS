@echo off
title Freefall Windows Computer Use (JP AI HARNESS)
cd /d "%~dp0services\freefall-windows"
echo ======================================================
echo   Freefall Windows 0.3.0 — Voice & Screen Computer Use
echo ======================================================
uv run freefall doctor
echo.
echo Iniciando servidor Freefall MCP/Brain...
uv run freefall serve
pause
