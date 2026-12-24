-- One row per item of paid work. The Worker also creates it on first use.
CREATE TABLE IF NOT EXISTS work_orders(
 id TEXT PRIMARY KEY,job_id TEXT NOT NULL,item_id TEXT NOT NULL,name TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('no_proof','error','ready','sending','submitted','in_review','accepted','failed','rejected','lost','paid')),
 outcome TEXT,answer TEXT,evidence TEXT,source TEXT,proof TEXT,price_minor INTEGER,
 attempts INTEGER NOT NULL DEFAULT 0,next_check_at INTEGER NOT NULL,updated_at INTEGER NOT NULL,
 prepared_at INTEGER,submitted_at INTEGER,verdict TEXT,tx TEXT);
