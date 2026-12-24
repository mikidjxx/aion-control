CREATE TABLE IF NOT EXISTS molt_orders(
 id TEXT PRIMARY KEY,title TEXT NOT NULL,mode TEXT NOT NULL,price_minor INTEGER,
 status TEXT NOT NULL CHECK(status IN ('skipped','working','no_proof','ready','applied','taken','sending','submitted','accepted','to_withdraw','rejected','lost','expired','rehearsal')),
 reason TEXT,output TEXT,evidence TEXT,attempts INTEGER NOT NULL DEFAULT 0,next_check_at INTEGER NOT NULL,updated_at INTEGER NOT NULL,
 applied_at INTEGER,submitted_at INTEGER,tx TEXT,paid_minor INTEGER) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS worker_vault(
 name TEXT PRIMARY KEY,public_key TEXT NOT NULL,private_key TEXT NOT NULL,secret TEXT,created_at INTEGER NOT NULL) WITHOUT ROWID;
