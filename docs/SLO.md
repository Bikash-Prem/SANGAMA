# Service level objectives (pilot)

The pilot is one cluster (Channapatna), tens of makers and a handful of buyers. The objectives below are commitments to ourselves for that pilot, not contractual SLAs. Each one has an alert in `infra/observability/alerts.yml` and a panel in the Grafana dashboard `SANGAMA pilot`.

| SLI | SLO (28-day window) | Error budget | Alert |
|---|---|---|---|
| API availability: share of non-5xx responses on `/v1/*` (streams excluded) | 99.5% | 0.5%, about 3 h 22 min of full outage per 28 days | `HighErrorRate`: >2% 5xx for 10 min |
| API latency: p95 of non-streaming `/v1/*` requests | < 300 ms | 5% of requests may be slower | `SlowP95`: p95 > 300 ms for 15 min |
| Mandate call completion: missed call to signed mandate | median < 4 min | 1 in 10 calls may hand off to a coordinator | dashboard panel; weekly review |
| Background work: callbacks, notifications, photo checks | 99% done within 10 min | dead letters reviewed daily | `QueueBacklog`, `DeadLetters` |
| Event publication: outbox to subscribers | 99% within 60 s | | `OutboxLag` |
| Telephony and speech reachability | circuit open < 1% of the time | | `TelephonyCircuitOpen` (page) |

## Pilot stop criteria (product, not infrastructure)

These come from the original brief. They are tracked through `/v1/admin/metrics/pilot`, computed from persisted, privacy-safe analytics events:

- **Guard refusal rate.** A sustained rate above 80% means capacity or prices are not matching demand (alert `GuardRefusalSpike`).
- **Mandate completion time.** As above.
- **On-time delivery rate** and **forecast calibration** (Brier score of the on-time probability against outcomes). A Brier score above 0.25 means the on-time estimate is no better than a coin; stop showing it to buyers until it is recalibrated.
- **Maker earnings vs prior.** Unit pay against the maker's self-reported prior income per piece (ASSUMED baseline, unverified). The pilot fails if the median is at or below 1.0.
- **Quote-to-order rate.**

## Error budget policy

- **Budget left:** ship normally. Canary each release (see `infra/README.md`).
- **More than 50% of the budget used in the window:** no feature releases. Only reliability fixes, plus a post-incident review for each page.
- **Budget exhausted:** freeze until 7 consecutive days are within the SLO. Fixes go out behind feature flags.

## Measurement notes

- Latency is measured in-process (`sangama_http_request_seconds`), so network time to the user is not included. On 2G that network time dominates, which is why the maker app is offline-first and keeps first load under 150 KB.
- The load-test numbers in `reports/load.md` come from a single laptop against in-memory SQLite. They are not a capacity claim for production.
