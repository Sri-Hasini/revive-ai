@echo off
cd /d "%~dp0"
echo [ReVive AI Phase 2] Starting FastAPI backend (requires installed requirements)...
py -m backend.seed_demo
py -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
pause
