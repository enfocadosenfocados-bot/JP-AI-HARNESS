@echo off
title ANDROMEDA OS — Portal Web SaaS & Admin (:4880)
cd /d "%~dp0"
start "" http://127.0.0.1:4880
uv run --directory "..\services\freefall-windows" python server.py
pause
