# syntax=docker/dockerfile:1.7
# Builds the SANGAMA web app (web/apps/web) and serves it with nginx (non-root): SPA fallback, gzip,
# immutable hashed assets, same-origin proxy to the API (so CSP connect-src 'self' holds).
FROM node:22-alpine AS build
WORKDIR /web
COPY web/package.json web/package-lock.json ./
COPY web/packages/ds/package.json packages/ds/
COPY web/apps/web/package.json apps/web/
RUN npm ci --no-audit --no-fund
COPY web/ ./
COPY docs/openapi.json /docs/openapi.json
RUN npm run build -w @sangama/web && npm run size -w @sangama/web

FROM nginxinc/nginx-unprivileged:mainline-alpine
USER root
RUN apk upgrade --no-cache && (apk del --no-cache curl || true)
USER 101
COPY infra/docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /web/apps/web/dist /usr/share/nginx/web
EXPOSE 8080
