-- AION's care of itself: settings, experiments, faults, daily summaries. The Worker also creates them every hour.
CREATE TABLE IF NOT EXISTS self_tuning(id INTEGER PRIMARY KEY CHECK(id=1),body TEXT NOT NULL,updated_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS self_experiments(id TEXT PRIMARY KEY,knob TEXT NOT NULL,value TEXT NOT NULL,previous TEXT NOT NULL,
 started_at INTEGER NOT NULL,ended_at INTEGER,outcome TEXT NOT NULL CHECK(outcome IN ('running','adopted','kept','stopped')),result TEXT);
CREATE TABLE IF NOT EXISTS self_events(id TEXT PRIMARY KEY,kind TEXT NOT NULL,opened_at INTEGER NOT NULL,last_seen_at INTEGER NOT NULL,closed_at INTEGER,action TEXT,detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS run_daily(day TEXT NOT NULL,agent TEXT NOT NULL,job TEXT NOT NULL,runs INTEGER NOT NULL,completed INTEGER NOT NULL,failed INTEGER NOT NULL,
 engine_calls INTEGER NOT NULL,engine_answers INTEGER NOT NULL,engine_seconds REAL NOT NULL,leads INTEGER NOT NULL,PRIMARY KEY(day,agent,job)) WITHOUT ROWID;
