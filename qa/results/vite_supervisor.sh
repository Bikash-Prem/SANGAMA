#!/bin/bash
# Restarts the QA vite dev server on :5177 whenever it dies (http-proxy ECONNRESET crash).
while true; do
  if ! curl -s -m 2 -o /dev/null http://127.0.0.1:5177/favicon.svg; then
    echo "$(date +%T) vite down, restarting" >> /d/SANGAMA/qa/results/vite_restarts.log
    (cd /d/SANGAMA/web/apps/web && SANGAMA_API=http://127.0.0.1:8002 node ../../scripts/run.mjs vite --host 127.0.0.1 --port 5177 --strictPort --bypass-lock >> /d/SANGAMA/qa_web4.log 2>&1 &)
    sleep 6
  fi
  sleep 1
done
