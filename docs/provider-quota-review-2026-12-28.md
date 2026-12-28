# Provider quota review — 2026-12-28

Public documentation review only; account entitlements, live credentials, commercial rights and billing hard stops are not verified. Proposed AION limits are not runtime settings. No paid calls or deposits authorized.

| Provider | Secret | Published allowance | Proposed internal ceiling | Source |
|---|---|---|---|---|
| Kitani | KITANI_API_KEY | 200/day UTC, 20/min, 32768 input and 4096 output tokens; shared capacity | 190/day, 18/min; fixed qwen/qwen4-35b-a3b | https://admin.kitani.ai/docs/free-tier |
| FreeAI.com | FREEAI_API_KEY | No published per-minute or daily request cap; availability varies | 1000/day provisional; free selector only, verify catalog | https://www.freeai.com/docs |
| InferAll | INFERALL_API_KEY | Unpaid accounts: 25 successful free open-model calls/day UTC, shared across keys | 24 attempts/day initially; verify zero-price model and usage | https://inferall.ai/docs/rate-limits |
| Svara | SVARA_API_KEY | 100000 characters/month, 2 concurrent streams on PAYG | 95000 characters/month, 2 streams; verify hard billing stop | https://docs.kenpathlabs.com/rate-limits |
| Sogni | SOGNI_API_KEY | 400 free Spark credits/month for verified accounts; API free credits support Z-Image Turbo | 380 Spark credits/month, verify free balance and job cost before admission | https://sdk-docs.sogni.ai/index.html |
| Tinker | TINKER_API_KEY | Inkling 2 Mini free training/sampling, 64K context, throttled; prepaid accounts need positive balance | Block until account eligibility confirmed; no paid serving | https://thinkingmachines.ai/tinker/pricing/ |
| Tinker storage | TINKER_API_KEY | Free plan 100 GB or 100 checkpoints | 90 GB / 90 checkpoints | https://tinker-docs.thinkingmachines.ai/administration/checkpoint-storage-pricing/ |

## Pending official quota review
DLNEW_API_KEY, LYRENTH_API_KEY, LIGHTCANVAS_API_KEY, AI_GATEWAY_API_KEY, OPENCODE_API_KEY, DEEPGRAM_API_KEY, ASSEMBLYAI_API_KEY; anonymous Openverse, FreeSerp, FreeApi.Pro, Bay Run and Puter. Keep blocked pending endpoint, quota, billing and terms verification. Animagine XL and Z-Image require separate compute and license checks.

## Runtime acceptance requirements
- Persist atomic quota reservations across workers; share account-level limits across keys and models. Count failed attempts conservatively.
- Fixed free models only, no paid fallback; verify account hard stops and current catalog before activation.
- On timeout, 429, authentication error, empty response or invalid output, record outcome and continue with another eligible provider within deadline. Honor Retry-After; quarantine billing errors.
- Periodically probe every eligible provider, not every provider on every task. Rotate fairly; persist last attempt, success, failure and reason for exclusion.
- If no provider is eligible, persist checkpoint and resume on a later scheduler turn. Never count failure as completion.
- Shared memory must preserve task context across model changes, with privacy filtering and no secrets in prompts.
- Existing Kitani PR #262 is unmerged and has failing tests. Do not deploy until registration, quota accounting, diagnostics and regression tests pass.
