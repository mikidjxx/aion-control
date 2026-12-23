CREATE TABLE IF NOT EXISTS opportunities (
 id TEXT PRIMARY KEY, agent TEXT NOT NULL, source_url TEXT NOT NULL,
 title TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'discovered' CHECK(status IN ('discovered','eligible','submitted','rejected','paid')),
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS payments (
 id TEXT PRIMARY KEY, opportunity_id TEXT NOT NULL REFERENCES opportunities(id),
 amount_minor INTEGER NOT NULL CHECK(amount_minor>0), currency TEXT NOT NULL,
 evidence_ref TEXT NOT NULL UNIQUE, verified_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_runs (
 id TEXT PRIMARY KEY, agent TEXT NOT NULL, started_at TEXT NOT NULL,
 finished_at TEXT, status TEXT NOT NULL, summary TEXT
);
