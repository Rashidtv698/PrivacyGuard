FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim-bookworm
WORKDIR /app
COPY requirements-web.txt ./
RUN pip install --no-cache-dir -r requirements-web.txt
COPY backend/ backend/
COPY scripts/prepare_data.py scripts/prepare_data.py
COPY models/phase32/LR-hybrid-1.joblib models/phase32/LR-hybrid-1.joblib
COPY --from=frontend /build/dist frontend/dist
USER 10001
CMD ["sh", "-c", "exec python -m uvicorn backend.public:app --host 0.0.0.0 --port \"${PORT:-10000}\" --no-access-log"]
