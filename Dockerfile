# syntax=docker/dockerfile:1.7
# SANGAMA API + worker image. Multi-stage, non-root, no compilers or secrets in the final layer.
FROM python:3.11-slim AS build
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /src
COPY requirements-runtime.txt .
RUN python -m venv /opt/venv && /opt/venv/bin/pip install -U pip setuptools wheel \
    && /opt/venv/bin/pip install -r requirements-runtime.txt
COPY pyproject.toml alembic.ini ./
COPY core core
COPY services services
COPY api api
COPY adapters adapters
COPY agents agents
COPY voice voice
COPY quality quality
COPY passport passport
COPY workers workers
COPY common common
COPY db db
RUN /opt/venv/bin/pip install --no-deps . && /opt/venv/bin/pip uninstall -y pip setuptools wheel

FROM python:3.11-slim AS runtime
# libgl/libglib are not needed: opencv-python-headless. Only CA certs and tzdata.
# OS packages are patched at build time (Trivy gate in CI). The base image's own pip tooling is
# removed: the app runs from /opt/venv and never installs anything at runtime.
RUN apt-get update && apt-get upgrade -y && apt-get install -y --no-install-recommends ca-certificates tzdata \
    && rm -rf /var/lib/apt/lists/* \
    && (python -m pip uninstall -y pip setuptools wheel || true) \
    && rm -rf /usr/local/lib/python3.11/site-packages/setuptools* /usr/local/lib/python3.11/site-packages/wheel* \
       /usr/local/lib/python3.11/site-packages/pip* /usr/local/lib/python3.11/ensurepip \
    && groupadd --system --gid 10001 sangama && useradd --system --uid 10001 --gid sangama --home /app sangama
COPY --from=build /opt/venv /opt/venv
WORKDIR /app
COPY --chown=sangama:sangama alembic.ini ./
COPY --chown=sangama:sangama db/migrations db/migrations
COPY --chown=sangama:sangama scripts/dev_server.py scripts/dev_server.py
ENV PATH=/opt/venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 SANGAMA_ENV=prod PORT=8000
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request,sys; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)" || exit 1
# Graceful shutdown: uvicorn drains in-flight requests for up to 20 s on SIGTERM.
CMD ["sh", "-c", "uvicorn api.app:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*' --timeout-graceful-shutdown 20 --no-server-header"]
