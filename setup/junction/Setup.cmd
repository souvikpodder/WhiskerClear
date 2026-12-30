@echo off
setlocal
echo Whisker Clear 1.9.0 - Whiskerwood 0.7.216.0 only
echo This enables UE4SS for every game launch until you run Disable.cmd.
echo This links the Clear companion directly to this Workshop folder.
echo Future Workshop updates can run new Lua and DLL code in the game.
echo Close the game first. Run Disable.cmd before unsubscribing.
choice /M "Enable the tested UE4SS runtime and Clear refresh companion"
if errorlevel 2 exit /b 1
powershell.exe -NoProfile -File "%~dp0Setup.ps1" -Action Enable
if errorlevel 1 (pause & exit /b 1)
pause
