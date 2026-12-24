# Guardian runtime

> Design note from before the first deployment. For what runs today see [docs/architettura.md](../docs/architettura.md).

Persistent incident ledger and atomic reservation of correction requests. Host must supply trusted telemetry and confirm actual remediation results. Pending requests are not executed by this module; a trusted handler and stale-request recovery remain required. GET /api/guardian is bearer protected and reports incident counts only. No live agent telemetry or automatic repair is connected yet. D1 binding AION_DB and MANAGER_TOKEN required. Integration tests and deployment pending.
