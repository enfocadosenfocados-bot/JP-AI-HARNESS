@echo off
title JP AI HARNESS Studio
cd /d "%~dp0"
echo ======================================================
echo   JP AI HARNESS Studio (Orca + Hoprig + Girru + Freefall Win)
echo   http://127.0.0.1:4848
echo ======================================================
start "" http://127.0.0.1:4848
node jp-harness\src\server.mjs
pause
