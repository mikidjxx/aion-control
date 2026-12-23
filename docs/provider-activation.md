# Provider activation (zero spend)
Reviewed public documentation 2026-12-23; not account-specific approval.
- OpenRouter: 50 requests/day, 20/minute for free accounts. https://openrouter.ai/docs/api_reference/limits . Read GET /api/v1/key with existing secret; verify free_model_daily_requests and use only openrouter/free with zero max_price.
- Cloudflare: 10000 neurons/day on Workers Free; paid plans can incur overage. https://developers.cloudflare.com/workers-ai/platform/pricing/ . Verify account Free, model eligibility, and account-wide usage before enabling.
- Groq: Free plan without a payment method; GPT OSS 20B public table 100 requests/day, 10/minute, 200000 tokens/day, 8000/minute (https://console.groq.com/docs/rate-limits). Save the key as Worker secret `GROQ_API_KEY`; the manager and the agents share it. Never upgrade the account to Developer.
- Gemini: free quota exists, but the terms allow only Paid Services when offering API clients to users in the EEA, Switzerland or the UK (https://ai.google.dev/gemini-api/terms). Leave disabled.
- Not free on 2026-12-23: Mistral free mode excludes API calls; Cerebras is a 30-day credit that needs a payment method; SambaNova asks for a payment method and credits; Hugging Face gives free users no credits.
- Manager: `AION_MANAGER_INTERVAL_MINUTES` (default 120) spaces the cycles, each up to 12 calls, so the free daily quotas last.
- Local engines require operator-owned host, authenticated HTTPS endpoint, hardware and electricity budget. Never expose unauthenticated inference endpoints. No local host provisioned by this repository.
Secrets belong in runtime secret storage, never D1 or git. Do not activate fleet until deployment and quota tests verified.
