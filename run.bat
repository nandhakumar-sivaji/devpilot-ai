@echo off
rem Prepares DevPilot AI on the first run, then starts it and opens the website.
setlocal
title DevPilot AI
cd /d "%~dp0"

if not exist "web\node_modules" (
    powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\setup.ps1"
    if errorlevel 1 goto failed
)
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\start.ps1"
if errorlevel 1 goto failed
start "" http://localhost:3100
exit /b 0

:failed
pause
exit /b 1
