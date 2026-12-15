"""Fixed-code checks on review text. No AI. A flagged review is not refused: it is held for a person to read.

The word list is small and English-only on purpose (ASSUMED, to be extended by the moderators); Kannada and
transliterated abuse are NOT reliably caught here, which is why reports and the moderator queue exist.
"""

from __future__ import annotations

import re

MAX_TEXT = 1000
MAX_REPLY = 500
MAX_PHOTOS = 3
TAGS = ("as_described", "good_packaging", "on_time", "good_value", "well_made")
REPORT_REASONS = ("ABUSIVE", "PERSONAL_DATA", "FAKE", "OFF_TOPIC", "OTHER")
MIN_TO_RANK = 3  # ASSUMED: a product needs this many real reviews before its average can lift it in rankings

_PHONE = re.compile(r"(?<!\d)(?:\+?91[\s\-.]?)?(?:[6-9](?:[\s\-.]?\d){9})(?!\d)")
_LONG_DIGITS = re.compile(r"(?:\d[\s\-.]?){12,}")  # Aadhaar-, card- or account-number-like runs
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_URL = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|in|net|org|co|io|me|app)\b/?\S*", re.I)
_WORDS = ("fuck", "shit", "bitch", "bastard", "asshole", "dick", "slut", "cunt", "whore")
_BAD = re.compile(r"\b(?:" + "|".join(_WORDS) + r")\w*\b", re.I)

REASONS = {
    "PERSONAL_DATA": "It looks like it has a phone number, an email, an ID number or a web address.",
    "LANGUAGE": "It has words a person should read before it is shown.",
}


def check(text: str) -> list[str]:
    """Codes for what a human should look at. Empty means it can be shown straight away."""
    out: list[str] = []
    if _PHONE.search(text) or _LONG_DIGITS.search(text) or _EMAIL.search(text) or _URL.search(text):
        out.append("PERSONAL_DATA")
    if _BAD.search(text):
        out.append("LANGUAGE")
    return out
