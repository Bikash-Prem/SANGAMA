# BUG-004: passport and tracker maker list do not match the real maker set

- Screens: passport (`/passport/ez6tvhncg8`), tracker maker avatars
- Severity: medium (data accuracy on a public trust artefact)
- Status: CLOSED (not a bug, confirmed by QA round 3)
- Steps: reset, run demo steps request_300 .. passport. maker3 withdraws at `withdrawal`; maker6 replaces her at `replan`. Final makers: maker1, maker2, maker4, maker5, maker6 (5). Open the passport and the tracker.
- Expected: named makers drawn from {maker1, maker2, maker4, maker5, maker6}; maker3 (withdrew, no work started) absent.
- Actual: `GET /p/ez6tvhncg8.json` stages list "Maker 1", "Maker 2", "Maker 3", "Maker 4" and the page shows "1 more maker chose not to be named". The 4 named people include the withdrawn Maker 3. The photo-check claim names "Maker 4". Tracker `GET /v1/orders/<id>/makers` returns 4 entries (3 with village, 1 without), all first name "Synthetic", for a 5-maker order. Could be a label mapping by index rather than maker id; I did not trace the API code.
- Evidence: `screenshots/passport/round2-1440.png`, `screenshots/tracker/round2-1440.png`.

## Resolution (backend investigation)

Reproduced the full demo story (reset, request_300 .. passport) in-process and dumped the order fold:

- `active_makers()` = maker1, maker2, maker4, maker5, maker6. `withdrawn` = maker3 (work_started False); its line is `active=False`. Delivered = those same five.
- Passport labels are positional over that sorted active list: Maker 1 = maker1, Maker 2 = maker2, Maker 3 = **maker4**, Maker 4 = maker5, Maker 5 = maker6. Withdrawn maker3 never gets a label (`passport/service.py` line 78-79 uses `active_makers()`). "Maker 3" is the third delivering maker, not the maker with id maker3.
- Passport claim says "Made by 5 makers"; stages list covers Maker 1-5 (all five delivered).
- Only people with `story_public` consent get a first name. maker6 (the replacement) has no story consent in the seed, so she appears as bare "Maker 5" with no name. The photo-check claim names a label only for makers with QC PASS.
- `GET /v1/orders/{id}/makers` returns only consented makers: maker1, maker2, maker4, maker5 = 4 entries (maker5 has no village, hence one without). maker6 is omitted by design (no consent). Privacy rule intended.

Conclusion: output correct; the report confused the positional label "Maker 3" with demo id maker3. No code change. Option for the frontend: do not read label numbers as maker ids.

## QA confirmation (round 3, 2026-12-06)
Re-ran the full demo (reset, request_300 .. passport). `screenshots/passport/round3-1440.png` (opened by QA): "Who made this" lists Maker 1 to Maker 4 with "1 more maker chose not to be named" = 5 makers, "Made by 5 makers"; the kanban drawer (`screenshots/kanban-drawer/round3-1440.png`) lists lines for Synthetic maker 5, 1, 4, 2, 6 (no maker 3, who withdrew). Labels "Maker N" are positional (Nth delivering maker), not demo ids. Status set to CLOSED by QA.
