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
RUN npm run build -w @sangama/web && npm run size -w @sangama/web && node scripts/precompress.mjs apps/web/dist

FROM nginxinc/nginx-unprivileged:mainline-alpine
USER root
RUN apk upgrade --no-cache && (apk del --no-cache curl || true)
USER 101
# nginx.conf.template is rendered to conf.d at start (API_UPSTREAM); conf.d is a tmpfs in compose.
COPY infra/docker/nginx.conf.template /etc/nginx/templates/default.conf.template
COPY infra/docker/proxy.conf /etc/nginx/snippets/proxy.conf
ENV API_UPSTREAM=api:8000 NGINX_ENVSUBST_FILTER=^API_
COPY --from=build /web/apps/web/dist /usr/share/nginx/web
EXPOSE 8080
