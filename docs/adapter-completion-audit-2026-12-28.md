# Adapter completion audit — 2026-12-28

User reports 14 enabled infrastructures after PR #265. This is not proof of successful calls. No additional expenditure is authorized.

| Provider | Credential binding | Documentation starting point | Required implementation |
|---|---|---|---|
| OpenCode | OPENCODE_API_KEY | https://opencode.ai/docs/zen/ | Explicit free model allowlist, chat adapter |
| Vercel | AI_GATEWAY_API_KEY | https://vercel.com/docs/ai-gateway | Free credit accounting, hard stop |
| Sogni | SOGNI_API_KEY | https://sdk-docs.sogni.ai/ | Async image jobs, free Spark balance |
| LightCanvas | LIGHTCANVAS_API_KEY | https://lightcanvasai.com/ | Image adapter, verify API terms |
| Svara | SVARA_API_KEY | https://docs.kenpathlabs.com/rate-limits | TTS, character accounting |
| Deepgram | DEEPGRAM_API_KEY | https://developers.deepgram.com/ | Audio adapter, credit guard |
| AssemblyAI | ASSEMBLYAI_API_KEY | https://www.assemblyai.com/docs | Async transcription, credit guard |
| Lyrenth | LYRENTH_API_KEY | https://www.lyrenth.com/docs/api | Research adapter, monthly credits |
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
