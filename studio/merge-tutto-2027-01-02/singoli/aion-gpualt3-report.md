# GPUAlt3 — Interpolazione + Upscaling CPU che sostituisce la GPU

Invenzione originale AION, zero spend, nessuna GPU, nessun merge (in attesa approvazione Mirko).

## Idea
Renderizzare solo il nativo economico **270×480 @ 8fps** (1/12 dei pixel di
540×960 @ 24fps) e ricostruire l'output pieno solo CPU:
1. **Interpolazione motion-compensated**: flusso ottico bidirezionale Farneback,
   warp avanti/indietro verso l'istante t, maschera di occlusione da consistenza
   forward-backward, blend pesato — niente duplicazione/ghosting.
2. **Upscaling edge-aware 2×**: Lanczos4 + iniezione dettaglio guidata dai bordi
   (unsharp mascherato dalla mappa gradienti) + micro-contrasto CLAHE leggero.
3. Cache flussi per coppia di frame nativi (riuso per t=1/3 e 2/3).

## Proof (ground truth = sculpt-strand 540×960 24fps, 43 frame)
- PSNR ricostruito **27,69 dB** vs baseline duplicazione+bilineare 25,50 dB (**+2,19 dB**)
- PSNR solo frame interpolati **26,48** vs 22,88 dB (**+3,60 dB**)
- SSIM **0,9398** vs 0,9038 · frozen **0** · motion medio 4,958
- **12× meno pixel da renderizzare**; tempo CPU 1,15 s/frame in VM contesa
- Gate **PASS** (prima iterazione FAIL onesto +0,5 dB, corretta dosando dettaglio/CLAHE)

## File
- `aion-gpualt3-ricostruito-cpu-2s.mp4` — output 540×960 24fps da nativo 270×480 8fps
- `aion-gpualt3-prima-dopo.png` — nativo | baseline | GPUAlt3 | ground truth
- `aion-gpualt3-contact.png`, `aion-gpualt3-gate.json`
- `aion-gpualt3-interp-upscale-cpu.py` — modulo riusabile del motore

## Gap onesto
Sostituisce la GPU per volume/fps/risoluzione (render economico + ricostruzione),
non inventa dettaglio film-3D che nel nativo non esiste: sculpt/acting/hero
restano da migliorare a monte. Tempo CPU da ottimizzare (DIS flow, mezza risoluzione)
prima dell'uso su episodi lunghi. Nel merge raggruppato: script + gate + report.
