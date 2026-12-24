# Scheduler

> Historical example, not deployed. The live clocks are in `wrangler.jsonc` and [docs/architettura.md](../docs/architettura.md).

Separate Cloudflare Worker example, disabled by default. Five-minute cron invokes the bridge only with D1 and at least two configured providers. Current registry intentionally supports one edge provider candidate only, so the scheduler remains blocked until a second independently approved provider is wired. Do not deploy as-is or claim zero-cost availability from the example. Persistent global quotas, real source adapters, reviewed provider configuration, integration tests and deployment remain required. Logs report status, not earnings.
