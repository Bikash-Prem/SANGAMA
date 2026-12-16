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
LABEL_HI = "साप्ताहिक रेडियो। पुरानी जानकारी, सलाह नहीं।"
LABEL_MR = "साप्ताहिक रेडिओ. जुनी माहिती, सल्ला नाही."

HEADROOM = {  # how much open demand there is compared with signed capacity (from core.signals.headroom_band)
    "NONE": ("Signed capacity already covers the open requests.", "ಸಹಿ ಮಾಡಿದ ಸಾಮರ್ಥ್ಯ ತೆರೆದ ಬೇಡಿಕೆಗೆ ಸಾಕು.",
             "हस्ताक्षरित क्षमता खुली माँग के लिए काफ़ी है।",
             "सही केलेली क्षमता खुल्या मागणीसाठी पुरेशी आहे."),
    "SOME": ("There is some extra demand beyond signed capacity.", "ಸಹಿ ಮಾಡಿದ ಸಾಮರ್ಥ್ಯಕ್ಕಿಂತ ಸ್ವಲ್ಪ ಹೆಚ್ಚು ಬೇಡಿಕೆ ಇದೆ.",
             "हस्ताक्षरित क्षमता से थोड़ी ज़्यादा माँग है।",
             "सही केलेल्या क्षमतेपेक्षा थोडी जास्त मागणी आहे."),
    "HIGH": ("There is a lot of extra demand beyond signed capacity.", "ಸಹಿ ಮಾಡಿದ ಸಾಮರ್ಥ್ಯಕ್ಕಿಂತ ತುಂಬಾ ಹೆಚ್ಚು ಬೇಡಿಕೆ ಇದೆ.",
             "हस्ताक्षरित क्षमता से बहुत ज़्यादा माँग है।",
             "सही केलेल्या क्षमतेपेक्षा खूप जास्त मागणी आहे."),
    "SUPPRESSED": ("Too few makers have signed to say anything about demand.", "ಬೇಡಿಕೆ ಬಗ್ಗೆ ಹೇಳಲು ಸಾಕಷ್ಟು ಕುಶಲಕರ್ಮಿಗಳು ಸಹಿ ಮಾಡಿಲ್ಲ.",
                   "माँग के बारे में कुछ कहने के लिए पर्याप्त कारीगरों ने हस्ताक्षर नहीं किए हैं।",
                   "मागणीबद्दल काही सांगण्यासाठी पुरेशा कारागिरांनी सही केलेली नाही."),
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

    def add(i: str, te: str, tk: str, en: str, kn: str, th: str, hi: str, tm: str, mr: str) -> None:
        seg.append({"id": i, "title_en": te, "title_kn": tk, "title_hi": th, "title_mr": tm, "en": en, "kn": kn, "hi": hi, "mr": mr})

    add("intro", "Welcome", "ಸ್ವಾಗತ",
        f"This is the SANGAMA weekly radio for {cl}, for the week of {_d(wk, 'en')}. "
        "It tells you what happened in the past. It is not advice on what to charge.",
        f"{cl} ಗಾಗಿ ಸಂಗಮ ವಾರದ ರೇಡಿಯೋ. {_d(wk, 'kn')} ವಾರ. "
        "ಇದು ಹಿಂದೆ ನಡೆದದ್ದನ್ನು ಹೇಳುತ್ತದೆ. ಯಾವ ಬೆಲೆ ಇಡಬೇಕು ಎಂಬ ಸಲಹೆ ಅಲ್ಲ.",
        "स्वागत",
        f"यह {cl} के लिए संगम का साप्ताहिक रेडियो है, {_d(wk, 'hi')} वाला सप्ताह। "
        "यह बताता है कि पहले क्या हुआ। यह इस बात की सलाह नहीं है कि कीमत क्या रखें।",
        "स्वागत",
        f"हा {cl} साठी संगमचा साप्ताहिक रेडिओ आहे, {_d(wk, 'mr')} चा आठवडा. "
        "पूर्वी काय घडले ते हा सांगतो. किंमत किती ठेवावी याचा हा सल्ला नाही.")

    rates_en, rates_kn, rates_hi, rates_mr = [], [], [], []
    for d in facts["designs"]:
        pr = d["price_range"]
        if pr is None:
            rates_en.append(f"{d['name']}: not enough settled sales to show a price range.")
            rates_kn.append(f"{d['name']}: ಬೆಲೆ ಶ್ರೇಣಿ ತೋರಿಸಲು ಸಾಕಷ್ಟು ಮಾರಾಟಗಳಿಲ್ಲ.")
            rates_hi.append(f"{d['name']}: कीमत की सीमा बताने के लिए पर्याप्त बिक्री नहीं हुई है।")
            rates_mr.append(f"{d['name']}: किंमतीची मर्यादा सांगण्याइतकी विक्री झालेली नाही.")
        else:
            lo, hi = _rs(pr["low_paise"]), _rs(pr["high_paise"])
            rates_en.append(f"{d['name']}: most settled prices per piece were between {lo} and {hi} rupees.")
            rates_kn.append(f"{d['name']}: ಹೆಚ್ಚಿನ ಮಾರಾಟಗಳ ಒಂದು ತುಂಡಿನ ಬೆಲೆ {lo} ರಿಂದ {hi} ರೂಪಾಯಿ ನಡುವೆ ಇತ್ತು.")
            rates_hi.append(f"{d['name']}: ज़्यादातर बिक्री में एक नग की कीमत {lo} से {hi} रुपये के बीच रही।")
            rates_mr.append(f"{d['name']}: बहुतेक विक्रीत एका नगाची किंमत {lo} ते {hi} रुपयांच्या दरम्यान होती.")
    if rates_en:
        add("rates", "Market rates", "ಮಾರುಕಟ್ಟೆ ಬೆಲೆ",
            "Market rates, from finished orders of at least five makers, rounded, and a week old. " + " ".join(rates_en),
            "ಮಾರುಕಟ್ಟೆ ಬೆಲೆ. ಕನಿಷ್ಠ ಐದು ಕುಶಲಕರ್ಮಿಗಳ ಮುಗಿದ ಆರ್ಡರ್‌ಗಳಿಂದ, ಸುತ್ತಿದ ಸಂಖ್ಯೆ, ಒಂದು ವಾರ ಹಳೆಯದು. " + " ".join(rates_kn),
            "बाज़ार भाव",
            "बाज़ार भाव, कम से कम पाँच कारीगरों के पूरे हुए ऑर्डरों से, पूर्णांकित, और एक सप्ताह पुराने। " + " ".join(rates_hi),
            "बाजारभाव",
            "बाजारभाव, किमान पाच कारागिरांच्या पूर्ण झालेल्या ऑर्डरवरून, पूर्णांकात, आणि एक आठवडा जुने. " + " ".join(rates_mr))

    dem_en, dem_kn, dem_hi, dem_mr = [], [], [], []
    for d in facts["designs"]:
        e, k, h, m = HEADROOM[d["headroom"]]
        dem_en.append(f"{d['name']}: {e}")
        dem_kn.append(f"{d['name']}: {k}")
        dem_hi.append(f"{d['name']}: {h}")
        dem_mr.append(f"{d['name']}: {m}")
    if dem_en:
        add("demand", "Demand", "ಬೇಡಿಕೆ", "Demand. " + " ".join(dem_en), "ಬೇಡಿಕೆ. " + " ".join(dem_kn),
            "माँग", "माँग। " + " ".join(dem_hi),
            "मागणी", "मागणी. " + " ".join(dem_mr))

    sh = facts["shop"]
    add("shop", "The shop", "ಅಂಗಡಿ",
        f"In the shop there are {sh['live_products']} products on sale from this cluster. "
        f"Buyers wrote {sh['new_reviews']} new reviews this week.",
        f"ಅಂಗಡಿಯಲ್ಲಿ ಈ ಕ್ಲಸ್ಟರ್‌ನ {sh['live_products']} ವಸ್ತುಗಳು ಮಾರಾಟಕ್ಕಿವೆ. "
        f"ಈ ವಾರ ಖರೀದಿದಾರರು {sh['new_reviews']} ಹೊಸ ವಿಮರ್ಶೆಗಳನ್ನು ಬರೆದಿದ್ದಾರೆ.",
        "दुकान",
        f"दुकान में इस क्लस्टर के {sh['live_products']} उत्पाद बिक्री के लिए हैं। "
        f"इस सप्ताह खरीदारों ने {sh['new_reviews']} नई समीक्षाएँ लिखीं।",
        "दुकान",
        f"दुकानात या क्लस्टरची {sh['live_products']} उत्पादने विक्रीसाठी आहेत. "
        f"या आठवड्यात खरेदीदारांनी {sh['new_reviews']} नवीन अभिप्राय लिहिले.")

    mine = facts.get("mine")
    if mine is not None:
        n = mine["agreements_waiting"]
        add("mine", "For you", "ನಿಮಗಾಗಿ",
            f"For you: {n} order agreement{'s' if n != 1 else ''} waiting for your signature." if n
            else "For you: no order agreement is waiting for your signature.",
            f"ನಿಮಗಾಗಿ: ನಿಮ್ಮ ಸಹಿಗಾಗಿ {n} ಆರ್ಡರ್ ಒಪ್ಪಂದ ಕಾಯುತ್ತಿದೆ." if n
            else "ನಿಮಗಾಗಿ: ನಿಮ್ಮ ಸಹಿಗಾಗಿ ಯಾವ ಆರ್ಡರ್ ಒಪ್ಪಂದವೂ ಕಾಯುತ್ತಿಲ್ಲ.",
            "आपके लिए",
            f"आपके लिए: आपके हस्ताक्षर की प्रतीक्षा में {n} ऑर्डर समझौता है।" if n
            else "आपके लिए: आपके हस्ताक्षर की प्रतीक्षा में कोई ऑर्डर समझौता नहीं है।",
            "तुमच्यासाठी",
            f"तुमच्यासाठी: तुमच्या सहीची वाट पाहणारे ऑर्डर करार: {n}." if n
            else "तुमच्यासाठी: तुमच्या सहीची वाट पाहणारा एकही ऑर्डर करार नाही.")

    add("outro", "That is all", "ಮುಗಿಯಿತು",
        "That is all for this week. Your minimum price is yours alone: nobody can set it for you. Thank you for listening.",
        "ಈ ವಾರಕ್ಕೆ ಇಷ್ಟೇ. ನಿಮ್ಮ ಕನಿಷ್ಠ ಬೆಲೆ ನಿಮ್ಮದೇ: ಬೇರೆ ಯಾರೂ ಅದನ್ನು ನಿರ್ಧರಿಸುವುದಿಲ್ಲ. ಕೇಳಿದ್ದಕ್ಕೆ ಧನ್ಯವಾದ.",
        "समाप्त",
        "इस सप्ताह के लिए बस इतना ही। आपकी न्यूनतम कीमत सिर्फ़ आपकी है: कोई और उसे तय नहीं कर सकता। सुनने के लिए धन्यवाद।",
        "समाप्त",
        "या आठवड्यासाठी एवढेच. तुमची किमान किंमत फक्त तुमची आहे: दुसरे कोणी ती ठरवू शकत नाही. ऐकल्याबद्दल धन्यवाद.")
    return {"week": wk.isoformat(), "cluster": cl, "label_en": LABEL_EN, "label_kn": LABEL_KN, "label_hi": LABEL_HI, "label_mr": LABEL_MR, "segments": seg}
