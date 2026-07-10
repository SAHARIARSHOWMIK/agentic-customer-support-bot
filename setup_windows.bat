@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher not found. Install Python 3.12 and enable Add Python to PATH.
  pause
  exit /b 1
)
py -3.12 -m venv .venv
if errorlevel 1 goto :error
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 goto :error
if not exist .env copy .env.example .env >nul
where npm >nul 2>nul
if errorlevel 1 (
  echo Node.js 22 or newer is required for the React console.
  pause
  exit /b 1
)
pushd frontend
call npm install
if errorlevel 1 goto :error_frontend
popd
echo.
echo Setup complete.
echo Run seed_demo.bat once, then start_backend.bat and start_frontend.bat.
pause
exit /b 0
:error_frontend
popd
:error
echo Setup failed. Review the error above.
pause
exit /b 1
