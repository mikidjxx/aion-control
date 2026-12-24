-- Last advice per agent, so unchanged evidence is not reviewed twice; the Worker also creates it on first use.
CREATE TABLE IF NOT EXISTS ai_review_cache(
 agent TEXT PRIMARY KEY,brief TEXT NOT NULL,result TEXT NOT NULL,created_at INTEGER NOT NULL);
