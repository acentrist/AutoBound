@echo off
setlocal
title AutoBound - Stage 1 Endless
pwsh.exe -NoLogo -NoProfile -File "%~dp0scripts\Watch.ps1" %*
set "status=%errorlevel%"
echo.
if not "%status%"=="0" echo AutoBound stopped. See the message above.
pause
exit /b %status%
