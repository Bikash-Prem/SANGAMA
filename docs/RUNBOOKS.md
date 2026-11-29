# Runbooks

Each incident starts the same way. Open the `SANGAMA pilot` Grafana dashboard. Note the alert's start time. Pull a failing request's `X-Trace-Id` from the logs (`trace_id` field) and follow it in Cloud Trace. Post in the incident channel: what is affected, since when, and who is on it.

Golden rule for every incident: **never "fix" data by editing events.** Corrections are new events (compensations). If `GET /v1/admin/audit/verify` ever reports `ok: false`, stop and escalate to security (see 6).

---

## 1. API error rate

**Alert:** `HighErrorRate`, 5xx above 2% for 10 minutes.

1. Check `/readyz` on each instance. If `database` is not `ok`, go to step 4.
2. Look up the top failing route: `sum by (route,status) (rate(sangama_http_requests_total{status=~"5.."}[5m]))`.
3. Read recent logs with `level=ERROR` (`unhandled error`, which carries the path and trace id).
4. **Database.** Check Cloud SQL CPU, connections and storage. If the connection pool is exhausted (`pool_timeout`), scale the API down or raise `max_connections`. Kill long transactions holding the `capacity:*` advisory lock: `SELECT pid, query FROM pg_stat_activity WHERE wait_event_type='Lock'`.
5. **Bad release.** If the errors started with a deploy, roll back by shifting Cloud Run traffic to the previous revision (`gcloud run services update-traffic sangama-api --to-revisions=PREV=100`). Migrations are additive (expand and contract), so rolling back the app is safe.
6. Afterwards, check that nothing was half-applied. Idempotency keys make client retries safe; confirm the outbox lag returns to 0.

## 2. Latency

**Alert:** `SlowP95`, p95 above 300 ms for 15 minutes.

1. Find the slow route on the latency panel. `Server-Timing` on responses shows in-app time.
2. The usual suspects:
   - `quote` and `replan` waiting on the per-design capacity lock while another quote runs. This is expected under bursts; check lock waits.
   - The order replay on very long streams.
   - Cloud SQL CPU.
3. Mitigate by scaling the API (Cloud Run max instances). If a single design is hot, quotes are serialised by design: tell coordinators to batch.
4. Follow-up: snapshot projections for long streams if replay time is above 50 ms (open item in LIMITS).

## 3. Worker backlog

**Alerts:** `QueueBacklog`, `DeadLetters`, `OutboxLag`.

1. Check that the worker is running: `gcloud run jobs/services describe sangama-worker` and Arq health in Redis (`arq:health-check`).
2. If dead letters are rising, `GET /v1/admin/dead-letters` shows the task and error.
   - A `place_callback` failure means **a maker did not get her callback**. The coordinator calls her by hand today, so put the list in the incident channel.
   - A `notify_maker` failure: confirm the SMS fallback went out. If not, the coordinator calls.
   - A payout task failure: **do not retry blindly.** Check the aggregator dashboard for the idempotency key `payout:<order>:<maker>` first. Retrying with the same key is safe, and a new key is never used.
3. Outbox lag: the relay stops at the first publish failure to keep order. Fix the bus (Redis) and lag drains automatically. Consumers de-duplicate by `seq`.

## 4. Telephony or speech down

**Alert:** `TelephonyCircuitOpen`. Makers cannot be called back.

1. Confirm on the provider status page (Exotel or Twilio, Bhashini).
2. The system has already degraded: the circuit is open, callbacks fail fast and go to dead letters, the ASR falls back to keypad entry, and WhatsApp falls back to SMS.
3. Tell the cluster coordinator to switch to assisted mode. She registers commitments in person through the maker app, which needs the maker's own OTP login and keypad confirmation. No one may sign a mandate on a maker's behalf.
4. If one provider is down for more than an hour, switch provider with `SANGAMA_TELEPHONY=twilio|exotel` (both adapters are configured in Secret Manager) and redeploy.
5. After recovery, replay the dead-lettered callbacks from the admin view. The idempotency keys prevent double calls.

## 5. Guard refusals

**Alert:** `GuardRefusalSpike`, more than 80% of proposals refused over an hour.

1. Break it down by decision: `sum by (decision, proposer) (rate(sangama_guard_decisions_total[1h]))`.
2. **SHORT or DATE_TOO_EARLY dominant:** real capacity shortage. Show the coordinator the gaps on the board and the discovery suggestions. This is a business signal, not a fault.
3. **PRICE_TOO_LOW from `proposer=agent`:** the dialogue agent is proposing low prices. The guard is doing its job, but check for an injection campaign in the dialogue logs. If needed, turn the agent off with the feature flag and hand off to coordinators.
4. **PRICE_TOO_LOW from coordinators:** the fee or floor expectations are off. Review with the cluster, never by lowering anyone's floor.
5. The guard is never bypassed to clear an incident.

## 6. Audit chain broken (security)

1. `GET /v1/admin/audit/verify` returns `ok: false` with `first_bad_seq`.
2. Freeze writes: scale the API to 0, then the worker. Snapshot the database (Cloud SQL backup on demand).
3. Compare against the last exported chain head (daily job, open item) and the PITR backup from before the bad seq.
4. Treat this as a security incident: rotate DB credentials and the HMAC, field and JWT keys (key versioning keeps old data readable), and preserve the logs.

---

## Disaster recovery

| | Target | How |
|---|---|---|
| RPO (data loss) | ≤ 5 min | Cloud SQL point-in-time recovery (WAL), automated daily backups kept 30 days, plus a weekly export to a separate project |
| RTO (time to restore) | ≤ 2 h | Terraform recreates the stack in a second region. Restore the latest PITR backup, apply secrets, deploy the last good images |

**Restore drill (quarterly):**
1. Restore PITR to a new instance at time T.
2. Run `alembic current`, which must equal head.
3. Run `GET /v1/admin/audit/verify`, which must return `ok: true`.
4. Replay the outbox from the restored DB. Consumers de-duplicate by seq.
5. Re-run the dead letters created after T, using their original idempotency keys.

Object storage (photos, voice) uses dual-region GCS with object versioning; blobs are AES-GCM encrypted, so the field key in Secret Manager must be restored too.

**What is lost if the region is gone:** in-flight IVR calls (makers are called back after restore, and dialogue state resumes from `voice_sessions` if the backup includes it) and in-process queue items (Arq keeps jobs in Redis, which is Memorystore with persistence).
