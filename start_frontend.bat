@echo off
cd /d "%~dp0frontend"
if not exist node_modules (
  echo Frontend dependencies not found. Run setup_windows.bat first.
  pause
  exit /b 1
)
call npm run dev
pause
