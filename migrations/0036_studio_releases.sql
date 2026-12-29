-- The way out of the studio: episodes waiting for Master's approval and their publication (src/studio-release.mjs).
CREATE TABLE IF NOT EXISTS studio_releases(episode INTEGER PRIMARY KEY,version TEXT NOT NULL,bytes INTEGER NOT NULL,got INTEGER NOT NULL DEFAULT 0,seconds REAL,credits TEXT NOT NULL DEFAULT '',
 state TEXT NOT NULL CHECK(state IN ('loading','waiting','approved','sending','published','rejected','failed')),stored INTEGER NOT NULL DEFAULT 1,note TEXT,asset TEXT,asset_ready INTEGER NOT NULL DEFAULT 0,posts TEXT NOT NULL DEFAULT '{}',
 tries INTEGER NOT NULL DEFAULT 0,next_at INTEGER NOT NULL DEFAULT 0,error TEXT,decided_at INTEGER,started_at INTEGER,updated_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS studio_channels(service TEXT PRIMARY KEY,channel TEXT,organization TEXT,name TEXT,ready INTEGER NOT NULL,error TEXT,checked_at INTEGER NOT NULL) WITHOUT ROWID;

