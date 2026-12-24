-- What the pool checks taught the agents; the Worker also creates it on first use.
CREATE TABLE IF NOT EXISTS pool_learning(id INTEGER PRIMARY KEY CHECK(id=1),updated_at INTEGER NOT NULL,body TEXT NOT NULL);
