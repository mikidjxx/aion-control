-- Open models with a licence that allows earning, seen by the Technology Scout. The Worker also creates it.
CREATE TABLE IF NOT EXISTS tech_open(id TEXT PRIMARY KEY,task TEXT NOT NULL,license TEXT NOT NULL,likes INTEGER NOT NULL,downloads INTEGER NOT NULL,born INTEGER NOT NULL,found_at INTEGER NOT NULL,listed INTEGER NOT NULL DEFAULT 1) WITHOUT ROWID;
