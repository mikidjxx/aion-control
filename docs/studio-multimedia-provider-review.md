# Multimedia provider review — 2026-12-29

Preserve current D1 routing, quota reservations, media parallelism and zero-spend controls. Existing secrets: HF_TOKEN, AIHUBMIX_API_KEY, NOVITA_API_KEY, LIGHTCANVAS_API_KEY.

## Hugging Face
https://huggingface.co/docs/inference-providers/pricing currently lists no monthly credits for free accounts; older /en/pricing documentation lists $0.10 subject to change. Use conservative zero allocation for hosted inference until account-specific entitlement is verified. https://huggingface.co/docs/inference-providers/index describes text/image/video/audio capabilities, not free entitlement. Hub model discovery and appropriately licensed downloadable weights remain candidates for existing compute infrastructure; verify license and compute cost separately.

## Novita
https://docs.novita.ai/api-reference/api-reference-overview documents Bearer authentication and base https://api.novita.ai. Read-only GET /openapi/v1/billing/balance/detail documented at https://docs.novita.ai/fr/api-reference/basic-get-user-balance. Values are in 1/10000 USD; availableBalance is not proof of free credit; creditLimit is debt capacity, not free credit. https://novita.ai/pricing lists paid inference. Existing AION_NOVITA_ZERO_SPEND=confirmed is not proof of current balance or zero-priced model. Do not submit generation until free entitlement and hard spend guard are established.

## AIHubMix and LightCanvas
Existing credentials recorded; authoritative free model and quota documentation not established in this review. Keep pending, do not invent endpoints or limits.

No production adapter changes, account calls or deployment verified. Do not modify scheduler or existing limits.
