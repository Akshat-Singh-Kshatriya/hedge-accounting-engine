# Hedge accounting: effectiveness testing and ineffectiveness measurement

Three hedge relationships of a USD-functional company, 31-Dec-2023 to 31-Dec-2025, accounted for under both **IFRS 9** and **US GAAP ASC 815 (as amended by ASU 2017-12)**.

## H1 Fair value hedge of fixed-rate debt

| Documentation | |
|---|---|
| Hedged item | USD 100m 5-year fixed-rate notes, 5.10% semi-annual, issued 31-Dec-2023 |
| Hedged risk | Changes in fair value attributable to the SOFR benchmark rate component (4.13%, set at designation) |
| Hedging instrument | Receive 4.18% fixed / pay compounded SOFR swap, USD 100m, traded 31-Dec-2023 |
| Designation | 2024-03-31 (late: swap traded a quarter earlier, so it is off-market at designation) |
| Effectiveness method | Regression (prospective and retrospective), 60 monthly historical rate shocks; dollar offset supplementary |
| Sources of ineffectiveness | Off-market swap at designation (swap fixed rate differs from the benchmark component); counterparty/own credit in the swap |

**Prospective regression at designation (2024-03-31):** slope -1.001, R² 1.000, F p-value 1.0e-225: **highly effective**.

| quarter | swap FV (incl. credit) | credit adj. | cum. swap change | cum. hedged item gain | dollar offset | P&L ineffectiveness (period) | highly effective |
|---|---|---|---|---|---|---|---|
| 2024-03-31 | -809,475 | 1,026 | 0.000 | 0.000 |  | 0.000 | Yes |
| 2024-06-30 | -1,139,878 | 20,514 | -330,402 | 339,457 | 0.973 | 9,055 | Yes |
| 2024-09-30 | 965,432 | -32,437 | 1,774,907 | -1,826,717 | 0.972 | -60,864 | Yes |
| 2024-12-31 | 417,773 | -9,534 | 1,227,249 | -1,266,640 | 0.969 | 12,418 | Yes |
| 2025-03-31 | 704,737 | -17,220 | 1,514,212 | -1,571,675 | 0.963 | -18,071 | Yes |
| 2025-06-30 | 914,622 | -17,667 | 1,724,097 | -1,792,439 | 0.962 | -10,880 | Yes |
| 2025-09-30 | 1,195,078 | -22,555 | 2,004,553 | -2,088,368 | 0.960 | -15,473 | Yes |
| 2025-12-31 | 1,519,208 | -21,373 | 2,328,683 | -2,421,794 | 0.962 | -9,296 | Yes |

## H2 Cash flow hedge of Term SOFR loan

| Documentation | |
|---|---|
| Hedged item | Variable interest on a USD 50m 4-year term loan paying 3M Term SOFR + 1.75%, quarterly |
| Hedged risk | Variability in cash flows from changes in the Term SOFR benchmark (credit spread excluded) |
| Hedging instrument | Pay 4.23% fixed / receive compounded SOFR in arrears, USD 50m, 4 years |
| Hypothetical derivative | Pay 4.2775% / receive 3M Term SOFR: matches the loan's terms, zero FV at inception |
| Effectiveness method | Hypothetical derivative method; regression on 60 monthly shocks (rates and Term-SOFR basis) |
| Sources of ineffectiveness | Index basis (compounded SOFR vs Term SOFR, fixing in arrears vs in advance); credit risk in the swap |

**Prospective regression at designation (2023-12-31):** slope -0.950, R² 0.988, F p-value 4.8e-57: **highly effective**.

| quarter | swap FV | hypothetical FV | dollar offset | IFRS 9 CFHR | IFRS 9 P&L ineffectiveness | ASC 815 AOCI | highly effective |
|---|---|---|---|---|---|---|---|
| 2023-12-31 | 6,703 | 0.000 |  | 0.000 | 0.000 | 0.000 | Yes |
| 2024-03-31 | 304,464 | 360,375 | 0.826 | 297,761 | 0.000 | 297,761 | Yes |
| 2024-06-30 | 446,019 | 468,749 | 0.937 | 439,316 | 0.000 | 439,316 | Yes |
| 2024-09-30 | -351,665 | -288,585 | 1.242 | -288,585 | -69,782 | -358,367 | Yes |
| 2024-12-31 | -240,816 | -258,827 | 0.956 | -247,519 | 69,782 | -247,519 | Yes |
| 2025-03-31 | -317,484 | -297,453 | 1.090 | -297,453 | -26,733 | -324,186 | Yes |
| 2025-06-30 | -365,711 | -324,754 | 1.147 | -324,754 | -20,927 | -372,413 | Yes |
| 2025-09-30 | -449,783 | -446,206 | 1.023 | -446,206 | 37,380 | -456,485 | Yes |
| 2025-12-31 | -579,279 | -558,191 | 1.050 | -558,191 | -17,510 | -585,981 | Yes |

## H3 Cash flow hedge of forecast EUR purchase

| Documentation | |
|---|---|
| Hedged item | Highly probable forecast purchase of EUR 20m inventory, expected 2025-06-30; revised at 2024-12-31 to 2025-09-30 (still highly probable) |
| Hedged risk | EURUSD spot risk on the purchase price (USD functional currency) |
| Hedging instrument | Buy EUR 20m forward at 1.0873, maturing 2025-06-30; spot element designated, forward element excluded |
| Excluded component | IFRS 9: forward element to cost-of-hedging reserve (transaction-related, basis-adjusted into inventory). ASC 815: forward points amortised straight-line to cost of sales, the rest to AOCI |
| Effectiveness method | Critical terms; regression on 60 monthly EURUSD shocks; dollar offset on the spot element |
| Sources of ineffectiveness | Timing: purchase delayed three months past the forward's maturity |

**Prospective regression at designation (2024-06-30):** slope -1.000, R² 1.000, F p-value 0.0e+00: **highly effective**.

| quarter | EURUSD | forward FV | spot element | forward element | hypothetical | dollar offset | IFRS 9 P&L ineffectiveness | purchase expected |
|---|---|---|---|---|---|---|---|---|
| 2024-06-30 | 1.071 | 0.000 | 0.000 | 0.000 | 0.000 |  | 0.000 | 2025-06-30 |
| 2024-09-30 | 1.113 | 759,292 | 812,033 | -52,741 | 812,033 | 1.000 | 0.000 | 2025-06-30 |
| 2024-12-31 | 1.035 | -816,900 | -704,924 | -111,976 | -697,734 | 1.010 | -7,190 | 2025-09-30 |
| 2025-03-31 | 1.081 | -18,643 | 197,875 | -216,517 | 195,834 | 1.010 | 9,231 | 2025-09-30 |
| 2025-06-30 | 1.172 | 1,694,217 | 2,020,000 | -325,783 | 1,998,802 | 1.011 | 19,157 | 2025-09-30 |

## Key judgements and findings

- **H1:** the swap was designated a quarter after it was traded, so the benchmark component set at designation differs from the swap's fixed rate. That off-market element, plus the swap's credit adjustment, is the whole of the ineffectiveness (the dollar offset settles at about 96%). With same-day designation and no credit risk the hedge is perfectly effective (tested).
- **H2:** compounded SOFR (in arrears) vs Term SOFR (in advance) is the basis risk. The regression slope is about -0.95, not -1. Under IFRS 9 the lower-of test books ineffectiveness only in over-hedged quarters and reverses it later; under ASC 815 the whole change goes to AOCI while the hedge stays highly effective.
- **H3:** delaying the forecast purchase by three months (still highly probable, so no de-designation) makes the hedged item's discounted spot change smaller than the forward's: a small over-hedge, recognised in P&L under IFRS 9 only.
- **Frameworks differ on H3 after the purchase:** IFRS 9 moves the cash flow hedge reserve and cost-of-hedging reserve into the inventory cost (basis adjustment). ASC 815 keeps AOCI until the inventory is sold, then reclassifies it to cost of sales. Once the inventory is sold, cumulative P&L is the same under both.

## SQL analytics on the ledger (`sql/hedge_queries.sql`)

### Every journal entry balances (control check)
| standard | entries | total_debits | total_credits | unbalanced_entries |
|---|---|---|---|---|
| ASC 815 | 14 | 32,330,376 | 32,330,376 | 0 |
| Both | 20 | 34,747,354 | 34,747,354 | 0 |
| IFRS 9 | 14 | 30,622,623 | 30,622,623 | 0 |

### OCI rollforward by relationship and framework (credit balance = cumulative gain)
| relationship | framework | quarter | oci_movement | oci_balance |
|---|---|---|---|---|
| H2 Cash flow hedge of Term SOFR loan | ASC 815 | 2024-03-31 | 297,761 | 297,761 |
| H2 Cash flow hedge of Term SOFR loan | ASC 815 | 2024-06-30 | 141,555 | 439,316 |
| H2 Cash flow hedge of Term SOFR loan | ASC 815 | 2024-09-30 | -797,684 | -358,367 |
| H2 Cash flow hedge of Term SOFR loan | ASC 815 | 2024-12-31 | 110,849 | -247,519 |
| H2 Cash flow hedge of Term SOFR loan | ASC 815 | 2025-03-31 | -76,668 | -324,186 |
| H2 Cash flow hedge of Term SOFR loan | ASC 815 | 2025-06-30 | -48,227 | -372,413 |
| H2 Cash flow hedge of Term SOFR loan | ASC 815 | 2025-09-30 | -84,072 | -456,485 |
| H2 Cash flow hedge of Term SOFR loan | ASC 815 | 2025-12-31 | -129,496 | -585,981 |
| H2 Cash flow hedge of Term SOFR loan | IFRS 9 | 2024-03-31 | 297,761 | 297,761 |
| H2 Cash flow hedge of Term SOFR loan | IFRS 9 | 2024-06-30 | 141,555 | 439,316 |
| H2 Cash flow hedge of Term SOFR loan | IFRS 9 | 2024-09-30 | -727,902 | -288,585 |
| H2 Cash flow hedge of Term SOFR loan | IFRS 9 | 2024-12-31 | 41,067 | -247,519 |
| H2 Cash flow hedge of Term SOFR loan | IFRS 9 | 2025-03-31 | -49,935 | -297,453 |
| H2 Cash flow hedge of Term SOFR loan | IFRS 9 | 2025-06-30 | -27,300 | -324,754 |
| H2 Cash flow hedge of Term SOFR loan | IFRS 9 | 2025-09-30 | -121,452 | -446,206 |
| H2 Cash flow hedge of Term SOFR loan | IFRS 9 | 2025-12-31 | -111,986 | -558,191 |
| H3 Cash flow hedge of forecast EUR purchase | ASC 815 | 2024-09-30 | 840,738 | 840,738 |
| H3 Cash flow hedge of forecast EUR purchase | ASC 815 | 2024-12-31 | -1,494,746 | -654,008 |
| H3 Cash flow hedge of forecast EUR purchase | ASC 815 | 2025-03-31 | 879,703 | 225,695 |
| H3 Cash flow hedge of forecast EUR purchase | ASC 815 | 2025-06-30 | 1,794,305 | 2,020,000 |
| H3 Cash flow hedge of forecast EUR purchase | ASC 815 | 2025-12-31 | -2,020,000 | 0.000 |
| H3 Cash flow hedge of forecast EUR purchase | IFRS 9 | 2024-09-30 | 759,292 | 759,292 |
| H3 Cash flow hedge of forecast EUR purchase | IFRS 9 | 2024-12-31 | -1,569,001 | -809,709 |
| H3 Cash flow hedge of forecast EUR purchase | IFRS 9 | 2025-03-31 | 789,026 | -20,683 |
| H3 Cash flow hedge of forecast EUR purchase | IFRS 9 | 2025-06-30 | 1,693,702 | 1,673,019 |
| H3 Cash flow hedge of forecast EUR purchase | IFRS 9 | 2025-09-30 | -1,673,019 | 0.000 |

### Hedge ineffectiveness recognised in P&L by quarter (IFRS 9 vs ASC 815)
| quarter | ifrs9_gain_loss | asc815_gain_loss |
|---|---|---|
| 2024-06-30 | 9,055 | 9,055 |
| 2024-09-30 | -130,646 | -60,864 |
| 2024-12-31 | 75,010 | 12,418 |
| 2025-03-31 | -35,573 | -18,071 |
| 2025-06-30 | -12,649 | -10,880 |
| 2025-09-30 | 21,907 | -15,473 |
| 2025-12-31 | -26,806 | -9,296 |

### Where the frameworks differ: total P&L and OCI per relationship to 31-Dec-2025
| relationship | framework | cumulative_pl_gain | closing_oci | closing_inventory |
|---|---|---|---|---|
| H1 Fair value hedge of fixed-rate debt | ASC 815 | -887,420 | 0.000 | 0.000 |
| H1 Fair value hedge of fixed-rate debt | IFRS 9 | -887,420 | 0.000 | 0.000 |
| H2 Cash flow hedge of Term SOFR loan | ASC 815 | 437,413 | -585,981 | 0.000 |
| H2 Cash flow hedge of Term SOFR loan | IFRS 9 | 409,623 | -558,191 | 0.000 |
| H3 Cash flow hedge of forecast EUR purchase | ASC 815 | -21,765,783 | 0.000 | 0.000 |
| H3 Cash flow hedge of forecast EUR purchase | IFRS 9 | -21,765,783 | 0.000 | 0.000 |

### Trial balance at 31-Dec-2025 (ASC 815)
| account | debits | credits | balance_dr_cr |
|---|---|---|---|
| Cash | 2,163,736 | 23,643 | 2,140,093 |
| Debt: fair value hedge basis adjustment | 899,534 | 3,321,328 | -2,421,794 |
| Derivative asset / (liability) | 7,034,020 | 6,094,091 | 939,929 |
| Inventory | 23,460,000 | 23,460,000 | 0.000 |
| OCI: cash flow hedge reserve | 4,673,103 | 4,087,122 | 585,981 |
| OCI: forward element reserve | 50,916 | 50,916 | 0.000 |
| P&L: cost of sales | 23,785,783 | 2,020,000 | 21,765,783 |
| P&L: derivative gains (undesignated) | 794,309 | 0.000 | 794,309 |
| P&L: interest expense | 16,940 | 454,353 | -437,413 |
| P&L: interest expense - fair value hedge adjustments | 4,199,389 | 4,106,278 | 93,111 |
| Trade payables | 0.000 | 23,460,000 | -23,460,000 |

### Effectiveness watch list (dollar offset close to the 80-125% band)
| relationship | quarter | dollar_offset | slope | r2 | status |
|---|---|---|---|---|---|
| H2 Cash flow hedge of Term SOFR loan | 2024-03-31 | 0.826 | -0.950 | 0.988 | Near the edge: monitor |
| H2 Cash flow hedge of Term SOFR loan | 2024-09-30 | 1.242 | -0.951 | 0.988 | Near the edge: monitor |

## Figures
![offset](figures/offset_by_quarter.png)

![regression](figures/regression_tests.png)
