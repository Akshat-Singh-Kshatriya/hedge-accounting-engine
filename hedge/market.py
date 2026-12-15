"""Quarterly market history (31-Dec-2023 to 31-Dec-2025) and historical shocks for regression testing.

USD SOFR zero curves use Nelson-Siegel with a stylised level/slope path (inverted curve in 2023-24,
then easing). Levels are illustrative and shaped like the period, not vendor data.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

QUARTERS = ["2023-12-31", "2024-03-31", "2024-06-30", "2024-09-30", "2024-12-31",
            "2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31"]
NS_LEVEL = [0.0385, 0.0410, 0.0420, 0.0360, 0.0410, 0.0395, 0.0385, 0.0375, 0.0380]
NS_SLOPE = [0.0145, 0.0120, 0.0115, 0.0130, 0.0025, 0.0040, 0.0045, 0.0040, -0.0005]
NS_CURV, NS_TAU = -0.0060, 1.5
TERM_BASIS_BP = [5.0, 8.0, 6.0, 10.0, 4.0, 7.0, 9.0, 6.0, 8.0]      # 3M Term SOFR over compounded SOFR
EURUSD = [1.1040, 1.0790, 1.0710, 1.1130, 1.0350, 1.0810, 1.1720, 1.1730, 1.1700]
EUR_RATE = [0.0300, 0.0330, 0.0340, 0.0290, 0.0220, 0.0230, 0.0200, 0.0195, 0.0200]  # flat €STR zero


@dataclass(frozen=True)
class Curve:
    """Nelson-Siegel zero curve (continuous compounding); level/slope shifts support scenario shocks."""
    level: float
    slope: float
    curv: float = NS_CURV
    tau: float = NS_TAU

    def zero(self, T):
        T = np.maximum(np.asarray(T, float), 1e-6)
        x = T / self.tau
        f1 = (1 - np.exp(-x)) / x
        return self.level + self.slope * f1 + self.curv * (f1 - np.exp(-x))

    def df(self, T):
        T = np.asarray(T, float)
        return np.exp(-self.zero(T) * T)

    def shocked(self, d_level: float, d_slope: float) -> "Curve":
        return Curve(self.level + d_level, self.slope + d_slope, self.curv, self.tau)


@dataclass(frozen=True)
class MarketQ:
    q: int
    date: str
    usd: Curve
    term_basis: float
    eurusd: float
    eur_rate: float

    def eur_df(self, T):
        return np.exp(-self.eur_rate * np.asarray(T, float))


def market(q: int) -> MarketQ:
    return MarketQ(q, QUARTERS[q], Curve(NS_LEVEL[q], NS_SLOPE[q]), TERM_BASIS_BP[q] / 1e4, EURUSD[q], EUR_RATE[q])


def historical_shocks(n: int = 60, seed: int = 42) -> np.ndarray:
    """Monthly (d_level, d_slope, d_basis, d_ln_fx) shocks with a realistic covariance (5-year lookback)."""
    rng = np.random.default_rng(seed)
    sd = np.array([0.0018, 0.0015, 0.0002, 0.023])
    corr = np.array([[1.0, -0.35, 0.10, -0.15],
                     [-0.35, 1.0, 0.00, 0.05],
                     [0.10, 0.00, 1.0, 0.00],
                     [-0.15, 0.05, 0.00, 1.0]])
    cov = corr * np.outer(sd, sd)
    return rng.multivariate_normal(np.zeros(4), cov, size=n)
