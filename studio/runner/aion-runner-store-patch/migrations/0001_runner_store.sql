-- AION runner store persistente (D1). Zero spend: piano free, nessuna risorsa
-- creata da questa patch. Applicare solo nel merge raggruppato, dopo login Mirko.
-- Token: salvato SOLO hash SHA-256, mai il token in chiaro.
-- Video: i byte NON vanno in D1/KV (limiti dimensione): vanno a un video sink
-- privato (R2) via hook; in D1 resta solo metadata + sha256 + stato QA.

CREATE TABLE IF NOT EXISTS runner_jobs (
  id              TEXT PRIMARY KEY,
  manifest_json   TEXT NOT NULL,
  manifest_sha256 TEXT NOT NULL,
  status          TEXT NOT NULL DEFAULT 'pending'
                  CHECK (status IN ('pending','qa_quarantine','promoted','rejected')),
  created_at      INTEGER NOT NULL,
  updated_at      INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_runner_jobs_status ON runner_jobs(status, created_at);

CREATE TABLE IF NOT EXISTS runner_tokens (
  token_sha256    TEXT PRIMARY KEY,
  job_id          TEXT NOT NULL REFERENCES runner_jobs(id),
  manifest_sha256 TEXT NOT NULL,
  expires_at      INTEGER NOT NULL,
  used_at         INTEGER
);
CREATE INDEX IF NOT EXISTS idx_runner_tokens_expiry ON runner_tokens(expires_at);

CREATE TABLE IF NOT EXISTS runner_uploads (
  job_id     TEXT PRIMARY KEY REFERENCES runner_jobs(id),
  sha256     TEXT NOT NULL,
  bytes      INTEGER NOT NULL,
  report_json TEXT,
  sink_key   TEXT,
  status     TEXT NOT NULL DEFAULT 'qa_quarantine'
             CHECK (status IN ('qa_quarantine','promoted','rejected')),
  created_at INTEGER NOT NULL
);
