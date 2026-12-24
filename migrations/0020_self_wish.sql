-- The next trial chosen by the daily review. The Worker also creates it every hour.
CREATE TABLE IF NOT EXISTS self_wish(id INTEGER PRIMARY KEY CHECK(id=1),knob TEXT NOT NULL,value TEXT NOT NULL,why TEXT NOT NULL,engines TEXT NOT NULL,asked_at INTEGER NOT NULL);
