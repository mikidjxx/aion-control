-- The Technology Scout: free models with their marks, free services and searches. The Worker also creates them.
CREATE TABLE IF NOT EXISTS tech_models(
 id TEXT PRIMARY KEY,context INTEGER,found_at INTEGER NOT NULL,listed INTEGER NOT NULL DEFAULT 1,
 marks TEXT NOT NULL DEFAULT '[]',exams INTEGER NOT NULL DEFAULT 0,ms INTEGER,last_error TEXT,examined_at INTEGER) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS tech_finds(
 host TEXT PRIMARY KEY,url TEXT NOT NULL,title TEXT NOT NULL,origin TEXT NOT NULL,found_at INTEGER NOT NULL,
 verdict TEXT NOT NULL DEFAULT 'new' CHECK(verdict IN ('new','ready','account','rejected','unverified')),
 use TEXT,reason TEXT,quote TEXT,engine TEXT,checked_at INTEGER,attempts INTEGER NOT NULL DEFAULT 0,next_check_at INTEGER NOT NULL DEFAULT 0) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS tech_searches(query TEXT PRIMARY KEY,read_at INTEGER NOT NULL,found INTEGER NOT NULL DEFAULT 0) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS tech_choice(id INTEGER PRIMARY KEY CHECK(id=1),models TEXT NOT NULL,updated_at INTEGER NOT NULL);
