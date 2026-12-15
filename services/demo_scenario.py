"""The SANGAMA demo story as importable steps. SYNTHETIC DATA, NOT FIELD DATA.

One code path, two drivers:
  * ``scripts/demo.py`` runs every step against a running API over HTTP and prints the story;
  * ``POST /v1/dev/demo/step/{name}`` (dev/test deployments only) runs one named step against the
    same API in-process, for the web /demo page.

Every step talks to the public HTTP API (dev header identities and the signed IVR webhook), so
the demo exercises exactly what a client would. ``seed_world`` builds the synthetic world the
story expects (4 signed makers -> the 300-piece order is refused at 240/300 until a fifth signs).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
import uuid
from datetime import date, timedelta
from typing import Any

from services.errors import Conflict

DESIGN = "channapatna-rattle-v1"
FLOOR = 20_000  # Rs 200 per piece: ASSUMED synthetic floor
CLUSTER = "channapatna"
SEED_VILLAGE = "Channapatna"
DEMO_BUYER_LOGIN = "buyer@demo.sangama.example"
FIFTH_MAKER_PHONE = "+919000000099"


class DemoStepFailed(Conflict):
    code = "demo_step_failed"


# ---------------------------------------------------------------- the synthetic world
def seed_world(svc, makers: int = 4, buyer: bool = False, phones: bool = True) -> dict:
    """Craft schemas, clusters, designs and ``makers`` synthetic makers with signed mandates.
    ``phones=False`` (hosted demo with real SMS): synthetic makers get no phone number, so no
    sign-in code can ever be texted to a stranger who happens to own one of the made-up numbers."""
    from api.auth import Actor, Role
    from db.seed import seed_catalog

    seed_catalog(svc)
    svc.seed_products()  # the shop's starting catalog (once)
    coord = Actor(Role.COORDINATOR, "coord1", CLUSTER)
    ready = svc.clock.now().date() + timedelta(days=20)
    for i in range(1, makers + 1):
        mid = f"maker{i}"
        svc.register_maker(coord, mid, f"Artisan {i}", CLUSTER, language="kn",
                           consents={"mandate": True, "phone": True, "photo": True, "story_public": True,
                                     "voice_public": True},
                           phone=f"+9190000000{i:02d}" if phones else None, evidence="synthetic seed",
                           idem_key=f"seed-{mid}",
                           village=SEED_VILLAGE)
        maker = Actor(Role.MAKER, mid)
        d = svc.draft_mandate(maker, mid, DESIGN, 60, ready, FLOOR, 30, idem_key=f"seed-d-{mid}")
        svc.confirm_mandate(maker, d["draft_id"], "1", f"seed-call-{mid}", idem_key=f"seed-c-{mid}")
    out = {"makers": makers, "mandates": makers}
    if buyer:
        svc.create_staff_user(None, "buyer", DEMO_BUYER_LOGIN, org="Demo buyer (synthetic)")
        out["buyer_login"] = DEMO_BUYER_LOGIN
    return out


DEMO_VERIFIED_LOGIN = "+919800000101"
DEMO_SUBMITTED_LOGIN = "+919800000102"


def seed_sell_demo(svc) -> bool:
    """Two DEMO makers for showing "Sell on SANGAMA": one VERIFIED with a live listing and signed capacity,
    one SUBMITTED and waiting for a coordinator. Skipped when any application exists. Everything is
    labelled demo (names, story, description). Returns True when it seeded."""
    from datetime import timedelta as _td

    from sqlalchemy import func, select

    from api.auth import Actor, Role
    from db.models import MakerProfile
    from db.seed import seed_catalog

    with svc.tx() as s:
        if s.execute(select(func.count()).select_from(MakerProfile)).scalar_one():
            return False
    seed_catalog(svc)  # crafts and clusters must exist (idempotent upserts)
    coord = Actor(Role.COORDINATOR, "coord1", CLUSTER)

    def applicant(login: str, name: str, story: str, maker_id: str | None) -> tuple[Actor, str]:
        uid = svc.create_staff_user(None, "buyer", login)["user_id"]
        me = Actor(Role.BUYER, uid)
        svc.save_sell_profile(me, {"name": name, "village": SEED_VILLAGE, "cluster_id": CLUSTER, "craft_id": CLUSTER,
                                   "years": 12, "language": "kn", "weekly_capacity": 120, "story": story,
                                   "credential_ref": "DEMO-ARTISAN-0001", "reference_person": "Demo cluster office",
                                   "id_type": "OTHER"}, 5)
        svc.set_sell_consents(me, {"passport": True, "photos": True, "signals": True, "id_check": True})
        for kind in ("WORK", "WORK", "ID"):  # demo pictures, not real documents
            svc.upload_proof(me, kind, photo_png())
        pid = svc.submit_sell_profile(me)["profile_id"]
        if maker_id:  # a stable id so the dev role switcher and the docs can name it
            with svc.tx() as s:
                s.get(MakerProfile, pid).maker_id = maker_id
        return me, pid

    _, pid = applicant(DEMO_VERIFIED_LOGIN, "Demo maker (verified)", "DEMO ACCOUNT. A lacquer turner for twelve years.",
                       "demo-verified")
    svc.decide_maker(coord, pid, "VERIFIED", {"verified_in_person": True, "craft_matches_cluster": True,
                                              "proof_checked": True, "photos_consented": True}, "DEMO: verified at seed time",
                     idem_key="demo-verify")
    maker = Actor(Role.MAKER, "demo-verified")
    photo = svc.upload_listing_photo(maker, photo_png())["photo_id"]
    ready = svc.clock.now().date() + _td(days=14)
    lst = svc.create_listing(maker, {
        "title": "Lacquered spinning top", "description": "DEMO LISTING. Hand-turned wood, natural lac colours.",
        "materials": "Wood, lac", "size": "8 cm", "mode": "MTO", "capacity_per_week": 120, "lead_time_days": 10,
        "min_order": 1, "qty": 240, "ready_by": ready, "floor_paise": 15_000, "photo_ids": [photo], "confirm": True,
    }, "demo-listing")
    svc.decide_photo(coord, photo, True)
    svc.review_listing(coord, lst["listing_id"], True)
    applicant(DEMO_SUBMITTED_LOGIN, "Demo maker (waiting for verification)", "DEMO ACCOUNT. Applied today.", None)
    return True


DEMO_REVIEW_PRODUCT = "Lacquered rattle (DEMO product)"


def seed_order_mandate_demo(svc, buyer_id: str = "buyer1") -> dict:
    """Labelled DEMO data for the signed order agreement and for reviews. Skipped when it is already there.

    ``buyer_id`` is the actor id of the buyer who owns the demo orders (the dev role switcher signs in as ``buyer1``).

    1. A 180-piece order, every maker sent an agreement. One maker declines (kept on record as version 1), the plan
       is made again, and then, in one order: one agreement SIGNED, the others still waiting (SENT), one DECLINED.
    2. A delivered shop order with a review and the maker's public reply. The review is flagged as a demo review:
       it is shown with "Demo review (not a real customer)" and is never counted in an average."""
    from sqlalchemy import func, select

    from api.auth import Actor, Role
    from db.models import MakerRecord, OrderMandate, ProductRecord, Review

    with svc.tx() as s:
        if s.execute(select(func.count()).select_from(OrderMandate)).scalar_one() or \
                s.execute(select(ProductRecord.product_id).where(ProductRecord.title == DEMO_REVIEW_PRODUCT)).first():
            return {"seeded": False}
        buyer = Actor(Role.BUYER, buyer_id)
    with svc.tx() as s:
        makers = sorted(m for (m,) in s.execute(select(MakerRecord.maker_id).where(MakerRecord.maker_id.like("maker%"))).all())
    if len(makers) < 4:
        return {"seeded": False, "why": "needs at least four synthetic makers"}
    coord = Actor(Role.COORDINATOR, "coord1", CLUSTER)
    today = svc.clock.now().date()
    qty = 180
    price = qty * FLOOR * 11 // 10 + 30_000  # floors, the 10% fee, and Rs 300 of headroom
    oid = svc.request_order(buyer, DESIGN, qty, today + timedelta(days=30), idem_key="demo-om-order",
                            notes="DEMO ORDER. Please make them bright red and yellow.")["order_id"]
    if not svc.quote(coord, oid, price, idem_key="demo-om-quote1")["ok"]:
        return {"seeded": False, "why": "the guard refused the demo quote"}
    svc.pay_advance(buyer, oid, idem_key="demo-om-advance")  # simulated test money: held until delivery
    svc.accept_quote(buyer, oid, idem_key="demo-om-accept1")
    first = svc.order_mandates_of_order(coord, oid)["items"]
    decliner = first[0]
    svc.decline_order_mandate(Actor(Role.MAKER, decliner["maker_id"]), decliner["id"], "BUSY", idem_key="demo-om-decline")
    if svc.quote(coord, oid, price, idem_key="demo-om-quote2")["ok"]:
        svc.accept_quote(buyer, oid, idem_key="demo-om-accept2")
    live = [m for m in svc.order_mandates_of_order(coord, oid)["items"] if m["status"] == "SENT"]
    signer = next((m for m in live if m["maker_id"] != decliner["maker_id"]), None)
    if signer:
        who = Actor(Role.MAKER, signer["maker_id"])
        rb = svc.read_back(who, signer["id"], "en")  # the code is the last four digits of the read-back
        code = "".join(rb["text"].rstrip(".").split()[-4:])
        svc.sign_order_mandate(who, signer["id"], code, idem_key="demo-om-sign")

    # 2. a delivered shop order, a review and the maker's reply
    seller = Actor(Role.MAKER, makers[0])
    photo = svc.upload_product_photo(seller, photo_png())["photo_id"]
    prod = svc.create_product(seller, {"title": DEMO_REVIEW_PRODUCT, "category": "toys", "price_paise": 24_900, "stock": 20,
                                       "photo_ids": [photo], "description": "DEMO PRODUCT for the reviews walkthrough."},
                              idem_key="demo-rv-product")
    addr = {"name": "Demo Buyer", "phone": "9812345678", "line1": "1 Demo Street", "city": "Mysuru", "pincode": "570001"}
    o = svc.place_shop_order(buyer, [{"product_id": prod["product_id"], "qty": 1}], addr, "cod", idem_key="demo-rv-order")
    for step in ("PACKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED"):
        svc.advance_shop_order(coord, o["order_id"], step, idem_key=f"demo-rv-{step}")
    rv = svc.write_review(buyer, prod["product_id"], o["order_id"], 4,
                          "DEMO REVIEW. The colours are bright and the wood is smooth.", ["as_described", "well_made"], [],
                          False, False, idem_key="demo-rv-review")
    svc.reply_to_review(seller, rv["id"], "DEMO REPLY. Thank you for the kind words!", idem_key="demo-rv-reply")
    with svc.tx() as s:  # a demo review: shown with its label, never counted
        s.get(Review, rv["id"]).is_demo = True
        s.info["wrote"] = True
    return {"seeded": True, "order_id": oid, "product_id": prod["product_id"]}


def wipe_in_memory(svc) -> None:
    """Drop and recreate every table of an IN-MEMORY SQLite database. Refuses anything else."""
    from db.models import Base
    from db.session import SerializedSession

    engine = svc.sm.kw["bind"]
    if engine.dialect.name != "sqlite" or (engine.url.database or ":memory:") != ":memory:":
        raise DemoStepFailed("reset is only possible on the in-memory demo database")
    with SerializedSession._lock:
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)


# ---------------------------------------------------------------- the story
def photo_png() -> bytes:
    import cv2
    import numpy as np

    img = np.full((360, 520, 3), 245, np.uint8)
    cv2.circle(img, (140, 180), 60, (40, 40, 200), -1)   # approved reference (left)
    cv2.circle(img, (380, 180), 61, (42, 40, 198), -1)   # new piece (right)
    return cv2.imencode(".png", img)[1].tobytes()


class DemoScenario:
    """The story's state (order id, board, quality queue) plus one method per step.

    ``client`` is anything with httpx's ``request``/``get``/``post`` (an ``httpx.Client`` for the
    script, starlette's ``TestClient`` for the in-process dev route).
    """

    def __init__(self, client: Any, webhook_secret: bytes, photo_wait_s: float = 1.0) -> None:
        self.c = client
        self.secret = webhook_secret
        self.photo_wait_s = photo_wait_s
        self.deadline = (date.today() + timedelta(days=30)).isoformat()
        self.price = 300 * FLOOR * 11 // 10 + 300_00  # floors + 10% fee + Rs 300
        self.phone = FIFTH_MAKER_PHONE
        self.oid: str | None = None
        self.board: dict = {}
        self.makers: list[str] = []
        self.queue: list[dict] = []
        self.passport_id: str | None = None

    # -- plumbing
    @staticmethod
    def h(role: str, actor: str, mutate: bool = True) -> dict:
        out = {"X-Role": role, "X-Actor-Id": actor}
        if mutate:
            out["Idempotency-Key"] = uuid.uuid4().hex
        return out

    def call(self, method: str, path: str, role: str, actor: str, json_body=None, expect=(200, 201, 202), **kw):
        r = self.c.request(method, path, headers=self.h(role, actor, method != "GET"), json=json_body, **kw)
        if r.status_code not in expect:
            raise DemoStepFailed(f"{method} {path} -> {r.status_code}: {r.text[:300]}")
        return r.json() if r.content else {}

    def ivr(self, call_ref: str, caller: str, **event) -> dict:
        """One IVR turn through the signed generic telephony webhook (what an Exotel bridge would send)."""
        body = json.dumps({"call_ref": call_ref, "caller": caller, "direction": "outbound", **event}).encode()
        ts = int(time.time())
        sig = "v1=" + hmac.new(self.secret, f"{ts}.".encode() + body, hashlib.sha256).hexdigest()
        r = self.c.post("/v1/voice/session", content=body, headers={
            "Content-Type": "application/json", "X-Sangama-Timestamp": str(ts), "X-Sangama-Signature": sig,
            "X-Sangama-Event-Id": uuid.uuid4().hex})
        if r.status_code >= 400:
            raise DemoStepFailed(f"POST /v1/voice/session -> {r.status_code}: {r.text[:300]}")
        return r.json()

    def need_order(self) -> str:
        if not self.oid:
            raise DemoStepFailed("no demo order yet: run request_300 first")
        return self.oid

    # -- steps (numbers match scripts/demo.py)
    def check_meta(self) -> dict:
        meta = self.call("GET", "/v1/meta", "admin", "a")
        if not meta["synthetic_data"]:
            raise DemoStepFailed("refusing to run the demo against a non-demo deployment")
        return meta

    def request_order(self) -> dict:  # 1
        o = self.call("POST", "/v1/orders", "buyer", "buyer1",
                      {"design_class": DESIGN, "qty": 300, "deadline": self.deadline})
        self.oid = o["order_id"]
        return o

    def first_quote(self) -> dict:  # 2: the guard refuses (240 of 300 signed)
        return self.call("POST", f"/v1/orders/{self.need_order()}/quote", "coordinator", "coord1",
                         {"price_paise": self.price})

    def fifth_maker_signs(self) -> list[tuple[str, str]]:  # 3
        self.call("POST", "/v1/makers", "coordinator", "coord1", {
            "maker_id": "maker5", "display_name": "Artisan 5", "cluster": "channapatna", "language": "kn",
            "phone": self.phone, "consents": {"phone": True, "photo": True, "story_public": True},
            "evidence": "registered at cluster visit (synthetic)"})
        ref = "demo-call-1"
        turns = [{}, {"digits": "1"}, {"digits": "1"}, {"digits": "1"}, {"digits": "1"},
                 {"speech_text": "ಅರವತ್ತು", "speech_confidence": 0.95}, {"digits": "1"},
                 {"digits": "20#"}, {"digits": "1"}, {"digits": "200#"}, {"digits": "1"}, {"digits": "1"}]
        labels = ["(call connects)", "1 (Kannada)", "1 (consent)", "1 (new commitment)", "1 (design)",
                  "says 'ಅರವತ್ತು' (sixty)", "1 (confirm 60)", "20# (days)", "1", "200# (least price)", "1",
                  "1 (sign)"]
        out = []
        for t, lab in zip(turns, labels, strict=True):
            p = self.ivr(ref, self.phone, **t)
            out.append((lab, p["say"]))
        return out

    def quote(self) -> dict:  # 4: the guard approves
        return self.call("POST", f"/v1/orders/{self.need_order()}/quote", "coordinator", "coord1",
                         {"price_paise": self.price})

    def buyer_accept(self) -> dict:  # 5a
        oid = self.need_order()
        self.call("POST", f"/v1/orders/{oid}/accept", "buyer", "buyer1")
        self.board = self.call("GET", f"/v1/board/{oid}", "coordinator", "coord1")
        return self.board

    def fresh_board(self) -> dict:
        self.board = self.call("GET", f"/v1/board/{self.need_order()}", "coordinator", "coord1")
        return self.board

    def sign_in_app(self, oid: str, m: str) -> str:
        """A maker signs her order mandate in the app: hear the read-back, type its code, sign (demo signature)."""
        items = self.call("GET", "/v1/order-mandates", "maker", m)["items"]
        mine = [i for i in items if i["order_id"] == oid and i["status"] == "SENT"]
        if not mine:  # no mandate waiting (for example the line was approved some other way)
            self.call("POST", f"/v1/orders/{oid}/makers/{m}/approve", "maker", m)
            return "approved in the maker app"
        mid = mine[0]["id"]
        rb = self.call("POST", f"/v1/order-mandates/{mid}/read-back", "maker", m, {"lang": "en"})
        code = "".join(rb["text"].rstrip(".").split()[-4:])
        self.call("POST", f"/v1/order-mandates/{mid}/sign", "maker", m, {"code": code})
        return "signed the order mandate in the maker app (demo signature, simulated)"

    def maker_approvals(self) -> dict:  # 5b: maker5 by phone (menu 3), the rest in the maker app
        """Idempotent against partial progress: lines already approved (in the maker app, say) are skipped."""
        oid = self.need_order()
        board = self.fresh_board()
        done = {l["maker_id"] for l in board["lines"] if l["approved"]}
        approvals: list[tuple[str, str, str]] = []
        for m in sorted({l["maker_id"] for l in board["lines"]}):
            if m in done:
                via = "ivr (already approved)" if m == "maker5" else "app (already approved)"
                approvals.append((m, via, "already approved before this step"))
            elif m == "maker5":
                for t in [{}, {"digits": "1"}, {"digits": "3"}, {"digits": "1"}]:
                    p = self.ivr("demo-call-2", self.phone, **t)
                approvals.append((m, "ivr", p["say"]))
            else:
                approvals.append((m, "app", self.sign_in_app(oid, m)))
        state = self.call("GET", f"/v1/orders/{oid}", "buyer", "buyer1")["state"]
        if state != "APPROVED":
            raise DemoStepFailed(f"all lines approved but the order is {state}, not APPROVED")
        self.fresh_board()
        return {"approvals": approvals, "state": state}

    def withdrawal(self) -> dict:  # 6
        oid = self.need_order()
        board = self.fresh_board()
        if not board["withdrawn"]:
            if board["state"] == "APPROVED":
                self.call("POST", f"/v1/orders/{oid}/start-production", "coordinator", "coord1")
            elif board["state"] != "IN_PRODUCTION":
                raise DemoStepFailed(f"cannot withdraw a maker while the order is {board['state']}")
            leaver = sorted(m for m in {l["maker_id"] for l in board["lines"]} if m != "maker5")[2]
            w = self.call("POST", f"/v1/orders/{oid}/makers/{leaver}/withdraw", "maker", leaver)
            self.fresh_board()
        else:  # a maker already withdrew (in the app): report that one
            last = board["withdrawn"][-1]
            leaver = last["maker_id"]
            w = {"work_started": last.get("work_started", False), "state": board["state"]}
        status_text = self.call("GET", f"/v1/orders/{oid}", "buyer", "buyer1")["status_text"]
        return {"leaver": leaver, "withdrawal": w, "status_text": status_text}

    def replan(self) -> dict:  # 7
        oid = self.need_order()
        board = self.fresh_board()
        if board["state"] != "RE_PLANNING":
            if board["withdrawn"] and board["state"] not in ("APPROVED", "QUOTED", "SOURCING"):
                return {"proposed": [], "state": board["state"],
                        "lines": [(l["maker_id"], l["qty"]) for l in board["lines"]]}
            raise DemoStepFailed(f"nothing to re-plan: order is {board['state']} and nobody has withdrawn")
        r = self.c.request("POST", "/v1/makers", headers=self.h("coordinator", "coord1"), json={
            "maker_id": "maker6", "display_name": "Artisan 6", "cluster": "channapatna",
            "consents": {"mandate": True}, "evidence": "synthetic"})
        if r.status_code in (200, 201):  # new maker: give her a mandate
            d = self.call("POST", "/v1/mandates/drafts", "maker", "maker6", {
                "maker_id": "maker6", "design_class": DESIGN, "qty": 80,
                "ready_by": (date.today() + timedelta(days=20)).isoformat(), "floor_paise": FLOOR})
            self.call("POST", f"/v1/mandates/drafts/{d['draft_id']}/confirm", "maker", "maker6",
                      {"digit": "1", "call_ref": "demo-call-3"})
        elif r.status_code != 409:
            raise DemoStepFailed(f"POST /v1/makers -> {r.status_code}: {r.text[:300]}")
        b = self.call("POST", f"/v1/orders/{oid}/replan", "coordinator", "coord1")
        proposed = [(l["maker_id"], l["qty"]) for l in b["lines"] if not l["approved"]]
        for m in sorted({l["maker_id"] for l in b["lines"] if not l["approved"]}):
            self.sign_in_app(oid, m)
        self.fresh_board()
        return {"proposed": proposed, "state": self.board["state"],
                "lines": [(l["maker_id"], l["qty"]) for l in self.board["lines"]]}

    def checkins_and_photo(self) -> list[dict]:  # 8
        oid = self.need_order()
        b = self.board
        self.makers = sorted({l["maker_id"] for l in b["lines"]})
        for m in self.makers:
            q_ = sum(l["qty"] for l in b["lines"] if l["maker_id"] == m)
            self.call("POST", f"/v1/orders/{oid}/makers/{m}/checkin", "maker", m,
                      {"stages": {"turning": q_, "lacquering": q_, "finishing": q_}})
        r = self.c.post(f"/v1/orders/{oid}/makers/maker5/photos", content=photo_png(),
                        headers={**self.h("maker", "maker5"), "Content-Type": "image/png"})
        if r.status_code >= 400:
            raise DemoStepFailed(f"POST /v1/orders/{oid}/makers/maker5/photos -> {r.status_code}: {r.text[:300]}")
        time.sleep(self.photo_wait_s)  # analysed in the background
        self.queue = self.call("GET", "/v1/quality/queue", "coordinator", "coord1")["items"]
        return self.queue

    def quality(self) -> dict:  # 9
        oid = self.need_order()
        board = self.fresh_board()
        if board["state"] == "IN_PRODUCTION":
            self.call("POST", f"/v1/orders/{oid}/start-qc", "coordinator", "coord1")
        elif board["state"] not in ("QUALITY_CHECK", "SETTLED"):
            raise DemoStepFailed(f"cannot start quality checks while the order is {board['state']}")
        check = {qc["maker_id"]: qc["check_id"] for qc in self.queue}
        for m in self.makers:
            if board["qc"].get(m) == "PASS":
                continue
            self.call("POST", f"/v1/orders/{oid}/makers/{m}/quality", "coordinator", "coord1",
                      {"result": "PASS", "notes": "matches reference", "check_id": check.get(m)})
        return {"passed": len(self.makers)}

    def settle(self) -> dict:  # 10
        board = self.fresh_board()
        if board["state"] == "SETTLED":  # already settled (in the app): report it
            return {"order_id": board["order_id"], "state": "SETTLED", "makers_paid": len(board["lines"]),
                    "order_on_time": None}
        return self.call("POST", f"/v1/orders/{self.need_order()}/settle", "coordinator", "coord1")

    def passport(self) -> dict:  # 11
        oid = self.need_order()
        self.passport_id = self.call("POST", f"/v1/orders/{oid}/passport", "coordinator", "coord1")["passport_id"]
        doc = self.c.get(f"/p/{self.passport_id}.json").json()
        return {"passport_id": self.passport_id, "doc": doc}

    def audit(self) -> dict:  # 12
        a = self.call("GET", "/v1/admin/audit/verify", "admin", "admin1")
        pm = self.call("GET", "/v1/admin/metrics/pilot", "admin", "admin1")
        return {"audit": a, "pilot": pm}


# ---------------------------------------------------------------- named steps for the dev route
def _request_300(d: DemoScenario) -> dict:
    o = d.request_order()
    q = d.first_quote()
    return {"order": {"order_id": o["order_id"], "status_text": o["status_text"]},
            "guard": {"decision": q["decision"], "reason": q["reason"]},
            "buyer_sees": {"status_text": q["order"]["status_text"], "options": q["order"]["options"]}}


def _fifth(d: DemoScenario) -> dict:
    return {"turns": [{"caller": lab, "ivr": say} for lab, say in d.fifth_maker_signs()]}


def _quote(d: DemoScenario) -> dict:
    q = d.quote()
    qt = q["order"].get("quote") or {}
    return {"guard": {"decision": q["decision"], "reason": q.get("reason")},
            "quote": {k: qt.get(k) for k in ("price_paise", "maker_count", "p_on_time", "p_on_time_note")}}


def _accept(d: DemoScenario) -> dict:
    b = d.buyer_accept()
    return {"state": b["state"], "makers": sorted({l["maker_id"] for l in b["lines"]})}


def _approvals(d: DemoScenario) -> dict:
    r = d.maker_approvals()
    return {"approvals": [{"maker_id": m, "via": via, "text": text} for m, via, text in r["approvals"]],
            "state": r["state"]}


def _withdrawal(d: DemoScenario) -> dict:
    r = d.withdrawal()
    w = r["withdrawal"]
    return {"maker_id": r["leaver"], "work_started": w["work_started"], "state": w["state"],
            "buyer_sees": r["status_text"]}


def _replan(d: DemoScenario) -> dict:
    r = d.replan()
    return {"proposed": [{"maker_id": m, "qty": q} for m, q in r["proposed"]], "state": r["state"],
            "lines": [{"maker_id": m, "qty": q} for m, q in r["lines"]]}


def _quality(d: DemoScenario) -> dict:
    if d.fresh_board()["state"] == "IN_PRODUCTION":
        queue = d.checkins_and_photo()
    else:  # already past production (in the app): only what is still missing gets done
        queue = d.queue
        d.makers = sorted({l["maker_id"] for l in d.board["lines"]})
    r = d.quality()
    return {"photo_checks": [{"check_id": qc["check_id"], "flags": qc["flags"],
                              "delta_e_2000": qc["metrics"].get("delta_e_2000")} for qc in queue],
            "lots_passed": r["passed"]}


def _settle(d: DemoScenario) -> dict:
    s = d.settle()
    return {"state": s["state"], "makers_paid": s["makers_paid"], "order_on_time": s["order_on_time"]}


def _passport(d: DemoScenario) -> dict:
    r = d.passport()
    return {"passport_id": r["passport_id"], "url": f"/p/{r['passport_id']}",
            "claims": r["doc"]["claims"]}


STEPS = {
    "request_300": _request_300,
    "fifth_maker_signs": _fifth,
    "quote": _quote,
    "buyer_accept": _accept,
    "maker_approvals": _approvals,
    "withdrawal": _withdrawal,
    "replan": _replan,
    "quality": _quality,
    "settle": _settle,
    "passport": _passport,
}


def run_step(d: DemoScenario, name: str) -> dict:
    if name not in STEPS:
        from services.errors import NotFound

        raise NotFound(f"unknown demo step {name!r}; steps: {', '.join(STEPS)}")
    result = STEPS[name](d)
    return {"step": name, "ok": True, "result": result, "order_id": d.oid}


__all__ = ["DemoScenario", "DemoStepFailed", "STEPS", "run_step", "seed_world", "seed_sell_demo", "wipe_in_memory",
           "photo_png"]
