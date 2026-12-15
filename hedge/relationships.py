"""The three hedge relationships: documentation, effectiveness tests, ineffectiveness and journal entries.

H1  Fair value hedge: fixed-rate debt hedged with a receive-fixed SOFR swap (benchmark rate component).
H2  Cash flow hedge: Term SOFR floating-rate loan hedged with a pay-fixed compounded-SOFR swap.
H3  Cash flow hedge: forecast EUR inventory purchase hedged with an FX forward (spot element designated).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .effectiveness import (dollar_offset, dollar_offset_passes, is_small_dollar, lower_of,
                            regression_test)
from .instruments import (benchmark_bond_clean, credit_adjustment, fx_forward, ois_forwards, ois_swap_clean,
                          par_rate, remaining, swap_expected_cashflows, term_sofr_swap)
from .ledger import (AP, CASH, CFHR, COGS, DEBT_BA, DERIV, FWD_RES, INEFF, INT, INT_HEDGE, INV, UNDESIG, Ledger)
from .market import QUARTERS, historical_shocks, market

S_CPTY, S_OWN = 0.0080, 0.0150      # counterparty bank / the Company's own credit spread
SHOCKS = historical_shocks()


def _row_common(q, cum_instr, cum_item, notional, reg):
    ratio = dollar_offset(cum_instr, cum_item)
    small = is_small_dollar(cum_item, notional)
    return {
        "quarter": QUARTERS[q], "dollar_offset": ratio, "dollar_offset_pass": dollar_offset_passes(ratio),
        "small_dollar": small, "reg_slope": reg.slope, "reg_r2": reg.r2, "reg_p_value": reg.p_value,
        "regression_pass": reg.passed,
        # Documented primary method is regression; dollar offset is supplementary and exempt when small-dollar.
        "highly_effective": reg.passed and (dollar_offset_passes(ratio) or small),
    }


# ------------------------------------------------------------------------------------------
def fair_value_hedge(ledger: Ledger, credit: bool = True, late_designation: bool = True) -> dict:
    name = "H1 Fair value hedge of fixed-rate debt"
    N, coupon, alpha = 100e6, 0.0510, 0.5
    schedule = np.arange(0.5, 5.0 + 1e-9, 0.5)          # 5Y semi-annual from 31-Dec-2023
    m0 = market(0)
    tau0, _ = remaining(schedule, 0.0)
    K_swap = round(par_rate(m0.usd, tau0, alpha), 4)      # swap traded at par on issue date
    q_des = 1 if late_designation else 0
    md = market(q_des)
    tau_d, _ = remaining(schedule, q_des / 4)
    K_bench = round(par_rate(md.usd, tau_d, alpha), 4) if late_designation else K_swap

    def values(q, curve=None):
        m = market(q)
        c = curve or m.usd
        tau, el = remaining(schedule, q / 4)
        item = benchmark_bond_clean(c, N, K_bench, tau, alpha, el)
        swap = ois_swap_clean(c, N, K_swap, tau, alpha, el, receive_fixed=True)
        adj = credit_adjustment(c, *swap_expected_cashflows(c, N, K_swap, tau, alpha, True), S_CPTY, S_OWN) if credit else 0.0
        return item, swap, adj

    def regression(q):
        item, swap, _ = values(q)
        base = market(q).usd
        d_item, d_swap = [], []
        for dl, ds, _, _ in SHOCKS:
            i2, s2, _ = values(q, base.shocked(dl, ds))
            d_item.append(-(i2 - item))        # hedged item is a liability: a fall in its value is a gain
            d_swap.append(s2 - swap)
        return regression_test(d_item, d_swap)

    i0, s0, a0 = values(0)
    ledger.post(name, "Both", QUARTERS[0], "Swap traded: initial recognition at fair value (upfront settlement)",
                (DERIV, s0 + a0), (CASH, -(s0 + a0)))
    rows, prev_fv = [], s0 + a0
    item_d, swap_d, adj_d = values(q_des)
    for q in range(0, 9):
        item, swap, adj = values(q)
        fv = swap + adj
        if q < q_des:
            continue
        if q == q_des:
            if q_des > 0:
                ledger.post(name, "Both", QUARTERS[q], "Swap fair value change before designation (no hedge accounting)",
                            (DERIV, fv - prev_fv), (UNDESIG, -(fv - prev_fv)))
            prev_fv, prev_item = fv, item
            rows.append({"quarter": QUARTERS[q], "hedged_item_fv": item, "swap_clean_fv": swap, "credit_adj": adj,
                         "derivative_fv": fv, "cum_d_instrument": 0.0, "cum_hedged_item_gain": 0.0,
                         "ineffectiveness_pl": 0.0, "dollar_offset": np.nan, "highly_effective": regression(q).passed,
                         "reg_slope": regression(q).slope, "reg_r2": regression(q).r2})
            continue
        d_fv, d_item = fv - prev_fv, item - prev_item
        ledger.post(name, "Both", QUARTERS[q], "Swap FV change and hedged-risk basis adjustment on the debt",
                    (DERIV, d_fv), (INT_HEDGE, -d_fv), (DEBT_BA, -d_item), (INT_HEDGE, d_item))
        cum_instr, cum_gain = fv - (swap_d + adj_d), -(item - item_d)
        rows.append({"quarter": QUARTERS[q], "hedged_item_fv": item, "swap_clean_fv": swap, "credit_adj": adj,
                     "derivative_fv": fv, "cum_d_instrument": cum_instr, "cum_hedged_item_gain": cum_gain,
                     "ineffectiveness_pl": d_fv - d_item,
                     **{k: v for k, v in _row_common(q, cum_instr, cum_gain, N, regression(q)).items() if k != "quarter"}})
        prev_fv, prev_item = fv, item
    return {"name": name, "type": "Fair value hedge", "table": pd.DataFrame(rows), "designation": QUARTERS[q_des],
            "prospective": regression(q_des),
            "doc": {
                "Hedged item": f"USD 100m 5-year fixed-rate notes, {coupon:.2%} semi-annual, issued 31-Dec-2023",
                "Hedged risk": f"Changes in fair value attributable to the SOFR benchmark rate component ({K_bench:.2%}, set at designation)",
                "Hedging instrument": f"Receive {K_swap:.2%} fixed / pay compounded SOFR swap, USD 100m, traded 31-Dec-2023",
                "Designation": f"{QUARTERS[q_des]}" + (" (late: swap traded a quarter earlier, so it is off-market at designation)" if late_designation else ""),
                "Effectiveness method": "Regression (prospective and retrospective), 60 monthly historical rate shocks; dollar offset supplementary",
                "Sources of ineffectiveness": "Off-market swap at designation (swap fixed rate differs from the benchmark component); counterparty/own credit in the swap",
            }}


# ------------------------------------------------------------------------------------------
def cash_flow_hedge_rates(ledger: Ledger, credit: bool = True) -> dict:
    name = "H2 Cash flow hedge of Term SOFR loan"
    N, alpha = 50e6, 0.25
    schedule = np.arange(0.25, 4.0 + 1e-9, 0.25)
    m0 = market(0)
    tau0, _ = remaining(schedule, 0.0)
    K_swap = round(par_rate(m0.usd, tau0, alpha), 4)                  # compounded-SOFR swap at par
    K_hypo = par_rate(m0.usd, tau0, alpha, m0.term_basis)             # hypothetical: Term SOFR at par (FV zero)

    def values(q, curve=None, basis=None):
        m = market(q)
        c = curve or m.usd
        b = m.term_basis if basis is None else basis
        tau, _ = remaining(schedule, q / 4)
        actual = ois_swap_clean(c, N, K_swap, tau, alpha, 0.0, receive_fixed=False)
        adj = credit_adjustment(c, *swap_expected_cashflows(c, N, K_swap, tau, alpha, False), S_CPTY, S_OWN) if credit else 0.0
        hypo = term_sofr_swap(c, b, N, K_hypo, tau, alpha, pay_fixed=True)
        return actual, adj, hypo

    def regression(q):
        a, _, h = values(q)
        m = market(q)
        x, y = [], []
        for dl, ds, db, _ in SHOCKS:
            a2, _, h2 = values(q, m.usd.shocked(dl, ds), m.term_basis + db)
            x.append(-(h2 - h))       # hedged item (forecast interest) moves opposite to the hypothetical derivative
            y.append(a2 - a)
        return regression_test(x, y)

    a0, adj0, h0 = values(0)
    ledger.post(name, "Both", QUARTERS[0], "Swap traded: initial recognition at fair value (upfront settlement)",
                (DERIV, a0 + adj0), (CASH, -(a0 + adj0)))
    rows, prev = [], {"fv": a0 + adj0, "ifrs_cfhr": 0.0}
    for q in range(0, 9):
        a, adj, h = values(q)
        fv = a + adj
        cum_a, cum_h = fv - (a0 + adj0), h - h0
        cfhr_ifrs = lower_of(cum_a, cum_h)
        if q > 0:
            d_fv = fv - prev["fv"]
            d_cfhr = cfhr_ifrs - prev["ifrs_cfhr"]
            ledger.post(name, "IFRS 9", QUARTERS[q], "Swap FV change: lower-of test to CFHR, excess to P&L",
                        (DERIV, d_fv), (CFHR, -d_cfhr), (INEFF, -(d_fv - d_cfhr)))
            ledger.post(name, "ASC 815", QUARTERS[q], "Swap FV change: entire change to AOCI (highly effective)",
                        (DERIV, d_fv), (CFHR, -d_fv))
            prev_curve = market(q - 1).usd
            fwd = ois_forwards(prev_curve, np.array([0.25]), alpha)[0]   # realised SOFR ~ prior-quarter forward
            settle = N * alpha * (fwd - K_swap)                          # pay fixed / receive SOFR
            ledger.post(name, "Both", QUARTERS[q], "Quarterly swap net settlement (hedged interest hits P&L)",
                        (CASH, settle), (INT, -settle))
        row = {"quarter": QUARTERS[q], "actual_swap_clean_fv": a, "credit_adj": adj, "derivative_fv": fv,
               "hypothetical_fv": h, "cum_d_instrument": cum_a, "cum_d_hypothetical": cum_h,
               "cfhr_ifrs9": cfhr_ifrs, "ineffectiveness_ifrs9_period": 0.0 if q == 0 else (fv - prev["fv"]) - (cfhr_ifrs - prev["ifrs_cfhr"]),
               "aoci_asc815": cum_a}
        if q > 0:
            row.update({k: v for k, v in _row_common(q, cum_a, -cum_h, N, regression(q)).items() if k != "quarter"})
        else:
            r = regression(0)
            row.update({"dollar_offset": np.nan, "reg_slope": r.slope, "reg_r2": r.r2, "highly_effective": r.passed})
        rows.append(row)
        prev = {"fv": fv, "ifrs_cfhr": cfhr_ifrs}
    return {"name": name, "type": "Cash flow hedge", "table": pd.DataFrame(rows), "designation": QUARTERS[0],
            "prospective": regression(0),
            "doc": {
                "Hedged item": "Variable interest on a USD 50m 4-year term loan paying 3M Term SOFR + 1.75%, quarterly",
                "Hedged risk": "Variability in cash flows from changes in the Term SOFR benchmark (credit spread excluded)",
                "Hedging instrument": f"Pay {K_swap:.2%} fixed / receive compounded SOFR in arrears, USD 50m, 4 years",
                "Hypothetical derivative": f"Pay {K_hypo:.4%} / receive 3M Term SOFR: matches the loan's terms, zero FV at inception",
                "Effectiveness method": "Hypothetical derivative method; regression on 60 monthly shocks (rates and Term-SOFR basis)",
                "Sources of ineffectiveness": "Index basis (compounded SOFR vs Term SOFR, fixing in arrears vs in advance); credit risk in the swap",
            }}


# ------------------------------------------------------------------------------------------
def cash_flow_hedge_fx(ledger: Ledger) -> dict:
    name = "H3 Cash flow hedge of forecast EUR purchase"
    N = 20e6
    q_des, q_fwd = 2, 6                      # designated 30-Jun-2024, forward matures 30-Jun-2025
    q_revised, q_purchase_new, q_sold = 4, 7, 8
    md = market(q_des)
    T0 = (q_fwd - q_des) / 4
    K = md.eurusd * float(md.eur_df(T0)) / float(md.usd.df(T0))   # at-market forward: zero fair value at inception
    S0 = md.eurusd
    total_fwd_points = N * (S0 - K)          # forward element at maturity (cost when K > S0)
    amort = total_fwd_points / (q_fwd - q_des)

    def purchase_q(q):
        return q_fwd if q < q_revised else q_purchase_new

    def values(q, spot=None):
        m = market(q)
        S = m.eurusd if spot is None else spot
        tF = max((q_fwd - q) / 4, 0.0)
        tP = max((purchase_q(q) - q) / 4, 0.0)
        f = fx_forward(S, m.usd, m.eur_df, N, K, tF)
        spot_el = N * (S - S0) * f["pd"]
        hypo = N * (S - S0) * (float(m.usd.df(tP)) if tP > 0 else 1.0)
        return f["fv"], spot_el, f["fv"] - spot_el, hypo

    def regression(q):
        fv, sp, _, hy = values(q)
        S = market(q).eurusd
        x, y = [], []
        for *_, dfx in SHOCKS:
            _, sp2, _, hy2 = values(q, S * np.exp(dfx))
            x.append(-(hy2 - hy))
            y.append(sp2 - sp)
        return regression_test(x, y)

    rows, prev = [], None
    for q in range(q_des, q_fwd + 1):
        fv, sp, fe, hy = values(q)
        cfhr_ifrs = lower_of(sp, hy)
        row = {"quarter": QUARTERS[q], "spot": market(q).eurusd, "forward_fv": fv, "spot_element": sp,
               "forward_element": fe, "hypothetical_fv": hy, "cfhr_ifrs9": cfhr_ifrs,
               "purchase_expected": QUARTERS[purchase_q(q)]}
        if prev is not None:
            d_fv, d_sp, d_fe = fv - prev["fv"], sp - prev["sp"], fe - prev["fe"]
            d_cfhr = cfhr_ifrs - prev["cfhr"]
            ledger.post(name, "IFRS 9", QUARTERS[q], "Forward FV change: spot element (lower-of) to CFHR, forward element to cost-of-hedging reserve",
                        (DERIV, d_fv), (CFHR, -d_cfhr), (FWD_RES, -d_fe), (INEFF, -(d_sp - d_cfhr)))
            ledger.post(name, "ASC 815", QUARTERS[q], "Forward FV change: spot element to AOCI; forward points amortised to cost of sales",
                        (DERIV, d_fv), (CFHR, -d_sp), (COGS, -amort), (FWD_RES, -(d_fe - amort)))
            row.update({k: v for k, v in _row_common(q, sp, -hy, N * S0, regression(q)).items() if k != "quarter"})
            row["ineffectiveness_ifrs9_period"] = d_sp - d_cfhr
        else:
            r = regression(q)
            row.update({"dollar_offset": np.nan, "reg_slope": r.slope, "reg_r2": r.r2, "highly_effective": r.passed,
                        "ineffectiveness_ifrs9_period": 0.0})
        rows.append(row)
        prev = {"fv": fv, "sp": sp, "fe": fe, "cfhr": cfhr_ifrs}

    # forward settles (net cash settlement in USD)
    ledger.post(name, "Both", QUARTERS[q_fwd], "Forward matures: net cash settlement", (CASH, prev["fv"]), (DERIV, -prev["fv"]))
    # purchase of inventory at the (delayed) forecast date
    cost = N * market(q_purchase_new).eurusd
    ledger.post(name, "Both", QUARTERS[q_purchase_new], "Inventory purchased (EUR 20m at spot)", (INV, cost), (AP, -cost))
    cfhr_bal = ledger.balance(CFHR, name, "IFRS 9", QUARTERS[q_purchase_new])
    fwd_bal = ledger.balance(FWD_RES, name, "IFRS 9", QUARTERS[q_purchase_new])
    ledger.post(name, "IFRS 9", QUARTERS[q_purchase_new], "Basis adjustment: CFHR and cost-of-hedging reserve into inventory cost (IFRS 9 6.5.11(d)(i))",
                (CFHR, -cfhr_bal), (FWD_RES, -fwd_bal), (INV, cfhr_bal + fwd_bal))
    # inventory sold
    for std in ("IFRS 9", "ASC 815"):
        inv = ledger.balance(INV, name, std, QUARTERS[q_sold])
        ledger.post(name, std, QUARTERS[q_sold], "Inventory sold", (COGS, inv), (INV, -inv))
    aoci = ledger.balance(CFHR, name, "ASC 815", QUARTERS[q_sold])
    ledger.post(name, "ASC 815", QUARTERS[q_sold], "Reclassify AOCI to cost of sales when the hedged item affects earnings (ASC 815-30-35-38)",
                (CFHR, -aoci), (COGS, aoci))
    return {"name": name, "type": "Cash flow hedge", "table": pd.DataFrame(rows), "designation": QUARTERS[q_des],
            "prospective": regression(q_des),
            "doc": {
                "Hedged item": f"Highly probable forecast purchase of EUR 20m inventory, expected {QUARTERS[q_fwd]}; revised at {QUARTERS[q_revised]} to {QUARTERS[q_purchase_new]} (still highly probable)",
                "Hedged risk": "EURUSD spot risk on the purchase price (USD functional currency)",
                "Hedging instrument": f"Buy EUR 20m forward at {K:.4f}, maturing {QUARTERS[q_fwd]}; spot element designated, forward element excluded",
                "Excluded component": "IFRS 9: forward element to cost-of-hedging reserve (transaction-related, basis-adjusted into inventory). ASC 815: forward points amortised straight-line to cost of sales, the rest to AOCI",
                "Effectiveness method": "Critical terms; regression on 60 monthly EURUSD shocks; dollar offset on the spot element",
                "Sources of ineffectiveness": "Timing: purchase delayed three months past the forward's maturity",
            },
            "forward_rate": K}


def run_all(credit: bool = True) -> tuple[list[dict], Ledger]:
    ledger = Ledger()
    rels = [fair_value_hedge(ledger, credit=credit), cash_flow_hedge_rates(ledger, credit=credit), cash_flow_hedge_fx(ledger)]
    return rels, ledger
