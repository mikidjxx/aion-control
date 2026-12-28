# AION Studio quality wave — 28/12/2026
Focus: detailed 2.5D cartoon / light cinematic anime, controllable movement, no new spending.

Implemented on the engine branch:
- Research catalog and capability-aware routing: Wan VACE 1.3B/14B, CoTracker3, SLEAP, LTX-2.5 and local Wan2.2 5B. Each is a candidate until real runtime, exact model license, quota and operator evidence are verified. HunyuanVideo 1.5 excluded under its community license in the EU; LaMa weights remain blocked for clarification. No new credentials, downloads or hosted calls.
- Operator-only loopback ComfyUI queue adapter: reviewed manifest, verified offline runtime and budget, workflow SHA-256, node class allowlist, one POST, no redirects; queue receipt is not a completed render. Tested with mocked Responses only; no actual ComfyUI host available. Not exposed as arbitrary tool to agents.
- Blender 4.3.2 actual armature/mesh-deformation probe on CPU: 3 bones, 18 weighted vertices; max displacement 0.2383 Blender units, fixed root (0). Not a finished dinosaur rig.
- CPU camera-compensated motion diagnostic in technical QA. Sampled actual Primal Chase V3: 18 s, 1080x1920, 24fps, 71 adjacent pairs, 52 reliable estimates, median residual 7.645%; technical pass, artistic pass explicitly false. Rotation, zoom and cuts can contribute to residual; this is not subject-specific proof.
- 3 new adapter/catalog tests and 2 motion QA tests; CI installs NumPy alongside Pillow. User's existing 18 s short remains unchanged.

Next: author consistent side/three-quarter/front raptor and T-rex rig with articulated feet, head, jaw, tail; use original cast asset sheets, reference skeleton/masks. Test one 4-5 s chase shot with synchronized foot contact, independent shoulder and hip movement, then cave arrival and eyelid close-up. Compare to V3 at same duration/FPS, confirm QA in shot masks and blind visual review. Only activate VACE on proven zero-cost runtime, then compare independent generations for identity drift.
