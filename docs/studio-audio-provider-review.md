# Studio audio provider review — 2026-12-29

Existing Cloudflare secrets: DEEPGRAM_API_KEY, ASSEMBLYAI_API_KEY. Never expose values. Preserve existing AION_D1_ROUTING, AION_GLOBAL_QUOTA_REVIEWED, AION_DAILY_CALL_LIMIT, AION_MEDIA_PARALLEL and paid-plan protections.

## Deepgram
- Official quickstart: https://developers.deepgram.com/guides/fundamentals/make-your-first-api-request — advertised $200 introductory credit, not a recurring quota or verified account balance.
- Auth: https://developers.deepgram.com/guides/fundamentals/authenticating — Authorization: Token; GET /v1/auth/token validates credentials, not credit.
- STT: https://developers.deepgram.com/docs/deepgram-whisper-cloud — POST https://api.deepgram.com/v1/listen?model=whisper.
- Limits: https://developers.deepgram.com/reference/api-rate-limits — project and endpoint scoped; no quota circumvention.

## AssemblyAI
- Trial: https://support.assemblyai.com/articles/5370767329-can-i-sign-up-for-free — $50 audio credit, no free LLM Gateway.
- STT: https://www.assemblyai.com/docs/pre-recorded-audio/getting-started/transcribe-an-audio-file — POST /v2/transcript, async status polling.
- Limits: https://www.assemblyai.com/docs/errors — five parallel prerecorded jobs on free tier; 60 polls/minute per transcript; respect Retry-After.

## Integration acceptance
Both are candidates for captioning, timing and audio QA, not verified production engines. Before any billable inference, confirm account-specific remaining free credit, no automatic top-up or paid overage, and reserve bounded usage through existing D1 accounting. If no enforceable zero-spend guard is available, keep disabled. Quota exhaustion is temporary only if a documented reset exists; introductory credit exhaustion is not a daily reset. Keep scheduler and production unchanged. No live credentials or account balances were verified in this review.
