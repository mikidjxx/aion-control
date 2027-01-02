# Continuita' CPU/GPU/QPU + API pubbliche + tool + layer densi

Batch 3, zero spese, niente approvazioni speciali (saltate), Quandela/Oracle/Anyscale esclusi.

## Scelte migliori per lavoro continuo
- CPU render: locale VM/PC (zero quota) > Tesser ($5) > GitHub Actions solo test/QA > Cloudflare orchestrazione.
- GPU video: LTX hero 156s > Wan 75s > Z-Image residuo 69s (ZeroGPU 300s/giorno condivisi); Flow manuale 5 clip/giorno; Kaggle solo test non commerciale.
- Immagini: CLoD 5/giorno $0, Z-Image nel residuo.
- QPU: classico esatto locale vince misurato; qBraid sim free; Open Quantum da attivare dati pubblici.
- Cervello: Gemini famiglia QA, riserve Groq/OpenRouter/Vaaya/CLoD reset scaglionati H24.

## API pubbliche senza chiave (librerie infinite)
Openverse (CC, filtro commercial/cc0, cache, anonimo limitato), Wikimedia Commons
(per-file CC0/CC-BY verificati), Poly Haven CC0, ambientCG CC0, Internet Archive
(solo rights verificati). Guard blocca licenze NC/ND/non verificate.

## Librerie/software
PixiJS/Konva/Fabric/Paper MIT (disegno/render 2D GPU), Mediabunny MPL-2.0
(WebCodecs hardware montaggio browser), Rapier Apache fisica, Tone.js audio,
ONNX locale, OpenCV. Tool: ffmpeg+MLT melt+darktable installati in VM;
Blender/Godot/Krita/OpenToonz/Pencil2D/OBS/Audacity/Ardour/Kdenlive/Natron/
LosslessCut/HandBrake su PC Mirko (licenze libere, adapter da stato reale).

## Piu' disegni per frame
Baseline layered 23 disegni/frame -> profilo denso 68 layer/frame in 6 gruppi
(cielo, pianeta, personaggi, effetti, luce-foto, camera), parallasse e timing
separati per gruppo. Misura nella prova: layer/frame, frame diff, tempo render.
Onesto: piu' layer alza profondita'/finitura, non sostituisce acting facce/mani
ne' video-model hero; keyframe benchmark restano la base qualita'.
