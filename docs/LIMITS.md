# Limits: what is NOT built or NOT validated

Read this before showing SANGAMA to anyone as "working". Everything below was true when this build was finished.

## Not validated with real people or data

1. **No real artisan or buyer evidence.** Every maker, order, price, delivery history and test result is **synthetic**. The personas in `docs/UX.md` are hypotheses. The usability script has not been run.
2. **Kannada speech recognition field accuracy is unknown.** The Bhashini adapter follows the public ULCA API shape but has never run against live Bhashini with real 2G recordings. The 0.85 confidence threshold is ASSUMED. The design avoids depending on it: numbers are always confirmed on the keypad.
3. **Kannada copy needs native-speaker review** (IVR prompts, maker app, rendered replies).
4. **The photo quality gate is a hypothesis.** CIEDE2000 matches the published Sharma (2005) test values, and the gate works on synthetic images. Its thresholds (ΔE00 > 10, ±15% size) are uncalibrated, it has not seen a real lacquered toy photographed on a phone, and it **cannot prove handmade origin**. It only flags gross colour or size mismatch, and the coordinator decides.
5. **The on-time probability is weak as built.** In the synthetic calibration study (`reports/calibration.json`), the flat Beta(1,1) prior is underconfident with short histories (predicted 0.30 vs observed 0.40), and a Brier score of about 0.23 is close to a coin (0.25). That is why the demo shows "3%" for five new makers. An empirical-Bayes prior calibrated the mean in simulation, but **switching it is an open decision**, to be made with real histories. Unmodelled cluster-wide shocks make the model overconfident.
6. **ASSUMED parameters everywhere:** the 40% share cap, 10% fee, 72 h quote hold, stage weights for every craft, check-in grace and windows, k = 5 and 7-day delay for signals, and the cost-per-order inputs. Each is marked ASSUMED in code and UI.

## Not real (sandbox or mock only)

7. **No real money has moved.** Payments run on an in-memory sandbox. The Razorpay test-mode adapter is contract-tested against mocked HTTP only, live keys are refused, and RazorpayX payouts need each maker's fund account registered out of band, which is not built.
8. **No live telephony, WhatsApp, Bhashini or Claude calls were made.** Every adapter has a mock (used in tests, demo and e2e) and a real implementation contract-tested with recorded or mocked HTTP. Exotel does not sign webhooks; the passthru-secret approach plus an IP allowlist is recommended but not deployed.
9. **Buyer OIDC SSO** is implemented and tested with a locally generated key. No real IdP is configured.

## Platform and security limits

10. **HMAC mandates are not third-party non-repudiation.** SANGAMA holds the key, so the signature proves the terms were not altered after confirmation, not that an independent party witnessed them. Upgrade path: asymmetric signatures with an external timestamp, or keeping consented call recordings.
11. **The audit chain head is not anchored externally.** A database superuser could rewrite the whole chain consistently. A daily export of the head to a write-once store is an open item.
12. **SIM-swap risk** on makers' phones (OTP and callbacks). Mitigated only by coordinator re-verification.
13. **Pay is pro-rata to floors**, so anyone who sees all payouts (admin) can infer floor ratios.

## Not measured or not run

14. **No production-scale performance numbers.** Load tests ran on one laptop, one process, in-memory SQLite (`reports/load.md`): p95 110 ms at 100 users, a ceiling of about 150 req/s. PostgreSQL concurrency and trigger tests exist (`tests/integration`) but were **skipped** here, because no test database was provided and none was created (ADR-003). They run in CI against a throwaway Postgres service.
15. **No cloud deployment was performed.** Terraform validates, the Helm chart lints and passes kubeconform, and the images build and scan clean. Nothing was applied to a GCP project. Cost per 1,000 orders (`infra/README.md`) is an estimate from list prices.
16. **GitHub Actions has not run.** The workflow is written and its YAML parses, but there is no GitHub remote in this environment.
17. **The API image is about 1 GB** (SciPy, OpenCV, LangGraph). Slimming it (a separate worker image for OpenCV, wheels without extras) is an open item.
18. **Long order streams are replayed on every read.** This is fine at pilot scale; add projection snapshots if replay exceeds 50 ms.

## Not built

19. Consent-manager integration, a nominee (DPDP s.14), a published grievance officer, written in-app privacy notices for makers.
20. Fund-account onboarding for maker payouts. Invoices and GST.
21. Real-time WhatsApp inbound conversations (inbound webhooks are verified, but there is no dialogue handler).
22. Two-way transfer of partially finished pieces between makers (withdrawal pays finished stages; replacements remake whole pieces).
23. Revising quantity during re-planning (buyer accepts fewer pieces mid-production). This goes to a coordinator.
