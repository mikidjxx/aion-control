# Nexus and Pioneer

> Design note from before the first deployment. For what runs today see [docs/architettura.md](../docs/architettura.md).

Nexus wraps configured providers, tracks session call budget and observed reliability, and queues requests when resources are insufficient. Pioneer evaluates candidate model configurations against trusted verification and benchmark callbacks. Neither module runs autonomously yet. The host must provide verified discovery, independent benchmark fixtures, persistent quota accounting, atomic registry updates, and scheduler. Auto-registration may only select models on already approved adapters and endpoints with existing authorized credentials and verified zero-spend limits. New code, endpoints, credentials, installations and spending require review. Session quotas reset on process restart; do not treat them as account-wide limits.
