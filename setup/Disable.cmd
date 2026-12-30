@echo off
powershell.exe -NoProfile -File "%~dp0Setup.ps1" -Action Disable
if errorlevel 1 (pause & exit /b 1)
pause
