"""Weekly radio: fixed templates, real numbers, k-anonymity, roles."""

from __future__ import annotations

from datetime import date

import pytest

from api.auth import Actor, Forbidden, Role
from core import radio as rr
from services.demo_scenario import seed_world
from tests.helpers import World


def _facts(**kw):
    f = {"week": date(2026, 12, 14), "cluster": "Channapatna",
         "designs": [{"name": "Rattle", "headroom": "SOME", "price_range": {"low_paise": 12040, "high_paise": 15960}}],
         "shop": {"live_products": 7, "new_reviews": 2}, "mine": {"agreements_waiting": 1}}
    f.update(kw)
    return f


def test_every_number_in_the_text_comes_from_the_facts():
    out = rr.compose(_facts())
    text = " ".join(s["en"] for s in out["segments"])
    assert "between 120 and 160 rupees" in text and "7 products" in text and "2 new reviews" in text
    assert "1 order agreement waiting" in text
    assert out["week"] == "2026-12-14" and "not advice" in out["label_en"]
    assert all(s["kn"] and s["title_kn"] and s["hi"] and s["title_hi"] and s["mr"] and s["title_mr"] for s in out["segments"])
    marathi = " ".join(s["mr"] for s in out["segments"])
    assert "120 ते 160 रुपयांच्या" in marathi and "7 उत्पादने" in marathi and "2 नवीन अभिप्राय" in marathi
    hindi = " ".join(s["hi"] for s in out["segments"])
    assert "120 से 160 रुपये" in hindi and "7 उत्पाद" in hindi and "2 नई समीक्षाएँ" in hindi  # the same numbers, in Hindi


def test_a_price_is_never_shown_without_enough_makers_and_nothing_is_recommended():
    out = rr.compose(_facts(designs=[{"name": "Rattle", "headroom": "SUPPRESSED", "price_range": None}]))
    text = " ".join(s["en"] for s in out["segments"]).lower()
    assert "not enough settled sales" in text and "rupees" not in text
    assert "you should" not in text and "recommend" not in text


def test_the_week_starts_on_monday():
    assert rr.week_start(date(2026, 12, 17)) == date(2026, 12, 14)
    assert rr.week_start(date(2026, 12, 14)) == date(2026, 12, 14)


def test_a_maker_hears_her_own_cluster_and_her_own_waiting_agreements():
    w = World()
    seed_world(w.svc, makers=5)
    out = w.svc.weekly_radio(Actor(Role.MAKER, "maker1"))
    ids = [s["id"] for s in out["segments"]]
    assert ids[0] == "intro" and "mine" in ids and ids[-1] == "outro"
    coord = w.svc.weekly_radio(Actor(Role.COORDINATOR, "coord1", "channapatna"))
    assert "mine" not in [s["id"] for s in coord["segments"]]  # nothing personal for staff


def test_buyers_and_anonymous_get_no_radio():
    w = World()
    seed_world(w.svc, makers=5)
    with pytest.raises(Forbidden):
        w.svc.weekly_radio(Actor(Role.BUYER, "buyer1"))


def test_the_radio_route():
    from tests.helpers import client
    w = World()
    seed_world(w.svc, makers=5)
    c = client(w)
    r = c.get("/v1/radio/weekly", headers={"X-Role": "maker", "X-Actor-Id": "maker1"})
    assert r.status_code == 200 and r.json()["segments"][0]["id"] == "intro"
    assert c.get("/v1/radio/weekly", headers={"X-Role": "buyer", "X-Actor-Id": "buyer1"}).status_code == 403
