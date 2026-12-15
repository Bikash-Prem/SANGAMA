"""Product reviews: verified-order reviews with a maker reply, an edit window, reports and moderation.

Rules held in fixed code (nothing here is AI):
  * Only the buyer of a DELIVERED shop order that contains the product can review it, once per order and product.
  * The average and the star breakdown are computed from the rows on every read. Nothing is stored, so nothing drifts.
    Hidden, held, deleted and demo reviews are never counted.
  * Reviews never touch prices, stock, capacity or the order guard (this module imports none of them).
  * A buyer's name is not shown unless they tick it: the default label is "Buyer from <city>".
"""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.auth import Actor, Role, require
from api.observability import current_trace_id
from core import review_filter as rf
from db import eventstore
from db.models import ProductRecord, Review, ReviewEdit, ReviewPhoto, ReviewReport, ShopOrderRecord, UserRecord
from services.base import ServiceBase, new_id
from services.errors import Conflict, Invalid, NotFound
from services.listings import MAX_PHOTO_BYTES, strip_metadata
from services.seller import sniff_photo

PUBLIC_PHOTO_BASE = "/v1/public/review-photos/"
REVIEWS_PER_HOUR = 5
REPORTS_PER_HOUR = 10
PHOTOS_PER_HOUR = 10
DEMO_LABEL = "Demo review (not a real customer)"
DEMO_LABEL_KN = "ಡೆಮೊ ವಿಮರ್ಶೆ (ನಿಜವಾದ ಗ್ರಾಹಕರದ್ದಲ್ಲ)"


def summarize(counts: dict[int, int]) -> dict:
    """The one place an average is made: from whole-number counts, at read time. No reviews means no average."""
    n = sum(counts.values())
    if n == 0:
        return {"count": 0, "average": None, "breakdown": {str(i): 0 for i in range(1, 6)}}
    total = sum(stars * c for stars, c in counts.items())
    return {"count": n, "average": round(total / n, 1), "breakdown": {str(i): counts.get(i, 0) for i in range(1, 6)}}


class ReviewsMixin(ServiceBase):
    review_edit_window = timedelta(days=7)  # settable; the app sets it from SANGAMA_REVIEW_EDIT_DAYS

    # ------------------------------------------------------------------ helpers
    def _r_audit(self, s: Session, rv: Review, type_: str, who: str, extra: dict | None = None) -> None:
        # The audit log holds ids and statuses, never what the buyer wrote.
        eventstore.append(s, f"review:{rv.id}", type_, {"product_id": rv.product_id, "order_id": rv.order_id,
                                                        "status": rv.status, **(extra or {})},
                          who, self.clock.now(), current_trace_id())
        s.info["wrote"] = True

    def _r_limit(self, s: Session, model, col, owner: str, per_hour: int, what: str) -> None:
        since = self.clock.now() - timedelta(hours=1)
        n = s.execute(select(func.count()).select_from(model).where(col == owner, model.created_at > since)).scalar_one()
        if n >= per_hour:
            raise Conflict(f"too many {what} in the last hour; wait a little")

    def _counts(self, s: Session, product_ids: list[str]) -> dict[str, dict[int, int]]:
        out: dict[str, dict[int, int]] = {p: {} for p in product_ids}
        if not product_ids:
            return out
        rows = s.execute(select(Review.product_id, Review.stars, func.count()).where(
            Review.product_id.in_(product_ids), Review.status == "PUBLISHED", Review.is_demo.is_(False))
            .group_by(Review.product_id, Review.stars)).all()
        for pid, stars, n in rows:
            out[pid][stars] = n
        return out

    def rating_summaries(self, s: Session, product_ids: list[str]) -> dict[str, dict]:
        return {p: summarize(c) for p, c in self._counts(s, product_ids).items()}

    def _product(self, s: Session, product_id: str) -> ProductRecord:
        p = s.get(ProductRecord, product_id)
        if p is None or not p.active:
            raise NotFound("no such product")
        return p

    def _seller_user(self, s: Session, p: ProductRecord) -> str | None:
        if not p.seller_id:
            return None
        u = s.execute(select(UserRecord).where(UserRecord.maker_id == p.seller_id)).scalar_one_or_none()
        return u.user_id if u else p.seller_id

    def _review_scope(self, actor: Actor, p: ProductRecord) -> None:
        if actor.role is Role.COORDINATOR and actor.cluster and p.cluster_id != actor.cluster:
            raise NotFound("no such review")  # another cluster's reviews are not theirs to moderate

    def _view(self, s: Session, rv: Review, *, mine: bool = False, staff: bool = False) -> dict:
        out = {"id": rv.id, "product_id": rv.product_id, "stars": rv.stars, "text": rv.text, "tags": list(rv.tags),
               "photos": [PUBLIC_PHOTO_BASE + p for p in rv.photos] if rv.photo_consent else [],
               "label": rv.label, "verified_order": True, "created_at": rv.created_at.isoformat(),
               "edited": rv.edited_at is not None,
               "reply": ({"text": rv.reply_text, "at": rv.replied_at.isoformat()} if rv.reply_text else None),
               "is_demo": rv.is_demo, "demo_label": DEMO_LABEL if rv.is_demo else "",
               "demo_label_kn": DEMO_LABEL_KN if rv.is_demo else ""}
        if mine or staff:
            out.update({"status": rv.status, "hold_reason": rv.hold_reason, "order_id": rv.order_id,
                        "can_edit": self._can_edit(rv), "edit_until": (rv.created_at + self.review_edit_window).isoformat()})
        if staff:
            out["photos"] = [PUBLIC_PHOTO_BASE + p for p in rv.photos]
            out["photo_consent"] = rv.photo_consent
            out["reports"] = s.execute(select(func.count()).select_from(ReviewReport).where(
                ReviewReport.review_id == rv.id, ReviewReport.resolved.is_(False))).scalar_one()
            out["edits"] = s.execute(select(func.count()).select_from(ReviewEdit).where(ReviewEdit.review_id == rv.id)).scalar_one()
        return out

    def _can_edit(self, rv: Review) -> bool:
        return rv.status in ("PUBLISHED", "HELD") and not rv.is_demo and self.clock.now() <= rv.created_at + self.review_edit_window

    def _clean_tags(self, tags: list[str]) -> list[str]:
        bad = [t for t in tags if t not in rf.TAGS]
        if bad:
            raise Invalid("unknown tick-box: " + ", ".join(bad))
        return sorted(set(tags), key=rf.TAGS.index)

    def _clean_text(self, text: str) -> str:
        text = (text or "").strip()
        if len(text) > rf.MAX_TEXT:
            raise Invalid(f"a review can have at most {rf.MAX_TEXT} characters")
        return text

    # ------------------------------------------------------------------ reading (public)
    def product_reviews(self, product_id: str, limit: int = 20, offset: int = 0) -> dict:
        with self.tx() as s:
            self._product(s, product_id)
            summary = self.rating_summaries(s, [product_id])[product_id]
            rows = s.execute(select(Review).where(Review.product_id == product_id, Review.status == "PUBLISHED")
                             .order_by(Review.is_demo, Review.created_at.desc(), Review.id)
                             .limit(max(1, min(limit, 50))).offset(max(0, offset))).scalars()
            return {"product_id": product_id, "summary": summary, "min_to_rank": rf.MIN_TO_RANK,
                    "items": [self._view(s, r) for r in rows]}

    def review_photo(self, photo_id: str) -> tuple[bytes, str]:
        """Public only while its review is published and the buyer ticked consent."""
        with self.tx() as s:
            ph = s.get(ReviewPhoto, photo_id)
            rv = s.get(Review, ph.review_id) if ph and ph.review_id else None
            if ph is None or rv is None or rv.status != "PUBLISHED" or not rv.photo_consent:
                raise NotFound("no such photo")
            return ph.data, ph.content_type

    def review_photo_preview(self, actor: Actor, photo_id: str) -> tuple[bytes, str]:
        """Not public: the buyer who uploaded it, or a moderator of the product's cluster."""
        with self.tx() as s:
            ph = s.get(ReviewPhoto, photo_id)
            if ph is None:
                raise NotFound("no such photo")
            if actor.role is Role.BUYER and ph.owner == actor.actor_id:
                return ph.data, ph.content_type
            require(actor, "review.moderate")
            rv = s.get(Review, ph.review_id) if ph.review_id else None
            if rv is None:
                raise NotFound("no such photo")
            self._review_scope(actor, s.get(ProductRecord, rv.product_id))
            return ph.data, ph.content_type

    # ------------------------------------------------------------------ the buyer
    def my_review_state(self, actor: Actor, product_id: str) -> dict:
        """What the buyer may do on this product page: which delivered orders can still review it, and their reviews."""
        require(actor, "review.write")
        with self.tx() as s:
            self._product(s, product_id)
            orders = s.execute(select(ShopOrderRecord).where(
                ShopOrderRecord.buyer_id == actor.actor_id, ShopOrderRecord.status == "DELIVERED")).scalars()
            mine = {r.order_id: r for r in s.execute(select(Review).where(
                Review.buyer_id == actor.actor_id, Review.product_id == product_id)).scalars()}
            eligible = [o.order_id for o in orders if any(i.get("product_id") == product_id for i in o.items)
                        and o.order_id not in mine]
            return {"can_review": bool(eligible), "order_ids": eligible,
                    "reviews": [self._view(s, r, mine=True) for r in mine.values()]}

    def upload_review_photo(self, actor: Actor, data: bytes) -> dict:
        require(actor, "review.write")
        with self.tx() as s:
            if not data:
                raise Invalid("the photo is empty")
            if len(data) > MAX_PHOTO_BYTES:
                raise Invalid("the photo is larger than 2 MB")
            ctype = sniff_photo(data)
            clean = strip_metadata(data, ctype)  # GPS, camera and time removed; also proves it is a real image
            self._r_limit(s, ReviewPhoto, ReviewPhoto.owner, actor.actor_id, PHOTOS_PER_HOUR, "photos")
            pid = new_id("rph")
            s.add(ReviewPhoto(photo_id=pid, owner=actor.actor_id, review_id=None, content_type=ctype, data=clean,
                              created_at=self.clock.now()))
            s.info["wrote"] = True
            return {"photo_id": pid}

    def write_review(self, actor: Actor, product_id: str, order_id: str, stars: int, text: str, tags: list[str],
                     photo_ids: list[str], photo_consent: bool, show_name: bool, idem_key: str | None = None) -> dict:
        require(actor, "review.write")
        text = self._clean_text(text)
        tags = self._clean_tags(tags)
        if not isinstance(stars, int) or isinstance(stars, bool) or not 1 <= stars <= 5:
            raise Invalid("stars must be a whole number from 1 to 5")
        if len(set(photo_ids)) != len(photo_ids) or len(photo_ids) > rf.MAX_PHOTOS:
            raise Invalid(f"at most {rf.MAX_PHOTOS} different photos")
        if photo_ids and not photo_consent:
            raise Invalid("tick the box to say we may show your photos, or remove them")

        def fn(s: Session) -> dict:
            p = self._product(s, product_id)
            o = s.get(ShopOrderRecord, order_id)
            if o is None or o.buyer_id != actor.actor_id:
                raise NotFound("no such order")  # another buyer's order id must not confirm it exists
            if o.status != "DELIVERED":
                raise Conflict("you can review a product after it is delivered")
            if not any(i.get("product_id") == product_id for i in o.items):
                raise Conflict("this order does not contain that product")
            if self._seller_user(s, p) == actor.actor_id:
                raise Conflict("you cannot review your own product")
            if s.execute(select(Review.id).where(Review.order_id == order_id, Review.product_id == product_id)).first():
                raise Conflict("you already reviewed this product from this order")
            self._r_limit(s, Review, Review.buyer_id, actor.actor_id, REVIEWS_PER_HOUR, "reviews")
            photos: list[ReviewPhoto] = []
            for pid in photo_ids:
                ph = s.get(ReviewPhoto, pid)
                if ph is None or ph.owner != actor.actor_id or ph.review_id is not None:
                    raise Invalid("a photo is not yours or was already used")
                photos.append(ph)
            import json

            addr = json.loads(o.address)
            first = (addr.get("name") or "").split(" ")[0].strip()
            label = first if (show_name and first) else f"Buyer from {addr.get('city', '').strip() or 'India'}"
            flags = rf.check(text)
            now = self.clock.now()
            rv = Review(id=new_id("rv"), product_id=product_id, order_id=order_id, buyer_id=actor.actor_id, stars=stars,
                        text=text, tags=tags, photos=list(photo_ids), photo_consent=bool(photo_ids) and photo_consent,
                        label=label[:80], status="HELD" if flags else "PUBLISHED",
                        hold_reason=" ".join(rf.REASONS[f] for f in flags)[:160], is_demo=False, created_at=now)
            s.add(rv)
            s.flush()
            for ph in photos:
                ph.review_id = rv.id
            self._r_audit(s, rv, "REVIEW_HELD" if flags else "REVIEW_PUBLISHED", actor.label, {"flags": flags, "stars": stars})
            if flags:
                self.notify(s, actor.actor_id, "review_held",  # type: ignore[attr-defined]
                            "Your review is being read by a person before it is shown.", f"/item/{product_id}")
                self._notify_staff(s, p.cluster_id, "review_held", f"A review of {p.title} needs a look.", "/coordinator/reviews")  # type: ignore[attr-defined]
            seller = self._seller_user(s, p)
            if seller and not flags:
                self.notify(s, seller, "review_new", f"A new review of {p.title}.", f"/item/{product_id}")  # type: ignore[attr-defined]
            return self._view(s, rv, mine=True)

        return self.run(actor, "review.write", idem_key,
                        {"p": product_id, "o": order_id, "s": stars, "t": text, "g": tags, "ph": photo_ids,
                         "c": photo_consent, "n": show_name}, fn)

    def _my_review(self, s: Session, actor: Actor, review_id: str) -> Review:
        rv = s.get(Review, review_id)
        if rv is None or rv.buyer_id != actor.actor_id:
            raise NotFound("no such review")
        return rv

    def edit_review(self, actor: Actor, review_id: str, stars: int, text: str, tags: list[str],
                    idem_key: str | None = None) -> dict:
        require(actor, "review.write")
        text = self._clean_text(text)
        tags = self._clean_tags(tags)
        if not isinstance(stars, int) or isinstance(stars, bool) or not 1 <= stars <= 5:
            raise Invalid("stars must be a whole number from 1 to 5")

        def fn(s: Session) -> dict:
            rv = self._my_review(s, actor, review_id)
            if not self._can_edit(rv):
                raise Conflict(f"a review can be changed for {self.review_edit_window.days} days after it is written")
            s.add(ReviewEdit(review_id=rv.id, stars=rv.stars, text=rv.text, tags=list(rv.tags), edited_at=self.clock.now()))
            rv.stars, rv.text, rv.tags, rv.edited_at = stars, text, tags, self.clock.now()
            flags = rf.check(text)
            if flags and rv.status == "PUBLISHED":
                rv.status, rv.hold_reason = "HELD", " ".join(rf.REASONS[f] for f in flags)[:160]
                p = s.get(ProductRecord, rv.product_id)
                self._notify_staff(s, p.cluster_id, "review_held", f"An edited review of {p.title} needs a look.", "/coordinator/reviews")  # type: ignore[attr-defined]
            self._r_audit(s, rv, "REVIEW_EDITED", actor.label, {"flags": flags, "stars": stars})
            return self._view(s, rv, mine=True)

        return self.run(actor, "review.edit", idem_key, {"r": review_id, "s": stars, "t": text, "g": tags}, fn)

    def delete_review(self, actor: Actor, review_id: str, idem_key: str | None = None) -> dict:
        require(actor, "review.write")

        def fn(s: Session) -> dict:
            rv = self._my_review(s, actor, review_id)
            if rv.status != "DELETED":
                rv.status = "DELETED"  # the row stays so the order and product cannot be reviewed twice
                self._r_audit(s, rv, "REVIEW_DELETED", actor.label)
            return {"id": rv.id, "status": rv.status}

        return self.run(actor, "review.delete", idem_key, {"r": review_id}, fn)

    # ------------------------------------------------------------------ the maker's reply
    def seller_reviews(self, actor: Actor) -> dict:
        """Shown reviews of the products this maker sells, newest first, so she can answer them. Demo ones are left out."""
        require(actor, "review.reply")
        with self.tx() as s:
            rows = s.execute(select(Review, ProductRecord).join(ProductRecord, ProductRecord.product_id == Review.product_id)
                             .where(ProductRecord.seller_id == actor.actor_id, Review.status == "PUBLISHED", Review.is_demo.is_(False))
                             .order_by(Review.created_at.desc()).limit(100)).all()
            return {"items": [{**self._view(s, rv), "product_title": p.title} for rv, p in rows]}

    def reply_to_review(self, actor: Actor, review_id: str, text: str, idem_key: str | None = None) -> dict:
        require(actor, "review.reply")
        text = (text or "").strip()
        if not 2 <= len(text) <= rf.MAX_REPLY:
            raise Invalid(f"a reply is between 2 and {rf.MAX_REPLY} characters")
        if rf.check(text):
            raise Invalid("a reply is public at once: leave out phone numbers, emails, web addresses and rude words")

        def fn(s: Session) -> dict:
            rv = s.get(Review, review_id)
            p = s.get(ProductRecord, rv.product_id) if rv else None
            if rv is None or p is None or p.seller_id != actor.actor_id:
                raise NotFound("no such review")  # only the maker who sells the product can answer
            if rv.status != "PUBLISHED" or rv.is_demo:
                raise Conflict("you can answer a review that is shown")
            if rv.reply_text:
                raise Conflict("this review already has your reply; there is one reply per review")
            rv.reply_text, rv.replied_at, rv.replied_by = text, self.clock.now(), actor.label
            self._r_audit(s, rv, "REVIEW_REPLIED", actor.label)
            self.notify(s, rv.buyer_id, "review_reply", f"The maker answered your review of {p.title}.", f"/item/{p.product_id}")  # type: ignore[attr-defined]
            return self._view(s, rv)

        return self.run(actor, "review.reply", idem_key, {"r": review_id, "t": text}, fn)

    # ------------------------------------------------------------------ reports and moderation
    def report_review(self, actor: Actor, review_id: str, reason: str, note: str = "", idem_key: str | None = None) -> dict:
        require(actor, "review.report")
        if reason not in rf.REPORT_REASONS:
            raise Invalid("choose a reason from the list")

        def fn(s: Session) -> dict:
            rv = s.get(Review, review_id)
            if rv is None or rv.status != "PUBLISHED":
                raise NotFound("no such review")
            if rv.buyer_id == actor.actor_id:
                raise Conflict("you cannot report your own review")
            if s.execute(select(ReviewReport.id).where(ReviewReport.review_id == rv.id, ReviewReport.reporter == actor.label)).first():
                raise Conflict("you already reported this review")
            self._r_limit(s, ReviewReport, ReviewReport.reporter, actor.label, REPORTS_PER_HOUR, "reports")
            s.add(ReviewReport(review_id=rv.id, reporter=actor.label, reason=reason, note=(note or "")[:300],
                               created_at=self.clock.now()))
            self._r_audit(s, rv, "REVIEW_REPORTED", actor.label, {"reason": reason})
            p = s.get(ProductRecord, rv.product_id)
            self._notify_staff(s, p.cluster_id, "review_reported", f"A review of {p.title} was reported.", "/coordinator/reviews")  # type: ignore[attr-defined]
            return {"reported": True}  # the review stays up until a person decides

        return self.run(actor, "review.report", idem_key, {"r": review_id, "x": reason}, fn)

    def review_queue(self, actor: Actor) -> dict:
        """Held reviews and reviews with open reports, for the coordinator of the cluster (admin: all)."""
        require(actor, "review.moderate")
        with self.tx() as s:
            open_reports = select(ReviewReport.review_id).where(ReviewReport.resolved.is_(False))
            rows = s.execute(select(Review, ProductRecord).join(ProductRecord, ProductRecord.product_id == Review.product_id)
                             .where((Review.status == "HELD") | ((Review.status == "PUBLISHED") & Review.id.in_(open_reports)))
                             .order_by(Review.created_at)).all()
            out = []
            for rv, p in rows:
                if actor.role is Role.COORDINATOR and actor.cluster and p.cluster_id != actor.cluster:
                    continue
                out.append({**self._view(s, rv, staff=True), "product_title": p.title,
                            "report_reasons": [r.reason for r in s.execute(select(ReviewReport).where(
                                ReviewReport.review_id == rv.id, ReviewReport.resolved.is_(False))).scalars()]})
            return {"items": out}

    def review_history(self, actor: Actor, review_id: str) -> dict:
        require(actor, "review.moderate")
        with self.tx() as s:
            rv = s.get(Review, review_id)
            if rv is None:
                raise NotFound("no such review")
            self._review_scope(actor, s.get(ProductRecord, rv.product_id))
            edits = s.execute(select(ReviewEdit).where(ReviewEdit.review_id == rv.id).order_by(ReviewEdit.id)).scalars()
            return {"review": self._view(s, rv, staff=True),
                    "edits": [{"stars": e.stars, "text": e.text, "tags": list(e.tags), "edited_at": e.edited_at.isoformat()}
                              for e in edits]}

    def moderate_review(self, actor: Actor, review_id: str, action: str, note: str = "", idem_key: str | None = None) -> dict:
        """approve (held -> shown), hide (shown or held -> hidden, needs a note), restore (hidden -> shown),
        dismiss (close the reports, keep it shown). Every action is audited and the buyer is told."""
        require(actor, "review.moderate")
        if action not in ("approve", "hide", "restore", "dismiss"):
            raise Invalid("unknown action")
        note = (note or "").strip()
        if action == "hide" and not note:
            raise Invalid("write the reason: the buyer will read it")

        def fn(s: Session) -> dict:
            rv = s.get(Review, review_id)
            if rv is None:
                raise NotFound("no such review")
            p = s.get(ProductRecord, rv.product_id)
            self._review_scope(actor, p)
            before = rv.status
            if action == "approve":
                if rv.status != "HELD":
                    raise Conflict("only a held review can be approved")
                rv.status, rv.hold_reason = "PUBLISHED", ""
            elif action == "hide":
                if rv.status not in ("PUBLISHED", "HELD"):
                    raise Conflict(f"this review is {rv.status.lower()}")
                rv.status, rv.hold_reason = "HIDDEN", note[:160]
            elif action == "restore":
                if rv.status != "HIDDEN":
                    raise Conflict("only a hidden review can be restored")
                rv.status, rv.hold_reason = "PUBLISHED", ""
            if action in ("approve", "hide", "restore", "dismiss"):
                for r in s.execute(select(ReviewReport).where(ReviewReport.review_id == rv.id, ReviewReport.resolved.is_(False))).scalars():
                    r.resolved = True
            self._r_audit(s, rv, f"REVIEW_MODERATED_{action.upper()}", actor.label, {"from": before, "note_given": bool(note)})
            if action == "hide":
                self.notify(s, rv.buyer_id, "review_hidden", f"Your review of {p.title} was taken down: {note}"[:300], f"/item/{p.product_id}")  # type: ignore[attr-defined]
            elif action in ("approve", "restore"):
                self.notify(s, rv.buyer_id, "review_shown", f"Your review of {p.title} is now shown.", f"/item/{p.product_id}")  # type: ignore[attr-defined]
            return self._view(s, rv, staff=True)

        return self.run(actor, "review.moderate", idem_key, {"r": review_id, "a": action, "n": note}, fn)
