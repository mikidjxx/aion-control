# AION Batch 3 — Audio ACE-Step/Kokoro + 3D TripoSR/TRELLIS
Tre aggiunte in `studio/` (merge raggruppato Batch 1+2+3):
1. `kokoro_tts.py` — Kokoro-82M ONNX int8 CPU adapter, Apache-2.0, IT voices
   if_sara/im_nicola, pinned model sha256, sentence chunking, Piper fallback.
   REAL test: if_sara 4.79s + im_nicola 2.30s speech on this VM (~1x realtime).
   Install: `pip install kokoro-onnx soundfile` + model files in `models/` (115MB).
2. `ace_step_music.py` — ACE-Step node (v1 Apache-2.0 default; 1.5 MIT card,
   re-verify; MusicGen/MMAudio CC-BY-NC and OpenRAIL LoRA hard-blocked),
   QuotaGuard ledger (cap+cooldown), HF dry-run default, Kaggle GPU package in
   `packages/ace-step-kaggle/`, REAL two-pass loudnorm finishing -14 LUFS/-1.5TP
   (measured -26.0 -> -14.9 LUFS on proof mix).
3. `image_to_3d.py` — TripoSR MIT (clean default, Kaggle pkg) / TRELLIS.2 MIT
   but gated DINOv3 + NVIDIA nvdiffrast -> explicit-ack license gate; pure-stdlib
   GLB parse/validate, normalize plan, Godot .tscn + Blender import script bundle.
Proof locale (non nel repo): campioni Kokoro/GLB generati in workspace; modelli (115MB) esclusi dal repo.
Honest gaps: ACE-Step and TripoSR/TRELLIS NOT executed (no GPU, ZeroGPU quota
~exhausted, Kaggle too new) — music bed procedural + GLB primitive stand-ins,
labeled everywhere. Tests: da `studio/`: `python3 -m unittest test_batch3` (12). Pacchetti Kaggle/Godot testuali in `packages/`.
