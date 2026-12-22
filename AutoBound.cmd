@echo off
setlocal
title AutoBound - Stage 1 Endless
pwsh.exe -NoLogo -NoProfile -File "%~dp0scripts\Watch.ps1" %*
set "status=%errorlevel%"
if "%status%"=="1" pause
exit /b %status%
