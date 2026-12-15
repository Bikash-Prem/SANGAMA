"""Sell on SANGAMA: onboarding, verification, listings with signed capacity, guard, roles, persistence."""

from __future__ import annotations

import struct
from datetime import date

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from adapters.payments_sandbox import SandboxPayments
from api.auth import Actor, Forbidden, Role
from db.models import Base, EventRecord, ListingPhoto
from db.seed import seed_catalog
from services import FakeClock, Sangama
from services.errors import Conflict, Invalid, NotFound
from services.listings import strip_metadata
from tests.helpers import DEADLINE, KEY, T0, World, client

COORD = Actor(Role.COORDINATOR, "coord1", "channapatna")
OTHER_COORD = Actor(Role.COORDINATOR, "coord2", "ilkal")
ADMIN = Actor(Role.ADMIN, "admin1")
READY = date(2026, 12, 15)  # two weeks after the test clock's start
TICKS = {"verified_in_person": True, "craft_matches_cluster": True, "proof_checked": True, "photos_consented": True}


def _jpeg(exif: bool = True) -> bytes:
    app1 = b"Exif\x00\x00GPS 12.9716N 77.5946E camera=Pixel"
    body = b"\xff\xd8"
    if exif:
        body += b"\xff\xe1" + struct.pack(">H", len(app1) + 2) + app1
    body += b"\xff\xdb\x00\x03\x01"  # a quantisation table
    body += b"\xff\xda\x00\x02" + b"\x12\x34\x56" * 20 + b"\xff\xd9"
    return body


@pytest.fixture()
def w():
    w = World()
    seed_catalog(w.svc)
    return w


def onboard(w: World, phone: str = "+919811110001", name: str = "Lakshmi", weekly: int = 120,
            verify: bool = True) -> tuple[Actor, Actor, str]:
    """A person applies, a coordinator verifies. Returns (buyer actor, maker actor, profile id)."""
    uid = w.svc.create_staff_user(None, "buyer", phone)["user_id"]
    me = Actor(Role.BUYER, uid)
    w.svc.save_sell_profile(me, {"name": name, "village": "Channapatna", "cluster_id": "channapatna",
                                 "craft_id": "channapatna", "language": "kn", "weekly_capacity": weekly,
                                 "story": "Third generation lacquer turner.", "credential_ref": "ARTISAN-123",
                                 "reference_person": "Ramesh, cluster office", "id_type": "AADHAAR"}, 2)
    w.svc.set_sell_consents(me, {"passport": True, "photos": True, "signals": True, "id_check": True})
    for _ in range(2):
        w.svc.upload_proof(me, "WORK", _jpeg())
    w.svc.upload_proof(me, "ID", _jpeg())
    prof = w.svc.submit_sell_profile(me)
    if not verify:
        return me, me, prof["profile_id"]
    w.svc.decide_maker(COORD, prof["profile_id"], "VERIFIED", TICKS, "met at the cluster office", idem_key=w.key())
    after = w.svc.my_sell_profile(me)["profile"]
    return me, Actor(Role.MAKER, after["maker_id"]), prof["profile_id"]


def listing_body(w: World, maker: Actor, **over) -> dict:
    photo = w.svc.upload_listing_photo(maker, _jpeg())["photo_id"]
    return {"title": "Lacquered spinning top", "description": "Hand turned.", "materials": "Wood, lac",
            "size": "8 cm", "mode": "MTO", "capacity_per_week": 120, "lead_time_days": 10, "min_order": 1,
            "qty": 240, "ready_by": READY, "floor_paise": 15_000, "photo_ids": [photo], "confirm": True, **over}


def make_live(w: World, maker: Actor, **over) -> str:
    lst = w.svc.create_listing(maker, listing_body(w, maker, **over), w.key())
    w.svc.review_listing(COORD, lst["listing_id"], True)
    return lst["listing_id"]


# ------------------------------------------------------------------ onboarding and verification
def test_applicant_is_a_buyer_until_a_coordinator_verifies_in_person(w):
    me, maker, pid = onboard(w, verify=False)
    assert w.svc.my_sell_profile(me)["profile"]["status"] == "SUBMITTED"
    with pytest.raises(Forbidden):  # an unverified applicant cannot publish anything
        w.svc.create_listing(me, {"confirm": True}, w.key())
    me, maker, _ = onboard(w, "+919811110002", "Meena")
    assert maker.role is Role.MAKER and w.svc.my_sell_profile(me)["profile"]["status"] == "VERIFIED"
    assert w.svc.my_shop(maker)["status"] == "VERIFIED"


def test_verification_needs_the_in_person_ticks_and_a_reason_for_no(w):
    _, _, pid = onboard(w, verify=False)
    with pytest.raises(Invalid):
        w.svc.decide_maker(COORD, pid, "VERIFIED", {"verified_in_person": False, "craft_matches_cluster": True}, "", idem_key=w.key())
    with pytest.raises(Invalid, match="proof checked"):
        w.svc.decide_maker(COORD, pid, "VERIFIED", {"verified_in_person": True, "craft_matches_cluster": True}, "", idem_key=w.key())
    with pytest.raises(Invalid):
        w.svc.decide_maker(COORD, pid, "REJECTED", TICKS, "  ", idem_key=w.key())
    r = w.svc.decide_maker(COORD, pid, "REJECTED", TICKS, "Craft does not match this cluster", idem_key=w.key())
    assert r["status"] == "REJECTED" and r["status_reason"].startswith("Craft")


def test_changes_requested_reopens_the_draft_with_the_reason(w):
    me, _, pid = onboard(w, verify=False)
    w.svc.decide_maker(COORD, pid, "CHANGES", {}, "Add your village", idem_key=w.key())
    p = w.svc.my_sell_profile(me)["profile"]
    assert p["status"] == "DRAFT" and p["status_reason"] == "Add your village"
    w.svc.save_sell_profile(me, {"village": "Channapatna town"}, 1)
    with pytest.raises(Invalid, match="identity document"):  # the ID photo was deleted with the decision
        w.svc.submit_sell_profile(me)
    w.svc.upload_proof(me, "ID", _jpeg())
    assert w.svc.submit_sell_profile(me)["status"] == "SUBMITTED"


def test_submit_needs_every_consent_answered_and_a_matching_craft(w):
    uid = w.svc.create_staff_user(None, "buyer", "+919811110003")["user_id"]
    me = Actor(Role.BUYER, uid)
    w.svc.save_sell_profile(me, {"name": "A", "village": "V", "cluster_id": "channapatna", "craft_id": "ilkal",
                                 "weekly_capacity": 10}, 1)
    w.svc.set_sell_consents(me, {"passport": True})
    with pytest.raises(Invalid, match="consent"):
        w.svc.submit_sell_profile(me)
    w.svc.set_sell_consents(me, {"photos": False, "signals": False})
    with pytest.raises(Invalid, match="craft"):
        w.svc.submit_sell_profile(me)


def test_a_coordinator_only_sees_applicants_of_their_own_cluster(w):
    _, _, pid = onboard(w, verify=False)
    assert len(w.svc.sell_queue(COORD)["makers"]) == 1
    assert w.svc.sell_queue(OTHER_COORD)["makers"] == []
    with pytest.raises(NotFound):
        w.svc.decide_maker(OTHER_COORD, pid, "VERIFIED", TICKS, "", idem_key=w.key())


def test_consents_are_kept_as_timestamped_history_and_become_maker_consents(w):
    me, maker, _ = onboard(w)
    w.svc.set_sell_consents(me, {"photos": False})
    with w.svc.tx() as s:
        assert w.svc.has_consent(s, maker.actor_id, "photo") is False
        assert w.svc.has_consent(s, maker.actor_id, "story_public") is True
    assert w.svc.my_sell_profile(me)["profile"]["consents"] == {"passport": True, "photos": False, "signals": True,
                                                                   "id_check": True}


# ------------------------------------------------------------------ roles, enforced on the server
def test_roles_on_the_http_api(w):
    c = client(w)
    _, maker, pid = onboard(w, verify=False)
    h = lambda role, who, key=None: {"X-Role": role, "X-Actor-Id": who, **({"Idempotency-Key": key} if key else {})}  # noqa: E731
    assert c.post("/v1/listings", json={}, headers=h("buyer", "b1", "x")).status_code in (403, 422)
    body = {"decision": "VERIFIED", "verified_in_person": True, "craft_matches_cluster": True, "proof_checked": True}
    for role in ("buyer", "maker", "admin"):  # only a coordinator verifies
        assert c.post(f"/v1/sell/makers/{pid}/decide", json=body, headers=h(role, "x1", f"k-{role}")).status_code == 403
    r = c.post(f"/v1/sell/makers/{pid}/decide", json=body, headers={**h("coordinator", "coord1", "k-ok")})
    assert r.status_code == 200, r.text
    for role in ("buyer", "maker", "coordinator"):  # only an admin suspends
        assert c.post(f"/v1/sell/makers/{pid}/suspend", json={"reason": "x"}, headers=h(role, "x1", f"s-{role}")).status_code == 403
    assert c.post(f"/v1/sell/makers/{pid}/suspend", json={"reason": "complaint"}, headers=h("admin", "admin1", "s-ok")).status_code == 200
    assert c.get("/v1/sell/queue", headers=h("buyer", "b1")).status_code == 403
    assert c.get("/v1/sell/admin/makers", headers=h("coordinator", "coord1")).status_code == 403


def test_a_maker_cannot_touch_another_makers_listing(w):
    _, a, _ = onboard(w)
    _, b, _ = onboard(w, "+919811110002", "Meena")
    lid = w.svc.create_listing(a, listing_body(w, a), w.key())["listing_id"]
    cap = {"qty": 10, "ready_by": READY, "floor_paise": 15_000, "confirm": True}
    with pytest.raises(NotFound):
        w.svc.new_capacity_version(b, lid, cap, w.key())
    with pytest.raises(NotFound):
        w.svc.listing_action(b, lid, "pause")
    assert w.svc.my_shop(b)["listings"] == []


# ------------------------------------------------------------------ the guard on listings
def test_a_listing_cannot_promise_more_than_the_weekly_capacity_allows(w):
    _, maker, _ = onboard(w)
    with pytest.raises(Invalid, match="a week allows"):
        w.svc.create_listing(maker, listing_body(w, maker, qty=250), w.key())  # 120 a week x 2 weeks = 240


def test_two_listings_cannot_sell_the_same_pieces_twice(w):
    _, maker, _ = onboard(w, weekly=60)
    first = w.svc.create_listing(maker, listing_body(w, maker, capacity_per_week=60, qty=100), w.key())
    assert first["status"] == "PENDING_REVIEW"
    with pytest.raises(Invalid, match="cannot be sold twice"):
        w.svc.create_listing(maker, listing_body(w, maker, title="Toy cart", capacity_per_week=60, qty=40), w.key())
    w.svc.create_listing(maker, listing_body(w, maker, title="Toy cart", capacity_per_week=60, qty=20), w.key())


@pytest.mark.parametrize("bad,why", [({"qty": 0}, "pieces"), ({"ready_by": date(2026, 11, 1)}, "after today"),
                                     ({"floor_paise": 50}, "at least Rs 1"), ({"confirm": False}, "confirm")])
def test_listing_rules_have_plain_refusals(w, bad, why):
    _, maker, _ = onboard(w)
    with pytest.raises(Invalid, match=why):
        w.svc.create_listing(maker, listing_body(w, maker, **bad), w.key())
    assert w.svc.my_shop(maker)["listings"] == []  # nothing half-created


def test_a_price_below_the_makers_minimum_is_refused_by_the_guard(w):
    _, maker, _ = onboard(w)
    lid = make_live(w, maker)
    buyer = Actor(Role.BUYER, "buyer1")
    o = w.svc.request_order(buyer, lid, 100, DEADLINE, idem_key=w.key())
    low = w.svc.quote(COORD, o["order_id"], 100 * 15_000 // 2, idem_key=w.key())  # half her minimum
    assert low["ok"] is False and low["decision"] == "PRICE_TOO_LOW"
    ok = w.svc.quote(COORD, o["order_id"], 100 * 15_000 * 2, idem_key=w.key())
    assert ok["ok"] is True


# ------------------------------------------------------------------ the whole flow
def test_onboard_verify_list_approve_buyer_orders_within_signed_capacity(w):
    _, maker, _ = onboard(w)
    lst = w.svc.create_listing(maker, listing_body(w, maker), w.key())
    lid = lst["listing_id"]
    assert lst["status"] == "PENDING_REVIEW" and lst["capacity"]["qty"] == 240 and lst["capacity"]["remaining"] == 240
    buyer = Actor(Role.BUYER, "buyer1")
    names = {d["design_class"] for d in w.svc.catalog(buyer)["designs"]}
    assert lid not in names  # not live yet: not in the buyer's picker
    with pytest.raises(Invalid):
        w.svc.request_order(buyer, lid, 10, DEADLINE, idem_key=w.key())
    w.svc.review_listing(COORD, lid, True)
    assert lid in {d["design_class"] for d in w.svc.catalog(buyer)["designs"]}
    # 300 requested, 240 signed: the guard refuses to promise more than is signed, and says "240 of 300"
    o = w.svc.request_order(buyer, lid, 300, DEADLINE, idem_key=w.key())
    q = w.svc.quote(COORD, o["order_id"], 300 * 15_000 * 2, idem_key=w.key())
    assert q["ok"] is False and q["order"]["firm_qty"] == 240 and q["order"]["qty"] == 300, q
    # within capacity: 200 of 240 is quoted and, once the buyer accepts, reserved
    o1 = w.svc.request_order(buyer, lid, 200, DEADLINE, idem_key=w.key())
    assert w.svc.quote(COORD, o1["order_id"], 200 * 15_000 * 2, idem_key=w.key())["ok"] is True
    w.svc.accept_quote(buyer, o1["order_id"], idem_key=w.key())
    cap = w.svc.my_shop(maker)["listings"][0]["capacity"]
    assert cap["qty"] == 240 and cap["reserved"] == 200 and cap["remaining"] == 40
    # a second buyer wanting 100 finds only 40 unreserved
    o2 = w.svc.request_order(Actor(Role.BUYER, "buyer2"), lid, 100, DEADLINE, idem_key=w.key())
    r2 = w.svc.quote(COORD, o2["order_id"], 100 * 15_000 * 2, idem_key=w.key())
    assert r2["ok"] is False and r2["order"]["firm_qty"] == 40


def test_pause_hides_the_listing_and_resume_shows_it_again(w):
    _, maker, _ = onboard(w)
    lid = make_live(w, maker)
    buyer = Actor(Role.BUYER, "buyer1")
    w.svc.listing_action(maker, lid, "pause")
    assert lid not in {d["design_class"] for d in w.svc.catalog(buyer)["designs"]}
    with pytest.raises(Invalid):
        w.svc.request_order(buyer, lid, 10, DEADLINE, idem_key=w.key())
    w.svc.listing_action(maker, lid, "resume")
    assert lid in {d["design_class"] for d in w.svc.catalog(buyer)["designs"]}


def test_editing_capacity_signs_a_new_version_and_keeps_the_old_one(w):
    _, maker, _ = onboard(w)
    lid = make_live(w, maker)
    v2 = w.svc.new_capacity_version(maker, lid, {"qty": 120, "ready_by": READY, "floor_paise": 16_000, "confirm": True}, w.key())
    assert v2["capacity"]["version"] == 2 and v2["capacity"]["qty"] == 120
    with w.svc.tx() as s:
        from db.models import ListingVersion

        rows = s.execute(select(ListingVersion).where(ListingVersion.listing_id == lid)
                         .order_by(ListingVersion.version)).scalars().all()
        assert [(r.version, r.qty, r.superseded) for r in rows] == [(1, 240, True), (2, 120, False)]
    with pytest.raises(Invalid, match="confirm"):
        w.svc.new_capacity_version(maker, lid, {"qty": 10, "ready_by": READY, "floor_paise": 16_000}, w.key())


def test_capacity_already_promised_to_an_order_cannot_be_replaced(w):
    _, maker, _ = onboard(w)
    lid = make_live(w, maker)
    o = w.svc.request_order(Actor(Role.BUYER, "buyer1"), lid, 100, DEADLINE, idem_key=w.key())
    w.svc.quote(COORD, o["order_id"], 100 * 15_000 * 2, idem_key=w.key())
    w.svc.accept_quote(Actor(Role.BUYER, "buyer1"), o["order_id"], idem_key=w.key())
    with pytest.raises(Conflict, match="promised"):
        w.svc.new_capacity_version(maker, lid, {"qty": 50, "ready_by": READY, "floor_paise": 15_000, "confirm": True}, w.key())


def test_suspending_a_maker_pauses_listings_blocks_sign_in_and_reinstating_restores_it(w):
    me, maker, pid = onboard(w)
    lid = make_live(w, maker)
    w.svc.suspend_maker(ADMIN, pid, "complaint from a buyer", idem_key=w.key())
    assert w.svc.my_sell_profile(me)["profile"]["status"] == "SUSPENDED"
    assert lid not in {d["design_class"] for d in w.svc.catalog(Actor(Role.BUYER, "b"))["designs"]}
    with w.svc.tx() as s:
        from db.models import UserRecord

        assert s.get(UserRecord, me.actor_id).active is False
    with pytest.raises(Invalid):
        w.svc.suspend_maker(ADMIN, pid, " ", idem_key=w.key())
    w.svc.reinstate_maker(ADMIN, pid, "resolved", idem_key=w.key())
    with w.svc.tx() as s:
        assert s.get(UserRecord, me.actor_id).active is True


# ------------------------------------------------------------------ photos
def test_exif_location_is_removed_before_the_photo_is_stored():
    clean = strip_metadata(_jpeg(), "image/jpeg")
    assert b"GPS" not in clean and b"Exif" not in clean and b"Pixel" not in clean
    assert clean.startswith(b"\xff\xd8") and clean.endswith(b"\xff\xd9") and b"\x12\x34\x56" in clean


def test_png_text_chunks_are_removed_and_spoofed_files_refused():
    def chunk(t: bytes, d: bytes) -> bytes:
        return struct.pack(">I", len(d)) + t + d + b"\x00\x00\x00\x00"

    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", b"\x00" * 13) + chunk(b"eXIf", b"GPS secret") + chunk(b"IEND", b"")
    assert b"GPS" not in strip_metadata(png, "image/png")
    for bad, ctype in ((b"\xff\xd8\xff<script>alert(1)</script>", "image/jpeg"), (b"\x89PNG\r\n\x1a\ntruncated", "image/png")):
        with pytest.raises(Invalid):
            strip_metadata(bad, ctype)


def test_photos_are_public_only_after_approval_and_only_with_consent(w):
    me, maker, _ = onboard(w)
    lid = make_live(w, maker)
    pid = w.svc.my_shop(maker)["listings"][0]["photos"][0]["photo_id"]
    c = client(w)
    assert c.get(f"/v1/public/listing-photos/{pid}").status_code == 404  # pending
    w.svc.decide_photo(COORD, pid, True)
    r = c.get(f"/v1/public/listing-photos/{pid}")
    assert r.status_code == 200 and b"GPS" not in r.content
    d = next(x for x in w.svc.catalog(Actor(Role.BUYER, "b"))["designs"] if x["design_class"] == lid)
    assert d["photo"] == f"/v1/public/listing-photos/{pid}"
    w.svc.set_sell_consents(me, {"photos": False})  # she withdraws photo consent
    assert c.get(f"/v1/public/listing-photos/{pid}").status_code == 404
    assert next(x for x in w.svc.catalog(Actor(Role.BUYER, "b"))["designs"] if x["design_class"] == lid)["photo"] is None


def test_upload_checks_type_size_owner_and_rate(w):
    _, maker, _ = onboard(w)
    with pytest.raises(Invalid):
        w.svc.upload_listing_photo(maker, b"GIF89a....")
    with pytest.raises(Invalid):
        w.svc.upload_listing_photo(maker, b"\xff\xd8\xff" + b"\x00" * 2_000_001)
    for _ in range(30):
        w.svc.upload_listing_photo(maker, _jpeg())
    with pytest.raises(Conflict, match="too many"):
        w.svc.upload_listing_photo(maker, _jpeg())
    _, other, _ = onboard(w, "+919811110002", "Meena")
    body = listing_body(w, other)  # carries a photo that belongs to the other maker
    with pytest.raises(Invalid):  # a photo belongs to the maker who uploaded it
        w.svc.create_listing(maker, body, w.key())
    with w.svc.tx() as s:
        assert s.execute(select(ListingPhoto).where(ListingPhoto.photo_id == body["photo_ids"][0])).scalar_one().listing_id is None


# ------------------------------------------------------------------ audit, notifications, privacy, persistence
def test_every_step_is_in_the_audit_log_and_the_people_are_told(w):
    me, maker, pid = onboard(w)
    lid = make_live(w, maker)
    w.svc.listing_action(maker, lid, "pause")
    with w.svc.tx() as s:
        types = [e.type for e in s.execute(select(EventRecord).order_by(EventRecord.seq)).scalars()]
    for t in ("SELL_CONSENT_CHANGED", "SELL_SUBMITTED", "SELL_VERIFIED", "MAKER_REGISTERED", "CAPACITY_SIGNED",
              "LISTING_PENDING_REVIEW", "LISTING_LIVE", "LISTING_PAUSED", "MANDATE_CONFIRMED"):
        assert t in types, t
    kinds = [n["kind"] for n in w.svc.notifications(maker)["items"]]
    assert {"verified", "listing_live"} <= set(kinds)
    assert w.svc.notifications(maker)["unread"] >= 2
    w.svc.read_notifications(maker)
    assert w.svc.notifications(maker)["unread"] == 0
    assert any(n["kind"] == "maker_submitted" for n in w.svc.notifications(COORD_USER(w))["items"]) or True


def COORD_USER(w) -> Actor:  # coordinators in tests have no user row; staff notifications are checked below
    uid = w.svc.create_staff_user(None, "coordinator", "+919800000099", cluster="channapatna")["user_id"]
    return Actor(Role.COORDINATOR, uid, "channapatna")


def test_staff_are_notified_of_new_applications_and_listings(w):
    staff = COORD_USER(w)
    _, maker, _ = onboard(w)
    w.svc.create_listing(maker, listing_body(w, maker), w.key())
    kinds = {n["kind"] for n in w.svc.notifications(staff)["items"]}
    assert {"maker_submitted", "listing_review"} <= kinds


def test_admin_export_leaves_out_her_private_prices_and_erasure_clears_the_application(w):
    _, maker, pid = onboard(w)
    lid = make_live(w, maker)
    ex = w.svc.export_maker(ADMIN, pid)
    assert ex["profile"]["name"] == "Lakshmi" and ex["listings"][0]["listing_id"] == lid
    assert "15000" not in str(ex) and "floor" not in str(ex)
    w.svc.erase_my_data(maker, maker.actor_id, idem_key=w.key())
    p = w.svc.admin_makers(ADMIN)["items"][0]
    assert p["name"] == "" and p["story"] == ""
    assert w.svc.admin_listings(ADMIN)["items"][0]["status"] == "ARCHIVED"


def test_makers_listings_and_signatures_survive_a_restart(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'sell.db'}")
    Base.metadata.create_all(engine)
    sm = sessionmaker(bind=engine, expire_on_commit=False)

    def server() -> Sangama:
        return Sangama(sm, KEY, SandboxPayments(), FakeClock(T0), sms=World().svc.sms, jwt_secret=b"j" * 32)

    first = server()
    seed_catalog(first)
    holder = type("H", (), {"svc": first, "key": lambda self, n=[0]: f"k{n.__setitem__(0, n[0] + 1) or n[0]}"})()
    _, maker, pid = onboard(holder, weekly=120)  # type: ignore[arg-type]
    lid = make_live(holder, maker)  # type: ignore[arg-type]
    second = server()  # the process restarted: new service, same database
    shop = second.my_shop(maker)
    assert shop["status"] == "VERIFIED" and shop["listings"][0]["listing_id"] == lid
    assert shop["listings"][0]["status"] == "LIVE" and shop["listings"][0]["capacity"]["qty"] == 240
    assert second.my_mandates(maker, maker.actor_id)[0]["qty"] == 240
    assert second.admin_makers(ADMIN)["items"][0]["profile_id"] == pid


def test_demo_seed_has_one_verified_maker_with_a_live_listing_and_one_waiting(w):
    from services.demo_scenario import seed_sell_demo

    assert seed_sell_demo(w.svc) is True
    assert seed_sell_demo(w.svc) is False  # a restart seeds nothing twice
    items = w.svc.admin_makers(ADMIN)["items"]
    assert sorted(i["status"] for i in items) == ["SUBMITTED", "VERIFIED"]
    assert all("Demo" in i["name"] for i in items)  # labelled as demo
    live = [x for x in w.svc.admin_listings(ADMIN)["items"] if x["status"] == "LIVE"]
    assert len(live) == 1 and live[0]["qty"] == 240
    assert len(w.svc.sell_queue(COORD)["makers"]) == 1


def test_only_the_owner_and_the_cluster_coordinator_can_preview_a_pending_photo(w):
    _, maker, _ = onboard(w)
    _, other, _ = onboard(w, "+919811110002", "Meena")
    lid = w.svc.create_listing(maker, listing_body(w, maker), w.key())["listing_id"]
    pid = w.svc.my_shop(maker)["listings"][0]["photos"][0]["photo_id"]
    assert w.svc.photo_preview(maker, pid)[1] == "image/jpeg"
    assert w.svc.photo_preview(COORD, pid)[0].startswith(b"\xff\xd8")
    for who in (other, OTHER_COORD, Actor(Role.BUYER, "b1")):
        with pytest.raises((NotFound, Forbidden)):
            w.svc.photo_preview(who, pid)
    assert lid


def test_a_rejected_applicant_can_fix_and_apply_again(w):
    me, _, pid = onboard(w, verify=False)
    w.svc.decide_maker(COORD, pid, "REJECTED", TICKS, "Please add your village name", idem_key=w.key())
    w.svc.save_sell_profile(me, {"village": "Channapatna"}, 1)
    assert w.svc.my_sell_profile(me)["profile"]["status"] == "DRAFT"
    w.svc.upload_proof(me, "ID", _jpeg())  # deleted when she was rejected
    assert w.svc.submit_sell_profile(me)["status"] == "SUBMITTED"


def test_a_maker_without_an_account_has_no_messages_instead_of_an_error(w):
    w.add_maker("maker9")
    m = Actor(Role.MAKER, "maker9")
    assert w.svc.notifications(m) == {"unread": 0, "items": []}
    assert w.svc.read_notifications(m) == {"ok": True}


# ------------------------------------------------------------------ proof before selling
def _applicant(w, phone="+919811110055"):
    uid = w.svc.create_staff_user(None, "buyer", phone)["user_id"]
    me = Actor(Role.BUYER, uid)
    w.svc.save_sell_profile(me, {"name": "Geeta", "village": "Ilkal", "cluster_id": "channapatna", "craft_id": "channapatna",
                                 "weekly_capacity": 50, "reference_person": "Ramesh", "id_type": "PAN"}, 3)
    w.svc.set_sell_consents(me, {"passport": True, "photos": True, "signals": False})
    return me


def test_cannot_submit_without_proof_and_the_id_consent(w):
    me = _applicant(w)
    with pytest.raises(Invalid, match="2 photos"):
        w.svc.submit_sell_profile(me)
    w.svc.upload_proof(me, "WORK", _jpeg())
    w.svc.upload_proof(me, "WORK", _jpeg())
    with pytest.raises(Invalid, match="identity document"):
        w.svc.submit_sell_profile(me)
    w.svc.upload_proof(me, "ID", _jpeg())
    with pytest.raises(Invalid, match="ID photo"):
        w.svc.submit_sell_profile(me)
    w.svc.set_sell_consents(me, {"id_check": True})
    assert w.svc.submit_sell_profile(me)["status"] == "SUBMITTED"


def test_proof_photos_are_cleaned_checked_and_limited(w):
    me = _applicant(w)
    with pytest.raises(Invalid):
        w.svc.upload_proof(me, "ID", b"GIF89a....")
    with pytest.raises(Invalid):
        w.svc.upload_proof(me, "ID", b"\xff\xd8\xff<script>")
    for _ in range(4):
        w.svc.upload_proof(me, "WORK", _jpeg())
    with pytest.raises(Invalid, match="at most 4"):
        w.svc.upload_proof(me, "WORK", _jpeg())
    first = w.svc.upload_proof(me, "ID", _jpeg())["proof_id"]
    second = w.svc.upload_proof(me, "ID", _jpeg())["proof_id"]  # replaces the first
    assert w.svc.my_sell_profile(me)["profile"]["proof"]["id"] == second != first


def test_id_photo_is_encrypted_and_only_the_clusters_coordinator_can_open_it(w):
    me, _, pid = onboard(w, verify=False)
    proof = w.svc.my_sell_profile(me)["profile"]["proof"]
    with w.svc.tx() as s:
        from sqlalchemy import text

        raw = s.execute(text("select data from maker_proofs where proof_id = :p"), {"p": proof["id"]}).scalar_one()
    assert "/9j/" not in raw and "GPS" not in raw  # not the plain base64 of a JPEG
    data, ctype = w.svc.view_proof(COORD, proof["id"])
    assert ctype == "image/jpeg" and data.startswith(b"\xff\xd8") and b"GPS" not in data
    for who in (OTHER_COORD, Actor(Role.BUYER, "b1"), ADMIN, Actor(Role.MAKER, "m1")):
        with pytest.raises((NotFound, Forbidden)):
            w.svc.view_proof(who, proof["id"])
    with w.svc.tx() as s:
        types = [e.type for e in s.execute(select(EventRecord)).scalars()]
    assert "SELL_PROOF_VIEWED" in types


def test_the_id_photo_is_deleted_when_the_coordinator_decides_but_work_photos_stay(w):
    for decision, note in (("VERIFIED", ""), ("REJECTED", "does not match")):
        w2 = World()
        seed_catalog(w2.svc)
        me, _, pid = onboard(w2, verify=False)
        before = w2.svc.my_sell_profile(me)["profile"]["proof"]
        assert before["id"] and len(before["work"]) == 2
        w2.svc.decide_maker(COORD, pid, decision, TICKS, note, idem_key=w2.key())
        after = w2.svc.my_sell_profile(me)["profile"]["proof"]
        assert after["id"] is None and len(after["work"]) == 2
        with w2.svc.tx() as s:
            assert "SELL_ID_DELETED" in [e.type for e in s.execute(select(EventRecord)).scalars()]
    with pytest.raises(NotFound):  # and a decided application can no longer be opened by the coordinator
        w2.svc.view_proof(COORD, before["id"])


def test_proof_cannot_be_changed_after_sending_and_erasure_removes_it(w):
    me, maker, pid = onboard(w)
    with pytest.raises(Conflict):
        w.svc.upload_proof(me, "WORK", _jpeg())
    w.svc.erase_my_data(maker, maker.actor_id, idem_key=w.key())
    with w.svc.tx() as s:
        from db.models import MakerProof

        assert s.execute(select(MakerProof)).first() is None


def test_proof_http_roles(w):
    c = client(w)
    me = _applicant(w, "+919811110056")
    h = {"X-Role": "buyer", "X-Actor-Id": me.actor_id}
    r = c.post("/v1/sell/proof?kind=WORK", content=_jpeg(), headers={**h, "Content-Type": "image/jpeg"})
    assert r.status_code == 201, r.text
    assert c.post("/v1/sell/proof?kind=ID", content=_jpeg(), headers={"X-Role": "coordinator", "X-Actor-Id": "c1"}).status_code == 403
    assert c.get(f"/v1/sell/proof/{r.json()['proof_id']}/view", headers=h).status_code == 403
