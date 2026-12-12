# Privacy: DPDP Act 2023 mapping

SANGAMA is a **Data Fiduciary** for makers, buyers and staff. This maps the Digital Personal Data Protection Act, 2023 to what the code does. It is an engineering mapping, **not legal advice**. Items marked ASSUMED need review by Indian counsel before the pilot, especially once the DPDP Rules are fully notified.

## Personal data held

| Data | Whose | Purpose | Where | Protection |
|---|---|---|---|---|
| Phone number | maker, staff | calls, OTP login, callbacks | `makers.phone_enc`, `users.login_enc` | AES-256-GCM; lookup by peppered HMAC; masked in views; deleted on phone-consent withdrawal |
| Display name | maker | coordination; passport first name only with consent | `makers.display_name` | encrypted; access logged |
| Commitment terms incl. floor price | maker | matching to orders | `mandates` | floor encrypted; never in events or other roles' views |
| Delivery history | maker | reliability estimate | `makers.on_time/late` | aggregate counts only |
| Voice clip and story | maker | public passport (optional) | GCS + `media` | encrypted blobs; shown only while consented |
| Photos of work | maker | quality checks | GCS + `media` | encrypted; deleted on photo-consent withdrawal |
| Email | buyer, staff | login (buyers may use Google sign-in; the Workspace domain, if any, is kept as `users.org`; name and photo are not stored) | `users.login_enc` | encrypted; peppered hash |
| Prior income per piece | maker (self-reported, optional) | pilot earnings metric | `makers.prior_unit_income_paise` | encrypted; analytics see only ratios |

The analytics events (`analytics_events`) contain no names, phones, floors or free text.

## Mapping

| DPDP provision | Implementation |
|---|---|
| **s.4 Lawful processing (consent or legitimate use)** | Purpose-specific consent per item (`consents` ledger: mandate, phone, voice_public, story_public, photo). Contract performance after she approves an order is treated as legitimate use under s.7 (ASSUMED: counsel to confirm). |
| **s.5 Notice** | The purpose text in `services/makers.PURPOSES` is read aloud in her language before she presses 1 (IVR consent step). Written notice in the maker app: open item. |
| **s.6 Consent: free, specific, informed, unambiguous, with clear affirmative action; withdrawable as easily as given** | A keypad 1 per purpose. Evidence (call reference) is stored with each grant. Withdrawal is one call or tap (`POST /v1/makers/{id}/consents`). Withdrawal stops the processing: uncommitted mandates revoked, phone deleted, photos deleted, passport content hidden at read time. Coordinators may record assisted consent only with evidence. |
| **s.6(7) to (9) Consent managers** | Not integrated. Open item, once registered Consent Managers operate. |
| **s.8(3) Accuracy** | Every number is read back and confirmed on the keypad. Makers can correct by re-signing; `DataRequest` supports `CORRECT`. |
| **s.8(5) Security safeguards** | Field-level encryption, TLS, RBAC with row checks, audit logs, rate limits, threat model (`docs/THREAT_MODEL.md`). |
| **s.8(6) Breach notification** | Runbook 6 (audit chain broken) and incident process. Notifying the Board and affected principals within the prescribed time is a procedure to adopt (ASSUMED: 72 h per the draft Rules). |
| **s.8(7) Erasure when purpose is served or consent withdrawn** | `POST /v1/makers/{id}/erase`: name, phone and media deleted, login disabled. Refused while she has an approved order in progress, so her contract and pay are not lost. |
| **s.8(7) Retention** | The pseudonymous ledger (events, payouts) is retained for statutory financial record-keeping (ASSUMED 8 years under Indian tax law; counsel to confirm). It contains no names or phones. |
| **s.8(10) Grievance redressal** | Coordinator first, then admin `data-requests` queue. A published grievance officer contact is an open item. |
| **s.11 Right to information** | `GET /v1/makers/{id}/export`: profile, consents, mandates (with her own floors), media list, and **who accessed her data and why**. |
| **s.12 Correction and erasure** | As above. |
| **s.13 Grievance** | As above. |
| **s.14 Nominee** | Not implemented. Open item (a maker can nominate someone to exercise her rights). |
| **s.9 Children** | Makers must be adults. Registration is done by coordinators who verify age; there is no self-signup for makers. |
| **s.16 Transfer outside India** | Primary data is stored in `asia-south1` (Mumbai) with dual-region India storage. The LLM provider may process buyer dialogue text outside India; buyer messages contain no maker personal data. ASSUMED acceptable unless the government restricts the destination. Review needed. |
| **s.10 Significant Data Fiduciary** | Not expected at pilot scale. Revisit if notified. |

## Privacy by design in market signals

Price ranges come from **settled** orders only, require **≥ 5 distinct makers** (each contributes one value, so a prolific maker cannot be singled out), show only the **middle half**, are **rounded** to ₹10, and are **delayed 7 days**. No collective price floor or recommendation is ever shown (Competition Act). A maker sees her own floor only on her own screen.
