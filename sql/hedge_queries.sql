-- name: Every journal entry balances (control check)
SELECT standard, COUNT(*) AS entries, ROUND(SUM(d), 2) AS total_debits, ROUND(SUM(c), 2) AS total_credits,
       SUM(ABS(d - c) > 0.01) AS unbalanced_entries
FROM (SELECT je_id, standard, SUM(debit) AS d, SUM(credit) AS c FROM journal_lines GROUP BY je_id, standard)
GROUP BY standard;

-- name: OCI rollforward by relationship and framework (credit balance = cumulative gain)
SELECT relationship, framework, quarter,
       ROUND(SUM(credit - debit), 0) AS oci_movement,
       ROUND(SUM(SUM(credit - debit)) OVER (PARTITION BY relationship, framework ORDER BY quarter), 0) AS oci_balance
FROM ledger_by_standard
WHERE account LIKE 'OCI:%'
GROUP BY relationship, framework, quarter
ORDER BY relationship, framework, quarter;

-- name: Hedge ineffectiveness recognised in P&L by quarter (IFRS 9 vs ASC 815)
SELECT quarter,
       ROUND(SUM(CASE WHEN framework = 'IFRS 9'  THEN credit - debit ELSE 0 END), 0) AS ifrs9_gain_loss,
       ROUND(SUM(CASE WHEN framework = 'ASC 815' THEN credit - debit ELSE 0 END), 0) AS asc815_gain_loss
FROM ledger_by_standard
WHERE account IN ('P&L: hedge ineffectiveness', 'P&L: interest expense - fair value hedge adjustments')
GROUP BY quarter
ORDER BY quarter;

-- name: Where the frameworks differ: total P&L and OCI per relationship to 31-Dec-2025
SELECT relationship, framework,
       ROUND(SUM(CASE WHEN account LIKE 'P&L:%' THEN credit - debit ELSE 0 END), 0) AS cumulative_pl_gain,
       ROUND(SUM(CASE WHEN account LIKE 'OCI:%' THEN credit - debit ELSE 0 END), 0) AS closing_oci,
       ROUND(SUM(CASE WHEN account = 'Inventory' THEN debit - credit ELSE 0 END), 0) AS closing_inventory
FROM ledger_by_standard
GROUP BY relationship, framework
ORDER BY relationship, framework;

-- name: Trial balance at 31-Dec-2025 (ASC 815)
SELECT account, ROUND(SUM(debit), 0) AS debits, ROUND(SUM(credit), 0) AS credits,
       ROUND(SUM(debit - credit), 0) AS balance_dr_cr
FROM ledger_by_standard
WHERE framework = 'ASC 815'
GROUP BY account
ORDER BY account;

-- name: Effectiveness watch list (dollar offset close to the 80-125% band)
SELECT relationship, quarter, ROUND(dollar_offset, 3) AS dollar_offset, ROUND(reg_slope, 3) AS slope,
       ROUND(reg_r2, 3) AS r2,
       CASE WHEN dollar_offset NOT BETWEEN 0.80 AND 1.25 THEN 'Outside band'
            WHEN dollar_offset NOT BETWEEN 0.85 AND 1.20 THEN 'Near the edge: monitor'
            ELSE 'Comfortable' END AS status
FROM effectiveness_results
WHERE dollar_offset IS NOT NULL AND dollar_offset NOT BETWEEN 0.85 AND 1.20
ORDER BY relationship, quarter;
