"""Run the hedge accounting engine: effectiveness tests, ineffectiveness, journals under IFRS 9 and ASC 815.

Outputs: reports/hedge_report.md, reports/hedge_workbook.xlsx (formula re-performance), figures,
and a SQLite hedge register + ledger (data/hedge.db) analysed with sql/hedge_queries.sql.

Run: python -m hedge.run_hedge
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Font, PatternFill  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

from .ledger import Ledger  # noqa: E402
from .relationships import run_all  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
HEAD, FILL = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="2E2E38")
USD = '#,##0;[Red](#,##0)'


def _series(rel: dict) -> pd.DataFrame:
    """Uniform view: cumulative change in the instrument, the hedged item (gain) and the hypothetical."""
    t = rel["table"]
    if rel["name"].startswith("H1"):
        return pd.DataFrame({"quarter": t.quarter, "instrument": t.cum_d_instrument, "item_gain": t.cum_hedged_item_gain,
                             "hypothetical": np.nan, "cfhr_python": np.nan})
    if rel["name"].startswith("H2"):
        return pd.DataFrame({"quarter": t.quarter, "instrument": t.cum_d_instrument, "item_gain": -t.cum_d_hypothetical,
                             "hypothetical": t.cum_d_hypothetical, "cfhr_python": t.cfhr_ifrs9})
    return pd.DataFrame({"quarter": t.quarter, "instrument": t.spot_element, "item_gain": -t.hypothetical_fv,
                         "hypothetical": t.hypothetical_fv, "cfhr_python": t.cfhr_ifrs9})


def run(reports: Path = ROOT / "reports", data: Path = ROOT / "data"):
    rels, ledger = run_all()
    reports.mkdir(parents=True, exist_ok=True)
    (reports / "figures").mkdir(exist_ok=True)
    data.mkdir(exist_ok=True)
    je = ledger.frame()
    je.to_csv(reports / "journal_entries.csv", index=False)
    con = _db(data / "hedge.db", rels, je)
    sql_out = [(n, pd.read_sql_query(q, con)) for n, q in _queries()]
    con.close()
    _workbook(reports / "hedge_workbook.xlsx", rels, je)
    _figures(rels, reports / "figures")
    _report(rels, ledger, sql_out, reports)
    return rels, ledger


def _db(path, rels, je):
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.executescript((ROOT / "sql" / "schema.sql").read_text())
    reg = pd.DataFrame([{
        "relationship": r["name"], "hedge_type": r["type"], "designation_date": r["designation"],
        "hedged_item": r["doc"]["Hedged item"], "hedged_risk": r["doc"]["Hedged risk"],
        "hedging_instrument": r["doc"]["Hedging instrument"], "effectiveness_method": r["doc"]["Effectiveness method"],
        "ineffectiveness_sources": r["doc"]["Sources of ineffectiveness"]} for r in rels])
    reg.to_sql("hedge_relationships", con, if_exists="append", index=False)
    eff = []
    for r in rels:
        t = r["table"]
        fv_col = "derivative_fv" if "derivative_fv" in t else "forward_fv"
        for row in t.itertuples():
            eff.append({"relationship": r["name"], "quarter": row.quarter, "derivative_fv": getattr(row, fv_col),
                        "dollar_offset": None if pd.isna(row.dollar_offset) else row.dollar_offset,
                        "reg_slope": row.reg_slope, "reg_r2": row.reg_r2, "highly_effective": int(bool(row.highly_effective))})
    pd.DataFrame(eff).to_sql("effectiveness_results", con, if_exists="append", index=False)
    je.to_sql("journal_lines", con, if_exists="append", index=False)
    con.commit()
    return con


def _queries():
    parts = re.split(r"^-- name:\s*(.+)$", (ROOT / "sql" / "hedge_queries.sql").read_text(), flags=re.M)
    return [(parts[i].strip(), parts[i + 1].strip()) for i in range(1, len(parts), 2)]


def _head(ws, row, labels, widths=None):
    for j, lab in enumerate(labels, 1):
        c = ws.cell(row=row, column=j, value=lab)
        c.font, c.fill = HEAD, FILL
    for j, w in enumerate(widths or [], 1):
        ws.column_dimensions[get_column_letter(j)].width = w


def _workbook(path: Path, rels: list[dict], je: pd.DataFrame) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Register"
    _head(ws, 1, ["Relationship", "Type", "Designated"] + list(rels[0]["doc"]), [34, 16, 12] + [55] * 6)
    for r in rels:
        ws.append([r["name"], r["type"], r["designation"]] + [r["doc"].get(k, "") for k in rels[0]["doc"]])

    for r in rels:
        s = _series(r)
        ws = wb.create_sheet(r["name"][:2] + "_Tests")
        ws["A1"] = r["name"]
        ws["A1"].font = Font(bold=True, size=12)
        cf = not r["name"].startswith("H1")
        _head(ws, 3, ["Quarter", "Cum. change: hedging instrument", "Cum. change: hedged item (gain)",
                      "Dollar offset (formula)", "80-125% pass", "Dollar offset (Python)"]
              + (["IFRS 9 CFHR: lower-of (formula)", "IFRS 9 CFHR (Python)", "Difference"] if cf else []),
              [12, 20, 20, 14, 11, 14, 22, 18, 11])
        for i, row in enumerate(s.itertuples(), start=4):
            py_ratio = r["table"].dollar_offset.iloc[i - 4]
            vals = [row.quarter, row.instrument, row.item_gain,
                    f'=IF(C{i}=0,"n/a",-B{i}/C{i})', f'=IF(C{i}=0,"n/a",AND(D{i}>=0.8,D{i}<=1.25))',
                    None if pd.isna(py_ratio) else py_ratio]
            if cf:
                vals += [f"=IF(SIGN(B{i})<>SIGN(-C{i}),0,SIGN(B{i})*MIN(ABS(B{i}),ABS(C{i})))", row.cfhr_python, f"=G{i}-H{i}"]
            ws.append(vals)
            for col in (2, 3, 7, 8):
                ws.cell(row=i, column=col).number_format = USD
            for col in (4, 6):
                ws.cell(row=i, column=col).number_format = "0.0%"

    ws = wb.create_sheet("Regression")
    ws["A1"] = "Prospective regression at designation: y = change in hedging instrument, x = change in hedged item (60 monthly shocks)"
    ws["A1"].font = Font(bold=True)
    col = 1
    for r in rels:
        reg = r["prospective"]
        L, R = get_column_letter(col), get_column_letter(col + 1)
        ws.cell(row=3, column=col, value=r["name"][:2] + " x: hedged item").font = Font(bold=True)
        ws.cell(row=3, column=col + 1, value="y: instrument").font = Font(bold=True)
        for k, (x, y) in enumerate(zip(reg.x, reg.y), start=4):
            ws.cell(row=k, column=col, value=float(x)).number_format = USD
            ws.cell(row=k, column=col + 1, value=float(y)).number_format = USD
        last = 3 + len(reg.x)
        stats_rows = [("Slope (formula)", f"=SLOPE({R}4:{R}{last},{L}4:{L}{last})"),
                      ("R-squared (formula)", f"=RSQ({R}4:{R}{last},{L}4:{L}{last})"),
                      ("Intercept (formula)", f"=INTERCEPT({R}4:{R}{last},{L}4:{L}{last})"),
                      ("Slope (Python)", reg.slope), ("R-squared (Python)", reg.r2),
                      ("Highly effective (formula)", f"=AND({R}{last + 2}>=-1.25,{R}{last + 2}<=-0.8,{R}{last + 3}>=0.8)")]
        for k, (lab, v) in enumerate(stats_rows, start=last + 2):
            ws.cell(row=k, column=col, value=lab)
            ws.cell(row=k, column=col + 1, value=v)
        ws.column_dimensions[L].width = 24
        ws.column_dimensions[R].width = 16
        col += 3

    ws = wb.create_sheet("Journal")
    _head(ws, 1, list(je.columns), [7, 36, 9, 11, 70, 44, 14, 14])
    for row in je.itertuples(index=False):
        ws.append(list(row))
    n = len(je) + 1
    for k in range(2, n + 1):
        ws.cell(row=k, column=7).number_format = ws.cell(row=k, column=8).number_format = USD

    ws = wb.create_sheet("Trial_Balance")
    _head(ws, 1, ["Account", "IFRS 9 balance (Dr +)", "ASC 815 balance (Dr +)"], [50, 20, 20])
    for k, acct in enumerate(sorted(je.account.unique()), start=2):
        def f(std):
            return (f'=SUMIFS(Journal!$G:$G,Journal!$F:$F,A{k},Journal!$C:$C,"{std}")+SUMIFS(Journal!$G:$G,Journal!$F:$F,A{k},Journal!$C:$C,"Both")'
                    f'-SUMIFS(Journal!$H:$H,Journal!$F:$F,A{k},Journal!$C:$C,"{std}")-SUMIFS(Journal!$H:$H,Journal!$F:$F,A{k},Journal!$C:$C,"Both")')
        ws.append([acct, f("IFRS 9"), f("ASC 815")])
        ws.cell(row=k, column=2).number_format = ws.cell(row=k, column=3).number_format = USD
    last = 1 + je.account.nunique()
    ws.cell(row=last + 1, column=1, value="Total (must be zero)").font = Font(bold=True)
    ws.cell(row=last + 1, column=2, value=f"=ROUND(SUM(B2:B{last}),2)")
    ws.cell(row=last + 1, column=3, value=f"=ROUND(SUM(C2:C{last}),2)")
    wb.save(path)


def _figures(rels, out: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6))
    for ax, r in zip(axes, rels):
        s = _series(r)
        x = np.arange(len(s))
        ax.bar(x - 0.2, s.instrument / 1e3, 0.4, label="Hedging instrument (cum.)", color="#2E86C1")
        ax.bar(x + 0.2, s.item_gain / 1e3, 0.4, label="Hedged item (cum.)", color="#F5B041")
        if r["name"][:2] != "H1":
            ax.plot(x, s.cfhr_python / 1e3, "k.--", label="IFRS 9 CFHR (lower-of)")
        ax.axhline(0, color="black", lw=0.6)
        ax.set_xticks(x, [q[2:7] for q in s.quarter], rotation=45, fontsize=8)
        ax.set_title(r["name"], fontsize=10)
        ax.set_ylabel("USD k")
    axes[0].legend(fontsize=8)
    axes[1].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "offset_by_quarter.png", dpi=130)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4))
    for ax, r in zip(axes, rels):
        reg = r["prospective"]
        ax.scatter(reg.x / 1e3, reg.y / 1e3, s=12, color="#5D6D7E")
        xs = np.linspace(reg.x.min(), reg.x.max(), 10)
        ax.plot(xs / 1e3, (reg.intercept + reg.slope * xs) / 1e3, color="#C0392B")
        ax.set_title(f"{r['name'][:2]}: slope {reg.slope:.3f}, R² {reg.r2:.3f}", fontsize=10)
        ax.set_xlabel("Change in hedged item (USD k)")
        ax.set_ylabel("Change in hedging instrument (USD k)")
    fig.tight_layout()
    fig.savefig(out / "regression_tests.png", dpi=130)
    plt.close(fig)


def _md(df: pd.DataFrame) -> str:
    def f(v):
        if isinstance(v, (bool, np.bool_)):
            return "Yes" if v else "No"
        if isinstance(v, (float, np.floating)):
            if np.isnan(v):
                return ""
            return f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.3f}"
        return str(v)
    return ("| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns) + "\n"
            + "\n".join("| " + " | ".join(f(v) for v in r) + " |" for r in df.itertuples(index=False)))


def _report(rels, ledger: Ledger, sql_out, out: Path) -> None:
    lines = ["# Hedge accounting: effectiveness testing and ineffectiveness measurement", "",
             "Three hedge relationships of a USD-functional company, 31-Dec-2023 to 31-Dec-2025, accounted for under both "
             "**IFRS 9** and **US GAAP ASC 815 (as amended by ASU 2017-12)**.", ""]
    for r in rels:
        t = r["table"]
        reg = r["prospective"]
        lines += [f"## {r['name']}", "", "| Documentation | |", "|---|---|"]
        lines += [f"| {k} | {v} |" for k, v in r["doc"].items()]
        lines += ["", f"**Prospective regression at designation ({r['designation']}):** slope {reg.slope:.3f}, "
                      f"R² {reg.r2:.3f}, F p-value {reg.p_value:.1e}: **{'highly effective' if reg.passed else 'NOT highly effective'}**.", ""]
        if r["name"].startswith("H1"):
            cols = {"quarter": "quarter", "derivative_fv": "swap FV (incl. credit)", "credit_adj": "credit adj.",
                    "cum_d_instrument": "cum. swap change", "cum_hedged_item_gain": "cum. hedged item gain",
                    "dollar_offset": "dollar offset", "ineffectiveness_pl": "P&L ineffectiveness (period)",
                    "highly_effective": "highly effective"}
        elif r["name"].startswith("H2"):
            cols = {"quarter": "quarter", "derivative_fv": "swap FV", "hypothetical_fv": "hypothetical FV",
                    "dollar_offset": "dollar offset", "cfhr_ifrs9": "IFRS 9 CFHR", "ineffectiveness_ifrs9_period": "IFRS 9 P&L ineffectiveness",
                    "aoci_asc815": "ASC 815 AOCI", "highly_effective": "highly effective"}
        else:
            cols = {"quarter": "quarter", "spot": "EURUSD", "forward_fv": "forward FV", "spot_element": "spot element",
                    "forward_element": "forward element", "hypothetical_fv": "hypothetical", "dollar_offset": "dollar offset",
                    "ineffectiveness_ifrs9_period": "IFRS 9 P&L ineffectiveness", "purchase_expected": "purchase expected"}
        lines += [_md(t[list(cols)].rename(columns=cols)), ""]
    lines += ["## Key judgements and findings", "",
              "- **H1:** the swap was designated a quarter after it was traded, so the benchmark component set at designation "
              "differs from the swap's fixed rate. That off-market element, plus the swap's credit adjustment, is the whole of "
              "the ineffectiveness (the dollar offset settles at about 96%). With same-day designation and no credit risk the "
              "hedge is perfectly effective (tested).",
              "- **H2:** compounded SOFR (in arrears) vs Term SOFR (in advance) is the basis risk. The regression slope is about "
              "-0.95, not -1. Under IFRS 9 the lower-of test books ineffectiveness only in over-hedged quarters and reverses it "
              "later; under ASC 815 the whole change goes to AOCI while the hedge stays highly effective.",
              "- **H3:** delaying the forecast purchase by three months (still highly probable, so no de-designation) makes the "
              "hedged item's discounted spot change smaller than the forward's: a small over-hedge, recognised in P&L under "
              "IFRS 9 only.",
              "- **Frameworks differ on H3 after the purchase:** IFRS 9 moves the cash flow hedge reserve and cost-of-hedging "
              "reserve into the inventory cost (basis adjustment). ASC 815 keeps AOCI until the inventory is sold, then "
              "reclassifies it to cost of sales. Once the inventory is sold, cumulative P&L is the same under both.",
              "", "## SQL analytics on the ledger (`sql/hedge_queries.sql`)"]
    for name, df in sql_out:
        lines += ["", f"### {name}", _md(df)]
    lines += ["", "## Figures", "![offset](figures/offset_by_quarter.png)", "", "![regression](figures/regression_tests.png)", ""]
    (out / "hedge_report.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    rels, ledger = run()
    print(open(ROOT / "reports" / "hedge_report.md", encoding="utf-8").read()[:6000])
