-- Music offered to the studio from the music console (src/tracks.mjs creates the same tables by itself).
CREATE TABLE IF NOT EXISTS studio_tracks(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,bpm REAL,seconds REAL NOT NULL,parts INTEGER NOT NULL,state TEXT NOT NULL CHECK(state IN ('loading','waiting','used','refused')),episode INTEGER,created_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS studio_track_parts(track INTEGER NOT NULL,part INTEGER NOT NULL,data TEXT NOT NULL,PRIMARY KEY(track,part)) WITHOUT ROWID;
