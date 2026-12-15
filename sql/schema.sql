-- Hedge register and accounting ledger (SQLite). Loaded by hedge/run_hedge.py.
DROP VIEW IF EXISTS ledger_by_standard;
DROP TABLE IF EXISTS journal_lines;
DROP TABLE IF EXISTS effectiveness_results;
DROP TABLE IF EXISTS hedge_relationships;

CREATE TABLE hedge_relationships (
    relationship         TEXT PRIMARY KEY,
    hedge_type           TEXT NOT NULL CHECK (hedge_type IN ('Fair value hedge', 'Cash flow hedge')),
    designation_date     TEXT NOT NULL,
    hedged_item          TEXT NOT NULL,
    hedged_risk          TEXT NOT NULL,
    hedging_instrument   TEXT NOT NULL,
    effectiveness_method TEXT NOT NULL,
    ineffectiveness_sources TEXT
);

CREATE TABLE effectiveness_results (
    relationship      TEXT NOT NULL REFERENCES hedge_relationships(relationship),
    quarter           TEXT NOT NULL,
    derivative_fv     REAL,
    dollar_offset     REAL,
    reg_slope         REAL,
    reg_r2            REAL,
    highly_effective  INTEGER,
    PRIMARY KEY (relationship, quarter)
);

CREATE TABLE journal_lines (
    je_id        INTEGER NOT NULL,
    relationship TEXT NOT NULL REFERENCES hedge_relationships(relationship),
    standard     TEXT NOT NULL CHECK (standard IN ('IFRS 9', 'ASC 815', 'Both')),
    quarter      TEXT NOT NULL,
    description  TEXT,
    account      TEXT NOT NULL,
    debit        REAL NOT NULL DEFAULT 0,
    credit       REAL NOT NULL DEFAULT 0
);

-- One row per standard: entries tagged 'Both' apply under each framework.
CREATE VIEW ledger_by_standard AS
SELECT je_id, relationship, 'IFRS 9' AS framework, quarter, description, account, debit, credit
FROM journal_lines WHERE standard IN ('IFRS 9', 'Both')
UNION ALL
SELECT je_id, relationship, 'ASC 815' AS framework, quarter, description, account, debit, credit
FROM journal_lines WHERE standard IN ('ASC 815', 'Both');
