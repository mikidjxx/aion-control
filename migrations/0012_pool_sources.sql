-- Read times of the pool sources; the Worker also creates it on first use.
CREATE TABLE IF NOT EXISTS pool_sources(
 url TEXT PRIMARY KEY,agent TEXT NOT NULL,name TEXT NOT NULL,read_at INTEGER NOT NULL,wait_until INTEGER NOT NULL,
 reads INTEGER NOT NULL DEFAULT 1,found INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS pool_candidates_due ON pool_candidates(next_check_at);
