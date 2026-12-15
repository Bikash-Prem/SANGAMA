"""Order mandates: the fixed rules for one maker's agreement on one order.

Everything here is plain, deterministic code. No model writes, fills in, signs or approves anything:

  * ``check_share`` is the guard for a mandate. It decides whether a share may be created or signed.
  * ``canonical`` / ``terms_hash`` fix the exact terms. A later change of any character changes the hash.
  * ``read_back`` turns the stored terms into the text that is read aloud, from fixed templates.
  * ``confirm_code`` and ``signature`` are the HMAC stand-in for "she heard it and confirmed".

LIMITS (also in docs/ORDER_MANDATE.md): the signature is a simulated, tamper-evident HMAC. SANGAMA holds the
key, so it is not a legally binding e-signature and says so on screen and in the PDF.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass, field
from datetime import date

SCHEMA = 1
SIGNATURE_METHOD = "DEMO_HMAC_READBACK_CODE"
LABEL_EN = "Demo signature (simulated)"
LABEL_KN = "ಡೆಮೊ ಸಹಿ (ಅನುಕರಣೆ)"
START_LEAD_DAYS = 5  # ASSUMED: days of work before a ready date; shown as "start by"
DECLINE_REASONS = {
    "PRICE": ("The price is too low", "ಬೆಲೆ ಕಡಿಮೆ ಇದೆ"),
    "QTY": ("Too many pieces", "ತುಂಡುಗಳು ಹೆಚ್ಚು"),
    "DATE": ("The date is too early", "ದಿನಾಂಕ ತುಂಬಾ ಬೇಗ"),
    "BUSY": ("I am busy with other work", "ನನಗೆ ಬೇರೆ ಕೆಲಸ ಇದೆ"),
    "OTHER": ("Another reason", "ಬೇರೆ ಕಾರಣ"),
}
QUALITY_CHECKLIST = (  # ASSUMED standard; the coordinator checks these at the quality check
    "Matches the reference design",
    "Colour and size within the agreed tolerance",
    "No cracks, chips or loose parts",
    "Clean finish",
    "Packed as agreed",
)
PACKAGING = "Each piece wrapped in paper; carton marked with the order number."  # ASSUMED


# ------------------------------------------------------------------ exact terms, hash, signature
def canonical(terms: dict, private: dict) -> bytes:
    """The exact bytes that are hashed and signed."""
    return json.dumps({"v": SCHEMA, "terms": terms, "private": private}, sort_keys=True,
                      separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def terms_hash(terms: dict, private: dict) -> str:
    return hashlib.sha256(canonical(terms, private)).hexdigest()


def confirm_code(key: bytes, mandate_id: str, thash: str) -> str:
    """Four digits that appear only at the end of the read-back text. Typing them is the confirmation."""
    mac = hmac.new(key, f"code:{mandate_id}:{thash}".encode(), hashlib.sha256).hexdigest()
    return f"{int(mac[:8], 16) % 10000:04d}"


def signature(key: bytes, mandate_id: str, maker_id: str, thash: str, signed_at_iso: str, method: str) -> str:
    msg = f"sign:{mandate_id}:{maker_id}:{thash}:{signed_at_iso}:{method}".encode()
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


def signature_ok(key: bytes, mandate_id: str, maker_id: str, thash: str, signed_at_iso: str, method: str,
                 sig: str) -> bool:
    return bool(sig) and hmac.compare_digest(signature(key, mandate_id, maker_id, thash, signed_at_iso, method), sig)


# ------------------------------------------------------------------ the guard for a share
@dataclass(frozen=True)
class LineCtx:
    """One of her lines in the order, with the facts the guard needs (read fresh from the database)."""

    line_id: str
    capacity_id: str        # her signed capacity (mandate) this line draws on
    qty: int
    unit_pay_paise: int
    floor_paise: int        # her private minimum for that capacity
    capacity_qty: int       # what she signed
    other_reserved: int     # already reserved by other orders (this order excluded)
    ready_by: date
    capacity_valid: bool    # signature intact, not expired, not revoked
    capacity_why: str = ""


@dataclass(frozen=True)
class Reason:
    code: str
    en: str
    kn: str
    # The same refusal worded for people who must not see her numbers (coordinator, admin).
    public_en: str = ""
    public_kn: str = ""


@dataclass
class Check:
    ok: bool
    reasons: list[Reason] = field(default_factory=list)


def _rs(paise: int) -> str:
    return f"{paise / 100:,.2f}".rstrip("0").rstrip(".")


def check_share(*, today: date, deadline: date, order_qty: int, plan_qty: int, line_ids_of_plan: list[str],
                lines: list[LineCtx]) -> Check:
    """May this maker's share be created, and signed? Re-run on both, with fresh data. Pure and deterministic."""
    out: list[Reason] = []

    def refuse(code, en, kn, pub_en="", pub_kn=""):
        out.append(Reason(code, en, kn, pub_en or en, pub_kn or kn))

    if not lines or any(not isinstance(l.qty, int) or isinstance(l.qty, bool) or l.qty <= 0 for l in lines):
        refuse("SHARE_EMPTY", "This share has no pieces.", "ಈ ಭಾಗದಲ್ಲಿ ತುಂಡುಗಳು ಇಲ್ಲ.")
    if len(set(line_ids_of_plan)) != len(line_ids_of_plan):
        refuse("DOUBLE_COUNT", "A share is counted twice in this order.", "ಒಂದು ಭಾಗವನ್ನು ಎರಡು ಬಾರಿ ಎಣಿಸಲಾಗಿದೆ.")
    if plan_qty != order_qty:
        refuse("PLAN_INCOMPLETE",
               f"The shares add up to {plan_qty}, but the order is {order_qty}. Ask the coordinator.",
               f"ಭಾಗಗಳ ಒಟ್ಟು {plan_qty}, ಆದರೆ ಆರ್ಡರ್ {order_qty}. ಸಂಯೋಜಕರನ್ನು ಕೇಳಿ.")
    if deadline <= today:
        refuse("DATE_PAST", "The delivery date has already passed.", "ತಲುಪಿಸುವ ದಿನಾಂಕ ಮುಗಿದಿದೆ.")

    by_capacity: dict[str, int] = {}
    for l in lines:
        by_capacity[l.capacity_id] = by_capacity.get(l.capacity_id, 0) + l.qty
        if not l.capacity_valid:
            refuse("CAPACITY_INVALID",
                   f"Your signed capacity is no longer valid ({l.capacity_why or 'expired or changed'}).",
                   "ನೀವು ಸಹಿ ಮಾಡಿದ ಸಾಮರ್ಥ್ಯ ಇನ್ನು ಮಾನ್ಯವಲ್ಲ.",
                   "The maker's signed capacity is no longer valid.", "ಕುಶಲಕರ್ಮಿಯ ಸಹಿ ಮಾಡಿದ ಸಾಮರ್ಥ್ಯ ಮಾನ್ಯವಲ್ಲ.")
        if l.unit_pay_paise < l.floor_paise:
            refuse("BELOW_MINIMUM",
                   f"Rs {_rs(l.unit_pay_paise)} per piece is below your minimum of Rs {_rs(l.floor_paise)}.",
                   f"ಒಂದು ತುಂಡಿಗೆ ₹{_rs(l.unit_pay_paise)} ನಿಮ್ಮ ಕನಿಷ್ಠ ₹{_rs(l.floor_paise)} ಕ್ಕಿಂತ ಕಡಿಮೆ.",
                   "The price per piece is below the maker's own signed minimum.",
                   "ಒಂದು ತುಂಡಿನ ಬೆಲೆ ಕುಶಲಕರ್ಮಿಯ ಕನಿಷ್ಠ ಬೆಲೆಗಿಂತ ಕಡಿಮೆ.")
        if l.ready_by > deadline:
            refuse("READY_AFTER_DELIVERY",
                   f"Your signed ready date {l.ready_by.isoformat()} is after the delivery date {deadline.isoformat()}.",
                   f"ನಿಮ್ಮ ಸಿದ್ಧ ದಿನಾಂಕ {l.ready_by.isoformat()} ತಲುಪಿಸುವ ದಿನಾಂಕ {deadline.isoformat()} ನಂತರ ಇದೆ.",
                   "The maker's signed ready date is after the delivery date.",
                   "ಕುಶಲಕರ್ಮಿಯ ಸಿದ್ಧ ದಿನಾಂಕ ತಲುಪಿಸುವ ದಿನಾಂಕದ ನಂತರ ಇದೆ.")
    seen: set[str] = set()
    for l in lines:
        if l.capacity_id in seen:
            continue
        seen.add(l.capacity_id)
        want = by_capacity[l.capacity_id]
        free = max(0, l.capacity_qty - l.other_reserved)
        if want > free:
            refuse("OVER_CAPACITY", f"Your signed capacity is {free}, this share is {want}.",
                   f"ನೀವು ಸಹಿ ಮಾಡಿದ ಸಾಮರ್ಥ್ಯ {free}, ಈ ಭಾಗ {want}.",
                   "This share is more than the maker's signed unreserved capacity.",
                   "ಈ ಭಾಗ ಕುಶಲಕರ್ಮಿಯ ಸಹಿ ಮಾಡಿದ ಸಾಮರ್ಥ್ಯಕ್ಕಿಂತ ಹೆಚ್ಚು.")
    return Check(not out, out)


# ------------------------------------------------------------------ the read-back, from fixed templates
def _d(iso: str) -> str:
    y, m, d = iso.split("-")
    return f"{d}-{m}-{y}"


def _price(terms: dict, kn: bool) -> str:
    lo, hi = terms["money"]["unit_min_paise"], terms["money"]["unit_max_paise"]
    if lo == hi:
        return f"ಒಂದು ತುಂಡಿಗೆ {_rs(lo)} ರೂಪಾಯಿ" if kn else f"{_rs(lo)} rupees per piece"
    return (f"ಒಂದು ತುಂಡಿಗೆ {_rs(lo)} ರಿಂದ {_rs(hi)} ರೂಪಾಯಿ" if kn
            else f"between {_rs(lo)} and {_rs(hi)} rupees per piece")


def read_back(terms: dict, code: str, lang: str) -> str:
    """The text read aloud. Fixed templates only; every number comes from ``terms``."""
    o, sh, t, m = terms["order"], terms["share"], terms["time"], terms["money"]
    spaced = " ".join(code)
    if lang == "kn":
        return (
            f"ಇದು ನಿಮ್ಮ ಆರ್ಡರ್ ಒಪ್ಪಂದ. ಆರ್ಡರ್ {o['order_id']}. ವಸ್ತು: {o['product']}. "
            f"ನೀವು {sh['of']} ರಲ್ಲಿ {sh['qty']} ತುಂಡುಗಳನ್ನು ಮಾಡುತ್ತೀರಿ. ಬೆಲೆ: {_price(terms, True)}. "
            f"ನಿಮ್ಮ ಭಾಗದ ಒಟ್ಟು {_rs(m['total_paise'])} ರೂಪಾಯಿ. ಇದು ಪರೀಕ್ಷಾ ಹಣ. "
            "ಇದು ನೀವು ಹೇಳಿದ ಕನಿಷ್ಠ ಬೆಲೆಗಿಂತ ಕಡಿಮೆ ಅಲ್ಲ. "
            "ಸಮನ್ವಯ ಶುಲ್ಕವನ್ನು ಖರೀದಿದಾರರು ಕೊಡುತ್ತಾರೆ. ಅದು ನಿಮ್ಮ ಬೆಲೆಯಿಂದ ಕಡಿಮೆ ಆಗುವುದಿಲ್ಲ. "
            f"ತುಂಡುಗಳು {_d(t['ready_by'])} ಒಳಗೆ ಸಿದ್ಧ ಆಗಬೇಕು. ಖರೀದಿದಾರರಿಗೆ {_d(t['deliver_by'])} ಒಳಗೆ ತಲುಪುತ್ತದೆ. "
            f"{_d(t['start_by'])} ಒಳಗೆ ಕೆಲಸ ಶುರು ಮಾಡಿ. ಗುಣಮಟ್ಟ ಪರಿಶೀಲನೆಯ ನಂತರ ನಿಮಗೆ ಹಣ ಸಿಗುತ್ತದೆ. "
            "ನಿಮಗೆ ಸಾಧ್ಯವಾಗದಿದ್ದರೆ ಹಿಂದೆ ಸರಿಯಬಹುದು. ಕೆಲಸ ಶುರು ಆಗದಿದ್ದರೆ ನೀವು ಏನೂ ಕೊಡಬೇಕಿಲ್ಲ. "
            "ಕೆಲಸ ಶುರು ಆಗಿದ್ದರೆ, ನೀವು ಮುಗಿಸಿದ ಹಂತಗಳಿಗೆ ಹಣ ಸಿಗುತ್ತದೆ, ಉಳಿದದ್ದನ್ನು ಬೇರೆ ಕುಶಲಕರ್ಮಿ ಮಾಡುತ್ತಾರೆ. "
            f"ಇದು ಡೆಮೊ ಸಹಿ, ಅನುಕರಣೆ. ಸಹಿ ಮಾಡಲು ಈ ಸಂಖ್ಯೆ ಟೈಪ್ ಮಾಡಿ: {spaced}."
        )
    return (
        f"This is your order agreement. Order {o['order_id']}. Product: {o['product']}. "
        f"You will make {sh['qty']} pieces out of {sh['of']}. Price: {_price(terms, False)}. "
        f"Your share is {_rs(m['total_paise'])} rupees in total. This is test money. "
        "This is not below your own minimum price. "
        "The coordination fee is paid by the buyer. It is not taken from your price. "
        f"Your pieces must be ready by {_d(t['ready_by'])}. They reach the buyer by {_d(t['deliver_by'])}. "
        f"Start work by {_d(t['start_by'])}. You are paid after the quality check. "
        "If you cannot make them, you can withdraw. If work has not started, you owe nothing. "
        "If work has started, the stages you finished are paid, and another maker takes the rest. "
        f"This is a demo signature, simulated. To sign, type this code: {spaced}."
    )
