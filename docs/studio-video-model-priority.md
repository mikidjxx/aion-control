# AION Studio — preferred motion engines, 29 December 2026

Selection is about repeatable zero-cost production, not a model's prestige.

| Priority | Engine | Status/role | Constraints |
|---|---|---|---|
| 1 | Wan 2.2 (including I2V and TI2V-5B) | Existing Hugging Face / local workflow; main research target for character motion | Account ZeroGPU is 5 GPU minutes/day (not 5 minutes of output); honor both quota counters; own compute is not necessarily free. |
| 2 | Agnes video 2.5 Flash | Existing image-to-video lane | Limited-time zero-price offer; existing expiry guard stays; free account 1 executable video RPM, not unlimited daily production. |
| 3 | CogVideoX-Flash / BigModel | New priority research candidate; no production traffic | Official Chinese model page describes it as free. Verify Italian account eligibility, separate credentials, actual quota and commercial terms before any activation; Z.ai international price list is not proof. |
| 4 | LTX-2.x | Candidate for independent local image-to-video pipeline | Community license conditions, separate text encoder terms, compatible GPU and no incremental compute cost required. |
| 5 | Local AION 2.5D | Existing continuity fallback | Camera/puppet motion is not neural video generation; use when real generation unavailable. |

Sources:
- https://github.com/Wan-Video/Wan2.2
- https://huggingface.co/docs/hub/spaces-zerogpu
- https://github.com/AgnesAI-Labs/AgnesAI-Models
- https://docs.bigmodel.cn/cn/guide/models/free/cogvideox-flash.md
- https://github.com/Lightricks/LTX-2/blob/main/LICENSE-2_x
- https://docs.sogni.ai/pricing/ (current free Spark API access is Krea 2 Turbo only, not Seedance/Wan 3 video; do not activate paid routes)

Do not add cards, buy credits, use shared accounts or bypass quota limits. Only use original scenes in tests; do not start a new project for benchmarking. New models should pass identical original scene checks for character consistency, motion, artifacts, output duration, latency and quota provenance before changing routing.
