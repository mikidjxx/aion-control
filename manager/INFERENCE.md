# Local inference

> Design note from before the first deployment. For what runs today see [docs/architettura.md](../docs/architettura.md).

Install Ollama on an operator-controlled computer and choose two distinct compatible models after reviewing licenses and hardware requirements. Start Ollama on loopback only. With Node 22+, run `node --test manager/*.test.mjs`. Set AION_LOCAL_MODELS to comma-separated installed model names and AION_LOCAL_APPROVED=yes after approving hardware and electricity usage. Run `node manager/local-run.mjs "Analyze a public factual task"`. No model is downloaded automatically. Cloudflare Pages cannot reach your computer's loopback interface. This is a local CLI integration, not a deployed agent service. Distinct model names do not prove independent training or equivalent reasoning quality. Benchmark actual results before making capability claims.
