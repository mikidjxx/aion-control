CREATE TABLE IF NOT EXISTS aionc_currency (symbol TEXT PRIMARY KEY, name TEXT NOT NULL, decimals INTEGER NOT NULL CHECK(decimals=8));
INSERT OR IGNORE INTO aionc_currency VALUES ('AIONC','AION Control',8);
CREATE TABLE IF NOT EXISTS aionc_ledger (id TEXT PRIMARY KEY, account TEXT NOT NULL, units INTEGER NOT NULL CHECK(units>0), reason TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
INSERT OR IGNORE INTO aionc_ledger(id,account,units,reason) VALUES ('genesis-aionc-v1','owner',5000000000,'genesis');
CREATE VIEW IF NOT EXISTS aionc_balances AS SELECT account,SUM(units) AS balance_minor FROM aionc_ledger GROUP BY account;
