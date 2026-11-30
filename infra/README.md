# Infrastructure

| Path | What |
|---|---|
| `../Dockerfile` | API and worker image: multi-stage, non-root (uid 10001), read-only filesystem compatible, OS packages patched at build, no pip at runtime |
| `docker/web.Dockerfile` + `docker/nginx.conf` | Portal (:8080) and maker PWA (:8081) on unprivileged nginx. `/v1` and `/p` proxied to the API; hashed assets `immutable` |
| `../docker-compose.yml` | Local: `docker compose up` (demo, in-memory synthetic data), `--profile app` (your database), `--profile observability` |
| `helm/sangama` | GKE: API (stable and canary), worker, web, HPA, PDB, ingress (TLS, SSE timeouts), pre-upgrade migration Job |
| `terraform/` | GCP: Cloud Run (API, worker, web), Memorystore, Secret Manager, Artifact Registry, GCS (dual-region, versioned), VPC connector, HTTPS LB with managed TLS, HTTP/2, Cloud CDN and Cloud Armor. Cloud SQL is created only with `create_database = true` |
| `observability/` | Prometheus scrape config and alerts, Grafana dashboard (generated), OTel collector |

Validated in this build: both images build and Trivy reports **0 fixable HIGH/CRITICAL** (`../reports/trivy.txt`); `helm lint` passes and the rendered manifests pass `kubeconform -strict` (Kubernetes 1.30); `terraform validate` passes. **Not done:** no `terraform apply` or deploy was run, because no GCP project or credentials are available here.

## Deploy to GCP (Cloud Run)

1. Run `terraform apply -var project_id=... -var domain=... -var api_image=... -var web_image=...`, with `create_database=false` unless you want Cloud SQL.
2. Add a version to every secret listed in the `secrets_to_populate` output. `DATABASE_URL` points at **your** PostgreSQL 16, reachable from the VPC connector.
3. Run the migration once:
   ```
   gcloud run jobs create sangama-migrate --image $API_IMAGE --command alembic --args upgrade,head --set-secrets DATABASE_URL=...
   gcloud run jobs execute sangama-migrate
   ```
4. Point DNS A records for `<domain>` and `m.<domain>` at `load_balancer_ip`. The managed certificate provisions in about 15 minutes.

## Canary releases

- **Cloud Run:** deploy the new image with `--tag canary --no-traffic`, then `terraform apply -var canary_percent=10 -var canary_revision=<rev>`. Watch the `SANGAMA pilot` dashboard (5xx ratio, p95, guard decisions by revision) for 30 minutes. Promote with `api_image=<new>` and `canary_percent=0`. Roll back with `canary_percent=0`.
- **GKE:** `helm upgrade --set canary.enabled=true --set canary.tag=<new> --set canary.weight=10`. Promote with `--set image.api.tag=<new> --set canary.enabled=false`.
- Migrations are **expand and contract**: add columns or tables in release N, switch code in N+1, remove the old ones in N+2. Rolling the app back never needs a database rollback.

## Graceful shutdown

- API: uvicorn `--timeout-graceful-shutdown 20`, and a k8s `preStop` sleep of 5 s so the LB stops routing first.
- Worker: Arq finishes running jobs (≤120 s) on SIGTERM; `terminationGracePeriodSeconds: 150`.
- Every job is idempotent, so a killed worker's job is safely retried.

## Cost estimate per 1,000 orders (ASSUMED, list prices, asia-south1, Nov 2026)

These are planning numbers, not quotes. They assume each order involves about 6 makers, 2 IVR calls per maker (signing and approval) of about 3 minutes each, 4 WhatsApp messages per maker, 1 photo per maker, and about 300 API requests per order.

| Item | Basis | Per 1,000 orders (₹) |
|---|---|---|
| IVR minutes | 6 makers × 2 calls × 3 min × ₹1.0/min (ASSUMED Exotel-class rate) | ₹36,000 |
| WhatsApp business messages | 6 × 4 × ₹0.12 (utility template, ASSUMED) | ₹2,880 |
| SMS fallback (10% of messages) | 2,400 × ₹0.25 | ₹600 |
| Bhashini ASR/TTS | public-sector service, assumed no charge for the pilot | ₹0 |
| Claude API (dialogue, ~20k tokens per order, Opus 5.5 at $4/$20 per M tokens) | ~₹0.9 per order | ₹900 |
| Cloud Run API + worker + web (always-on min 1 + bursts) | prorated from about ₹9,000/month at pilot volume | ₹1,500 |
| Memorystore 1 GB basic + VPC connector | prorated | ₹1,200 |
| GCS (photos ~6 MB/order) + egress | | ₹150 |
| Payment aggregator fee (~2% of value) | ₹66,300 average order | ₹13,26,000 (borne per the commercial terms; not infrastructure) |
| **Infrastructure and messaging total** | | **about ₹43,000, about ₹43 per order** |

Telephony dominates. The levers are shorter IVR prompts, one call that covers signing and approval when timing allows, and the WhatsApp-first channel for makers who have data. Your own PostgreSQL is not included.
