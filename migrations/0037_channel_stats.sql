-- The figures of the channels read from Buffer, kept day by day (src/channel-stats.mjs).
CREATE TABLE IF NOT EXISTS channel_posts(id TEXT PRIMARY KEY,channel TEXT NOT NULL,text TEXT NOT NULL,url TEXT,sent_at INTEGER,metrics TEXT NOT NULL DEFAULT '{}',metrics_at INTEGER,seen_at INTEGER NOT NULL) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS channel_days(channel TEXT NOT NULL,day TEXT NOT NULL,posts INTEGER NOT NULL,views INTEGER,PRIMARY KEY(channel,day)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS channel_reads(channel TEXT PRIMARY KEY,next_at INTEGER NOT NULL,read_at INTEGER,error TEXT) WITHOUT ROWID;
