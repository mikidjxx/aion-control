-- Already created on the live aion-db on 2026-12-23; IF NOT EXISTS makes this a no-op there.
CREATE INDEX IF NOT EXISTS agent_runs_agent_started ON agent_runs(agent,started_at);
CREATE INDEX IF NOT EXISTS agent_runs_started ON agent_runs(started_at);
CREATE INDEX IF NOT EXISTS agent_runs_running ON agent_runs(started_at) WHERE status='running';
CREATE INDEX IF NOT EXISTS opportunities_status_agent ON opportunities(status,agent);
CREATE INDEX IF NOT EXISTS opportunities_created ON opportunities(created_at);
