# Studio inference provider review — 2026-12-29

Preserve existing D1 reservations, daily call limits, scheduler and zero-spend controls. Existing secrets: SOGNI_API_KEY, NVIDIA_API_KEY, SILICONFLOW_API_KEY. Never expose values.

## Sogni
Sources: https://docs.sogni.ai/pricing/ ; https://docs.sogni.ai/agents/pricing/ ; https://docs.sogni.ai/sogni-intelligence/billing-and-cost-control/ . Restricted free API model: krea2_turbo_fp8_scaled; reference estimate 2.43 Spark for 1024px, 8 steps. Check account eligibility, balance and exact quote before submission. Premium Spark is spent first, so do not submit if premium funds could be consumed. No automatic purchase, subscription or trial enrollment. Keep AION_SOGNI_FREE_ONLY=true. Existing adapter must enforce these conditions. Vendor video models are not eligible for free Spark.

## NVIDIA
Source: https://build.nvidia.com/explore/discover?modal=api-key . Catalog advertises free serverless development endpoints including nemotron-3.5-super-vl-120b-a12b and nemotron-3.5-lightning-30b-a3b. Candidate roles: visual QA and text reasoning. Catalog listing does not establish account quota or production-use permission. Confirm exact endpoint/model identifier, account limits and allowed use before enabling. Do not invent a numeric quota.

## SiliconFlow
Source: https://docs.siliconflow.com/en/userguide/introduction . Platform offers text, image, audio and video models on pay-as-you-go terms. Model availability is not evidence of free access. Confirm exact zero-priced model and account hard spending guard before activation. Do not infer free image/video access from a free text model.

## Status
Documentation review only. No account balances, live calls, adapter changes or deployment verified. Quota exhaustion must be distinguished from credential failures and permanent credit exhaustion. Existing production remains untouched.
