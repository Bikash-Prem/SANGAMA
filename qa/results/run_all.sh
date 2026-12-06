#!/bin/bash
cd /d/SANGAMA/web
for n in 1 2 3; do
  if ! curl -s -o /dev/null http://127.0.0.1:5177/; then
    (cd apps/web && SANGAMA_API=http://127.0.0.1:8002 node ../../scripts/run.mjs vite --host 127.0.0.1 --port 5177 --strictPort --bypass-lock > ../../../qa_web3.log 2>&1 &)
    sleep 12
  fi
  curl -s -X POST http://127.0.0.1:8002/v1/dev/demo/reset -H X-Role:coordinator -H X-Actor-Id:coord1 -H "Idempotency-Key: runreset$n$RANDOM" > /dev/null
  rm -rf ../qa/results/artifacts ../qa/results/axe/*.json
  QA_JSON=../qa/results/run$n.json node scripts/run.mjs playwright test -c playwright.web.config.ts > ../qa/results/run$n.txt 2>&1
  mkdir -p ../qa/results/axe-run$n; cp ../qa/results/axe/*.json ../qa/results/axe-run$n/ 2>/dev/null
  mkdir -p ../qa/results/artifacts-run$n; cp -r ../qa/results/artifacts/. ../qa/results/artifacts-run$n/ 2>/dev/null
done
echo ALLDONE > ../qa/results/alldone.txt
