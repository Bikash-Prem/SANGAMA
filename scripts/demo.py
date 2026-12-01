"""The 5-minute SANGAMA story, played against a running API. SYNTHETIC DATA, NOT FIELD DATA.

Run via scripts/demo.sh (starts an in-memory demo server; no database is created).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
import time
import uuid
from datetime import date, timedelta
from pathlib import Path

import httpx

BASE = os.environ.get("SANGAMA_URL", "http://127.0.0.1:8000")
WEBHOOK_SECRET = os.environ.get("SANGAMA_WEBHOOK_SECRET_TELEPHONY", "dev-webhook-telephony").encode()
DESIGN = "channapatna-rattle-v1"
FLOOR = 20_000  # Rs 200 per piece: ASSUMED synthetic floor
ROOT = Path(__file__).resolve().parents[1]
c = httpx.Client(base_url=BASE, timeout=30)


def say(n: int, text: str) -> None:
    print(f"\n\033[1m[{n}] {text}\033[0m")


def h(role: str, actor: str, mutate: bool = True) -> dict:
    out = {"X-Role": role, "X-Actor-Id": actor}
    if mutate:
        out["Idempotency-Key"] = uuid.uuid4().hex
    return out


def call(method: str, path: str, role: str, actor: str, json_body=None, expect=(200, 201, 202), **kw):
    r = c.request(method, path, headers=h(role, actor, method != "GET"), json=json_body, **kw)
    if r.status_code not in expect:
        sys.exit(f"{method} {path} -> {r.status_code}: {r.text[:300]}")
    return r.json() if r.content else {}


def ivr(call_ref: str, caller: str, **event) -> dict:
    """One IVR turn through the signed generic telephony webhook (what an Exotel bridge would send)."""
    body = json.dumps({"call_ref": call_ref, "caller": caller, "direction": "outbound", **event}).encode()
    ts = int(time.time())
    sig = "v1=" + hmac.new(WEBHOOK_SECRET, f"{ts}.".encode() + body, hashlib.sha256).hexdigest()
    r = c.post("/v1/voice/session", content=body, headers={
        "Content-Type": "application/json", "X-Sangama-Timestamp": str(ts), "X-Sangama-Signature": sig,
        "X-Sangama-Event-Id": uuid.uuid4().hex})
    r.raise_for_status()
    return r.json()


def photo_png() -> bytes:
    import cv2
    import numpy as np

    img = np.full((360, 520, 3), 245, np.uint8)
    cv2.circle(img, (140, 180), 60, (40, 40, 200), -1)   # approved reference (left)
    cv2.circle(img, (380, 180), 61, (42, 40, 198), -1)   # new piece (right)
    return cv2.imencode(".png", img)[1].tobytes()


def main() -> None:
    print("SANGAMA demo - SYNTHETIC SIMULATION, NOT FIELD DATA")
    meta = call("GET", "/v1/meta", "admin", "a")
    assert meta["synthetic_data"], "refusing to run the demo against a non-demo deployment"
    deadline = (date.today() + timedelta(days=30)).isoformat()
    price = 300 * FLOOR * 11 // 10 + 300_00  # floors + 10% fee + Rs 300

    say(1, "A corporate buyer requests 300 lacquered rattles")
    o = call("POST", "/v1/orders", "buyer", "buyer1", {"design_class": DESIGN, "qty": 300, "deadline": deadline})
    oid = o["order_id"]
    print(f"    order {oid}: {o['status_text']}")

    say(2, f"Coordinator proposes Rs {price // 100:,}. The guard checks the signed mandates")
    q = call("POST", f"/v1/orders/{oid}/quote", "coordinator", "coord1", {"price_paise": price})
    print(f"    guard: {q['decision']}: {q['reason']}")
    print(f"    buyer sees: \"{q['order']['status_text']}\" with options {q['order']['options']}")

    say(3, "A fifth maker gives a missed call; SANGAMA calls her back (mock IVR, Kannada)")
    phone = "+919000000099"
    call("POST", "/v1/makers", "coordinator", "coord1", {
        "maker_id": "maker5", "display_name": "Synthetic maker 5", "cluster": "channapatna", "language": "kn",
        "phone": phone, "consents": {"phone": True, "photo": True, "story_public": True},
        "evidence": "registered at cluster visit (synthetic)"})
    ref = "demo-call-1"
    turns = [{}, {"digits": "1"}, {"digits": "1"}, {"digits": "1"}, {"digits": "1"},
             {"speech_text": "ಅರವತ್ತು", "speech_confidence": 0.95}, {"digits": "1"},
             {"digits": "20#"}, {"digits": "1"}, {"digits": "200#"}, {"digits": "1"}, {"digits": "1"}]
    labels = ["(call connects)", "1 (Kannada)", "1 (consent)", "1 (new commitment)", "1 (design)",
              "says 'ಅರವತ್ತು' (sixty)", "1 (confirm 60)", "20# (days)", "1", "200# (least price)", "1", "1 (sign)"]
    for t, lab in zip(turns, labels, strict=True):
        p = ivr(ref, phone, **t)
        print(f"    caller: {lab:22s} IVR: {p['say'][:110]}")
    print("    numbers were confirmed on the keypad; speech only pre-filled the quantity")

    say(4, "Coordinator re-proposes the same price; the guard approves")
    q = call("POST", f"/v1/orders/{oid}/quote", "coordinator", "coord1", {"price_paise": price})
    qt = q["order"]["quote"]
    print(f"    guard: {q['decision']}; quote Rs {qt['price_paise'] // 100:,} for 300 pieces from {qt['maker_count']} makers")
    print(f"    on-time chance {round(qt['p_on_time'] * 100)}% ({qt['p_on_time_note']})")

    say(5, "Buyer accepts; every maker approves her own line (maker5 by phone, menu 3)")
    call("POST", f"/v1/orders/{oid}/accept", "buyer", "buyer1")
    board = call("GET", f"/v1/board/{oid}", "coordinator", "coord1")
    for m in sorted({l["maker_id"] for l in board["lines"]}):
        if m == "maker5":
            for t in [{}, {"digits": "1"}, {"digits": "3"}, {"digits": "1"}]:
                p = ivr("demo-call-2", phone, **t)
            print(f"    maker5 (IVR): {p['say'][:90]}")
        else:
            call("POST", f"/v1/orders/{oid}/makers/{m}/approve", "maker", m)
            print(f"    {m}: approved in the maker app")
    print(f"    order state: {call('GET', f'/v1/orders/{oid}', 'buyer', 'buyer1')['state']} "
          "(sandbox payment collect; SANGAMA never holds funds)")

    say(6, "Production starts. maker3 withdraws before starting work")
    call("POST", f"/v1/orders/{oid}/start-production", "coordinator", "coord1")
    leaver = sorted(m for m in {l["maker_id"] for l in board["lines"]} if m != "maker5")[2]
    w = call("POST", f"/v1/orders/{oid}/makers/{leaver}/withdraw", "maker", leaver)
    print(f"    {leaver} withdrew: work started={w['work_started']}, penalty Rs 0, state {w['state']}")
    print(f"    buyer sees: \"{call('GET', f'/v1/orders/{oid}', 'buyer', 'buyer1')['status_text']}\"")

    say(7, "A backup maker signs; the coordinator re-plans through the guard")
    call("POST", "/v1/makers", "coordinator", "coord1", {
        "maker_id": "maker6", "display_name": "Synthetic maker 6", "cluster": "channapatna",
        "consents": {"mandate": True}, "evidence": "synthetic"})
    d = call("POST", "/v1/mandates/drafts", "maker", "maker6", {
        "maker_id": "maker6", "design_class": DESIGN, "qty": 80,
        "ready_by": (date.today() + timedelta(days=20)).isoformat(), "floor_paise": FLOOR})
    call("POST", f"/v1/mandates/drafts/{d['draft_id']}/confirm", "maker", "maker6", {"digit": "1", "call_ref": "demo-call-3"})
    b = call("POST", f"/v1/orders/{oid}/replan", "coordinator", "coord1")
    print(f"    re-plan proposes: {[(l['maker_id'], l['qty']) for l in b['lines'] if not l['approved']]}")
    call("POST", f"/v1/orders/{oid}/makers/maker6/approve", "maker", "maker6")
    b = call("GET", f"/v1/board/{oid}", "coordinator", "coord1")
    print(f"    state {b['state']}: {[(l['maker_id'], l['qty']) for l in b['lines']]}")

    say(8, "Makers report each stage; maker5 sends a photo for the quality gate")
    makers = sorted({l["maker_id"] for l in b["lines"]})
    for m in makers:
        q_ = sum(l["qty"] for l in b["lines"] if l["maker_id"] == m)
        call("POST", f"/v1/orders/{oid}/makers/{m}/checkin", "maker", m,
             {"stages": {"turning": q_, "lacquering": q_, "finishing": q_}})
    r = c.post(f"/v1/orders/{oid}/makers/maker5/photos", content=photo_png(),
               headers={**h("maker", "maker5"), "Content-Type": "image/png"})
    r.raise_for_status()
    time.sleep(1.0)  # analysed in the background
    queue = call("GET", "/v1/quality/queue", "coordinator", "coord1")["items"]
    for qc in queue:
        print(f"    photo check {qc['check_id']}: flags={qc['flags'] or 'none'}, "
              f"colour difference {qc['metrics'].get('delta_e_2000')} (CIEDE2000; thresholds ASSUMED)")

    say(9, "Quality check: the coordinator decides (flags are hints, never verdicts)")
    call("POST", f"/v1/orders/{oid}/start-qc", "coordinator", "coord1")
    check = {qc["maker_id"]: qc["check_id"] for qc in queue}
    for m in makers:
        call("POST", f"/v1/orders/{oid}/makers/{m}/quality", "coordinator", "coord1",
             {"result": "PASS", "notes": "matches reference", "check_id": check.get(m)})
    print(f"    {len(makers)} lots passed")

    say(10, "Settlement through the sandbox aggregator")
    s = call("POST", f"/v1/orders/{oid}/settle", "coordinator", "coord1")
    print(f"    {s['state']}: {s['makers_paid']} makers paid (sandbox payouts), on time={s['order_on_time']}")

    say(11, "Craft passport with QR code")
    pid = call("POST", f"/v1/orders/{oid}/passport", "coordinator", "coord1")["passport_id"]
    doc = c.get(f"/p/{pid}.json").json()
    for cl in doc["claims"]:
        print(f"    [{cl['proof']:19s}] {cl['claim']}")
    out = ROOT / "reports" / "demo_passport_qr.svg"
    out.write_bytes(c.get(f"/p/{pid}/qr.svg").content)
    print(f"    public page: {BASE}/p/{pid}   QR saved to {out}")

    say(12, "Audit chain and pilot measures")
    a = call("GET", "/v1/admin/audit/verify", "admin", "admin1")
    pm = call("GET", "/v1/admin/metrics/pilot", "admin", "admin1")
    print(f"    audit chain intact: {a['ok']} ({a['checked']} events verified)")
    print(f"    guard refusal rate {pm['guard_refusal_rate']:.2f}; on-time rate {pm['on_time_rate']}")
    print("\nAll figures above are SYNTHETIC demo data, not field data.")


if __name__ == "__main__":
    main()
