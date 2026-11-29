"""Step 5: quality gate (CIEDE2000 + OpenCV, flags only) and the craft passport (consent at read time)."""

import cv2
import numpy as np
import pytest

from api.auth import Forbidden
from quality.ciede2000 import delta_e_2000
from quality.gate import analyse_image
from tests.helpers import ADMIN, COORD, World, client, maker

# Sharma, Wu & Dalal (2005) CIEDE2000 test data (pairs 1, 2, 3, 7, 17, 25, 26).
SHARMA = [
    ((50.0, 2.6772, -79.7751), (50.0, 0.0, -82.7485), 2.0425),
    ((50.0, 3.1571, -77.2803), (50.0, 0.0, -82.7485), 2.8615),
    ((50.0, 2.8361, -74.0200), (50.0, 0.0, -82.7485), 3.4412),
    ((50.0, 0.0, 0.0), (50.0, -1.0, 2.0), 2.3669),
    ((50.0, 2.5, 0.0), (73.0, 25.0, -18.0), 27.1492),
    ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644),
    ((63.0109, -31.0961, -5.8663), (62.8187, -29.7946, -4.0864), 1.2630),
]


@pytest.mark.parametrize("a,b,expected", SHARMA)
def test_ciede2000_matches_published_values(a, b, expected):
    assert float(delta_e_2000(a, b)) == pytest.approx(expected, abs=1e-4)
    assert float(delta_e_2000(b, a)) == pytest.approx(expected, abs=1e-4)  # symmetric


def photo(left=(40, 40, 200), right=(40, 40, 200), r_left=60, r_right=60, two=True) -> bytes:
    img = np.full((360, 520, 3), 245, np.uint8)  # plain light background
    cv2.circle(img, (140, 180), r_left, left, -1)
    if two:
        cv2.circle(img, (380, 180), r_right, right, -1)
    ok, buf = cv2.imencode(".png", img)
    return buf.tobytes()


def test_matching_pieces_raise_no_flags():
    r = analyse_image(photo())
    assert r.ok_to_review and r.flags == [] and r.metrics["delta_e_2000"] < 2


def test_colour_mismatch_flagged():
    r = analyse_image(photo(right=(200, 60, 30)))  # red vs blue lacquer (BGR)
    assert any("colour" in f for f in r.flags)


def test_size_mismatch_flagged():
    r = analyse_image(photo(r_right=95))
    assert any("size" in f for f in r.flags) and r.metrics["height_ratio"] > 1.15


def test_one_piece_asks_for_retake():
    r = analyse_image(photo(two=False))
    assert not r.ok_to_review and "two pieces" in r.flags[0]


def test_garbage_bytes_handled():
    assert not analyse_image(b"not an image").ok_to_review


def _production_world(photo_consent=True):
    w = World()
    for i in range(1, 6):
        w.svc.register_maker(COORD, f"maker{i}", f"Kamala{i} Bai", "channapatna",
                             consents={"mandate": True, "photo": photo_consent, "story_public": True,
                                       "voice_public": True}, idem_key=f"r{i}")
        w.sign(f"maker{i}")
    oid = w.order()
    w.quoted_and_approved(oid)
    w.svc.start_production(COORD, oid, idem_key="sp")
    return w, oid


def test_photo_upload_analysed_in_background_and_coordinator_decides():
    w, oid = _production_world()
    c = client(w)
    r = c.post(f"/v1/orders/{oid}/makers/maker1/photos", content=photo(right=(200, 60, 30)),
               headers={"X-Role": "maker", "X-Actor-Id": "maker1", "Content-Type": "image/png"})
    assert r.status_code == 202
    q = c.get("/v1/quality/queue", headers={"X-Role": "coordinator", "X-Actor-Id": "c1"}).json()["items"]
    assert q[0]["status"] == "PENDING_REVIEW" and any("colour" in f for f in q[0]["flags"])
    assert w.board(oid)["state"] == "IN_PRODUCTION"  # a flag never rejects anything by itself
    w.finish(oid)
    w.svc.start_qc(COORD, oid, idem_key="qc")
    w.svc.qc_result(COORD, oid, "maker1", "PASS", "colour is within the lacquer batch range", q[0]["check_id"],
                    idem_key="d1")
    assert c.get("/v1/quality/queue", headers={"X-Role": "coordinator", "X-Actor-Id": "c1"}).json()["items"] == []


def test_photo_needs_consent_and_real_image():
    w, oid = _production_world(photo_consent=False)
    c = client(w)
    r = c.post(f"/v1/orders/{oid}/makers/maker1/photos", content=photo(),
               headers={"X-Role": "maker", "X-Actor-Id": "maker1"})
    assert r.status_code == 403
    w.svc.set_consent(maker("maker1"), "maker1", "photo", True, "ivr", idem_key="pc")
    r = c.post(f"/v1/orders/{oid}/makers/maker1/photos", content=b"<script>",
               headers={"X-Role": "maker", "X-Actor-Id": "maker1"})
    assert r.status_code == 422


def test_passport_shows_proof_levels_and_respects_consent():
    w, oid = _production_world()
    c = client(w)
    from passport.service import set_story

    set_story(w.svc, w.svc.adapters.storage if hasattr(w.svc, "adapters") else c.app.state.svc.adapters.storage,
              maker("maker1"), "maker1", text="I learnt lacquer work from my mother.", audio=b"OGGclip")
    w.svc.checkin(maker("maker1"), oid, "maker1", {"turning": 60}, idem_key="ci")
    pid = c.post(f"/v1/orders/{oid}/passport", headers={"X-Role": "coordinator", "X-Actor-Id": "c1"}).json()["passport_id"]
    doc = c.get(f"/p/{pid}.json").json()  # public: no auth
    assert {"claim": "Made by 5 makers working together", "proof": "ledger-recorded"} in doc["claims"]
    assert not any(cl["proof"] == "credential-verified" for cl in doc["claims"])  # no credential, no GI label
    m1 = [m for m in doc["makers"] if m.get("story")][0]
    assert m1["first_name"] == "Kamala1" and m1["story_proof"] == "maker-stated" and m1["voice_clip"]
    assert doc["stages"][0]["stage"] == "turning" and "maker1" not in str(doc)
    assert c.get(m1["voice_clip"]).content == b"OGGclip"
    html = c.get(f"/p/{pid}").text
    assert "lacquer work" in html and len(html.encode()) < 8000
    assert c.get(f"/p/{pid}/qr.svg").headers["content-type"].startswith("image/svg")
    # Withdraw consent: story and voice disappear immediately.
    w.svc.set_consent(maker("maker1"), "maker1", "story_public", False, "ivr", idem_key="w1")
    w.svc.set_consent(maker("maker1"), "maker1", "voice_public", False, "ivr", idem_key="w2")
    doc2 = c.get(f"/p/{pid}.json").json()
    mine = [m for m in doc2["makers"] if m["maker"] == m1["maker"]][0]
    assert set(mine) == {"maker"}  # her name, story and voice are gone; others who consented still show
    assert c.get(m1["voice_clip"]).status_code == 404


def test_passport_credential_label():
    w, oid = _production_world()
    from db.seed import seed_catalog

    seed_catalog(w.svc)
    w.svc.add_credential(ADMIN, "design", "channapatna-rattle-v1", "GI", "TEST-REF-123 (synthetic)")
    c = client(w)
    pid = c.post(f"/v1/orders/{oid}/passport", headers={"X-Role": "coordinator", "X-Actor-Id": "c1"}).json()["passport_id"]
    claims = c.get(f"/p/{pid}.json").json()["claims"]
    assert {"claim": "GI", "proof": "credential-verified", "registry_ref": "TEST-REF-123 (synthetic)"} in claims


def test_only_maker_sets_her_story():
    w, _ = _production_world()
    from passport.service import set_story

    with pytest.raises(Forbidden):
        set_story(w.svc, None, COORD, "maker1", text="made up story")
