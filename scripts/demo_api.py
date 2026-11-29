"""5-minute demo against a running SANGAMA API. SYNTHETIC DATA, NOT FIELD DATA.

    uvicorn api.app:app --port 8000          (in one terminal)
    python scripts/demo_api.py               (in another)

Story: a buyer asks for 300 Channapatna toys. Four makers have signed 60 each,
so the guard refuses ("only 240 of 300"). A fifth maker signs by keypad, the
quote goes through, everyone approves, production starts. One maker withdraws
before starting; the system re-plans onto a backup who signs and approves.
"""

from __future__ import annotations

import os
import sys
import uuid
from datetime import date, timedelta

import httpx

BASE = os.environ.get("SANGAMA_URL", "http://127.0.0.1:8000")
DESIGN = "channapatna-rattle-v1"
FLOOR = 20_000  # Rs 200 per piece: an ASSUMED synthetic floor, not a market price
c = httpx.Client(base_url=BASE, timeout=30)


def h(role: str, actor: str, idem: bool = True) -> dict:
    out = {"X-Role": role, "X-Actor-Id": actor}
    if idem:
        out["Idempotency-Key"] = uuid.uuid4().hex
    return out


def call(method: str, path: str, role: str, actor: str, json=None, idem=True, expect=(200,)):
    r = c.request(method, path, headers=h(role, actor, idem and method == "POST"), json=json)
    if r.status_code not in expect:
        sys.exit(f"{method} {path} -> {r.status_code} {r.text}")
    return r.json()


def step(n: int, text: str) -> None:
    print(f"\n[{n}] {text}")


def sign(maker: str, qty: int, ready_by: date) -> str:
    call("POST", "/makers", "coordinator", "coord1", {
        "maker_id": maker, "display_name": maker.title(), "cluster": "channapatna",
        "consents": {"mandate": True}})
    d = call("POST", "/mandates/drafts", "maker", maker, {
        "maker_id": maker, "design_class": DESIGN, "qty": qty,
        "ready_by": ready_by.isoformat(), "floor_paise": FLOOR})
    rb = d["read_back"]
    print(f"    IVR read-back to {maker}: {rb['qty']} pieces by {rb['ready_by']}, "
          f"least Rs {rb['floor_paise'] // 100} each -> '{d['prompt']}'")
    r = call("POST", f"/mandates/drafts/{d['draft_id']}/confirm", "maker", maker,
             {"digit": "1", "call_ref": f"call-{maker}"})
    print(f"    {maker} pressed 1 -> mandate {r['mandate_id']} signed")
    return r["mandate_id"]


def main() -> None:
    print("SANGAMA demo - synthetic simulation, not field data")
    print("health:", call("GET", "/health", "admin", "a", idem=False))
    today = date.today()
    ready_by, deadline = today + timedelta(days=20), today + timedelta(days=30)
    price = 300 * FLOOR * 11 // 10 + 300_00  # floors + 10% fee + Rs 300

    step(1, "Four makers sign 60 pieces each by voice + keypad")
    for i in range(1, 5):
        sign(f"maker{i}", 60, ready_by)

    step(2, "Buyer requests 300 pieces")
    order = call("POST", "/orders", "buyer", "buyer1", {
        "design_class": DESIGN, "qty": 300, "deadline": deadline.isoformat()})
    oid = order["order_id"]
    print(f"    order {oid}: {order['state']}")

    step(3, f"Coordinator proposes Rs {price // 100:,} -> guard decides")
    q = call("POST", f"/orders/{oid}/quote", "coordinator", "coord1", {"price_paise": price})
    print(f"    guard: {q['decision']} - {q['reason']}")
    print(f"    buyer sees: '{q['order']['status_text']}', options {q['order']['options']}")

    step(4, "A fifth maker signs; coordinator re-proposes")
    sign("maker5", 60, ready_by)
    q = call("POST", f"/orders/{oid}/quote", "coordinator", "coord1", {"price_paise": price})
    quote = q["order"]["quote"]
    print(f"    guard: {q['decision']}; buyer sees price Rs {quote['price_paise'] // 100:,}, "
          f"{quote['maker_count']} makers, on-time probability {quote['p_on_time']}")
    print(f"    note shown with it: {quote['p_on_time_note']}")

    step(5, "Buyer accepts; each maker hears her own line and approves")
    call("POST", f"/orders/{oid}/accept", "buyer", "buyer1")
    for i in range(1, 6):
        mid = f"maker{i}"
        p = call("GET", f"/makers/{mid}/pending", "maker", mid, idem=False)["lines"][0]
        call("POST", f"/orders/{oid}/makers/{mid}/approve", "maker", mid)
        print(f"    {mid}: {p['qty']} pcs by {p['deadline']} at Rs {p['unit_pay_paise'] / 100:.2f}/pc "
              f"(her floor Rs {FLOOR // 100}) -> approved")
    print("    order state:", call("GET", f"/orders/{oid}", "buyer", "buyer1", idem=False)["state"],
          "(sandbox payment collect created; SANGAMA holds no funds)")

    step(6, "Production starts; maker3 withdraws before starting work")
    call("POST", f"/orders/{oid}/start-production", "coordinator", "coord1")
    w = call("POST", f"/orders/{oid}/makers/maker3/withdraw", "maker", "maker3")
    print(f"    withdrawal: work_started={w['work_started']}, penalty Rs 0, state {w['state']}")
    print("    buyer sees:", call("GET", f"/orders/{oid}", "buyer", "buyer1", idem=False)["status_text"])

    step(7, "Backup maker6 signs; coordinator re-plans through the guard")
    sign("maker6", 80, ready_by)
    b = call("POST", f"/orders/{oid}/replan", "coordinator", "coord1")
    new = [l for l in b["lines"] if not l["approved"]]
    print(f"    re-plan proposes: {[(l['maker_id'], l['qty']) for l in new]}")
    call("POST", f"/orders/{oid}/makers/maker6/approve", "maker", "maker6")
    b = call("GET", f"/board/{oid}", "coordinator", "coord1", idem=False)
    print(f"    state {b['state']}; lines {[(l['maker_id'], l['qty']) for l in b['lines']]}")

    step(8, "Illegal jump is refused and logged")
    r = c.post(f"/orders/{oid}/settle", headers=h("coordinator", "coord1"))
    print(f"    settle now -> HTTP {r.status_code}: {r.json()['error']}")

    step(9, "Audit chain and pilot metrics")
    print("    audit:", call("GET", "/audit/verify", "admin", "a1", idem=False))
    m = call("GET", "/metrics", "admin", "a1", idem=False)
    print(f"    guard decisions {m['guard_decisions']}, refusal rate {m['guard_refusal_rate']:.2f}, "
          f"rejected transitions {m['transitions_rejected']}")
    events = [e["type"] for e in b["events"]]
    print(f"    {len(events)} events on this order: {' > '.join(events)}")
    print("\nAll figures above are synthetic demo data, not field data.")


if __name__ == "__main__":
    main()
