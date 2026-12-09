"""Probabilistic reliability modelling.

Each maker's on-time rate is a Beta posterior over her own delivery history.
``p_on_time`` runs a Monte Carlo over a plan: an order is on time only if every
maker in the plan delivers her share on time.

ASSUMPTIONS (state them wherever the number is shown):
  * Prior Beta(1, 1): a new maker with no history is treated as 50/50. This is
    a modelling choice, not a measurement.
  * Makers are independent. Shared shocks (monsoon, festival season, a lacquer
    supply delay) are NOT modelled unless ``common_shock`` is set, so the
    estimate is optimistic for clustered failures.
  * One delivery = one Bernoulli trial, regardless of lot size.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from core.allocator import Plan

PRIOR_ALPHA = 1.0  # ASSUMED
PRIOR_BETA = 1.0   # ASSUMED


@dataclass(frozen=True)
class History:
    on_time: int = 0
    late: int = 0

    def __post_init__(self) -> None:
        if self.on_time < 0 or self.late < 0:
            raise ValueError("counts must be non-negative")

    def posterior(self, prior_alpha: float = PRIOR_ALPHA, prior_beta: float = PRIOR_BETA) -> tuple[float, float]:
        return prior_alpha + self.on_time, prior_beta + self.late

    def mean(self, prior_alpha: float = PRIOR_ALPHA, prior_beta: float = PRIOR_BETA) -> float:
        a, b = self.posterior(prior_alpha, prior_beta)
        return a / (a + b)


def reliability_means(histories: Mapping[str, History]) -> dict[str, float]:
    """Point estimates the allocator uses to prefer reliable makers."""
    return {maker: h.mean() for maker, h in histories.items()}


@dataclass(frozen=True)
class OnTimeEstimate:
    p: float
    ci_low: float     # 95% Monte Carlo interval on p (sampling error only)
    ci_high: float
    n_sims: int
    assumptions: str = "synthetic model: Beta(1,1) prior, independent makers"


def p_on_time(
    plan: Plan,
    histories: Mapping[str, History],
    n_sims: int = 20_000,
    seed: int | None = 0,
    common_shock: float = 0.0,
) -> OnTimeEstimate:
    """Probability that every maker in the plan delivers on time.

    ``common_shock``: probability per simulation that a cluster-wide event
    makes the whole order late. Default 0 (ASSUMED none); set it to stress-test.
    """
    if n_sims <= 0:
        raise ValueError("n_sims must be positive")
    if not 0.0 <= common_shock <= 1.0:
        raise ValueError("common_shock must be in [0, 1]")
    rng = np.random.default_rng(seed)
    all_on_time = np.ones(n_sims, dtype=bool)
    for maker in plan.makers:
        a, b = histories.get(maker, History()).posterior()
        # Parameter uncertainty: draw her rate, then draw the outcome.
        rate = rng.beta(a, b, size=n_sims)
        all_on_time &= rng.random(n_sims) < rate
    if common_shock > 0:
        all_on_time &= rng.random(n_sims) >= common_shock
    p = float(all_on_time.mean())
    se = float(np.sqrt(max(p * (1 - p), 1e-12) / n_sims))
    return OnTimeEstimate(p=p, ci_low=max(0.0, p - 1.96 * se), ci_high=min(1.0, p + 1.96 * se), n_sims=n_sims)


@dataclass(frozen=True)
class Calibration:
    brier: float
    bins: tuple[tuple[float, float, float, int], ...]  # (bin_low, mean_pred, observed_rate, count)


def calibration(predictions: Sequence[float], outcomes: Sequence[bool], n_bins: int = 5) -> Calibration:
    """Check forecasts against what happened: Brier score and a reliability table."""
    p = np.asarray(predictions, dtype=float)
    y = np.asarray(outcomes, dtype=float)
    if p.shape != y.shape or p.size == 0:
        raise ValueError("predictions and outcomes must be non-empty and the same length")
    brier = float(np.mean((p - y) ** 2))
    edges = np.linspace(0, 1, n_bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, n_bins - 1)
    bins = []
    for b in range(n_bins):
        mask = idx == b
        if mask.any():
            bins.append((float(edges[b]), float(p[mask].mean()), float(y[mask].mean()), int(mask.sum())))
    return Calibration(brier=brier, bins=tuple(bins))
