@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat
if not exist .env copy .env.example .env
set PYTHONPATH=%CD%
set DEMO_MODE=true
uvicorn app.main:app --reload
pause
