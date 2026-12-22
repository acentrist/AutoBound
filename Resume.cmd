@echo off
call "%~dp0AutoBound.cmd" -Resume latest %*
exit /b %errorlevel%
