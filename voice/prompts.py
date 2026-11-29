"""IVR prompts in Kannada and English. Short, one question per prompt, keypad first.

Kannada copy was written for this build and MUST be reviewed by native speakers
from the cluster before the pilot (docs/LIMITS.md). Numbers are inserted as
digits so the TTS engine reads them in the caller's language.
"""

from __future__ import annotations

PROMPTS: dict[str, dict[str, str]] = {
    "kn": {
        "language": "ಕನ್ನಡಕ್ಕೆ 1, ಇಂಗ್ಲಿಷ್‌ಗೆ 2 ಒತ್ತಿ.",
        "unknown_caller": "ಈ ಸಂಖ್ಯೆ ನೋಂದಣಿಯಾಗಿಲ್ಲ. ದಯವಿಟ್ಟು ನಿಮ್ಮ ಕ್ಲಸ್ಟರ್ ಸಂಯೋಜಕರನ್ನು ಸಂಪರ್ಕಿಸಿ. ಧನ್ಯವಾದ.",
        "callback_only": "ಧನ್ಯವಾದ. ನಾವು ನಿಮಗೆ ಕೆಲವೇ ನಿಮಿಷಗಳಲ್ಲಿ ಮರಳಿ ಕರೆ ಮಾಡುತ್ತೇವೆ.",
        "consent": "ನೀವು ಒಪ್ಪುವ ಪ್ರಮಾಣ, ದಿನಾಂಕ ಮತ್ತು ಕನಿಷ್ಠ ಬೆಲೆಯನ್ನು ಆರ್ಡರ್‌ಗಳಿಗೆ ಹೊಂದಿಸಲು ನಾವು ಉಳಿಸುತ್ತೇವೆ. ಒಪ್ಪಿದರೆ 1, ಇಲ್ಲದಿದ್ದರೆ 2 ಒತ್ತಿ.",
        "menu": "ಹೊಸ ಒಪ್ಪಂದಕ್ಕೆ 1. ಕೆಲಸದ ಪ್ರಗತಿ ಹೇಳಲು 2. ಬಾಕಿ ಇರುವ ಒಪ್ಪಿಗೆಗಳಿಗೆ 3 ಒತ್ತಿ.",
        "design": "ಯಾವ ವಿನ್ಯಾಸ? {options}",
        "design_option": "{name}ಕ್ಕೆ {n}",
        "qty": "ಎಷ್ಟು ತುಣುಕುಗಳನ್ನು ಮಾಡಬಹುದು? ಸಂಖ್ಯೆಯನ್ನು ಹೇಳಿ, ಅಥವಾ ಒತ್ತಿ ನಂತರ ಹ್ಯಾಶ್ ಒತ್ತಿ.",
        "qty_keypad": "ಸಂಖ್ಯೆಯನ್ನು ಕೀಪ್ಯಾಡ್‌ನಲ್ಲಿ ಒತ್ತಿ, ನಂತರ ಹ್ಯಾಶ್ ಒತ್ತಿ.",
        "confirm_number": "ನೀವು {value} ಎಂದಿರಿ. ಸರಿ ಇದ್ದರೆ 1, ಬದಲಿಸಲು 2 ಒತ್ತಿ.",
        "days": "ಎಷ್ಟು ದಿನಗಳಲ್ಲಿ ತಯಾರಾಗುತ್ತವೆ? ದಿನಗಳ ಸಂಖ್ಯೆ ಒತ್ತಿ, ನಂತರ ಹ್ಯಾಶ್.",
        "confirm_date": "{days} ದಿನಗಳಲ್ಲಿ, ಅಂದರೆ {date} ಒಳಗೆ. ಸರಿ ಇದ್ದರೆ 1, ಬದಲಿಸಲು 2.",
        "floor": "ಒಂದು ತುಣುಕಿಗೆ ನೀವು ಒಪ್ಪುವ ಕನಿಷ್ಠ ಬೆಲೆ ಎಷ್ಟು ರೂಪಾಯಿ? ಒತ್ತಿ, ನಂತರ ಹ್ಯಾಶ್. ಇದು ನಿಮಗೆ ಮಾತ್ರ ಕಾಣುತ್ತದೆ.",
        "confirm_floor": "ಕನಿಷ್ಠ ರೂ {value} ಒಂದು ತುಣುಕಿಗೆ. ಸರಿ ಇದ್ದರೆ 1, ಬದಲಿಸಲು 2.",
        "readback": "ಕೇಳಿ: {design}, {qty} ತುಣುಕುಗಳು, {date} ಒಳಗೆ, ಕನಿಷ್ಠ ರೂ {floor} ಒಂದು ತುಣುಕಿಗೆ, {valid} ದಿನ ಮಾನ್ಯ. ಒಪ್ಪಲು 1, ಬದಲಿಸಲು 2 ಒತ್ತಿ.",
        "signed": "ಒಪ್ಪಂದ ಉಳಿಸಲಾಗಿದೆ. ನಿಮ್ಮ ಒಪ್ಪಿಗೆಯಿಲ್ಲದೆ ಯಾರೂ ಇದನ್ನು ಮೀರಿ ಬದ್ಧಗೊಳಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ. ಧನ್ಯವಾದ.",
        "cancelled": "ಸರಿ, ಮತ್ತೆ ಕೇಳುತ್ತೇವೆ.",
        "invalid": "ಕ್ಷಮಿಸಿ, ಅರ್ಥವಾಗಲಿಲ್ಲ.",
        "too_many": "ಕ್ಷಮಿಸಿ. ಸಂಯೋಜಕರು ನಿಮಗೆ ಕರೆ ಮಾಡುತ್ತಾರೆ. ಧನ್ಯವಾದ.",
        "no_orders": "ಈಗ ಯಾವುದೇ ಸಕ್ರಿಯ ಆರ್ಡರ್ ಇಲ್ಲ. ಧನ್ಯವಾದ.",
        "pick_order": "ಆರ್ಡರ್ ಆಯ್ಕೆ ಮಾಡಿ. {options}",
        "stage_count": "{stage} ಮುಗಿದ ತುಣುಕುಗಳು ಎಷ್ಟು? ಒತ್ತಿ, ನಂತರ ಹ್ಯಾಶ್.",
        "progress_saved": "ಪ್ರಗತಿ ಉಳಿಸಲಾಗಿದೆ. ಧನ್ಯವಾದ.",
        "approval": "ಆರ್ಡರ್: {qty} ತುಣುಕುಗಳು, {date} ಒಳಗೆ, ತುಣುಕಿಗೆ ರೂ {pay}. ಒಪ್ಪಲು 1, ನಿರಾಕರಿಸಲು 2.",
        "approved": "ನಿಮ್ಮ ಒಪ್ಪಿಗೆ ಉಳಿಸಲಾಗಿದೆ.",
        "declined": "ನೀವು ನಿರಾಕರಿಸಿದ್ದೀರಿ. ಯಾವುದೇ ದಂಡವಿಲ್ಲ.",
        "no_pending": "ಬಾಕಿ ಇರುವ ಒಪ್ಪಿಗೆಗಳಿಲ್ಲ. ಧನ್ಯವಾದ.",
        "resume": "ಹಿಂದಿನ ಕರೆ ತುಂಡಾಗಿತ್ತು. ನಿಲ್ಲಿಸಿದ ಕಡೆಯಿಂದ ಮುಂದುವರಿಸೋಣ.",
        "goodbye": "ಧನ್ಯವಾದ.",
    },
    "en": {
        "language": "For Kannada press 1, for English press 2.",
        "unknown_caller": "This number is not registered. Please contact your cluster coordinator. Thank you.",
        "callback_only": "Thank you. We will call you back in a few minutes.",
        "consent": "We will store the quantity, date and least price you agree to, to match you to orders. Press 1 to agree, 2 to refuse.",
        "menu": "For a new commitment press 1. To report progress press 2. For pending approvals press 3.",
        "design": "Which design? {options}",
        "design_option": "for {name} press {n}",
        "qty": "How many pieces can you make? Say the number, or type it and press hash.",
        "qty_keypad": "Please type the number on the keypad, then press hash.",
        "confirm_number": "You said {value}. Press 1 if correct, 2 to change.",
        "days": "In how many days will they be ready? Type the number of days, then hash.",
        "confirm_date": "In {days} days, that is by {date}. Press 1 if correct, 2 to change.",
        "floor": "What is the least price per piece you accept, in rupees? Type it, then hash. Only you will see this.",
        "confirm_floor": "At least rupees {value} per piece. Press 1 if correct, 2 to change.",
        "readback": "Please listen: {design}, {qty} pieces, by {date}, at least rupees {floor} per piece, valid for {valid} days. Press 1 to agree, 2 to change.",
        "signed": "Your commitment is saved. Nobody can commit you beyond it without your approval. Thank you.",
        "cancelled": "All right, let us ask again.",
        "invalid": "Sorry, I did not get that.",
        "too_many": "Sorry. A coordinator will call you. Thank you.",
        "no_orders": "You have no active orders right now. Thank you.",
        "pick_order": "Choose the order. {options}",
        "stage_count": "How many pieces have finished {stage}? Type the number, then hash.",
        "progress_saved": "Progress saved. Thank you.",
        "approval": "Order: {qty} pieces by {date}, rupees {pay} per piece. Press 1 to approve, 2 to decline.",
        "approved": "Your approval is saved.",
        "declined": "You declined. There is no penalty.",
        "no_pending": "You have no pending approvals. Thank you.",
        "resume": "Your last call was cut off. Let us continue where we stopped.",
        "goodbye": "Thank you.",
    },
}

# Spoken-number hints for ASR output (used only to pre-fill; the keypad confirms).
KN_NUMBERS = {
    "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5, "ಆರು": 6, "ಏಳು": 7, "ಎಂಟು": 8, "ಒಂಬತ್ತು": 9,
    "ಹತ್ತು": 10, "ಇಪ್ಪತ್ತು": 20, "ಮೂವತ್ತು": 30, "ನಲವತ್ತು": 40, "ಐವತ್ತು": 50, "ಅರವತ್ತು": 60, "ಎಪ್ಪತ್ತು": 70,
    "ಎಂಬತ್ತು": 80, "ತೊಂಬತ್ತು": 90, "ನೂರು": 100,
}
EN_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    "hundred": 100,
}


def t(lang: str, key: str, **kw) -> str:
    return PROMPTS.get(lang, PROMPTS["en"])[key].format(**kw)


def parse_spoken_number(text: str) -> int | None:
    """Best-effort: digits, or a sum of number words ("ಅರವತ್ತು ಐದು" -> 65). Returns None if unsure."""
    digits = "".join(ch for ch in text if ch.isdigit())
    if digits:
        return int(digits)
    total, seen = 0, False
    for word in text.replace(",", " ").split():
        w = word.strip().lower()
        if w in KN_NUMBERS or w in EN_NUMBERS:
            total += KN_NUMBERS.get(w, EN_NUMBERS.get(w, 0))
            seen = True
    return total if seen else None
