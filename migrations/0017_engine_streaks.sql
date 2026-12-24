-- Failures in a row per engine, so that one that stopped answering rests; the Worker also creates it every hour.
CREATE TABLE IF NOT EXISTS ai_engine_streaks(provider TEXT PRIMARY KEY,failures INTEGER NOT NULL,updated_at INTEGER NOT NULL);
