# AION zero-spend baseline

No deposits, paid inference, paid browser services or automatic purchases. Do not enable billing or upgrade Cloudflare plans. Public APIs remain subject to terms and quotas. AI Horde is opt-in, public data only, subject to availability. No unauthorized compute or account access.

## Deployment checklist
- GitHub is connected to Cloudflare Workers: every merge to main deploys.
- Confirm free plan and D1 binding DB; do not upgrade on quota exhaustion.
- Apply migrations: `npx wrangler d1 migrations apply aion-db --remote`.
- Set AION_VIEW_TOKEN as a secret; configure public wallet addresses if desired.
- Deploy with `npx wrangler deploy`.
- Verify /api/health, authenticated /api/status and /api/wallets, /jarvis.html, cron logs and voice permissions.
- Verify public source responses and marketplace permissions before claiming any task.

## Revenue gate
No paid service until attributable settled receipts are independently verified, net proceeds cover proposed costs, and the owner explicitly approves a spending cap. Wallet balances are not revenue. No automatic reinvestment implemented.

## Known gaps
Delivery is automatic only on Silicon Wage, with Mirko's permission. A payment is recorded only after its transfer is seen on Base. No payment has arrived yet, and no autonomous browser is used.
