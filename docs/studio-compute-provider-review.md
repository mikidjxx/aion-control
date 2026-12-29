# Compute and free model review — 2026-12-29

Preserve existing D1 reservations and zero-spend controls. Do not change scheduler.

## Modal
https://modal.com/pricing — Starter includes $30 monthly compute, 10 concurrent GPUs, 250 containers and 1 TiB egress. Model APIs excluded from compute credits since September 1 2026. T4 $0.000150/s; L4 $0.000206/s; theoretical GPU-only allowance 55.56h T4 or 40.45h L4; actual allowance lower with CPU, memory and startup. Existing MODAL_TOKEN_ID and MODAL_TOKEN_SECRET. Verify workspace budget and residual allowance before dispatch; no paid overage.

## AIHubMix
https://aihubmix.com/models/free and https://aihubmix.com/developers — 10 lifetime trial calls before top-up; existing funded accounts may have 100 requests/day, 10/minute and 1M tokens/day, shared and weighted. No top-up authorized. POST https://aihubmix.com/v1/chat/completions, Bearer AIHUBMIX_API_KEY, candidate coding-glm-5.3-free. Read live quota configuration and validate response content (exhausted trial can return HTTP success). Restrict key to free models; never fallback to paid IDs. Apply existing AION_DAILY_CALL_LIMIT=50 where applicable.

## Tinker
https://thinkingmachines.ai/tinker/pricing/ — thinkingmachines/Inkling-2-Mini:peft:65536:free, 64K context, rate-limited free training and sampling. Prepaid accounts require positive balance. Checkpoint storage listed at $0.10/GB/month. Existing TINKER_API_KEY; no persistent checkpoint creation or paid serving until zero-cost verified.

## Pending
Saturn, OpenCode, LightCanvas: authoritative quota and API eligibility not established in this review. Keep pending, no invented limits. No live calls, adapter changes or deployment verified.
