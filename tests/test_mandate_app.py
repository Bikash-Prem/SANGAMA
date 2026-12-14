"""Signing a mandate from the app: the same draft + confirm ("1") the phone call uses."""

from __future__ import annotations

from datetime import timedelta

from services.demo_scenario import seed_world
from tests.helpers import World, client


def H(role: str, who: str, key: str | None = None) -> dict:
    h = {"X-Role": role, "X-Actor-Id": who}
    if key:
        h["Idempotency-Key"] = key
    return h


def test_maker_signs_in_the_app_and_sees_her_mandate_with_her_floor_only():
    w = World()
    seed_world(w.svc, makers=1)
    w.clock.advance(hours=1)  # signed after the seeded mandates
    c = client(w)
    ready = (w.svc.clock.now().date() + timedelta(days=10)).isoformat()
    before = len(c.get("/v1/makers/maker1/mandates", headers=H("maker", "maker1")).json()["items"])
    d = c.post("/v1/mandates/drafts", headers=H("maker", "maker1", "app-1-draft"),
               json={"maker_id": "maker1", "design_class": "channapatna-rattle-v1", "qty": 40, "ready_by": ready,
                     "floor_paise": 14_000, "valid_days": 14})
    assert d.status_code == 201, d.text
    r = c.post(f"/v1/mandates/drafts/{d.json()['draft_id']}/confirm", headers=H("maker", "maker1", "app-1-confirm"),
               json={"digit": "1", "call_ref": "app:4f2a"})
    assert r.status_code == 200 and r.json()["status"] == "CONFIRMED", r.text
    mine = c.get("/v1/makers/maker1/mandates", headers=H("maker", "maker1")).json()["items"]
    assert len(mine) == before + 1
    new = [m for m in mine if m["mandate_id"] == r.json()["mandate_id"]][0]
    assert new["qty"] == 40 and new["floor_paise"] == 14_000 and new["committed_qty"] == 0
    # her price is hers: another maker and the coordinator cannot read her mandates
    assert c.get("/v1/makers/maker1/mandates", headers=H("maker", "maker2")).status_code == 403
    assert c.get("/v1/makers/maker1/mandates", headers=H("coordinator", "coord1")).status_code == 403
    # market signals answer for the design; the floor shown back is only her own
    s = c.get("/v1/signals/channapatna-rattle-v1", headers=H("maker", "maker1")).json()
    assert s["my_floor_paise"] == 14_000


def test_a_maker_cannot_sign_for_another_maker():
    w = World()
    seed_world(w.svc, makers=2)
    c = client(w)
    ready = (w.svc.clock.now().date() + timedelta(days=10)).isoformat()
    d = c.post("/v1/mandates/drafts", headers=H("maker", "maker2", "x"),
               json={"maker_id": "maker1", "design_class": "channapatna-rattle-v1", "qty": 5, "ready_by": ready,
                     "floor_paise": 10_000})
    assert d.status_code == 403
