FROM node:24-bookworm-slim AS panel
WORKDIR /panel
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 IOT_SERVE_PANEL=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements-runtime.txt .
RUN python -m pip install --no-cache-dir -r requirements-runtime.txt && python -m pip check
COPY backend/app/ backend/app/
COPY scripts/ scripts/
COPY reports/calibration-v1-decision.json reports/
COPY --from=panel /panel/dist/ frontend/dist/
USER 10001:10001
CMD ["python", "-m", "uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
