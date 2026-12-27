-- What the page of a video service or of a free GPU says about each condition, read by the Technology Scout. The Worker also creates it.
CREATE TABLE IF NOT EXISTS tech_video(host TEXT PRIMARY KEY,facts TEXT NOT NULL,checked_at INTEGER NOT NULL) WITHOUT ROWID;
