# Guardian

> Design note from before the first deployment. For what runs today see [docs/architettura.md](../docs/architettura.md).

One supervisory role with 20 specialist roles: ten anomaly detectors and ten corresponding remediation planners. Consumes host telemetry events; no fabricated heartbeat or anomaly detection. Proposes bounded corrections, maximum two attempts per incident when host persists attempt count. No automatic code changes, permission escalation, spending or external execution. Host integration, durable telemetry, actual remediation handlers and tests remain required.
