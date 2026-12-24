# Production bridge

> Design note from before the first deployment. For what runs today see [docs/architettura.md](../docs/architettura.md).

First integration of Nexus, Cognitive Team, shared learning, Guardian and sustainability planning. D1 slot reservation prevents duplicate five-minute rounds. Host must invoke tick with reviewed public inputs and approved providers. GET /api/bridge is authenticated status only, not a scheduler. No provider configured by endpoint. No external submissions, spending or automatic repairs. Remaining: real provider secrets and quota enforcement, cron host, persistent distributed bus, stale slot recovery, verified receipts, identity enforcement, integration tests, deployment and dashboard telemetry. A failed cycle currently uses a generic provider_failure classification; refine with typed errors before production.
