@echo off
cd /d "%~dp0"
start "SIPJ-V1 Backend" cmd /k "cd /d "%~dp0backend" && iniciar_backend.bat"
timeout /t 6 /nobreak >nul
start "" "http://127.0.0.1:8000"
