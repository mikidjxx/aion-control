-- The least an offer must pay to be shown and planned, chosen by Master. The Worker also creates it.
CREATE TABLE IF NOT EXISTS value_minimums(
 kind TEXT PRIMARY KEY CHECK(kind IN ('jobs','pools')),minimum_eur INTEGER NOT NULL CHECK(minimum_eur>0),updated_at TEXT NOT NULL);

