@echo off
setlocal
cd /d "%~dp0" || exit /b 1
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0install.ps1" -Install
set "rc=%errorlevel%"
if not "%rc%"=="0" echo Operation failed. Read the error above.
pause
exit /b %rc%
