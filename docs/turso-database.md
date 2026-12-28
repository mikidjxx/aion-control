# Second database: Turso (free only)
D1 remains the source of truth for agent runs, payments, task claims, provider limits and user choices. The Turso service holds only two bounded, replaceable read projections: authenticated growth analytics and recent shared learning from research. No payment ledger, credentials or job state is replicated. Review the external storage of these projections before enabling it.
- Growth analytics refresh every five minutes; shared learning every fifteen minutes. If D1 fails, a previously cached projection up to one hour old may be served. The growth API marks stale answers and origin in response headers.
- A cache miss or Turso outage reads D1 normally; no mutations are retried or redirected. There is no full database migration or guaranteed continuation of stateful agents if D1 is exhausted.
- Turso's plan currently includes monthly row quotas independent from D1's account-wide daily quota. Verify Free in Turso dashboard, never enable a paid plan. See https://turso.tech/pricing.
- Create a dedicated libSQL Turso database named aion-read-cache, then add the database URL, narrowly scoped database authentication token and zero-spend confirmation to the production Cloudflare Worker as secrets. Never commit tokens.
  - `npx wrangler secret put TURSO_URL`
  - `npx wrangler secret put TURSO_AUTH_TOKEN`
  - `npx wrangler secret put AION_TURSO_ZERO_SPEND` (value: confirmed, only after checking Free).
- The cache table is created automatically on first successful population. No D1 migrations are necessary.
- GET /api/database with the existing AION_VIEW_TOKEN as bearer verifies Turso connectivity independently of D1 (not_configured, reachable, unreachable). It does not expose credentials.
- Monitor Turso quotas in its dashboard; only keep enabled on Free. Remove AION_TURSO_ZERO_SPEND to disable with no loss of authoritative data.
- Reference protocol: https://github.com/tursodatabase/libsql/blob/main/docs/HTTP_V2_SPEC.md
