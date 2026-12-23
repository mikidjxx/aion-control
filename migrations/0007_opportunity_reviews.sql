-- The Worker also creates this table on first use; IF NOT EXISTS keeps both paths safe.
CREATE TABLE IF NOT EXISTS opportunity_reviews (
 opportunity_id TEXT PRIMARY KEY REFERENCES opportunities(id),
 verdict TEXT NOT NULL CHECK(verdict IN ('eligible','needs_human','rejected','unverified')),
 reasons TEXT NOT NULL, reward_minor INTEGER CHECK(reward_minor>0), currency TEXT, currency_decimals INTEGER,
 rules_version INTEGER NOT NULL, attempts INTEGER NOT NULL DEFAULT 1,
 checked_at INTEGER NOT NULL, next_check_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS opportunity_reviews_verdict ON opportunity_reviews(verdict,rules_version);
