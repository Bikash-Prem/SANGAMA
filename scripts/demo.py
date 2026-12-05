"""The 5-minute SANGAMA story, played against a running API. SYNTHETIC DATA, NOT FIELD DATA.

Run via scripts/demo.sh (starts an in-memory demo server; no database is created).
The steps live in services/demo_scenario.py, shared with the dev-only /v1/dev/demo routes.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from services.demo_scenario import DemoScenario, DemoStepFailed  # noqa: E402

BASE = os.environ.get("SANGAMA_URL", "http://127.0.0.1:8000")
WEBHOOK_SECRET = os.environ.get("SANGAMA_WEBHOOK_SECRET_TELEPHONY", "dev-webhook-telephony").encode()
c = httpx.Client(base_url=BASE, timeout=30)


def say(n: int, text: str) -> None:
    print(f"\n\033[1m[{n}] {text}\033[0m")


def story(d: DemoScenario) -> None:
    print("SANGAMA demo - SYNTHETIC SIMULATION, NOT FIELD DATA")
    d.check_meta()
    price = d.price

    say(1, "A corporate buyer requests 300 lacquered rattles")
    o = d.request_order()
    oid = o["order_id"]
    print(f"    order {oid}: {o['status_text']}")

    say(2, f"Coordinator proposes Rs {price // 100:,}. The guard checks the signed mandates")
    q = d.first_quote()
    print(f"    guard: {q['decision']}: {q['reason']}")
    print(f"    buyer sees: \"{q['order']['status_text']}\" with options {q['order']['options']}")

    say(3, "A fifth maker gives a missed call; SANGAMA calls her back (mock IVR, Kannada)")
    for lab, said in d.fifth_maker_signs():
        print(f"    caller: {lab:22s} IVR: {said[:110]}")
    print("    numbers were confirmed on the keypad; speech only pre-filled the quantity")

    say(4, "Coordinator re-proposes the same price; the guard approves")
    q = d.quote()
    qt = q["order"]["quote"]
    print(f"    guard: {q['decision']}; quote Rs {qt['price_paise'] // 100:,} for 300 pieces from {qt['maker_count']} makers")
    print(f"    on-time chance {round(qt['p_on_time'] * 100)}% ({qt['p_on_time_note']})")

    say(5, "Buyer accepts; every maker approves her own line (maker5 by phone, menu 3)")
    d.buyer_accept()
    r = d.maker_approvals()
    for m, via, text in r["approvals"]:
        print(f"    maker5 (IVR): {text[:90]}" if via == "ivr" else f"    {m}: approved in the maker app")
    print(f"    order state: {r['state']} "
          "(sandbox payment collect; SANGAMA never holds funds)")

    say(6, "Production starts. maker3 withdraws before starting work")
    r = d.withdrawal()
    w = r["withdrawal"]
    print(f"    {r['leaver']} withdrew: work started={w['work_started']}, penalty Rs 0, state {w['state']}")
    print(f"    buyer sees: \"{r['status_text']}\"")

    say(7, "A backup maker signs; the coordinator re-plans through the guard")
    r = d.replan()
    print(f"    re-plan proposes: {r['proposed']}")
    print(f"    state {r['state']}: {r['lines']}")

    say(8, "Makers report each stage; maker5 sends a photo for the quality gate")
    for qc in d.checkins_and_photo():
        print(f"    photo check {qc['check_id']}: flags={qc['flags'] or 'none'}, "
              f"colour difference {qc['metrics'].get('delta_e_2000')} (CIEDE2000; thresholds ASSUMED)")

    say(9, "Quality check: the coordinator decides (flags are hints, never verdicts)")
    print(f"    {d.quality()['passed']} lots passed")

    say(10, "Settlement through the sandbox aggregator")
    s = d.settle()
    print(f"    {s['state']}: {s['makers_paid']} makers paid (sandbox payouts), on time={s['order_on_time']}")

    say(11, "Craft passport with QR code")
    p = d.passport()
    pid = p["passport_id"]
    for cl in p["doc"]["claims"]:
        print(f"    [{cl['proof']:19s}] {cl['claim']}")
    out = ROOT / "reports" / "demo_passport_qr.svg"
    out.write_bytes(c.get(f"/p/{pid}/qr.svg").content)
    print(f"    public page: {BASE}/p/{pid}   QR saved to {out}")

    say(12, "Audit chain and pilot measures")
    r = d.audit()
    a, pm = r["audit"], r["pilot"]
    print(f"    audit chain intact: {a['ok']} ({a['checked']} events verified)")
    print(f"    guard refusal rate {pm['guard_refusal_rate']:.2f}; on-time rate {pm['on_time_rate']}")
    print("\nAll figures above are SYNTHETIC demo data, not field data.")


def main() -> None:
    try:
        story(DemoScenario(c, WEBHOOK_SECRET))
    except DemoStepFailed as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
