@echo off
title JP AI HARNESS (Orca Desktop + Auto-Fallback + Freefall Windows)
cd /d "%~dp0"
echo ======================================================
echo   Iniciando JP AI HARNESS (App Real de Escritorio Orca)
echo   - Fallback automatico multi-cuenta activado por defecto
echo   - Cambio de modelo en vivo sin perder conversacion
echo   - Freefall Windows instalado en services\freefall-windows
echo ======================================================
node config\scripts\development\launch\run-electron-vite-dev.mjs
pause
