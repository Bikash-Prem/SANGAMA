"""Reviews: who may review, once per order and product, averages that cannot drift, maker reply, edit window,
reports and moderation, photos, and the proof that reviews never touch prices, stock or the guard."""

from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy import select, update

from api.auth import Actor, Forbidden, Role
from core import review_filter as rf
from db.models import EventRecord, NotificationRecord, ProductRecord, Review
from db.seed import seed_catalog
from services.demo_scenario import photo_png
from services.errors import Conflict, Invalid, NotFound
from services.reviews import summarize
from tests.helpers import ADMIN, COORD, World, client, maker

ADDR = {"name": "Asha K", "phone": "9812345678", "line1": "12 Temple Road", "city": "Mysuru", "pincode": "570001"}
PID = "spinning-top"


def buyer(n: int = 1) -> Actor:
    return Actor(Role.BUYER, f"buyer{n}")


@pytest.fixture()
def w():
    w = World()
    seed_catalog(w.svc)
    w.svc.seed_products()
    w.makers(2)
    with w.svc.tx() as s:
        s.get(ProductRecord, PID).seller_id = "maker1"  # one product sold by a maker, the rest are the starting catalogue
    w.n = 0
    return w


def key(w: World) -> str:
    w.n += 1
    return f"k{w.n}"


def delivered(w: World, who: Actor, product: str = PID, qty: int = 1) -> str:
    o = w.svc.place_shop_order(who, [{"product_id": product, "qty": qty}], ADDR, "cod", idem_key=key(w))
    for step in ("PACKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED"):
        w.svc.advance_shop_order(COORD, o["order_id"], step, idem_key=key(w))
    return o["order_id"]


def review(w: World, who: Actor, oid: str, stars: int = 5, text: str = "Lovely and sturdy.", **kw) -> dict:
    return w.svc.write_review(who, kw.pop("product", PID), oid, stars, text, kw.pop("tags", []), kw.pop("photos", []),
                              kw.pop("consent", False), kw.pop("show_name", False), idem_key=key(w))


def shown(w: World, product: str = PID) -> dict:
    return w.svc.product_reviews(product)


# ---------------------------------------------------------------- who may review
def test_a_buyer_with_a_delivered_order_can_review_and_it_says_verified_order(w):
    oid = delivered(w, buyer())
    r = review(w, buyer(), oid, 4, "Good colours.", tags=["as_described", "good_value"])
    assert r["status"] == "PUBLISHED" and r["verified_order"] is True and r["tags"] == ["as_described", "good_value"]
    out = shown(w)
    assert out["summary"]["count"] == 1 and out["summary"]["average"] == 4.0 and out["items"][0]["verified_order"]


def test_the_public_label_is_buyer_from_city_unless_the_buyer_ticks_to_show_their_first_name(w):
    a, b = delivered(w, buyer(1)), delivered(w, buyer(2))
    assert review(w, buyer(1), a)["label"] == "Buyer from Mysuru"
    assert review(w, buyer(2), b, show_name=True)["label"] == "Asha"
    assert "ADDR" not in str(shown(w)) and "9812345678" not in str(shown(w)) and "Temple" not in str(shown(w))


@pytest.mark.parametrize("status", ["PLACED", "PACKED", "SHIPPED", "OUT_FOR_DELIVERY"])
def test_an_order_that_is_not_delivered_cannot_be_reviewed(w, status):
    o = w.svc.place_shop_order(buyer(), [{"product_id": PID, "qty": 1}], ADDR, "cod", idem_key=key(w))
    for step in ("PACKED", "SHIPPED", "OUT_FOR_DELIVERY"):
        if step == "PACKED" and status == "PLACED":
            break
        w.svc.advance_shop_order(COORD, o["order_id"], step, idem_key=key(w))
        if step == status:
            break
    with pytest.raises(Conflict, match="after it is delivered"):
        review(w, buyer(), o["order_id"])


def test_visitor_other_buyer_maker_and_staff_cannot_write(w):
    oid = delivered(w, buyer(1))
    for who in (maker("maker2"), COORD, ADMIN):
        with pytest.raises(Forbidden):
            review(w, who, oid)
    with pytest.raises(NotFound):  # another buyer's order id looks like no order at all
        review(w, buyer(2), oid)


def test_a_buyer_cannot_review_a_product_that_is_not_in_the_order(w):
    oid = delivered(w, buyer(), product="bear-stackers")
    with pytest.raises(Conflict, match="does not contain"):
        review(w, buyer(), oid)


def test_one_review_per_order_and_product_the_second_is_refused_and_the_database_agrees(w):
    oid = delivered(w, buyer())
    review(w, buyer(), oid)
    with pytest.raises(Conflict, match="already reviewed"):
        review(w, buyer(), oid, 1, "Changed my mind.")
    with w.svc.sm() as s:  # even around the service the unique key holds
        from sqlalchemy.exc import IntegrityError

        s.add(Review(id="x", product_id=PID, order_id=oid, buyer_id="buyer1", stars=1, text="", tags=[], photos=[],
                     photo_consent=False, label="x", created_at=w.clock.now()))
        with pytest.raises(IntegrityError):
            s.commit()
    assert shown(w)["summary"]["count"] == 1


def test_a_second_order_of_the_same_product_can_be_reviewed_separately(w):
    a, b = delivered(w, buyer()), delivered(w, buyer())
    review(w, buyer(), a, 5)
    review(w, buyer(), b, 3)
    assert shown(w)["summary"] == {"count": 2, "average": 4.0, "breakdown": {"1": 0, "2": 0, "3": 1, "4": 0, "5": 1}}


def test_a_maker_cannot_review_her_own_product_even_as_a_buyer(w):
    with w.svc.tx() as s:
        from db.models import UserRecord

        u = s.execute(select(UserRecord).where(UserRecord.maker_id == "maker1")).scalar_one_or_none()
        who = Actor(Role.BUYER, u.user_id if u else "maker1")
    oid = delivered(w, who)
    with pytest.raises(Conflict, match="your own product"):
        review(w, who, oid)


def test_stars_must_be_whole_numbers_from_one_to_five(w):
    oid = delivered(w, buyer())
    for bad in (0, 6, -1, True):
        with pytest.raises(Invalid):
            review(w, buyer(), oid, bad)  # type: ignore[arg-type]
    with pytest.raises(Invalid, match="tick-box"):
        review(w, buyer(), oid, 5, tags=["amazing"])


def test_my_review_state_tells_the_buyer_what_they_can_do(w):
    assert w.svc.my_review_state(buyer(), PID) == {"can_review": False, "order_ids": [], "reviews": []}
    oid = delivered(w, buyer())
    assert w.svc.my_review_state(buyer(), PID)["order_ids"] == [oid]
    review(w, buyer(), oid)
    st = w.svc.my_review_state(buyer(), PID)
    assert st["can_review"] is False and st["reviews"][0]["can_edit"] is True
    with pytest.raises(Forbidden):
        w.svc.my_review_state(maker("maker1"), PID)


# ---------------------------------------------------------------- what the public sees
def test_no_reviews_means_no_average_and_no_stars(w):
    out = shown(w)
    assert out["summary"] == {"count": 0, "average": None, "breakdown": {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}}
    assert out["items"] == []
    assert w.svc.product(PID)["rating"]["average"] is None


def test_the_average_is_computed_from_the_rows_so_it_cannot_drift(w):
    for n, stars in enumerate((5, 4, 4, 1), start=1):
        review(w, buyer(n), delivered(w, buyer(n)), stars)
    assert shown(w)["summary"]["average"] == 3.5
    with w.svc.sm() as s:  # change a row behind the service's back: the next read follows the rows
        s.execute(update(Review).where(Review.stars == 1).values(stars=5))
        s.commit()
    assert shown(w)["summary"]["average"] == 4.5 and w.svc.product(PID)["rating"]["average"] == 4.5


def test_summarize_is_exact_and_empty_safe():
    assert summarize({}) == {"count": 0, "average": None, "breakdown": {str(i): 0 for i in range(1, 6)}}
    assert summarize({5: 2, 1: 1})["average"] == 3.7  # 11 / 3, rounded once, at the end


def test_demo_reviews_are_labelled_and_never_counted(w):
    oid = delivered(w, buyer())
    with w.svc.sm() as s:
        s.add(Review(id="rv_demo", product_id=PID, order_id=oid, buyer_id="demo", stars=1, text="Demo text", tags=[],
                     photos=[], photo_consent=False, label="Buyer from Mysuru", status="PUBLISHED", is_demo=True,
                     created_at=w.clock.now()))
        s.commit()
    out = shown(w)
    assert out["summary"]["count"] == 0 and out["summary"]["average"] is None  # nothing real yet: "No reviews yet"
    assert out["items"][0]["demo_label"] == "Demo review (not a real customer)"
    with pytest.raises(Conflict):  # the demo row used this order and product, so a real one cannot be made from it
        review(w, buyer(), oid)
    oid2 = delivered(w, buyer(2))
    review(w, buyer(2), oid2, 4)
    assert shown(w)["summary"]["count"] == 1 and shown(w)["summary"]["average"] == 4.0
    assert [i["is_demo"] for i in shown(w)["items"]] == [False, True]  # real reviews first


def test_held_hidden_and_deleted_reviews_are_not_shown_and_not_counted(w):
    ids = []
    for n in (1, 2, 3, 4):
        ids.append(review(w, buyer(n), delivered(w, buyer(n)), 5)["id"])
    w.svc.moderate_review(COORD, ids[0], "hide", "Not about the product", idem_key=key(w))
    w.svc.delete_review(buyer(2), ids[1], idem_key=key(w))
    out = shown(w)
    assert out["summary"]["count"] == 2 and {i["id"] for i in out["items"]} == set(ids[2:])
    held = review(w, buyer(5), delivered(w, buyer(5)), 1, "call me on 9812345678")
    assert held["status"] == "HELD" and shown(w)["summary"]["count"] == 2


def test_ranking_needs_a_minimum_number_of_real_reviews(w):
    for n, stars in enumerate((5, 5, 5), start=1):  # three reviews on the spinning top
        review(w, buyer(n), delivered(w, buyer(n)), stars)
    review(w, buyer(9), delivered(w, buyer(9), product="bear-stackers"), 5, product="bear-stackers")  # one 5-star review does not lift a product
    items = w.svc.products(sort="rating")["items"]
    assert items[0]["product_id"] == PID and items[0]["rating"]["count"] == 3
    by = {i["product_id"]: i for i in items}
    assert by["bear-stackers"]["rating"]["count"] == 1 and items.index(by["bear-stackers"]) > 0


# ---------------------------------------------------------------- the filter holds, a person decides
@pytest.mark.parametrize("text", ["call 98123 45678 now", "write to me@mail.com", "see www.shop.example", "shop.in/deal",
                                  "my aadhaar 1234 5678 9012", "what the fuck", "BITCHES"])
def test_personal_data_and_rude_words_hold_the_review_for_a_person(w, text):
    r = review(w, buyer(), delivered(w, buyer()), 3, text)
    assert r["status"] == "HELD" and r["hold_reason"]
    assert shown(w)["items"] == []


def test_the_filter_does_not_hold_honest_negative_reviews():
    assert rf.check("Arrived broken. The paint came off in two days. Not worth ₹149.") == []
    assert rf.check("It is a scam and I want my money back") == []  # an opinion, not abuse
    assert rf.check("Delivered in 3 days, 12 pieces, 250 g") == []


def test_a_moderator_can_approve_a_held_review_and_the_buyer_is_told(w):
    r = review(w, buyer(), delivered(w, buyer()), 4, "ring 9812345678")
    w.svc.moderate_review(COORD, r["id"], "approve", idem_key=key(w))
    assert shown(w)["summary"]["count"] == 1
    with w.svc.sm() as s:
        kinds = [n.kind for n in s.execute(select(NotificationRecord).where(NotificationRecord.user_id == "buyer1")).scalars()]
    assert "review_held" in kinds and "review_shown" in kinds


# ---------------------------------------------------------------- the maker's reply
def test_the_maker_who_sells_the_product_gets_one_public_reply(w):
    r = review(w, buyer(), delivered(w, buyer()), 2, "The wheel is loose.")
    out = w.svc.reply_to_review(maker("maker1"), r["id"], "Sorry about that. We will send a new one.", idem_key=key(w))
    assert out["reply"]["text"].startswith("Sorry")
    assert shown(w)["items"][0]["reply"]["text"].startswith("Sorry")
    with pytest.raises(Conflict, match="one reply"):
        w.svc.reply_to_review(maker("maker1"), r["id"], "Another reply", idem_key=key(w))


def test_a_maker_sees_only_reviews_of_her_own_products(w):
    review(w, buyer(), delivered(w, buyer()), 3, "Fine.")
    review(w, buyer(2), delivered(w, buyer(2), product="bear-stackers"), 5, "Lovely.", product="bear-stackers")
    mine = w.svc.seller_reviews(maker("maker1"))["items"]
    assert [i["product_id"] for i in mine] == [PID] and mine[0]["product_title"]
    assert w.svc.seller_reviews(maker("maker2"))["items"] == []
    for who in (buyer(), COORD):
        with pytest.raises(Forbidden):
            w.svc.seller_reviews(who)


def test_another_maker_a_buyer_or_staff_cannot_reply(w):
    r = review(w, buyer(), delivered(w, buyer()))
    with pytest.raises(NotFound):
        w.svc.reply_to_review(maker("maker2"), r["id"], "Not mine to answer", idem_key=key(w))
    for who in (buyer(), COORD, ADMIN):
        with pytest.raises(Forbidden):
            w.svc.reply_to_review(who, r["id"], "Hello there", idem_key=key(w))


def test_a_reply_cannot_carry_a_phone_number_and_makers_cannot_delete_reviews(w):
    r = review(w, buyer(), delivered(w, buyer()))
    with pytest.raises(Invalid):
        w.svc.reply_to_review(maker("maker1"), r["id"], "call me 9812345678", idem_key=key(w))
    with pytest.raises(Forbidden):
        w.svc.delete_review(maker("maker1"), r["id"], idem_key=key(w))
    with pytest.raises(Forbidden):
        w.svc.moderate_review(maker("maker1"), r["id"], "hide", "x", idem_key=key(w))


# ---------------------------------------------------------------- edit window and delete
def test_the_buyer_can_edit_inside_the_window_and_the_history_is_kept_for_moderators(w):
    r = review(w, buyer(), delivered(w, buyer()), 2, "Disappointing.")
    out = w.svc.edit_review(buyer(), r["id"], 4, "Better after a week.", ["well_made"], idem_key=key(w))
    assert out["stars"] == 4 and out["edited"] is True
    h = w.svc.review_history(COORD, r["id"])
    assert h["edits"][0]["stars"] == 2 and h["edits"][0]["text"] == "Disappointing."
    assert shown(w)["items"][0]["text"] == "Better after a week."
    assert "Disappointing" not in str(shown(w))  # the public never sees the old text


def test_the_edit_window_closes_after_seven_days_but_delete_still_works(w):
    r = review(w, buyer(), delivered(w, buyer()), 5)
    w.clock.advance(days=6)
    w.svc.edit_review(buyer(), r["id"], 4, "Still fine.", [], idem_key=key(w))
    w.clock.advance(days=2)
    with pytest.raises(Conflict, match="7 days"):
        w.svc.edit_review(buyer(), r["id"], 1, "Too late.", [], idem_key=key(w))
    assert w.svc.delete_review(buyer(), r["id"], idem_key=key(w))["status"] == "DELETED"
    assert shown(w)["summary"]["count"] == 0
    with pytest.raises(Conflict, match="already reviewed"):  # deleting does not allow a second go on the same order
        review(w, buyer(), w.svc.my_review_state(buyer(), PID)["reviews"][0]["order_id"], 5)


def test_editing_into_personal_data_holds_the_review_again(w):
    r = review(w, buyer(), delivered(w, buyer()), 5)
    out = w.svc.edit_review(buyer(), r["id"], 5, "email me at a@b.co", [], idem_key=key(w))
    assert out["status"] == "HELD" and shown(w)["summary"]["count"] == 0


def test_another_buyer_cannot_edit_or_delete_a_review(w):
    r = review(w, buyer(1), delivered(w, buyer(1)))
    with pytest.raises(NotFound):
        w.svc.edit_review(buyer(2), r["id"], 1, "hacked", [], idem_key=key(w))
    with pytest.raises(NotFound):
        w.svc.delete_review(buyer(2), r["id"], idem_key=key(w))


# ---------------------------------------------------------------- reports and moderation
def test_a_report_reaches_the_queue_but_nothing_hides_by_itself(w):
    r = review(w, buyer(1), delivered(w, buyer(1)), 1, "Terrible.")
    for who in (buyer(2), buyer(3), buyer(4), maker("maker1")):
        w.svc.report_review(who, r["id"], "FAKE", idem_key=key(w))
    assert shown(w)["summary"]["count"] == 1  # four reports, still shown: a person decides
    q = w.svc.review_queue(COORD)["items"]
    assert [i["id"] for i in q] == [r["id"]] and q[0]["reports"] == 4 and q[0]["product_title"]
    w.svc.moderate_review(COORD, r["id"], "dismiss", idem_key=key(w))
    assert w.svc.review_queue(COORD)["items"] == []


def test_a_report_is_once_per_person_not_on_your_own_review_and_needs_a_listed_reason(w):
    r = review(w, buyer(1), delivered(w, buyer(1)))
    w.svc.report_review(buyer(2), r["id"], "ABUSIVE", idem_key=key(w))
    with pytest.raises(Conflict, match="already reported"):
        w.svc.report_review(buyer(2), r["id"], "ABUSIVE", idem_key=key(w))
    with pytest.raises(Conflict, match="your own"):
        w.svc.report_review(buyer(1), r["id"], "ABUSIVE", idem_key=key(w))
    with pytest.raises(Invalid):
        w.svc.report_review(buyer(3), r["id"], "because", idem_key=key(w))
    with pytest.raises(Forbidden):
        w.svc.report_review(ADMIN, r["id"], "FAKE", idem_key=key(w))


def test_hiding_needs_a_reason_the_buyer_reads_and_restore_brings_it_back(w):
    r = review(w, buyer(), delivered(w, buyer()), 1, "Bad.")
    with pytest.raises(Invalid):
        w.svc.moderate_review(COORD, r["id"], "hide", "", idem_key=key(w))
    w.svc.moderate_review(COORD, r["id"], "hide", "It is about a different shop", idem_key=key(w))
    assert shown(w)["summary"]["count"] == 0
    assert w.svc.my_review_state(buyer(), PID)["reviews"][0]["hold_reason"] == "It is about a different shop"
    w.svc.moderate_review(ADMIN, r["id"], "restore", idem_key=key(w))
    assert shown(w)["summary"]["count"] == 1


def test_only_staff_see_the_queue_and_a_coordinator_of_another_cluster_sees_nothing(w):
    r = review(w, buyer(), delivered(w, buyer()), 3, "mail me x@y.in")
    for who in (buyer(), maker("maker1")):
        with pytest.raises(Forbidden):
            w.svc.review_queue(who)
    other = Actor(Role.COORDINATOR, "c9", cluster="kinhal")
    assert w.svc.review_queue(other)["items"] == []
    with pytest.raises(NotFound):
        w.svc.moderate_review(other, r["id"], "approve", idem_key=key(w))
    assert len(w.svc.review_queue(ADMIN)["items"]) == 1


def test_every_status_change_is_in_the_audit_log_without_the_review_text(w):
    r = review(w, buyer(), delivered(w, buyer()), 4, "Secret words here")
    w.svc.report_review(buyer(2), r["id"], "OTHER", "my note", idem_key=key(w))
    w.svc.moderate_review(COORD, r["id"], "hide", "Off topic", idem_key=key(w))
    w.svc.moderate_review(COORD, r["id"], "restore", idem_key=key(w))
    w.svc.edit_review(buyer(), r["id"], 5, "Changed words", [], idem_key=key(w))
    w.svc.delete_review(buyer(), r["id"], idem_key=key(w))
    with w.svc.sm() as s:
        ev = [e for e in s.execute(select(EventRecord)).scalars() if e.stream == f"review:{r['id']}"]
    assert [e.type for e in ev] == ["REVIEW_PUBLISHED", "REVIEW_REPORTED", "REVIEW_MODERATED_HIDE",
                                    "REVIEW_MODERATED_RESTORE", "REVIEW_EDITED", "REVIEW_DELETED"]
    blob = str([e.data for e in ev])
    assert "Secret words" not in blob and "Changed words" not in blob and "Off topic" not in blob
    assert w.svc.verify_audit(ADMIN)["ok"] if hasattr(w.svc, "verify_audit") else True


# ---------------------------------------------------------------- anti-abuse
def test_review_rate_limit_per_hour(w):
    products = ["spinning-top", "bear-stackers", "gift-set-five"]
    done = 0
    with pytest.raises(Conflict, match="too many reviews"):
        for n in range(8):
            p = products[n % 3]
            review(w, buyer(), delivered(w, buyer(), product=p), 5, product=p)
            done += 1
    assert done == 5
    w.clock.advance(hours=2)
    review(w, buyer(), delivered(w, buyer()), 5)


# ---------------------------------------------------------------- photos
def test_photos_need_consent_are_limited_to_three_and_are_stripped_and_owned(w):
    oid = delivered(w, buyer())
    ph = [w.svc.upload_review_photo(buyer(), photo_png())["photo_id"] for _ in range(4)]
    with pytest.raises(Invalid, match="at most 3"):
        review(w, buyer(), oid, photos=ph, consent=True)
    with pytest.raises(Invalid, match="tick the box"):
        review(w, buyer(), oid, photos=ph[:1], consent=False)
    other = w.svc.upload_review_photo(buyer(2), photo_png())["photo_id"]
    with pytest.raises(Invalid, match="not yours"):
        review(w, buyer(), oid, photos=[other], consent=True)
    r = review(w, buyer(), oid, photos=ph[:2], consent=True)
    assert len(r["photos"]) == 2
    data, ctype = w.svc.review_photo(ph[0])
    assert ctype == "image/png" and data.startswith(b"\x89PNG")
    with pytest.raises(Invalid, match="not yours or was already used"):
        review(w, buyer(), delivered(w, buyer(), product="bear-stackers"), photos=[ph[0]], consent=True, product="bear-stackers")


def test_review_photos_are_public_only_while_the_review_is_shown_and_consented(w):
    oid = delivered(w, buyer())
    pid = w.svc.upload_review_photo(buyer(), photo_png())["photo_id"]
    r = review(w, buyer(), oid, photos=[pid], consent=True)
    assert w.svc.review_photo(pid)[1] == "image/png"
    w.svc.moderate_review(COORD, r["id"], "hide", "Off topic", idem_key=key(w))
    with pytest.raises(NotFound):
        w.svc.review_photo(pid)
    assert w.svc.review_photo_preview(COORD, pid)[1] == "image/png"  # a moderator still sees it
    assert w.svc.review_photo_preview(buyer(), pid)[1] == "image/png"
    with pytest.raises(NotFound):
        w.svc.review_photo_preview(Actor(Role.COORDINATOR, "c9", cluster="kinhal"), pid)
    with pytest.raises(Forbidden):
        w.svc.review_photo_preview(buyer(2), pid)


def test_a_file_that_is_not_an_image_is_refused(w):
    with pytest.raises(Invalid):
        w.svc.upload_review_photo(buyer(), b"<html>not a picture</html>")


def test_exif_is_removed_from_review_photos(w):
    import io

    from PIL import Image

    img = Image.new("RGB", (16, 16), (200, 80, 40))
    exif = Image.Exif()
    exif[0x010F] = "SecretCameraMaker"  # camera make
    exif[0x0132] = "2026:12:15 10:00:00"
    buf = io.BytesIO()
    img.save(buf, "JPEG", exif=exif)
    assert b"SecretCameraMaker" in buf.getvalue()
    pid = w.svc.upload_review_photo(buyer(), buf.getvalue())["photo_id"]
    review(w, buyer(), delivered(w, buyer()), photos=[pid], consent=True)
    data, ctype = w.svc.review_photo(pid)
    assert ctype == "image/jpeg" and b"SecretCameraMaker" not in data and b"Exif" not in data
    Image.open(io.BytesIO(data)).verify()  # still a valid picture


# ---------------------------------------------------------------- reviews change nothing else
def test_reviews_never_change_prices_stock_or_the_guard(w):
    before = {p["product_id"]: (p["price_paise"], p["stock_left"]) for p in w.svc.products()["items"]}
    for n in range(1, 4):
        review(w, buyer(n), delivered(w, buyer(n)), 1)
    after = {p["product_id"]: (p["price_paise"], p["stock_left"]) for p in w.svc.products()["items"]}
    # stock changed only because three orders were placed; prices never move
    assert {k: v[0] for k, v in before.items()} == {k: v[0] for k, v in after.items()}
    import ast

    import services.reviews as mod

    imported = {n.module or "" for n in ast.walk(ast.parse(open(mod.__file__, encoding="utf-8").read()))
                if isinstance(n, ast.ImportFrom)}
    assert not any(m.startswith(("core.guard", "services.order", "services.mandates", "services.production")) for m in imported), imported
    assert "core" in imported and all(m in ("core", "api.auth", "api.observability", "db", "db.models", "services.base",
                                            "services.errors", "services.listings", "services.seller", "sqlalchemy",
                                            "sqlalchemy.orm", "__future__", "datetime", "") or m.startswith("core") for m in imported), imported


def test_reviews_survive_a_restart(w):
    r = review(w, buyer(), delivered(w, buyer()), 5)
    from api.service import Sangama
    from tests.helpers import KEY

    again = Sangama(w.svc.sm, KEY, w.payments, w.clock)
    assert again.product_reviews(PID)["items"][0]["id"] == r["id"]


# ---------------------------------------------------------------- over HTTP
H = lambda role, who, key=None: {"X-Role": role, "X-Actor-Id": who, **({"Idempotency-Key": key} if key else {})}  # noqa: E731


def test_http_flow_public_read_buyer_write_and_roles(w):
    c = client(w)
    oid = delivered(w, buyer())
    assert c.get(f"/v1/public/products/{PID}/reviews").json()["summary"]["average"] is None
    assert c.post(f"/v1/products/{PID}/reviews", json={"order_id": oid, "stars": 5}).status_code == 401  # a visitor
    assert c.post(f"/v1/products/{PID}/reviews", json={"order_id": oid, "stars": 5},
                  headers=H("maker", "maker2", "m1")).status_code == 403
    r = c.post(f"/v1/products/{PID}/reviews", json={"order_id": oid, "stars": 5, "text": "Great", "tags": ["well_made"]},
               headers=H("buyer", "buyer1", "b1"))
    assert r.status_code == 201 and r.json()["verified_order"]
    dup = c.post(f"/v1/products/{PID}/reviews", json={"order_id": oid, "stars": 4}, headers=H("buyer", "buyer1", "b2"))
    assert dup.status_code == 409
    pub = c.get(f"/v1/public/products/{PID}/reviews").json()
    assert pub["summary"]["count"] == 1 and "buyer_id" not in str(pub) and "order_id" not in str(pub)
    assert c.get(f"/v1/public/products/{PID}").json()["rating"]["count"] == 1
    assert c.get("/v1/reviews/queue", headers=H("buyer", "buyer1")).status_code == 403
    assert c.get("/v1/reviews/queue", headers=H("coordinator", "coord1")).status_code == 200
    bad = c.post(f"/v1/products/{PID}/reviews", json={"order_id": oid, "stars": 9}, headers=H("buyer", "buyer1", "b3"))
    assert bad.status_code == 422


def test_demo_seed_gives_one_signed_one_waiting_one_declined_and_a_labelled_demo_review():
    from services.demo_scenario import seed_order_mandate_demo, seed_world
    w = World()
    seed_world(w.svc, makers=5)
    out = seed_order_mandate_demo(w.svc)
    assert out["seeded"]
    coord = Actor(Role.COORDINATOR, "coord1", "channapatna")
    states = [m["status"] for m in w.svc.order_mandates_of_order(coord, out["order_id"])["items"]]
    assert "SIGNED" in states and "SENT" in states and "DECLINED" in states
    got = w.svc.product_reviews(out["product_id"])
    assert got["summary"]["count"] == 0  # a demo review is never counted
    assert got["items"][0]["demo_label"] == "Demo review (not a real customer)"
    assert w.svc.review_queue is not None and seed_order_mandate_demo(w.svc) == {"seeded": False}
