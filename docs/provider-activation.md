# Provider activation (zero spend)
Reviewed public documentation 2026-12-23; not account-specific approval.
- OpenRouter: 50 requests/day, 20/minute for free accounts. https://openrouter.ai/docs/api_reference/limits . Read GET /api/v1/key with existing secret; verify free_model_daily_requests and use only openrouter/free with zero max_price.
- Cloudflare: 10000 neurons/day on Workers Free; paid plans can incur overage. https://developers.cloudflare.com/workers-ai/platform/pricing/ . Verify account Free, model eligibility, and account-wide usage before enabling.
- Groq: consult organization limits https://console.groq.com/docs/rate-limits ; GPT OSS 20B public table 100 RPD, 10 RPM, 200000 TPD, 8000 TPM. Do not enable until token admission and account limits verified.
- Gemini and other cloud routes: verify exact model, account plan, reset window, token limits, permitted use and billing before enabling.
- Local engines require operator-owned host, authenticated HTTPS endpoint, hardware and electricity budget. Never expose unauthenticated inference endpoints. No local host provisioned by this repository.
Secrets belong in runtime secret storage, never D1 or git. Do not activate fleet until deployment and quota tests verified.
