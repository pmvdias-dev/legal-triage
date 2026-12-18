# ---- stage 1: build the React frontend -------------------------------------------------
FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---- stage 2: Python API + built frontend ----------------------------------------------
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    PORT=8000 DB_PATH=/data/triage.db KB_DIR=/srv/kb FRONTEND_DIR=/srv/frontend

WORKDIR /srv/app
COPY backend/requirements.txt .
RUN pip install -r requirements.txt

COPY backend/app ./app
COPY --from=web /web/dist /srv/frontend
COPY kb /srv/kb

# non-root user; /data holds the SQLite file (mount a volume)
RUN useradd --create-home --uid 1000 appuser && mkdir /data && chown appuser:appuser /data
USER appuser
VOLUME /data
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request,os; urllib.request.urlopen('http://127.0.0.1:%s/health' % os.environ['PORT'], timeout=3)"

# ONE worker: SQLite + in-memory FAISS + in-memory job events. Do not scale replicas.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --workers 1"]
