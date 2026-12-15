"""Valuation of hedged items, hedging instruments and hypothetical derivatives (clean values).

Times are in years from the valuation date. 'Clean' excludes accrued interest: periodic settlements and
coupon accruals go to interest expense, so the derivative's carrying amount equals its clean fair value.
"""
from __future__ import annotations

import numpy as np

from .market import Curve


def remaining(schedule: np.ndarray, t: float) -> tuple[np.ndarray, float]:
    """Payment times after t (as times from t) and the elapsed accrual of the period in progress."""
    future = schedule[schedule > t + 1e-9]
    paid = schedule[schedule <= t + 1e-9]
    last = paid[-1] if len(paid) else 0.0
    return future - t, t - last


def fixed_leg_clean(curve: Curve, N: float, K: float, tau: np.ndarray, alpha: float, elapsed: float) -> float:
    return N * K * (alpha * float(np.sum(curve.df(tau))) - elapsed)


def benchmark_bond_clean(curve: Curve, N: float, K_bench: float, tau: np.ndarray, alpha: float, elapsed: float) -> float:
    """Fair value of a fixed-rate bond attributable to the benchmark rate (SOFR) component: benchmark
    coupon plus principal discounted on the SOFR curve (ASC 815-20-25-6 / IFRS 9 6.3.7 risk component)."""
    if len(tau) == 0:
        return 0.0
    return fixed_leg_clean(curve, N, K_bench, tau, alpha, elapsed) + N * float(curve.df(tau[-1]))


def ois_swap_clean(curve: Curve, N: float, K: float, tau: np.ndarray, alpha: float, elapsed: float,
                   receive_fixed: bool) -> float:
    """Fixed vs compounded SOFR. Clean float leg = N (1 - P(t, T_n)) (the accrued compounding is excluded)."""
    if len(tau) == 0:
        return 0.0
    v = fixed_leg_clean(curve, N, K, tau, alpha, elapsed) - N * (1.0 - float(curve.df(tau[-1])))
    return v if receive_fixed else -v


def ois_forwards(curve: Curve, tau: np.ndarray, alpha: float) -> np.ndarray:
    start = np.concatenate([[0.0], tau[:-1]]) if len(tau) else tau
    return (curve.df(start) / curve.df(tau) - 1.0) / alpha


def term_sofr_swap(curve: Curve, basis: float, N: float, K: float, tau: np.ndarray, alpha: float,
                   pay_fixed: bool) -> float:
    """Hypothetical derivative for a Term-SOFR loan: receive 3M Term SOFR (forward OIS + basis), pay fixed.
    Valued on quarter-end reset dates, so there is no period in progress."""
    if len(tau) == 0:
        return 0.0
    df = curve.df(tau)
    v = N * alpha * float(np.sum((ois_forwards(curve, tau, alpha) + basis - K) * df))
    return v if pay_fixed else -v


def par_rate(curve: Curve, tau: np.ndarray, alpha: float, basis: float = 0.0) -> float:
    df = curve.df(tau)
    return float(np.sum((ois_forwards(curve, tau, alpha) + basis) * df) / np.sum(df))


def swap_expected_cashflows(curve: Curve, N: float, K: float, tau: np.ndarray, alpha: float, receive_fixed: bool):
    cf = N * alpha * (K - ois_forwards(curve, tau, alpha))
    return tau, (cf if receive_fixed else -cf)


def credit_adjustment(curve: Curve, times: np.ndarray, cfs: np.ndarray, s_cpty: float, s_own: float) -> float:
    """Non-performance risk adjustment by spread-adjusted discounting: counterparty spread when the swap
    is an asset, own spread when it is a liability (directional, uncollateralised hedging swaps)."""
    if len(times) == 0:
        return 0.0
    df = curve.df(times)
    pv = float(np.sum(cfs * df))
    s = s_cpty if pv > 0 else s_own
    return float(np.sum(cfs * df * (np.exp(-s * times) - 1.0)))


def fx_forward(spot: float, usd: Curve, eur_df, N_eur: float, K: float, T: float) -> dict:
    """Buy EUR forward (USD functional currency). Spot element measured on a discounted basis."""
    if T <= 1e-9:
        return {"fv": N_eur * (spot - K), "pd": 1.0}
    pd_, pf = float(usd.df(T)), float(eur_df(T))
    return {"fv": N_eur * (spot * pf - K * pd_), "pd": pd_}
