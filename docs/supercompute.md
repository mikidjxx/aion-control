# AION Supercompute

> Documento storico del 23 dicembre 2026, prima della messa in funzione. I motori in uso sono in [contratti-motori.md](contratti-motori.md), quelli sul computer di Master in [motori-locali.md](motori-locali.md).

Cloudflare coordinates jobs; external compute is opt-in. Never upgrade or buy credits automatically.
## CPU host
Provision an eligible Oracle Always Free instance manually, without upgrading. Confirm regional capacity, terms and billing. Install Node 22 and optionally Ollama; use local/operator.mjs. No remote execution endpoint is exposed yet. Do not expose Ollama publicly.
## GPU
Workers AI binding is available; enable AION_CF_FREE_VERIFIED=true only after confirming Workers Free. Other free pool providers require their own verified free-only accounts. Hugging Face ZeroGPU and AI Horde remain experimental; no arbitrary public endpoint execution.
## Quantum
IBM Quantum Open Plan is a research resource, not an LLM accelerator. Account and quota verification required. No QPU jobs are submitted. Use only bounded optimization experiments with classical baselines, never private wallet data.
## Operational acceptance
Check CI, deployment, actual model responses, quota and costs. Record useful outputs and verified settlements separately. No claimed compute capacity before a successful probe. No external submissions until platform permission and schema verified.

