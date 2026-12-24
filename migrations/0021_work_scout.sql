-- Open paid jobs declared by the places found. The Worker also creates it.
CREATE TABLE IF NOT EXISTS work_place_jobs(
 host TEXT PRIMARY KEY,list_url TEXT,open_jobs INTEGER,sample TEXT,reward TEXT,misses INTEGER NOT NULL DEFAULT 0,
 checked_at INTEGER NOT NULL,next_check_at INTEGER NOT NULL) WITHOUT ROWID;
