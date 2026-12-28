# OpenCode API policy review — 2026-12-28

Official references: https://opencode.ai/docs/console/api/inference/ and https://opencode.ai/docs/console/gateways

External clients cannot use free-tier chat models; documentation specifies HTTP 403 even with an API key. Paid Console or Go access is not authorized by AION's zero-extra-spend policy.

OpenAI-compatible endpoint: https://opencode.ai/inference/openai/v1/chat/completions. Model metadata: https://opencode.ai/inference/v1/models.

Decision: keep OpenCode candidate disabled for productive inference. Do not circumvent client restrictions or attempt paid fallback. Revisit only if official terms permit free external clients. No live call performed.
