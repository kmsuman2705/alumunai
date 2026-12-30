# Backend image (FastAPI). Base image comes from Red Hat's registry:
#   podman login registry.redhat.io   (free Red Hat account)
FROM registry.redhat.io/ubi9/ubi-minimal:latest

RUN microdnf install -y --nodocs python3.11 python3.11-pip shadow-utils \
    && microdnf clean all \
    && useradd --uid 1001 --no-create-home --shell /sbin/nologin appuser

WORKDIR /app
COPY requirements.txt .
RUN python3.11 -m pip install --no-cache-dir -r requirements.txt

COPY --chown=1001:1001 app ./app
COPY --chown=1001:1001 entrypoint.py .

# Non-root; run with a read-only root filesystem (images live in S3, database in RDS)
USER 1001
ENV PYTHONUNBUFFERED=1 PORT=8000
EXPOSE 8000
CMD ["python3.11", "entrypoint.py"]
