#!/usr/bin/env bash
# Single-container start: the API (one process; it holds the in-memory database) on 127.0.0.1:8000,
# nginx in front on $PORT serving the web app and proxying /v1, /p and /healthz on the same origin.
# If either process exits, the container exits and the platform restarts it.
set -euo pipefail

export API_UPSTREAM="127.0.0.1:8000"
export LISTEN_PORT="${PORT:-10000}"
# Render's proxy is the only way in and its address range is not published, so every hop is "trusted"
# and nginx takes the LAST X-Forwarded-For entry (the one Render's proxy appended). Never set this on
# with 0.0.0.0/0: the first entry is whatever the client sent.
export TRUSTED_PROXY_CIDR="${TRUSTED_PROXY_CIDR:-0.0.0.0/0}"
export REAL_IP_RECURSIVE="off"

mkdir -p /tmp/nginx/conf.d /tmp/nginx/body /tmp/nginx/proxy /tmp/nginx/fastcgi /tmp/nginx/uwsgi /tmp/nginx/scgi
envsubst '${API_UPSTREAM} ${LISTEN_PORT} ${TRUSTED_PROXY_CIDR} ${REAL_IP_RECURSIVE}' \
  < /etc/sangama/nginx.conf.template > /tmp/nginx/conf.d/default.conf

python scripts/serve_demo.py --port 8000 &
api=$!

# Do not take traffic until the API answers.
for _ in $(seq 1 120); do
  if python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=1)" 2>/dev/null; then
    break
  fi
  kill -0 "$api" 2>/dev/null || { echo "API exited during start" >&2; exit 1; }
  sleep 0.5
done

nginx -c /etc/sangama/nginx-main.conf -g 'daemon off;' &
web=$!

trap 'kill -TERM "$api" "$web" 2>/dev/null || true' TERM INT
wait -n "$api" "$web"
status=$?
kill -TERM "$api" "$web" 2>/dev/null || true
exit "$status"
