CREATE TABLE IF NOT EXISTS aionc_transfers (
 id TEXT PRIMARY KEY,
 sender TEXT NOT NULL,
 recipient TEXT NOT NULL,
 units INTEGER NOT NULL CHECK(typeof(units)='integer' AND units>0),
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 CHECK(sender<>recipient)
);
DROP VIEW IF EXISTS aionc_balances;
CREATE VIEW aionc_balances AS
SELECT account,SUM(delta) AS balance_minor FROM (
 SELECT account,units AS delta FROM aionc_ledger
 UNION ALL SELECT sender,-units FROM aionc_transfers
 UNION ALL SELECT recipient,units FROM aionc_transfers
) GROUP BY account;
CREATE TRIGGER IF NOT EXISTS aionc_transfer_guard BEFORE INSERT ON aionc_transfers
BEGIN
 SELECT CASE WHEN COALESCE((SELECT balance_minor FROM aionc_balances WHERE account=NEW.sender),0)<NEW.units THEN RAISE(ABORT,'insufficient balance') END;
END;
CREATE TRIGGER IF NOT EXISTS aionc_transfer_no_update BEFORE UPDATE ON aionc_transfers BEGIN SELECT RAISE(ABORT,'immutable transfer'); END;
CREATE TRIGGER IF NOT EXISTS aionc_transfer_no_delete BEFORE DELETE ON aionc_transfers BEGIN SELECT RAISE(ABORT,'immutable transfer'); END;
