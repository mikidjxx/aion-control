# Batch 3 — RAM, software, AI locale, GPU trial (2027-01-02)

## 1. Ottimizzazione RAM (il problema era reale)
Misurato in VM: 7.8 GiB totali, **7.3 GiB usati, 544 MiB disponibili**.
Causa: un ffmpeg con 9 input e 9 `minterpolate` paralleli nello stesso
filtergraph, RSS **3.1 GiB**.
`studio/ram_optimizer_25d.py`: budget RAM per job, regola dura
minterpolate sempre sequenziale, comandi per-segmento su intermedi,
thread cappati (`-filter_threads 1`, x264 threads), RSS guard,
cache LRU a tetto byte.
Benchmark sintetico 4 segmenti 320x568 16→60fps: parallelo **329 MiB /
55.5s**, sequenziale **145 MiB (-56%) / 79.4s**. Tradeoff onesto: più
lento, ma niente OOM; a 720x1280x9 il parallelo ha saturato la VM.

## 2. AI locale leggera (zero quota, zero carta)
- **ONNX Runtime 1.32 MIT**: installato in venv e benchmarkato in VM,
  tile conv 256x256 **3.1 ms/frame** (2 thread, CPUExecutionProvider).
  Inferenza senza torch per upscale/QA/segmentazione. Router `ai-locale`
  lo sceglie per primo (attivo-verificato).
- sherpa-onnx Apache-2.0 (TTS/ASR offline), llama.cpp MIT (GGUF ≤3B Q4,
  mai con render pesante), OpenVINO Apache-2.0 (Intel PC Mirko),
  ncnn BSD-3 Vulkan (GPU integrata PC, non VM): da-attivare/manuali.

## 3. GPU trial onesti
- **Render Network Blender Cycles**: crediti gratis nuovi utenti Blender
  riportati 50–100 EUR (fonti 2025, da verificare saldo reale dopo
  signup). Manuale, diritti da confermare, mai comprare crediti/carta,
  scene cifrate non riscaricabili → backup locale.
- **Akash trial $1/30gg no carta: quarantena.** L'onboarding ufficiale
  dice trial CPU-only, GPU richiede crediti oltre trial/carta. Non conta
  come GPU gratis nonostante il marketing "up to RTX 3090".
- molab / Paperspace Gradient free: manuali, quota/commerciale non
  garantiti, solo test.

Router: nuove capacità `ai-locale` e `gpu-render`; Akash/molab/Paperspace
commerciale vietato, Render da-confermare. Nessun nodo manuale viene
auto-selezionato.

Fonti: akash.network/docs/getting-started/console-onboarding ·
rendernetwork.medium.com (Blender Cycles public support) ·
onnxruntime MIT / OpenVINO Apache-2.0 / ncnn BSD-3.
