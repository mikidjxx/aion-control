-- Record of the manager's team runs; the Worker also creates it on first use.
CREATE TABLE IF NOT EXISTS ai_team_runs(
 slot INTEGER PRIMARY KEY,opportunity_id TEXT NOT NULL,title TEXT NOT NULL,status TEXT NOT NULL,
 trace TEXT NOT NULL DEFAULT '[]',draft TEXT,review TEXT,created_at TEXT NOT NULL);
