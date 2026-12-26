-- Stories started from an idea written in the dashboard (src/studio.mjs creates the same table by itself).
CREATE TABLE IF NOT EXISTS studio_stories(id INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT NOT NULL CHECK(kind IN ('short','season')),idea TEXT NOT NULL,total INTEGER NOT NULL,stage TEXT NOT NULL DEFAULT 'plan',plan TEXT,
 made INTEGER NOT NULL DEFAULT 0,tries INTEGER NOT NULL DEFAULT 0,next_at INTEGER NOT NULL DEFAULT 0,error TEXT,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL);
