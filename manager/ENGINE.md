# Unified engine

> Design note from before the first deployment. For what runs today see [docs/architettura.md](../docs/architettura.md).

The cycle joins scheduling selection, job ranking, provider routing, reasoning, failure diagnosis and technology candidate filtering. It returns advisory proposals only. It does not schedule itself, submit work, verify receipts, or write memory. Inputs must come from trusted adapters. Run node --test manager/*.test.mjs. Production integration still requires persistent quotas, authenticated telemetry, verified provider configuration, scheduler and agent adapters. Swarm and Lab remain separate until concurrency and benchmark tests are validated.
