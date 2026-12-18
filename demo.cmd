@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
if not exist "local\tmp" mkdir "local\tmp"
set "TEMP=%CD%\local\tmp"
set "TMP=%TEMP%"
if exist "runtime\python.exe" (
  "runtime\python.exe" -X utf8 -B -m backend.demo || goto fail
  exit /b 0
)
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
  where python >nul || goto fail
  python -m venv .venv || goto fail
)
if not exist ".venv\mx-ready" (
  "%PY%" -B -m pip install --no-cache-dir --disable-pip-version-check -r requirements.txt || goto fail
  echo v6>.venv\mx-ready
)
"%PY%" -B -m backend.demo || goto fail
exit /b 0
:fail
echo Startup failed. Check Python 3.10 or 3.11, installed dependencies and port 18786.
pause
exit /b 1
