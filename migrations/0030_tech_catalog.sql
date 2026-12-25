-- The models of Workers AI seen by the Technology Scout. The Worker also creates it.
CREATE TABLE IF NOT EXISTS tech_catalog(id TEXT PRIMARY KEY,task TEXT,paid INTEGER NOT NULL DEFAULT 0,retires TEXT,born INTEGER NOT NULL,listed INTEGER NOT NULL DEFAULT 1) WITHOUT ROWID;
