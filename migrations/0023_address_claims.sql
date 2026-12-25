CREATE TABLE IF NOT EXISTS address_claims(
 host TEXT PRIMARY KEY,url TEXT NOT NULL,network TEXT,amount TEXT,usd REAL,
 status TEXT NOT NULL CHECK(status IN ('skipped','sending','sent','refused','paid','unpaid')),
 reason TEXT,reply TEXT,tx TEXT,proof TEXT,checked_at INTEGER NOT NULL,next_check_at INTEGER NOT NULL,sent_at INTEGER) WITHOUT ROWID;
