"""Calibration of the on-time probability: predicted vs simulated outcomes.

SYNTHETIC SIMULATION, NOT FIELD DATA.

Each synthetic maker has a TRUE on-time rate drawn from Beta(8, 2) (ASSUMED:
mostly reliable). We observe a short history for each maker (0-20 past
deliveries, ASSUMED), compute the model's ``p_on_time`` for random plans of
2-6 makers, then simulate the order with the true rates. Three scenarios:

  A. independent   - the world matches the model's independence assumption (as-built flat prior,
                     and again with an empirical-Bayes prior fitted to the cluster)
  B. shock-ignored - the world has a cluster-wide shock (monsoon, lacquer supply)
                     with probability 0.15 that the model does not know about
  C. shock-modelled - same world, model told common_shock=0.15

Reported: Brier score, mean predicted vs observed rate, and a reliability table.

    python -m sim.calibration     # writes reports/calibration.json
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.allocator import Plan, PlanLine  # noqa: E402
from core.reliability import History, calibration, p_on_time  # noqa: E402

TRUE_ALPHA, TRUE_BETA = 8, 2      # ASSUMED distribution of true maker reliability
SHOCK = 0.15                       # ASSUMED probability of a cluster-wide delay per order


def run(n_orders: int = 2000, n_makers: int = 60, seed: int = 11, write: bool = True) -> dict:
    rng = np.random.default_rng(seed)
    true = rng.beta(TRUE_ALPHA, TRUE_BETA, n_makers)
    hist = {}
    for i, r in enumerate(true):
        k = int(rng.integers(0, 21))
        on = int(rng.binomial(k, r))
        hist[f"m{i}"] = History(on, k - on)
    plans = []
    for _ in range(n_orders):
        size = int(rng.integers(2, 7))
        idx = rng.choice(n_makers, size=size, replace=False)
        plans.append(idx)

    def predict(idx, shock, h):
        plan = Plan("d", date(2026, 12, 31), 60 * len(idx), tuple(PlanLine(f"x{i}", f"m{i}", 60) for i in idx))
        return p_on_time(plan, h, n_sims=4000, seed=int(idx.sum()), common_shock=shock).p

    def outcome(idx, shock):
        ok = all(rng.random() < true[i] for i in idx)
        return ok and not (shock and rng.random() < SHOCK)

    # Empirical-Bayes prior: method-of-moments Beta fit to the cluster's observed on-time rates,
    # applied as pseudo-counts on top of core's Beta(1,1) (core is unchanged; ADR-002).
    rates = np.array([h.on_time / (h.on_time + h.late) for h in hist.values() if h.on_time + h.late >= 5])
    m, v = float(rates.mean()), float(rates.var()) or 1e-3
    strength = max(1.0, m * (1 - m) / v - 1)
    a0, b0 = m * strength, (1 - m) * strength
    eb_hist = {k: History(h.on_time + round(a0 - 1), h.late + round(b0 - 1)) for k, h in hist.items()}

    out = {}
    for name, world_shock, model_shock, prior in (
            ("independent", False, 0.0, "flat"), ("independent_empirical_prior", False, 0.0, "empirical"),
            ("shock_ignored", True, 0.0, "empirical"), ("shock_modelled", True, SHOCK, "empirical")):
        h_used = hist if prior == "flat" else eb_hist
        preds = [predict(i, model_shock, h_used) for i in plans]
        ys = [outcome(i, world_shock) for i in plans]
        cal = calibration(preds, ys, n_bins=5)
        out[name] = {"prior": prior, "brier": round(cal.brier, 4), "mean_predicted": round(float(np.mean(preds)), 3),
                     "observed_rate": round(float(np.mean(ys)), 3),
                     "bins": [{"bin_from": b[0], "mean_predicted": round(b[1], 3), "observed": round(b[2], 3), "n": b[3]}
                              for b in cal.bins]}
    report = {"label": "SYNTHETIC SIMULATION, NOT FIELD DATA",
              "assumptions": {"true_reliability": f"Beta({TRUE_ALPHA},{TRUE_BETA})", "history_len": "0-20",
                              "plan_size": "2-6 makers", "shock_probability": SHOCK, "orders": n_orders,
                              "model_prior": "Beta(1,1) as built; empirical = method-of-moments pseudo-counts",
                              "empirical_prior_fit": {"alpha": round(a0, 2), "beta": round(b0, 2)}, "seed": seed},
              "scenarios": out}
    if write:
        (ROOT / "reports").mkdir(exist_ok=True)
        (ROOT / "reports" / "calibration.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":  # pragma: no cover
    r = run()
    for k, v in r["scenarios"].items():
        print(f"{k:15s} brier {v['brier']:.4f}  predicted {v['mean_predicted']:.3f}  observed {v['observed_rate']:.3f}")
    print(r["label"])
