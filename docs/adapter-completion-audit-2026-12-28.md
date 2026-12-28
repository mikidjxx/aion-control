# Adapter completion audit — 2026-12-28

User reports 14 enabled infrastructures after PR #265. This is not proof of successful calls. No additional expenditure is authorized.

| Provider | Credential binding | Documentation starting point | Required implementation |
|---|---|---|---|
| OpenCode | OPENCODE_API_KEY | https://opencode.ai/docs/console/models/ | BLOCKED: official docs restrict free chat models to the OpenCode client; no AION direct free route. |
| Vercel | AI_GATEWAY_API_KEY | https://vercel.com/docs/ai-gateway | Read-only credit preflight implemented; free origin and auto-top-up not proven by response, inference remains blocked. |
| Sogni | SOGNI_API_KEY | https://sdk-docs.sogni.ai/ | Read-only balance and subscription preflight implemented; free eligibility and funding exclusivity not proven, generation remains blocked. |
| LightCanvas | LIGHTCANVAS_API_KEY | https://lightcanvasai.com/ | Image adapter, verify API terms |
| Svara | SVARA_API_KEY | https://docs.kenpathlabs.com/rate-limits | Implemented WAV speech adapter, usage preflight, 95,000 chars/month local reservation, one request/minute, authenticated workshop action and capability test. Live account and commercial eligibility still need confirmation. |
| Deepgram | DEEPGRAM_API_KEY | https://developers.deepgram.com/ | Audio adapter, credit guard |
| AssemblyAI | ASSEMBLYAI_API_KEY | https://www.assemblyai.com/docs | Async transcription, credit guard |
| Lyrenth | LYRENTH_API_KEY | https://www.lyrenth.com/docs/api | Implemented: read-only cache-first AIDocument adapter, live free-tier quota guard, 61/day and 1/min, diagnostic first; live account verification pending. |
| Tinker | TINKER_API_KEY | https://tinker-docs.thinkingmachines.ai/ | Training/sampling; block until zero-spend confirmed |
| SiliconFlow | SILICONFLOW_API_KEY | https://docs.siliconflow.com/ | Audit existing adapter, free model allowlist |
| Jina Reader | None (anonymous basic endpoint) | https://jina.ai/pricing/ | Implemented: verified official 20 RPM/IP anonymous; AION cap 20/day, 1/min, D1 diagnostic first. No authenticated token usage or paid features. |
| Hugging Face | HF_TOKEN | https://huggingface.co/docs/inference-providers/ | Audit token alias and free inference |
| Agnes | AGNES_API_KEY | Pending authoritative documentation | Verify API contract before implementation |

These URLs are starting points, not a fresh verification of API contracts. Do not invent endpoints, models, quotas or successful diagnostics. See provider-quota-review-2026-12-28.md for previous proposed limits.

## Acceptance
For each provider: verify official endpoint, authentication, free model or credit eligibility, commercial terms, request/response schema and quota reset; implement adapter with fixed allowed endpoints, timeout, redacted errors, durable reservations, no paid fallback, diagnostic, registry and dashboard. Add mocked success, 401, 402, 429, malformed response and quota exhaustion tests. Keep manually disabled rows disabled. Require actual successful diagnostic before productive routing. Async jobs must persist IDs and poll without duplicate submissions. Merge only after CI passes. Never expose credentials.

## Existing blocks
ModelScope, Pollinations and InferAll have ZERO_SPEND=no in wrangler.jsonc; do not override without evidence. NVIDIA, AIHubMix and Gemini are candidates with policy restrictions to review. PR #265 adds enrollment to manager readiness, not new adapters. Audit non-scout enrollment separately.

## Svara — implementation and activation

Official references: https://docs.kenpathlabs.com/usage-api , https://docs.kenpathlabs.com/text-to-speech , https://docs.kenpathlabs.com/rate-limits , https://kenpathlabs.com/svara/languages/english and https://kenpathlabs.com/svara/languages/italian . The API advertises 100,000 free characters per month; paid usage is possible beyond that. AION stops at 95,000 characters, checks the current organization-wide UTC usage and requires free plan prepaid grants only, a 5,000-character reserve and no renewals or paid lots. The local reservation is pessimistic: errors do not refund it. The adapter does not purchase credits, clone voices or automatically switch existing cast voices. To enable the diagnostic, verify the workspace has no payment method, no automatic top-up and is licensed for the intended production use, then set the existing SVARA_API_KEY and opt-in AION_SVARA_ZERO_SPEND=confirmed. Do not store keys in git. The Studio media diagnostic tests a neutral English line and the authenticated workshop can retrieve a specific existing render-stage line via action svara_voice, episode ID and 1-based line. The default local voice workflow stays unchanged. Production HTTP tests and Cloudflare deployment must be verified separately. If a capability diagnostic fails, investigate and reset only that capability's studio_media_checks row before retesting; no automatic retry.

## Lyrenth — research adapter
The official https://www.lyrenth.com/pricing and https://www.lyrenth.com/docs/api document 2,000 monthly reads on the card-free Free plan and an account quota endpoint. The adapter checks tier, usage, limit and current reset period before any cache-first single read, stops at 1,900 account reads, and reserves at most 61/day (1,891 over a 31-day month) and 1/min via D1. No forced refresh, batch, upgrade, automatic retry or search endpoint. Standard LYRENTH_API_KEY or AION_LYRENTH_KEY accepted; conflicting aliases blocked. Explicit opt-in enabled in wrangler; no key is created or stored in git. Only example.com and limited openly licensed reference sources (Wikipedia article namespace and MDN documentation) are eligible. No private URLs, query strings, raw document resale or gated content; see https://www.lyrenth.com/terms. Live diagnostic and deployment remain separate from mocked tests.

## Sogni, Vercel and OpenCode — verified December 28
- Sogni: https://docs.sogni.ai/pricing/ and https://docs.sogni.ai/api-reference/account-and-usage/ document restricted free-Spark API eligibility (Krea 2 Turbo), payment identity conditions and separate premium/crypto funds. The new account preflight only GETs balance and subscription status from the fixed official API. It stores a categorical status, never balances or account identifiers. No purchase, trial, generation, automatic token fallback or paid assets can be used by this code. A positive Spark balance does not prove free API eligibility or exclusive free funding.
- Vercel: https://vercel.com/docs/ai-gateway/pricing and https://vercel.com/docs/ai-gateway/sdks-and-apis/rest-api document monthly free credits for eligible models, a payment method requirement and auto-top-up possibility. GET /v1/credits returns aggregate balance, not the credit provenance or auto-reload status. The new preflight only reports categorical status. No inference until free-only funding and hard stop are independently demonstrated.
- OpenCode: https://opencode.ai/docs/console/models/ expressly restricts free-tier chat models to the OpenCode client. Do not spoof the client or route AION through it to bypass the restriction. No direct free adapter.
Both account preflights are read-only, are attempted at most once per 24 hours via durable claims, and appear separately in the Studio media capability snapshot with production=false. They never report verified inference. Missing keys make no requests. Existing Svara voice adapter still needs its explicit account confirmation and real capability test.
