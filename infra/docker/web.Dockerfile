# syntax=docker/dockerfile:1.7
# Builds both web apps and serves them with nginx (non-root). CDN-ready: hashed assets are immutable.
FROM node:22-alpine AS build
WORKDIR /web
COPY web/package.json web/package-lock.json ./
COPY web/packages/ds/package.json packages/ds/
COPY web/apps/portal/package.json apps/portal/
COPY web/apps/maker/package.json apps/maker/
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build && node scripts/size.mjs

FROM nginxinc/nginx-unprivileged:mainline-alpine
# Patch OS packages at build time; curl is not needed at runtime.
USER root
RUN apk upgrade --no-cache && (apk del --no-cache curl || true)
USER 101
COPY infra/docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /web/apps/portal/dist /usr/share/nginx/portal
COPY --from=build /web/apps/maker/dist /usr/share/nginx/maker
EXPOSE 8080 8081
