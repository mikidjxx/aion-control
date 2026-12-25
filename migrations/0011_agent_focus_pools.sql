-- Task chosen in the dashboard and register of free pools; the Worker also creates both on first use.
CREATE TABLE IF NOT EXISTS agent_focus(
 id INTEGER PRIMARY KEY CHECK(id=1),focus TEXT NOT NULL,updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pool_candidates(
 url TEXT PRIMARY KEY,title TEXT NOT NULL,source TEXT NOT NULL,found_by TEXT NOT NULL,found_at INTEGER NOT NULL,
 verdict TEXT NOT NULL DEFAULT 'new' CHECK(verdict IN ('new','candidate','needs_human','rejected','unverified')),
 reasons TEXT NOT NULL DEFAULT '[]',amount TEXT,checked_by TEXT,checked_at INTEGER,attempts INTEGER NOT NULL DEFAULT 0,
 next_check_at INTEGER NOT NULL DEFAULT 0,rules_version INTEGER NOT NULL DEFAULT 0,ai_provider TEXT,ai_note TEXT,page_mark TEXT,network TEXT,
 choice TEXT,choice_reason TEXT,choice_at INTEGER,origin TEXT,bots TEXT,value_eur REAL,claim TEXT);
