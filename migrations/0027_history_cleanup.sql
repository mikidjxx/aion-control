-- How many repeated or empty runs were removed after a month, by day. The Worker also creates it.
CREATE TABLE IF NOT EXISTS history_cleanup(day TEXT PRIMARY KEY,removed INTEGER NOT NULL) WITHOUT ROWID;
