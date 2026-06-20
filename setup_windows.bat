@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================================
echo Agentic Customer Support Bot - Windows setup
echo ============================================================

where py >nul 2>nul
if %errorlevel%==0 (
    set PYTHON_CMD=py -3.12
) else (
    set PYTHON_CMD=python
)

%PYTHON_CMD% --version
if %errorlevel% neq 0 (
    echo Python 3.12 was not found. Install Python 3.12 from python.org and tick "Add Python to PATH".
    pause
    exit /b 1
)

%PYTHON_CMD% -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3,12) else 1)"
if %errorlevel% neq 0 (
    echo This project is tested with Python 3.12. Please install Python 3.12 and try again.
    pause
    exit /b 1
)

if not exist .venv (
    %PYTHON_CMD% -m venv .venv
)

call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r dashboard\requirements.txt

if not exist .env (
    copy .env.example .env
)

set DEMO_MODE=true
set DATABASE_URL=sqlite:///:memory:
set PYTHONPATH=%CD%
pytest -v

if %errorlevel% neq 0 (
    echo Tests failed. Please copy the error and ask for help.
    pause
    exit /b 1
)

echo.
echo Setup complete. Use start_backend.bat, then start_dashboard.bat.
pause
