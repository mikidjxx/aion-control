-- What AION decided about each open job of the promising places, and what each place asks of a worker. The Worker also creates them.
CREATE TABLE IF NOT EXISTS place_jobs(
 host TEXT NOT NULL,job_key TEXT NOT NULL,title TEXT NOT NULL,url TEXT NOT NULL,amount TEXT,currency TEXT,eur REAL,deadline INTEGER,funded INTEGER,brief TEXT,docs_url TEXT,
 site_need TEXT NOT NULL,verdict TEXT NOT NULL CHECK(verdict IN ('doable','needs_owner','not_doable','closed')),reason TEXT,found_at INTEGER NOT NULL,checked_at INTEGER NOT NULL,
 PRIMARY KEY(host,job_key)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS place_access(host TEXT PRIMARY KEY,need TEXT NOT NULL,quote TEXT,docs_url TEXT,checked_at INTEGER NOT NULL) WITHOUT ROWID;
