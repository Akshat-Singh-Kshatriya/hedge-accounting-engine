"""Double-entry journal for hedge accounting entries. Amounts are signed: debit positive, credit negative."""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

DERIV = "Derivative asset / (liability)"
CASH = "Cash"
CFHR = "OCI: cash flow hedge reserve"
FWD_RES = "OCI: forward element reserve"
INEFF = "P&L: hedge ineffectiveness"
INT_HEDGE = "P&L: interest expense - fair value hedge adjustments"
INT = "P&L: interest expense"
UNDESIG = "P&L: derivative gains (undesignated)"
DEBT_BA = "Debt: fair value hedge basis adjustment"
INV = "Inventory"
AP = "Trade payables"
COGS = "P&L: cost of sales"


@dataclass
class Entry:
    relationship: str
    standard: str          # "IFRS 9", "ASC 815" or "Both"
    quarter: str
    description: str
    lines: list[tuple[str, float]]

    @property
    def balanced(self) -> bool:
        return abs(sum(a for _, a in self.lines)) < 1e-6


@dataclass
class Ledger:
    entries: list[Entry] = field(default_factory=list)

    def post(self, relationship, standard, quarter, description, *lines):
        lines = [(acct, float(a)) for acct, a in lines if abs(a) > 1e-9]
        if lines:
            e = Entry(relationship, standard, quarter, description, lines)
            if not e.balanced:
                raise ValueError(f"unbalanced entry: {description} {lines}")
            self.entries.append(e)

    def frame(self) -> pd.DataFrame:
        rows = []
        for k, e in enumerate(self.entries, 1):
            for acct, a in e.lines:
                rows.append({"je_id": k, "relationship": e.relationship, "standard": e.standard, "quarter": e.quarter,
                             "description": e.description, "account": acct,
                             "debit": a if a > 0 else 0.0, "credit": -a if a < 0 else 0.0})
        return pd.DataFrame(rows)

    def balance(self, account: str, relationship: str, standard: str, up_to: str) -> float:
        """Balance of an account under one standard (entries tagged 'Both' apply to each)."""
        return sum(a for e in self.entries
                   if e.relationship == relationship and e.standard in (standard, "Both") and e.quarter <= up_to
                   for acct, a in e.lines if acct == account)
