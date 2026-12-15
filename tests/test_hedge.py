import numpy as np
import pytest

from hedge.effectiveness import dollar_offset, dollar_offset_passes, is_small_dollar, lower_of, regression_test
from hedge.ledger import CFHR, DERIV, FWD_RES, Ledger
from hedge.market import QUARTERS
from hedge.relationships import cash_flow_hedge_fx, cash_flow_hedge_rates, fair_value_hedge, run_all


@pytest.fixture(scope="module")
def book():
    return run_all()


def test_regression_on_perfect_offset():
    x = np.linspace(-1e6, 1e6, 30)
    r = regression_test(x, -x)
    assert r.slope == pytest.approx(-1.0) and r.r2 == pytest.approx(1.0) and r.passed
    noisy = regression_test(x, -0.5 * x + np.random.default_rng(1).normal(0, 1e5, 30))
    assert not noisy.passed                                   # slope outside -0.8 / -1.25


def test_dollar_offset_band_and_small_dollar():
    assert dollar_offset(-90.0, 100.0) == pytest.approx(0.9)
    assert dollar_offset_passes(0.80) and dollar_offset_passes(1.25)
    assert not dollar_offset_passes(0.79) and not dollar_offset_passes(1.26)
    assert is_small_dollar(1_000.0, 50e6) and not is_small_dollar(500_000.0, 50e6)


def test_lower_of_test():
    assert lower_of(-120.0, -100.0) == -100.0                 # over-hedge: excess goes to P&L
    assert lower_of(-80.0, -100.0) == -80.0                   # under-hedge: whole change to OCI
    assert lower_of(50.0, -10.0) == 0.0                       # opposite signs: nothing deferred


def test_every_entry_balances(book):
    _, ledger = book
    assert all(e.balanced for e in ledger.entries)
    tb = ledger.frame()
    for std in ("IFRS 9", "ASC 815"):
        rows = tb[tb.standard.isin([std, "Both"])]
        assert rows.debit.sum() == pytest.approx(rows.credit.sum(), abs=1e-6)


def test_derivative_ledger_reconciles_to_fair_value(book):
    rels, ledger = book
    for rel in rels:
        t = rel["table"]
        fv_col = "derivative_fv" if "derivative_fv" in t else "forward_fv"
        for row in t.itertuples():
            for std in ("IFRS 9", "ASC 815"):
                bal = ledger.balance(DERIV, rel["name"], std, row.quarter)
                expected = getattr(row, fv_col) if row.quarter < "2025-06-30" or fv_col == "derivative_fv" else 0.0
                assert bal == pytest.approx(expected, abs=1e-4), (rel["name"], row.quarter, std)


def test_perfect_fair_value_hedge_has_no_ineffectiveness():
    rel = fair_value_hedge(Ledger(), credit=False, late_designation=False)
    t = rel["table"]
    assert t.ineffectiveness_pl.abs().max() < 1e-4
    assert t.dollar_offset.dropna().to_numpy() == pytest.approx(1.0)


def test_cash_flow_hedge_reserve_rules(book):
    rels, _ = book
    t = rels[1]["table"]
    assert (t.cfhr_ifrs9.abs() <= t.cum_d_instrument.abs() + 1e-9).all()        # IFRS 9 lower-of
    assert t.aoci_asc815.to_numpy() == pytest.approx(t.cum_d_instrument.to_numpy())  # ASC 815: all to AOCI
    assert t.ineffectiveness_ifrs9_period.abs().max() > 1_000                    # basis risk shows up


def test_fx_hedge_ends_with_same_pl_under_both_frameworks(book):
    rels, ledger = book
    name, end = rels[2]["name"], QUARTERS[-1]
    for std in ("IFRS 9", "ASC 815"):
        assert ledger.balance(CFHR, name, std, end) == pytest.approx(0.0, abs=1e-4)
        assert ledger.balance(FWD_RES, name, std, end) == pytest.approx(0.0, abs=1e-4)
    tb = ledger.frame()
    pl = {std: -(tb[(tb.relationship == name) & tb.standard.isin([std, "Both"]) & tb.account.str.startswith("P&L")]
                 .eval("debit - credit").sum()) for std in ("IFRS 9", "ASC 815")}
    assert pl["IFRS 9"] == pytest.approx(pl["ASC 815"], abs=1e-4)
    # but the timing differs: IFRS 9 empties OCI into inventory at purchase, ASC 815 keeps AOCI until the sale
    assert ledger.balance(CFHR, name, "IFRS 9", "2025-09-30") == pytest.approx(0.0, abs=1e-4)
    assert abs(ledger.balance(CFHR, name, "ASC 815", "2025-09-30")) > 1e5


def test_all_relationships_highly_effective(book):
    rels, _ = book
    for rel in rels:
        assert rel["prospective"].passed
        assert rel["table"].highly_effective.all()


def test_pipeline_outputs(tmp_path):
    from hedge.run_hedge import run
    run(tmp_path / "reports", tmp_path / "data")
    assert (tmp_path / "reports" / "hedge_workbook.xlsx").exists()
    text = (tmp_path / "reports" / "hedge_report.md").read_text(encoding="utf-8")
    assert "lower-of" in text and "unbalanced_entries" in text
