-- Measured results of the engines, alone and combined; the Worker also creates it on first use.
CREATE TABLE IF NOT EXISTS ai_team_evals(
 slot INTEGER PRIMARY KEY,kind TEXT NOT NULL,result TEXT NOT NULL,created_at TEXT NOT NULL);
