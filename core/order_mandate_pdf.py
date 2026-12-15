"""The order mandate as a PDF: the same page as on screen, made on the server from the stored terms.

Fixed layout, no AI. One font (Noto Sans Kannada, SIL OFL 1.1, in core/fonts) covers Kannada, English and the rupee sign.
The demo label is on every page. Staff copies carry no pay, minimum price or capacity (the terms they get are redacted).
Kannada shaping needs ``uharfbuzz``; without it the PDF still builds in English and the Kannada line is left out.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from fpdf import FPDF

from core import order_mandate as rules

FONT = Path(__file__).resolve().parent / "fonts" / "NotoSansKannada.ttf"
INK, MUTED, BRAND, WARN = (28, 25, 23), (96, 88, 80), (156, 58, 30), (255, 244, 214)


def _d(iso: str) -> str:
    try:
        return date.fromisoformat(iso[:10]).strftime("%d %b %Y")
    except ValueError:
        return iso


def _rs(paise: int) -> str:
    return f"₹{paise / 100:,.0f}"


class _Doc(FPDF):
    def footer(self) -> None:
        self.set_y(-14)
        self.set_font("Noto", size=8)
        self.set_text_color(*MUTED)
        self.multi_cell(0, 4, f"{rules.LABEL_EN}. A practice signature with test money, not a legally binding e-signature.  "
                              f"Page {self.page_no()}/{{nb}}", align="C")


def build(d: dict, lang_note: bool = True) -> bytes:
    """``d`` is the mandate as the service returns it to this reader (``_full``): terms already redacted for staff."""
    t = d["terms"]
    pdf = _Doc(format="A4")
    pdf.set_auto_page_break(True, 20)
    pdf.add_font("Noto", "", str(FONT))
    try:
        pdf.set_text_shaping(True)
        shaped = True
    except (ImportError, OSError, RuntimeError):  # uharfbuzz missing: English only
        shaped = False
    pdf.alias_nb_pages()
    pdf.add_page()
    W = pdf.w - pdf.l_margin - pdf.r_margin

    def text(size: float, color=INK) -> None:
        pdf.set_font("Noto", size=size)
        pdf.set_text_color(*color)

    def h(title: str) -> None:
        pdf.ln(3)
        text(12, BRAND)
        pdf.cell(W, 7, title, new_x="LMARGIN", new_y="NEXT")
        pdf.set_draw_color(220, 210, 200)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.l_margin + W, pdf.get_y())
        pdf.ln(1.5)

    def row(k: str, v: str) -> None:
        text(9, MUTED)
        pdf.cell(52, 5.5, k)
        text(10)
        pdf.multi_cell(W - 52, 5.5, v, new_x="LMARGIN", new_y="NEXT")

    text(20, BRAND)
    pdf.cell(W, 10, "Order agreement", new_x="LMARGIN", new_y="NEXT")
    pdf.set_fill_color(*WARN)
    text(10)
    pdf.multi_cell(W, 6, f"{rules.LABEL_EN}\n" + (f"{rules.LABEL_KN}\n" if shaped else "") +
                   "Test money. Not a legally binding e-signature.", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    row("Status", f"{d['status']}   ·   version {d['version']}")
    row("Agreement id", d["id"])
    row("Order", t["order"]["order_id"])

    h("The order")
    o = t["order"]
    row("Product", o["product"])
    if o["spec"]:
        row("Details", "; ".join(f"{k}: {v}" for k, v in o["spec"].items()))
    if o["notes"]:
        row("Buyer's note", o["notes"])
    if o["buyer"]["place"]:
        row("Buyer from", o["buyer"]["first_name"] or o["buyer"]["place"])
    row("Whole order", f"{o['order_qty']} pieces")

    h("Maker's share")
    row("Share", f"{t['share']['qty']} of {t['share']['of']} pieces")
    if "money" in t:  # the maker's own copy only
        m = t["money"]
        lo, hi = m["unit_min_paise"], m["unit_max_paise"]
        row("Pay for one piece", _rs(lo) if lo == hi else f"{_rs(lo)} – {_rs(hi)}")
        row("Total for the share", f"{_rs(m['total_paise'])}  (test money, no real money moves)")
        row("Minimum price", "At or above the maker's own minimum price" if m["at_or_above_minimum"] else "BELOW the minimum")
        row("Platform fee", "Paid by the buyer, not taken from the maker's pay")
    else:
        row("Money", "Private to the maker. Not shown on this copy.")

    h("Dates")
    row("Start by", _d(t["time"]["start_by"]))
    row("Ready by", _d(t["time"]["ready_by"]))
    row("Delivered to buyer by", _d(t["time"]["deliver_by"]))

    h("Other terms")
    row("Payment", t["payment"]["when"] + " (test money)")
    if t["payment"].get("if_withdrawn"):
        row("If the maker must stop", t["payment"]["if_withdrawn"])
    row("Quality check", "; ".join(t["quality"]))
    row("Packing", t["packaging"])
    row("Questions", t["contact"])
    if "capacity" in t:
        c = t["capacity"]
        row("Capacity check", f"Signed capacity {c['signed_qty']}; this share {c['this_share']}; free afterwards {c['remaining_after']}")

    h("Signature and proof")
    row("Method", "Demo signature with a read-back code (simulated)" if d.get("signature_method") else "Not signed")
    row("Signed at", d["signed_at"] or "—")
    row("Terms fingerprint", d["terms_hash"])
    text(8, MUTED)
    pdf.ln(1)
    pdf.multi_cell(W, 4.2, "The fingerprint is a SHA-256 hash of the terms. Anyone can press Verify in the app to recompute it. "
                           "If a single term were changed the fingerprint would no longer match. A change to any term makes a "
                           "new version that has to be signed again; this version stays on record.", new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
