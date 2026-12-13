# syntax=docker/dockerfile:1.7
# SANGAMA hosted demo: ONE container with nginx (web app + same-origin proxy) and the API.
# One container on purpose: same origin means no CORS preflight round trips. The database is the
# DATABASE_URL PostgreSQL (render.yaml) or, if unset, in-memory in the API process (scripts/serve_demo.py).
# Build context: repository root.  docker build -f infra/render/Dockerfile -t sangama-demo .

# ---------------------------------------------------------------- web app
FROM node:22-alpine AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
COPY web/packages/ds/package.json packages/ds/
COPY web/apps/web/package.json apps/web/
RUN npm ci --no-audit --no-fund
COPY web/ ./
COPY docs/openapi.json /docs/openapi.json
COPY design/tokens.css /design/tokens.css
# Production build: the dev role switcher and /demo runner are compiled out.
ENV VITE_ENABLE_DEV_AUTH=false VITE_API_BASE=
RUN npm run build -w @sangama/web && find apps/web/dist -name "*.map" -delete && node scripts/precompress.mjs apps/web/dist \
    && (npm run size -w @sangama/web || echo "WARNING: size budget exceeded (see REPORT.md, BUG-001)")

# ---------------------------------------------------------------- Python venv
FROM python:3.11-slim AS py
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

# ---------------------------------------------------------------- runtime
FROM python:3.11-slim
RUN apt-get update && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends nginx-light gettext-base ca-certificates tzdata \
    && rm -rf /var/lib/apt/lists/* /etc/nginx/sites-enabled /etc/nginx/conf.d/* \
    && groupadd --system --gid 10001 sangama && useradd --system --uid 10001 --gid sangama --home /app sangama \
    && mkdir -p /var/cache/nginx/public && chown -R sangama:sangama /var/cache/nginx
COPY --from=py /opt/venv /opt/venv
WORKDIR /app
COPY --chown=sangama:sangama scripts/serve_demo.py scripts/serve_demo.py
# Alembic migrations for a PostgreSQL DATABASE_URL (outside /app/db so they never shadow the db package).
COPY db/migrations /app/migrations
COPY --from=web /web/apps/web/dist /usr/share/nginx/web
COPY infra/docker/nginx.conf.template /etc/sangama/nginx.conf.template
COPY infra/docker/proxy.conf /etc/nginx/snippets/proxy.conf
COPY infra/docker/security-headers.conf /etc/nginx/snippets/security-headers.conf
COPY infra/render/nginx-main.conf /etc/sangama/nginx-main.conf
COPY --chmod=0755 infra/render/start.sh /app/start.sh
ENV PATH=/opt/venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    SANGAMA_ENV=demo DATABASE_URL=sqlite:// SANGAMA_NO_DEFAULT_APP=1 PORT=10000 \
    SANGAMA_MIGRATIONS_DIR=/app/migrations
USER 10001:10001
EXPOSE 10000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import os,urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/healthz', timeout=2)" || exit 1
CMD ["/app/start.sh"]
