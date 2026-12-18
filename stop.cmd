@echo off
setlocal
cd /d "%~dp0"
if not exist ".env" exit /b 0
docker compose --project-name mxedu_v65_private --env-file .env -f ops/compose.yaml stop

