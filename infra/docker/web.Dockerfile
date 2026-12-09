# syntax=docker/dockerfile:1.7
# Builds the SANGAMA web app (web/apps/web) and serves it with nginx (non-root): SPA fallback, gzip,
# immutable hashed assets, precompressed text, micro-cached public aggregates, same-origin proxy
# to the API (so CSP connect-src 'self' holds and no request needs a CORS preflight).
FROM node:22-alpine AS build
WORKDIR /web
COPY web/package.json web/package-lock.json ./
COPY web/packages/ds/package.json packages/ds/
COPY web/apps/web/package.json apps/web/
RUN npm ci --no-audit --no-fund
COPY web/ ./
COPY docs/openapi.json /docs/openapi.json
COPY design/tokens.css /design/tokens.css
RUN npm run build -w @sangama/web && npm run size -w @sangama/web \
    && find apps/web/dist -name "*.map" -delete && node scripts/precompress.mjs apps/web/dist

FROM nginxinc/nginx-unprivileged:mainline-alpine
USER root
RUN apk upgrade --no-cache && (apk del --no-cache curl || true)
USER 101
# nginx.conf.template is rendered to conf.d at start (API_UPSTREAM); conf.d is a tmpfs in compose.
COPY infra/docker/nginx.conf.template /etc/nginx/templates/default.conf.template
COPY infra/docker/proxy.conf /etc/nginx/snippets/proxy.conf
COPY infra/docker/security-headers.conf /etc/nginx/snippets/security-headers.conf
ENV API_UPSTREAM=api:8000 LISTEN_PORT=8080 TRUSTED_PROXY_CIDR=127.0.0.1/32 REAL_IP_RECURSIVE=on \
    NGINX_ENVSUBST_FILTER=^(API_UPSTREAM|LISTEN_PORT|TRUSTED_PROXY_CIDR|REAL_IP_RECURSIVE)$
COPY --from=build /web/apps/web/dist /usr/share/nginx/web
EXPOSE 8080
