-- Pannello di controllo: video importati (con scopo dell'upload), coda canali e job del motore 2.5D autonomo.
-- Su D1 già in produzione le colonne nuove le aggiunge ensureControlSchema a runtime (ALTER con try/catch).
CREATE TABLE IF NOT EXISTS video_imports(id INTEGER PRIMARY KEY AUTOINCREMENT,source TEXT NOT NULL,title TEXT NOT NULL,
  url TEXT,filename TEXT,bytes INTEGER,seconds REAL,note TEXT,version TEXT,got INTEGER NOT NULL DEFAULT 0,
  stored INTEGER NOT NULL DEFAULT 0,state TEXT NOT NULL DEFAULT 'imported',purpose TEXT NOT NULL DEFAULT 'publish',publish_channels TEXT,
  created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS channel_queue(id INTEGER PRIMARY KEY AUTOINCREMENT,import_id INTEGER NOT NULL,
  channel TEXT NOT NULL,state TEXT NOT NULL DEFAULT 'queued',error TEXT,asset TEXT,post_id TEXT,post_url TEXT,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL,
  UNIQUE(import_id,channel));
CREATE TABLE IF NOT EXISTS engine25d_jobs(id INTEGER PRIMARY KEY AUTOINCREMENT,params TEXT NOT NULL,
  state TEXT NOT NULL DEFAULT 'queued',result TEXT,error TEXT,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL);
