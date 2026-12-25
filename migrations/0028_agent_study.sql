-- What each agent is studying: the next question, the ones already asked and the lessons. The Worker also creates it.
CREATE TABLE IF NOT EXISTS agent_study(
 area TEXT PRIMARY KEY,next TEXT,asked TEXT NOT NULL DEFAULT '[]',lessons TEXT NOT NULL DEFAULT '[]',sessions INTEGER NOT NULL DEFAULT 0,
 verified INTEGER NOT NULL DEFAULT 0,refused INTEGER NOT NULL DEFAULT 0,updated_at INTEGER NOT NULL) WITHOUT ROWID;
