# AION Lab

> Design note from before the first deployment. For what runs today see [docs/architettura.md](../docs/architettura.md).

Run node --test manager/*.test.mjs using Node 22 or later.
The laboratory compares registered trusted strategies on identical fixtures.
It is not a security sandbox for arbitrary code. Never execute model-generated
JavaScript in this process. Use a separate disposable no-network environment
with no secrets, read-only inputs, CPU/memory/time limits and explicit review
for any future generated-code testing. Benchmark metrics are local fixture
measurements, not proof of real-world earnings or model equivalence.
Latency measurements are noisy; repeat experiments before approval.
No deployment or financial action is authorized by benchmark output.
