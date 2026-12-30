@echo off
powershell.exe -NoProfile -File "%~dp0Play-With-Clear.ps1"
if errorlevel 1 pause
