# Provider activation (zero spend)
Reviewed public documentation 2026-12-23; not account-specific approval. Current limits: contratti-motori.md.
- OpenRouter: 50 requests/day, 20/minute for free accounts. https://openrouter.ai/docs/api_reference/limits . Read GET /api/v1/key with existing secret; verify free_model_daily_requests and use only openrouter/free with zero max_price.
- Cloudflare: 10000 neurons/day on Workers Free; paid plans can incur overage. https://developers.cloudflare.com/workers-ai/platform/pricing/ . Verify account Free, model eligibility, and account-wide usage before enabling.
- Groq: Free plan without a payment method; GPT OSS 120B public table 100 requests/day, 10/minute, 200000 tokens/day, 8000/minute (https://console.groq.com/docs/rate-limits). Save the key as Worker secret `GROQ_API_KEY`; the manager and the agents share it. Never upgrade the account to Developer.
- OVHcloud AI Endpoints: anonymous calls, 2/minute per IP and model, no account and so nothing to bill (https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-capabilities). Worker addresses are shared, so some calls may get 429. Switched off in D1 on 2026-12-24 for that reason.
- Z.ai: `glm-4.7-flash` is listed as free (https://docs.z.ai/guides/overview/pricing). Needs an account and the Worker secret `ZAI_API_KEY`. Do not add credit or switch to a paid model.
- SEA-LION (AI Singapore, its own hosting): `aisingapore/Qwen-SEA-LION-v5-27B`, free trial key, 10 requests/minute, Google sign-in (https://docs.sea-lion.ai/guides/inferencing/api). No daily limit or price is published, so AION caps itself. Needs the Worker secret `SEALION_API_KEY`.
- Requesty: `nvidia/nemotron-3-ultra-550b-a55b` and other free models, 200 requests/day, zero balance and no payment method (https://docs.requesty.ai/features/free-models). Needs the Worker secret `REQUESTY_API_KEY`. Some free models may keep prompts: public data only.
- BlockRun: free models without key, account or wallet (`blockrunFree`). Same shared-address caveat as OVHcloud.
- Kilo gateway: `:free` models without an account, 200 requests/hour per IP. Same shared-address caveat as OVHcloud.
- Inferaft: `deepseek-v4.1-flash`, needs the Worker secret `INFERAFT_API_KEY`. Under congestion it answers 429 and the manager waits.
- AI Horde: anonymous and slow, public text only, used by the agents and not by the manager.
- Excluded for continuous use: NVIDIA (prototyping only), Cohere trial keys (testing only), GitHub Models (retired 2026-07-30), Ollama Cloud (pay as you go).
- Gemini: free quota exists, but the terms allow only Paid Services when offering API clients to users in the EEA, Switzerland or the UK (https://ai.google.dev/gemini-api/terms). Leave disabled.
- Not free on 2026-12-23: Mistral free mode excludes API calls; Cerebras is a 30-day credit that needs a payment method; SambaNova asks for a payment method and credits; Hugging Face gives free users no credits.
- Manager: has its own five-minute cron, and calls engines only for an eligible opportunity without a plan (2 to 4 calls) or for a measured task (5 calls, first 12 idle runs, then every six hours). `AION_TEAM_EVAL=off` stops the measured tasks.
- Local engines require operator-owned host, authenticated HTTPS endpoint, hardware and electricity budget. Never expose unauthenticated inference endpoints. No local host provisioned by this repository.
Secrets belong in runtime secret storage, never D1 or git. Do not activate fleet until deployment and quota tests verified.
