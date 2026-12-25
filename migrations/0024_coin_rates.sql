-- Euro rates of the main coins, and the value and claim request of each pool. The Worker also creates them on first use:
-- pool_candidates gains the columns value_eur REAL and claim TEXT.
CREATE TABLE IF NOT EXISTS coin_rates(id INTEGER PRIMARY KEY CHECK(id=1),updated_at INTEGER NOT NULL,body TEXT NOT NULL);
