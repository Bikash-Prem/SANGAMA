"""Weekly radio: a short spoken bulletin for a cluster, built by fixed code from numbers the app already has.

* No AI writes any of it. Every sentence is a fixed template; every number comes from the ``facts`` passed in.
* No new data is collected and nothing is stored: the bulletin is composed on read for the current week.
* Market figures come from ``core.signals`` (settled orders only, at least 5 makers, middle half, rounded, delayed
  a week). The radio never recommends a price. It says what past settlements looked like, and that is all.
* Kannada templates are ASSUMED wording until a native speaker reviews them (see docs/TRANSLATIONS_REVIEW.md).
"""

from __future__ import annotations

from datetime import date, timedelta

LABEL_EN = "Weekly radio. Past facts, not advice. Demo data where marked."
LABEL_KN = "ವಾರದ ರೇಡಿಯೋ. ಹಿಂದಿನ ಮಾಹಿತಿ, ಸಲಹೆ ಅಲ್ಲ."

HEADROOM = {  # how much open demand there is compared with signed capacity (from core.signals.headroom_band)
    "NONE": ("Signed capacity already covers the open requests.", "ಸಹಿ ಮಾಡಿದ ಸಾಮರ್ಥ್ಯ ತೆರೆದ ಬೇಡಿಕೆಗೆ ಸಾಕು."),
    "SOME": ("There is some extra demand beyond signed capacity.", "ಸಹಿ ಮಾಡಿದ ಸಾಮರ್ಥ್ಯಕ್ಕಿಂತ ಸ್ವಲ್ಪ ಹೆಚ್ಚು ಬೇಡಿಕೆ ಇದೆ."),
    "HIGH": ("There is a lot of extra demand beyond signed capacity.", "ಸಹಿ ಮಾಡಿದ ಸಾಮರ್ಥ್ಯಕ್ಕಿಂತ ತುಂಬಾ ಹೆಚ್ಚು ಬೇಡಿಕೆ ಇದೆ."),
    "SUPPRESSED": ("Too few makers have signed to say anything about demand.", "ಬೇಡಿಕೆ ಬಗ್ಗೆ ಹೇಳಲು ಸಾಕಷ್ಟು ಕುಶಲಕರ್ಮಿಗಳು ಸಹಿ ಮಾಡಿಲ್ಲ."),
}


def week_start(d: date) -> date:
    """The Monday of the week that holds ``d``."""
    return d - timedelta(days=d.weekday())


def _rs(paise: int) -> int:
    return int(round(paise / 100))


def _d(d: date, lang: str) -> str:
    return d.strftime("%d-%m-%Y")


def compose(facts: dict) -> dict:
    """``facts``: week (date), cluster (str), designs [{name, headroom, price_range: {low_paise, high_paise}|None}],
    shop {live_products, new_reviews}, mine {agreements_waiting}|None.
    Returns {week, label_en, label_kn, segments: [{id, title_en, title_kn, en, kn}]}."""
    wk: date = facts["week"]
    cl = facts["cluster"]
    seg: list[dict] = []

    def add(i: str, te: str, tk: str, en: str, kn: str) -> None:
        seg.append({"id": i, "title_en": te, "title_kn": tk, "en": en, "kn": kn})

    add("intro", "Welcome", "ಸ್ವಾಗತ",
        f"This is the SANGAMA weekly radio for {cl}, for the week of {_d(wk, 'en')}. "
        "It tells you what happened in the past. It is not advice on what to charge.",
        f"{cl} ಗಾಗಿ ಸಂಗಮ ವಾರದ ರೇಡಿಯೋ. {_d(wk, 'kn')} ವಾರ. "
        "ಇದು ಹಿಂದೆ ನಡೆದದ್ದನ್ನು ಹೇಳುತ್ತದೆ. ಯಾವ ಬೆಲೆ ಇಡಬೇಕು ಎಂಬ ಸಲಹೆ ಅಲ್ಲ.")

    rates_en, rates_kn = [], []
    for d in facts["designs"]:
        pr = d["price_range"]
        if pr is None:
            rates_en.append(f"{d['name']}: not enough settled sales to show a price range.")
            rates_kn.append(f"{d['name']}: ಬೆಲೆ ಶ್ರೇಣಿ ತೋರಿಸಲು ಸಾಕಷ್ಟು ಮಾರಾಟಗಳಿಲ್ಲ.")
        else:
            lo, hi = _rs(pr["low_paise"]), _rs(pr["high_paise"])
            rates_en.append(f"{d['name']}: most settled prices per piece were between {lo} and {hi} rupees.")
            rates_kn.append(f"{d['name']}: ಹೆಚ್ಚಿನ ಮಾರಾಟಗಳ ಒಂದು ತುಂಡಿನ ಬೆಲೆ {lo} ರಿಂದ {hi} ರೂಪಾಯಿ ನಡುವೆ ಇತ್ತು.")
    if rates_en:
        add("rates", "Market rates", "ಮಾರುಕಟ್ಟೆ ಬೆಲೆ",
            "Market rates, from finished orders of at least five makers, rounded, and a week old. " + " ".join(rates_en),
            "ಮಾರುಕಟ್ಟೆ ಬೆಲೆ. ಕನಿಷ್ಠ ಐದು ಕುಶಲಕರ್ಮಿಗಳ ಮುಗಿದ ಆರ್ಡರ್‌ಗಳಿಂದ, ಸುತ್ತಿದ ಸಂಖ್ಯೆ, ಒಂದು ವಾರ ಹಳೆಯದು. " + " ".join(rates_kn))

    dem_en, dem_kn = [], []
    for d in facts["designs"]:
        e, k = HEADROOM[d["headroom"]]
        dem_en.append(f"{d['name']}: {e}")
        dem_kn.append(f"{d['name']}: {k}")
    if dem_en:
        add("demand", "Demand", "ಬೇಡಿಕೆ", "Demand. " + " ".join(dem_en), "ಬೇಡಿಕೆ. " + " ".join(dem_kn))

    sh = facts["shop"]
    add("shop", "The shop", "ಅಂಗಡಿ",
        f"In the shop there are {sh['live_products']} products on sale from this cluster. "
        f"Buyers wrote {sh['new_reviews']} new reviews this week.",
        f"ಅಂಗಡಿಯಲ್ಲಿ ಈ ಕ್ಲಸ್ಟರ್‌ನ {sh['live_products']} ವಸ್ತುಗಳು ಮಾರಾಟಕ್ಕಿವೆ. "
        f"ಈ ವಾರ ಖರೀದಿದಾರರು {sh['new_reviews']} ಹೊಸ ವಿಮರ್ಶೆಗಳನ್ನು ಬರೆದಿದ್ದಾರೆ.")

    mine = facts.get("mine")
    if mine is not None:
        n = mine["agreements_waiting"]
        add("mine", "For you", "ನಿಮಗಾಗಿ",
            f"For you: {n} order agreement{'s' if n != 1 else ''} waiting for your signature." if n
            else "For you: no order agreement is waiting for your signature.",
            f"ನಿಮಗಾಗಿ: ನಿಮ್ಮ ಸಹಿಗಾಗಿ {n} ಆರ್ಡರ್ ಒಪ್ಪಂದ ಕಾಯುತ್ತಿದೆ." if n
            else "ನಿಮಗಾಗಿ: ನಿಮ್ಮ ಸಹಿಗಾಗಿ ಯಾವ ಆರ್ಡರ್ ಒಪ್ಪಂದವೂ ಕಾಯುತ್ತಿಲ್ಲ.")

    add("outro", "That is all", "ಮುಗಿಯಿತು",
        "That is all for this week. Your minimum price is yours alone: nobody can set it for you. Thank you for listening.",
        "ಈ ವಾರಕ್ಕೆ ಇಷ್ಟೇ. ನಿಮ್ಮ ಕನಿಷ್ಠ ಬೆಲೆ ನಿಮ್ಮದೇ: ಬೇರೆ ಯಾರೂ ಅದನ್ನು ನಿರ್ಧರಿಸುವುದಿಲ್ಲ. ಕೇಳಿದ್ದಕ್ಕೆ ಧನ್ಯವಾದ.")
    return {"week": wk.isoformat(), "cluster": cl, "label_en": LABEL_EN, "label_kn": LABEL_KN, "segments": seg}
