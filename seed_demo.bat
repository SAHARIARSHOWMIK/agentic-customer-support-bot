@echo off
powershell -NoProfile -Command "try { $r = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/demo/bootstrap; $r | ConvertTo-Json -Depth 6 } catch { Write-Host 'Start the backend first with start_backend.bat.'; Write-Host $_.Exception.Message; exit 1 }"
pause
