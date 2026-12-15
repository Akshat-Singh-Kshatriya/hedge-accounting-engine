# Hedge accounting engine: effectiveness testing and ineffectiveness under ASC 815 and IFRS 9

An engine that does what a valuation team checks for an audit client's hedge accounting. It documents each
hedge relationship, runs **prospective and retrospective effectiveness tests** (regression and dollar offset),
measures **ineffectiveness** (including the IFRS 9 **lower-of test** with a **hypothetical derivative**), and
generates the **journal entries under both IFRS 9 and US GAAP ASC 815** (post ASU 2017-12) for eight quarters.
It then reconciles the ledger back to the valuations.

## The three hedge relationships (31-Dec-2023 to 31-Dec-2025)

| | Hedge | Hedged item → instrument | Source of ineffectiveness |
|---|---|---|---|
| **H1** | Fair value hedge | USD 100m 5Y fixed-rate notes (SOFR benchmark component) → receive-fixed / pay-SOFR swap | Late designation (the swap is off-market at designation); credit risk in the swap |
| **H2** | Cash flow hedge | USD 50m Term SOFR + 1.75% loan → pay-fixed / receive compounded-SOFR swap | Index basis: compounded SOFR in arrears vs Term SOFR in advance; credit risk |
| **H3** | Cash flow hedge | Forecast EUR 20m inventory purchase → buy-EUR forward (spot element designated) | Purchase delayed 3 months past the forward's maturity |

## Results

| | H1 fair value hedge | H2 Term SOFR cash flow hedge | H3 FX cash flow hedge |
|---|---|---|---|
| Prospective regression (60 monthly shocks) | slope **-1.001**, R² 1.000 | slope **-0.950**, R² **0.988** | slope -1.000, R² 1.000 |
| Retrospective dollar offset, range over quarters | 96.0% to 97.3% | **82.6% to 124.2%** (twice near the edge) | 100.0% to 101.1% |
| Highly effective every quarter | Yes | Yes | Yes |
| Ineffectiveness in P&L to 31-Dec-2025 | -93k (same under both frameworks) | IFRS 9 **-27.8k**; ASC 815 **nil** (all to AOCI) | IFRS 9 +21.2k; ASC 815 nil |
| Closing OCI, 31-Dec-2025 | n/a | IFRS 9 -558k vs ASC 815 -586k | 0 under both (inventory sold) |

- **48 journal entries**, all balanced. The derivative account in the ledger **reconciles to the valuation every quarter
  under both frameworks** (tested), and the trial balance in Excel sums to zero.
- **Where IFRS 9 and ASC 815 differ** (shown in the SQL output and the tests):
  - *H2:* IFRS 9 books ineffectiveness in over-hedged quarters only (lower-of test) and reverses it when the hedge swings
    back (-70k in Q3-24, +70k in Q4-24). ASC 815 puts the entire change in AOCI while the hedge is highly effective.
  - *H3:* the forward element. IFRS 9 treats it as a cost of hedging, and because the hedged item is transaction-related,
    the forward element is basis-adjusted into inventory. ASC 815 amortises the forward points straight-line into cost of
    sales.
  - *H3 after the purchase:* IFRS 9 moves the reserves into inventory cost on purchase (basis adjustment). ASC 815 leaves
    them in AOCI until the inventory is sold, then reclassifies to cost of sales. **Cumulative P&L is identical** once the
    inventory is sold; only the timing and the balance-sheet presentation differ.
- **H1** loses USD 794k in P&L *before* designation: a swap held without hedge documentation gets no hedge accounting.
  Designating late also leaves the swap off-market against the benchmark component, which shows up as permanent
  ineffectiveness (dollar offset about 96%). With same-day designation and no credit risk the hedge is exactly 100%
  effective (tested).

Full report: [reports/hedge_report.md](reports/hedge_report.md) · journal: `reports/journal_entries.csv` ·
workbook: `reports/hedge_workbook.xlsx`

![offset](reports/figures/offset_by_quarter.png)
![regression](reports/figures/regression_tests.png)

## How it works
```
hedge/market.py         quarterly SOFR curves (Nelson-Siegel), Term SOFR basis, EURUSD, €STR; 60 historical shocks
hedge/instruments.py    clean valuation: benchmark component of the bond, OIS swap, Term SOFR hypothetical
                        derivative, FX forward split into spot and forward elements, credit adjustment
hedge/effectiveness.py  regression (slope -0.80 to -1.25, R² >= 0.80, F-test), dollar offset (80-125%),
                        small-dollar exemption, IFRS 9 lower-of test
hedge/relationships.py  H1/H2/H3: documentation, quarterly tests, ineffectiveness, journal entries per framework
hedge/ledger.py         double-entry journal (balanced-entry check, balances by framework)
hedge/run_hedge.py      SQLite register + ledger, SQL analytics, Excel re-performance, figures, report
```

## Key design decisions
- **Hypothetical derivative method** for cash flow hedges: a perfect hedge of the loan's actual terms (receive 3M Term
  SOFR, zero fair value at inception, no credit risk). The actual swap's credit adjustment and index basis are therefore
  measured as ineffectiveness, as IFRS 9 B6.5.5 and ASC 815-30-35 require.
- **Benchmark rate component** for the fair value hedge (ASC 815-20-25-6 / IFRS 9 6.3.7). The component is set at
  designation, so a late designation creates a measurable off-market mismatch.
- **Clean values throughout.** Periodic settlements go to interest expense, and changes in clean fair value go through the
  hedge accounting entries, so the derivative's carrying amount always equals its clean fair value.
- **Regression is the documented primary method.** Dollar offset is supplementary, with a small-dollar exemption, because
  dollar offset fails spuriously when the changes are tiny.
- **Excel re-performance:** dollar offset, pass/fail, the lower-of CFHR, `SLOPE` / `RSQ` / `INTERCEPT` on the 60 shocks,
  and a `SUMIFS` trial balance by framework all tie to Python with zero difference.

## SQL (SQLite)
`sql/schema.sql`: hedge register, effectiveness results and journal lines, plus a view that expands entries tagged
"Both" into each framework. `sql/hedge_queries.sql`: a control check that every entry balances; an OCI rollforward with
a running balance (`SUM(SUM(...)) OVER (PARTITION BY ... ORDER BY quarter)`); P&L ineffectiveness by quarter under each
framework; cumulative P&L / OCI / inventory by framework; the ASC 815 trial balance; and an effectiveness watch list.

## Run it
```powershell
python -m venv .venv; .venv\Scripts\activate; pip install -r requirements.txt
python -m hedge.run_hedge   # -> reports/, data/hedge.db
pytest                      # 10 tests
```
Tests: regression and dollar-offset rules; the lower-of test (over-hedge, under-hedge, opposite signs); every entry
balances under both frameworks; the derivative ledger equals fair value every quarter; a perfect fair value hedge has
zero ineffectiveness; IFRS 9 CFHR never exceeds the instrument's cumulative change while ASC 815 AOCI equals it; the FX
hedge ends with identical P&L under both frameworks but different OCI timing; and the pipeline outputs.

## Limitations
- Market history is stylised (shaped like 2024-25, not vendor data). Single-curve SOFR. The credit adjustment uses
  spread-adjusted discounting (see the CVA/DVA project for when that shortcut is and isn't acceptable).
- Realised SOFR for each settlement is approximated by the prior quarter's forward. Hedged-item interest accruals and
  basis-adjustment amortisation of the debt are outside the hedge-entry scope.
