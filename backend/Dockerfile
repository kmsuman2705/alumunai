# Backend image (FastAPI). Public base image: no registry login needed on Lightsail.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    BIND_HOST=0.0.0.0

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 1001 --create-home --shell /usr/sbin/nologin appuser

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=1001:1001 app ./app
COPY --chown=1001:1001 entrypoint.py .
# Bundled demo images (copied into the data volume on startup only when ALLOW_DEMO_DATA=true).
COPY --chown=1001:1001 data/uploads ./sample_uploads

# Data (SQLite DB + local uploads) lives in a mounted volume owned by uid 1001.
RUN mkdir -p /app/data && chown -R 1001:1001 /app
USER 1001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS "http://127.0.0.1:${PORT}/api/health" || exit 1
CMD ["python", "entrypoint.py"]
