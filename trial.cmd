@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "MX_CONFIG=%CD%\.env.trial"
set "MX_DB_PORT=23965"
where python >nul || goto fail
docker compose version || goto fail
if not exist ".env.trial" python -B -m ops.init_env .env.trial || goto fail
if not exist ".venv\Scripts\python.exe" python -m venv .venv || goto fail
set "PY=.venv\Scripts\python.exe"
if not exist ".venv\mx-ready" (
  "%PY%" -m pip install --disable-pip-version-check -r requirements.txt || goto fail
  echo v6>.venv\mx-ready
)
if not defined MX_TRIAL_PROJECT set "MX_TRIAL_PROJECT=mxedu_v65_trial"
docker compose --project-name "%MX_TRIAL_PROJECT%" --env-file .env.trial -f ops/qa-compose.yaml up -d || goto fail
echo TEMPORARY TEST DATABASE. SYNTHETIC DATA ONLY.
"%PY%" -B -m ops.launch || goto fail
exit /b 0
:fail
echo Startup failed. Check Python, Docker Desktop, local ports and the preceding error.
pause
exit /b 1

