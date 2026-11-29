"""Craft passport: the public story of an order, with a proof level on every claim.

Proof levels (weakest to strongest):
  maker-stated          she said it (her story); we have not checked it
  ledger-recorded       derived from the signed, hash-chained event log
  photo-checked         the photo gate found no gross mismatch AND a coordinator passed the lot
  credential-verified   backed by a registry reference recorded by an admin (GI, handloom mark)

Consent is checked at READ time: withdrawing story or voice consent removes it
from the page immediately. Only first names are shown, and only with consent.
"""

from __future__ import annotations

import html
import secrets
from datetime import datetime

from sqlalchemy import select

from api.auth import Actor, Forbidden, require, require_self
from db import eventstore
from db.models import CraftRecord, DesignRecord, MakerRecord, MediaRecord, PassportRecord, QualityCheckRecord
from services.base import new_id
from services.errors import Conflict, Invalid, NotFound

ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"  # no look-alikes, for printed QR labels


def set_story(svc, storage, actor: Actor, maker_id: str, text: str | None = None, audio: bytes | None = None) -> dict:
    """Her story, in her words. Shown only if she consented (story_public / voice_public)."""
    require_self(actor, maker_id)
    if actor.role.value not in ("maker", "system"):
        raise Forbidden("only the maker records her own story")
    if text is not None and len(text) > 2000:
        raise Invalid("story must be at most 2000 characters")
    if audio is not None and len(audio) > 2_000_000:
        raise Invalid("voice clip must be at most 2 MB")
    with svc.tx() as s:
        for old in s.execute(select(MediaRecord).where(MediaRecord.owner_maker_id == maker_id,
                                                       MediaRecord.kind == "voice",
                                                       MediaRecord.deleted_at.is_(None))).scalars():
            old.deleted_at = svc.clock.now()
        mid = new_id("med")
        key = f"voice/{maker_id}/{mid}.audio"
        if audio:
            storage.put(key, audio, "audio/ogg")
        s.add(MediaRecord(media_id=mid, owner_maker_id=maker_id, kind="voice", storage_key=key if audio else "",
                          consent_item="voice_public", transcript=text, created_at=svc.clock.now()))
        return {"media_id": mid, "visible_if_consented": True}


def create_passport(svc, actor: Actor, order_id: str) -> dict:
    require(actor, "passport.create")
    with svc.tx() as s:
        v = svc.order(s, order_id)
        if v.state.value not in ("IN_PRODUCTION", "QUALITY_CHECK", "SETTLED"):
            raise Conflict("a passport is issued once production has started")
        existing = s.execute(select(PassportRecord).where(PassportRecord.order_id == order_id)).scalar_one_or_none()
        if existing:
            return {"passport_id": existing.passport_id}
        pid = "".join(secrets.choice(ALPHABET) for _ in range(10))
        s.add(PassportRecord(passport_id=pid, order_id=order_id, design_class=v.design_class,
                             created_at=svc.clock.now()))
        return {"passport_id": pid}


def passport(svc, passport_id: str) -> dict:
    """Public view. No maker IDs, phones, floors, pay or buyer identity."""
    with svc.tx() as s:
        p = s.get(PassportRecord, passport_id)
        if p is None:
            raise NotFound("passport not found")
        v = svc.order(s, p.order_id)
        d = s.get(DesignRecord, p.design_class)
        craft = s.get(CraftRecord, d.craft_id) if d else None
        events = eventstore.read_stream(s, f"order:{p.order_id}")
        makers = v.active_makers()
        alias = {m: f"Maker {i + 1}" for i, m in enumerate(makers)}  # stable public pseudonyms
        claims: list[dict] = [
            {"claim": f"Made by {len(makers)} makers working together", "proof": "ledger-recorded"},
            {"claim": f"Design: {d.name if d else p.design_class}", "proof": "ledger-recorded"},
        ]
        if d:
            claims.append({"claim": f"From the {d.cluster_id} cluster", "proof": "ledger-recorded"})
        for lab in svc.labels_for(s, p.design_class):
            claims.append({"claim": lab["label"], "proof": "credential-verified", "registry_ref": lab["registry_ref"]})
        stages: list[dict] = []
        seen: set[tuple[str, str]] = set()
        for e in events:
            if e.type == "CHECKIN" and e.data["maker_id"] in alias:
                for stage, q in e.data["stages"].items():
                    k = (e.data["maker_id"], stage)
                    if q and k not in seen:
                        seen.add(k)
                        stages.append({"maker": alias[e.data["maker_id"]], "stage": stage,
                                       "first_reported": e.at[:10], "proof": "ledger-recorded"})
        passed = {c.maker_id for c in s.execute(select(QualityCheckRecord).where(
            QualityCheckRecord.order_id == p.order_id, QualityCheckRecord.status == "DECIDED")).scalars()
            if not c.flags}
        for m in makers:
            if v.qc.get(m) == "PASS" and m in passed:
                claims.append({"claim": f"{alias[m]}'s pieces matched the approved reference in a photo check",
                               "proof": "photo-checked"})
        people = []
        for m in makers:
            mk = s.get(MakerRecord, m)
            if mk is None or mk.erased_at:
                continue
            story = s.execute(select(MediaRecord).where(MediaRecord.owner_maker_id == m, MediaRecord.kind == "voice",
                                                        MediaRecord.deleted_at.is_(None))
                              .order_by(MediaRecord.created_at.desc()).limit(1)).scalar_one_or_none()
            entry: dict = {"maker": alias[m]}
            if svc.has_consent(s, m, "story_public"):
                entry["first_name"] = (mk.display_name or "").split(" ")[0] or None
                if story and story.transcript:
                    entry["story"] = story.transcript
                    entry["story_proof"] = "maker-stated"
            if story and story.storage_key and svc.has_consent(s, m, "voice_public"):
                entry["voice_clip"] = f"/p/{passport_id}/voice/{alias[m].split()[-1]}"
                entry["subtitles"] = story.transcript if svc.has_consent(s, m, "story_public") else None
            people.append(entry)
        return {"passport_id": passport_id, "craft": craft.name if craft else None,
                "state": v.state.value, "issued": p.created_at.date().isoformat(), "claims": claims,
                "stages": stages, "makers": people,
                "proof_levels": ["maker-stated", "ledger-recorded", "photo-checked", "credential-verified"],
                "audit": {"events": len(events), "chain_head": events[-1].hash[:16] if events else None}}


def voice_clip(svc, storage, passport_id: str, n: int) -> bytes:
    with svc.tx() as s:
        p = s.get(PassportRecord, passport_id)
        if p is None:
            raise NotFound("passport not found")
        makers = svc.order(s, p.order_id).active_makers()
        if not 1 <= n <= len(makers):
            raise NotFound("clip not found")
        m = makers[n - 1]
        if not svc.has_consent(s, m, "voice_public"):
            raise NotFound("clip not found")  # consent withdrawn: gone, without saying why
        story = s.execute(select(MediaRecord).where(MediaRecord.owner_maker_id == m, MediaRecord.kind == "voice",
                                                    MediaRecord.deleted_at.is_(None))
                          .order_by(MediaRecord.created_at.desc()).limit(1)).scalar_one_or_none()
        if story is None or not story.storage_key:
            raise NotFound("clip not found")
        return storage.get(story.storage_key)


def render_html(doc: dict, base_url: str) -> str:
    """Server-rendered, no JavaScript, ~3 KB: opens on any phone browser over 2G."""
    e = html.escape
    claims = "".join(f"<li>{e(c['claim'])} <small class=p>{e(c['proof'])}</small></li>" for c in doc["claims"])
    stages = "".join(f"<li>{e(x['maker'])}: {e(x['stage'])} ({e(x['first_reported'])})</li>" for x in doc["stages"])
    people = ""
    for m in doc["makers"]:
        name = e(m.get("first_name") or m["maker"])
        story = f"<p>{e(m['story'])} <small class=p>maker-stated</small></p>" if m.get("story") else ""
        audio = (f'<audio controls preload=none src="{e(m["voice_clip"])}"></audio>' if m.get("voice_clip") else "")
        people += f"<section><h3>{name}</h3>{story}{audio}</section>"
    return f"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Craft passport {e(doc['passport_id'])}</title><style>body{{font:16px/1.5 system-ui,sans-serif;margin:0 auto;max-width:40rem;padding:1rem;background:#FFF4EF;color:#2B2A7E}}h1{{color:#A13E26}}.p{{background:#2B2A7E;color:#fff;border-radius:4px;padding:0 .3rem;font-size:.75rem}}section{{border-top:1px solid #A13E2633;padding:.5rem 0}}</style></head>
<body><h1>Craft passport</h1><p>{e(doc.get('craft') or '')} &middot; issued {e(doc['issued'])}</p>
<h2>What we can show</h2><ul>{claims}</ul><h2>How it was made</h2><ul>{stages or '<li>No stages reported yet</li>'}</ul>
<h2>The makers</h2>{people}<p><small>Every claim shows how it is known. Audit chain head {e(str(doc['audit']['chain_head']))}.
Verify at {e(base_url)}/p/{e(doc['passport_id'])}.json</small></p></body></html>"""


def qr_svg(url: str) -> str:
    import io

    import segno

    buf = io.BytesIO()
    segno.make(url, error="m").save(buf, kind="svg", scale=4, dark="#2B2A7E", light="#FFF4EF", xmldecl=False)
    return buf.getvalue().decode()


__all__ = ["datetime"]
