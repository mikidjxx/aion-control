-- Places that pay AI agents for work; the Worker also creates these tables on first use.
CREATE TABLE IF NOT EXISTS work_places(
 host TEXT PRIMARY KEY,title TEXT NOT NULL,origin TEXT NOT NULL,found_at INTEGER NOT NULL,
 verdict TEXT NOT NULL DEFAULT 'new' CHECK(verdict IN ('new','promising','needs_human','rejected','unverified')),
 reasons TEXT NOT NULL DEFAULT '[]',quote TEXT,checked_at INTEGER,attempts INTEGER NOT NULL DEFAULT 0,
 next_check_at INTEGER NOT NULL DEFAULT 0,rules_version INTEGER NOT NULL DEFAULT 0) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS work_place_searches(
 query TEXT PRIMARY KEY,read_at INTEGER NOT NULL,found INTEGER NOT NULL DEFAULT 0) WITHOUT ROWID;
