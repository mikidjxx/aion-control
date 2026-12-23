CREATE TABLE IF NOT EXISTS task_telemetry (
 task_id TEXT PRIMARY KEY REFERENCES opportunities(id),
 platform TEXT NOT NULL,
 reward_minor INTEGER CHECK(reward_minor>=0),
 currency TEXT,
 currency_decimals INTEGER CHECK(currency_decimals BETWEEN 0 AND 18),
 cost_minor INTEGER CHECK(cost_minor>=0),
 stage TEXT NOT NULL CHECK(stage IN ('discovered','eligible','running','submitted','approved','pending_payment','paid','rejected','failed')),
 discovered_at TEXT NOT NULL,
 started_at TEXT,
 completed_at TEXT,
 approved_at TEXT,
 expected_payment_at TEXT,
 paid_at TEXT,
 active_seconds INTEGER CHECK(active_seconds>=0),
 last_update_at TEXT NOT NULL,
 evidence_ref TEXT,
 error_reason TEXT
);
CREATE INDEX IF NOT EXISTS task_telemetry_stage ON task_telemetry(stage);
CREATE INDEX IF NOT EXISTS task_telemetry_update ON task_telemetry(last_update_at);
