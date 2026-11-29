from datetime import timedelta

from core.signals import Headroom, SettledLine, headroom_band, price_range
from tests.conftest import DESIGN, NOW

OLD = NOW - timedelta(days=30)


def lines(n_makers, price=25_000, status="SETTLED", when=OLD, design=DESIGN):
    return [
        SettledLine(f"o{i}", f"maker{i}", design, price + 1_000 * i, when, status)
        for i in range(n_makers)
    ]


def test_k_anonymity_suppresses_small_groups():
    assert price_range(lines(4), DESIGN, NOW) is None
    assert price_range(lines(5), DESIGN, NOW) is not None


def test_one_maker_many_orders_does_not_count_as_many():
    rows = [SettledLine(f"o{i}", "maker1", DESIGN, 25_000, OLD, "SETTLED") for i in range(20)]
    assert price_range(rows, DESIGN, NOW) is None


def test_only_settled_orders_count():
    rows = lines(4) + [SettledLine("q", "maker9", DESIGN, 99_000, OLD, "QUOTED")]
    assert price_range(rows, DESIGN, NOW) is None


def test_publication_is_delayed():
    fresh = lines(5, when=NOW - timedelta(days=1))
    assert price_range(fresh, DESIGN, NOW) is None


def test_middle_half_rounded_outward():
    # per-maker prices 25,000 .. 29,000 paise -> IQR 26,000 .. 28,000 -> already on Rs 10 grid
    r = price_range(lines(5), DESIGN, NOW)
    assert (r.low_paise, r.high_paise) == (26_000, 28_000)
    rows = [SettledLine(f"o{i}", f"maker{i}", DESIGN, p, OLD, "SETTLED")
            for i, p in enumerate([20_050, 21_550, 22_350, 23_950, 30_000])]
    r = price_range(rows, DESIGN, NOW)
    assert r.low_paise % 1000 == 0 and r.high_paise % 1000 == 0
    assert r.low_paise <= 21_550 and r.high_paise >= 23_950


def test_other_design_class_excluded():
    assert price_range(lines(5, design="other"), DESIGN, NOW) is None


def test_headroom_bands():
    cap5 = {f"maker{i}": 60 for i in range(5)}  # 300 signed
    assert headroom_band(1000, {f"maker{i}": 60 for i in range(4)}) is Headroom.SUPPRESSED
    assert headroom_band(250, cap5) is Headroom.NONE
    assert headroom_band(400, cap5) is Headroom.SOME
    assert headroom_band(800, cap5) is Headroom.HIGH


def test_headroom_ignores_zero_capacity_makers():
    caps = {f"maker{i}": 60 for i in range(4)} | {"maker9": 0}
    assert headroom_band(500, caps) is Headroom.SUPPRESSED
