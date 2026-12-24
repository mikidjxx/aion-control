# Release gate (phases 7–13)

> Design note from before the first deployment. For what runs today see [docs/architettura.md](../docs/architettura.md).

Identity: static role registry, not authentication.
Knowledge: provenance graph, unverified assertions.
Benchmark: reviewed fixtures required; no measured performance yet.
Treasury: host-attested USD receipt ledger; no blockchain verifier or spending.
Telemetry: authenticated bridge status; dashboard wiring pending.
Evolution: advisory proposals, no autonomous deployment.
Deployment: run node --test manager/*.test.mjs; run D1 integration tests with actual bindings; verify provider terms and account spending caps; configure secrets and daily quotas; deploy disabled scheduler; verify smoke tests; enable only after approval. No production deployment has occurred.
