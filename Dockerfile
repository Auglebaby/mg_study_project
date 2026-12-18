FROM python:3.11-slim@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MX_CONTAINER=1
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt && python -m pip check
RUN mkdir /app/local && chown 10001:10001 /app/local
COPY backend/*.py backend/
COPY database/__init__.py database/query_plan.py database/schema.sql database/
COPY ops/__init__.py ops/serve_https.py ops/regression.py ops/
COPY web/*.js web/*.css web/*.html web/*.png web/*.svg web/
USER 10001:10001
CMD ["python","-B","-m","ops.serve_https"]
