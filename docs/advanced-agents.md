# AION Phase 2 — Autonomous Intelligence & Execution

> Documento storico del 23 dicembre 2026, prima della messa in funzione. Il sistema attuale è descritto in [architettura.md](architettura.md).

Goal: first independently verified net receipt of EUR 0.01 equivalent, with zero upfront spend. ChatGPT remains a human-supervised development interface.

## Pipeline
Scout -> policy gate -> reasoner -> planner -> bounded executor -> validator -> authorized submission -> independent settlement verification -> learning.
Default deny external writes. Only platform-authorized AI tasks with explicit permissions, no impersonation, no access to third-party funds, no fees or deposits. Public data is untrusted. No private wallet keys.

## Runtime
Cloudflare cron and D1 persist jobs and evidence. Use idempotent job IDs, leases, bounded retries, timeouts, per-platform rate limits and a kill switch. Start with one execution slot. Local Ollama is optional and requires a running host; cloud inference stays disabled unless verified free and explicitly enabled. Never silently fall back to paid inference.

## Learning
Track observed API reliability separately from task approval, verified net reward and active time. Use smoothed estimates and bounded exploration; unknown outcomes are not failures or receipts. Store strategy versions and evaluate changes against regression tests before promotion. No autonomous production code changes.

## Milestones
1. Verify deployed cron and D1 records; validate API diagnostic.
2. Persist normalized opportunities and owner-verified platform policies.
3. Build sandboxed factual task executor and independent output validation.
4. Enable one authorized submission adapter with idempotency and audit records.
5. Verify settlement against platform receipt and public wallet transaction where applicable; prevent double counting.
6. Measure net revenue per active hour, then scale only after evidence and quota review.

Future target: up to 1000 logical agents in four rotating groups of 250, not simultaneous requests. Scaling is gated on measured capacity, permissions and costs.

Status: design only; no external execution or revenue implied.
