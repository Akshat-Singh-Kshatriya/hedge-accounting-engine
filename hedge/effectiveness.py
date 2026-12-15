"""Effectiveness assessment and ineffectiveness measurement.

ASC 815 'highly effective' is commonly evidenced by: regression slope between -0.80 and -1.25,
R-squared >= 0.80 and a significant F-statistic; or a dollar-offset ratio between 80% and 125%.
IFRS 9 has no bright line (economic relationship, credit risk not dominant, hedge ratio), but the
same quantitative evidence is typically used and ineffectiveness is measured with the lower-of test.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import stats

SLOPE_BAND = (-1.25, -0.80)
R2_MIN = 0.80
DOLLAR_OFFSET_BAND = (0.80, 1.25)


@dataclass
class RegressionResult:
    slope: float
    intercept: float
    r2: float
    f_stat: float
    p_value: float
    n: int
    x: np.ndarray | None = None
    y: np.ndarray | None = None

    @property
    def passed(self) -> bool:
        return SLOPE_BAND[0] <= self.slope <= SLOPE_BAND[1] and self.r2 >= R2_MIN and self.p_value < 0.05


def regression_test(d_hedged_item, d_instrument) -> RegressionResult:
    """Regress the change in the hedging instrument (y) on the change in the hedged item (x)."""
    x, y = np.asarray(d_hedged_item, float), np.asarray(d_instrument, float)
    lr = stats.linregress(x, y)
    n = len(x)
    r2 = lr.rvalue ** 2
    f = r2 / (1 - r2) * (n - 2) if r2 < 1 else np.inf
    return RegressionResult(lr.slope, lr.intercept, r2, f, stats.f.sf(f, 1, n - 2) if np.isfinite(f) else 0.0, n, x, y)


def dollar_offset(cum_instrument: float, cum_hedged_item: float) -> float:
    """Ratio of the cumulative change in the instrument to the cumulative change in the hedged item (offsetting sign)."""
    if cum_hedged_item == 0:
        return float("nan")
    return -cum_instrument / cum_hedged_item


def dollar_offset_passes(ratio: float) -> bool:
    return DOLLAR_OFFSET_BAND[0] <= ratio <= DOLLAR_OFFSET_BAND[1]


def is_small_dollar(cum_hedged_item: float, notional: float, threshold: float = 0.0025) -> bool:
    """Changes too small for a ratio to mean anything (the 'small dollar' problem)."""
    return abs(cum_hedged_item) < threshold * notional


def lower_of(cum_instrument: float, cum_hypothetical: float) -> float:
    """IFRS 9 6.5.11 / IAS 39: cash flow hedge reserve = lesser (in absolute amount) of the cumulative change
    in the hedging instrument and of the hedged item (measured by the hypothetical derivative)."""
    if np.sign(cum_instrument) != np.sign(cum_hypothetical):
        return 0.0
    return float(np.sign(cum_instrument) * min(abs(cum_instrument), abs(cum_hypothetical)))
