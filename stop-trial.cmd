@echo off
setlocal
cd /d "%~dp0"
if not exist ".env.trial" exit /b 0
if not defined MX_TRIAL_PROJECT set "MX_TRIAL_PROJECT=mxedu_v65_trial"
docker compose --project-name "%MX_TRIAL_PROJECT%" --env-file .env.trial -f ops/qa-compose.yaml stop

