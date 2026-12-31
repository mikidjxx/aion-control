# Strumenti fotografici, cartoon, render, NVIDIA-equivalenti, AION Text-to-Video

## Perché Ep.5 faceva schifo
Misure (frame-diff 90×160): Ep.3 Calzini motion mean **24,53** a 24fps;
Ep.5 Lumache Turbo **11,65** a 60fps. A 60fps il diff per frame cala, ma
visivamente Ep.5 era statico: camera debole, azione lenta, niente escalation.
Gate dinamismo irrigidito in `studio/photography_25d.py`: motion ≥650/s (diff×fps, confronto equo),
frozen ≤0,5%, quasi-fermi ≤2%, ≥18 inquadrature/min, percorso camera lungo.
Sotto gate = short respinto e segmento rigenerato.

## Strumenti fotografici (`studio/photography_25d.py`)
- **Ottiche**: fisheye 8, wide 14/24, normale 35, ritratto 50, tele 85/135;
  apertura/DOF/bokeh, distorsione, vignetta.
- **Camera**: otturatore (motion blur), ISO (grana), esposizione EV,
  bilanciamento bianco Kelvin, rack focus, rig dolly/crane/orbit/tracking/
  handheld/whip pan/crash zoom/dutch/shake impatto.
- **Grammatica**: ECU/CU/MS/WS/EWS, angoli low/high/dutch, composizione.
- **Luci**: key/fill/rim/back, softbox/diffusione, gelatine, temperatura,
  gobos, practicals, rapporti di contrasto, rig giorno/tramonto/notte neon/
  studio/drammatica.
- **Pellicola**: LUT-look pulito/pellicola35/technicolor/pastello/noir,
  grana, halation, split-tone, flare, aberrazione cromatica, vignetta.

## Render e metodi cartonati
Renderer: Godot (realtime/fisica), three.js toon/outline/bloom/LUT, Babylon,
Blender Cycles (OptiX/CUDA se GPU), Eevee (serve GL), Mitsuba path tracing,
pyrender QA, ffmpeg finishing, renderer cel PIL Livello 2.
Metodi: cel multi-banda 2–6 toni, ink outline variabile, retino/halftone,
hatching, flat+rim, squash-stretch, smear, speed lines, impact frame,
proporzioni/espressioni esagerate, posterizzazione palette limitata,
texture carta/grana, offset stampa. Preset default **Livello 2 cel**;
varianti cel_ink_forte, fumetto_retino, incisione, poster_pop, flat_rim.
Confronto stessa scena: sheet 9 metodi generata dal remake Ep.5.

## NVIDIA: onestà e strumenti paragonabili
Verificato: **nessuna GPU NVIDIA in questa VM** (`nvidia-smi` assente;
NVENC compilato in ffmpeg ma senza device = inutilizzabile). Detection in
`nvidia_status()`: se il PC di Mirko con GPU NVIDIA entra nel render farm,
auto-detect e uso CUDA/NVENC/OptiX. Fino ad allora equivalenti gratuiti
integrati e testati:

| Proprietario | Paragonabile gratuito | Stato |
|---|---|---|
| DLSS | upscale + interpolazione flusso ottico | attivo/testato |
| RTX | path tracing CPU Mitsuba/Cycles + riflessi/GI approssimati | attivo |
| CUDA | CPU SIMD/numpy + software GL | equivalente attivo |
| NVENC | ffmpeg libx264; NVENC auto con GPU | attivo |
| Omniverse/USD | Godot/three.js + glTF/OBJ | attivo |
| PhysX | fisica Godot + pymunk | attivo |
| Broadcast | cleanup audio ffmpeg, niente eco | attivo |
| Canva / Photoshop / AutoCAD | Design Studio / Photo Lab / Drafting | integrati #400 |

## Come funziona la generazione video IA, e cosa replichiamo
Un servizio video IA commerciale usa un modello proprietario
diffusion/transformer text/image-to-video addestrato su dataset enormi:
**modello, pesi e codice non si copiano** e non sono replicabili qui.
Mirko ha chiarito: niente copia-incolla, solo la parte per fare cartoni.
`studio/aion_text_to_video_25d.py` è un'implementazione **originale** dei
meccanismi generali del workflow cartoon:
descrizione → beat/inquadrature a tempo; schede personaggio/ambiente +
keyframe inizio/fine come ancore di coerenza; movimento da pose chiave,
fisica e in-between a flusso ottico; QA contact sheet ogni 2s con
rigenerazione del singolo segmento; linguaggio camera e 7 regole del
regista; audio sincronizzato; upscale/finishing/thumbnail/caption.
Modelli diffusion gratuiti (HF Wan ecc.) restano carburante **manuale**,
zero spese, mai automatismo sprecone.

## Prova Ep.5 remake cine (misure)
18s, 720×1280, 60fps, niente voci. Motion mean 12,79/frame = **767/s**,
contro Ep.3 24,53×24=**589/s** (+30%) e vecchio Ep.5 11,65×60=699/s (+10%);
frozen 0%, quasi-fermi 0%, 7 inquadrature/18s = 23,3/min, camera
crash-zoom/whip/tracking/orbit/dutch/tele/crane. RIFE/Real-ESRGAN veri:
torch assente e RAM ~1,3GB liberi, non installati; equivalenti misurati
ffmpeg minterpolate 60fps + upscale lanczos/unsharp. Roadmap: RIFE anime
selettivo e Real-ESRGAN AnimeVideo quando GPU/RAM, dataset LoRA-ready e
pacchetti key-shot già esportati, ToonCrafter/Wan manuali, mai Hunyuan (UE).
Ogni milestone deve aumentare potenza o qualità con numeri: questa ha
+30% dinamismo/s vs Ep.3 e toolkit fotografico/cartoon completo.
