# ApplicazioneRendering1 — wgpu-py / WebGPU nativo dentro AION

## Integrazione

- Applicazione: **wgpu-py 0.29.0**, renderer WebGPU nativo offscreen.
- Modulo motore: `applicazione_rendering.py`, classe `AionWgpuRenderer`.
- Pipeline reale: adapter → device → shader WGSL originale → render pass su texture
  `rgba8unorm` 540×960 → copia texture→buffer con row padding 256 byte → mapping
  readback → frame RGBA NumPy per QA/encode.
- Nella VM senza GPU l'adapter misurato è **llvmpipe (LLVM 20.1.2, 256 bits)**,
  backend OpenGL, tipo CPU. La stessa API WebGPU è il percorso da misurare sulla
  GPU vera del PC Windows di Mirko; nessun fps PC viene dichiarato senza misura.
- Bootstrap headless VM: se presenti le librerie Mesa EGL già vendorizzate in
  `workspace/aion-tool-batch1/egl`, il modulo le precarica e imposta il vendor
  ICD surfaceless. Senza questo passaggio wgpu-native non trovava `libEGL` di
  sistema e l'adapter spariva in modo intermittente.
- Vendor fuori repo: `~/workspace/aion-applicazione-rendering/vendor` (14 MB).
  Installazione con `--no-deps` per non duplicare NumPy e non riempire workspace.

## Proof

- Scena arena originale in shader SDF: aurora/stelle/luna, vulcani con colate,
  tribune/pubblico, fossato turchese, esattamente 1 pinna di megalodonte,
  piattaforma prospettica con anelli/raggi/crepe lava, ombre contatto, anelli
  ruggito dorati, braci, unico push-in continuo.
- Identità design: Aion sinistra 2,6 m, 1 dente oro, cravatta oro, testa
  grigio-blu; rivale destra 4,2 m, rapporto altezze 1,6146, solo occhio
  anatomico destro rosso, sinistro cicatrice chiusa; niente testo in scena.
- Video: 36 frame nativi 540×960 a 12 fps = 3,0 s; output 24 fps per
  duplicazione dichiarata, ffprobe 72 frame, **0 frozen**, motion diff media 1,9247.
- Tempo medio render+readback VM llvmpipe: **400,8 ms/frame** in questo run
  conteso (min 119,4 ms, max 796,2 ms; primo frame include compilazione shader).

## Gate

- **Gate integrazione: PASS** — adapter disponibile, 36 frame, 0 frozen,
  dettaglio migliorato, scala 1,615, video 540×960 verificato.
- Saturazione: 0,5686 → **0,6693** (benchmark Mecha Cat 0,337).
- Dettaglio gradiente con metrica di questa proof: 0,001617 → **0,005456**
  (×3,37), ma sotto soglia monitor 0,025 e benchmark 0,0562: **FAIL**.
- Contrasto std: 0,1070 → **0,1202**, sotto soglia 0,14 e benchmark 0,155: **FAIL**.
- **Gate pixel completo: FAIL. Monitor film-3D: FAIL.**

## Gap onesto

Questa è una prova vera di applicazione/pipeline rendering e ambiente shader,
non un salto film-3D: personaggi SDF 2.5D primitivi, niente sculpt, skinning,
acting facciale o shell fur veri. Prossimo passo utile: usare lo stesso renderer
offscreen per pass materiali/VFX/ambiente sopra scena Godot/Blender sculpt/strand
e misurare la stessa pipeline sulla GPU del PC di Mirko.

## Licenze

Uso commerciale in Italia consentito con notice, nessun peso IA e nessun asset
esterno. Dettaglio in `registro.json`.
