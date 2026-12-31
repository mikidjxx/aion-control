# Software studio: bridge di animazione e strumenti utili

Risposta a Mirko ("integra nel motore software di animazione e software che
possono servirci"), con le regole di sempre: **zero spesa, nessuna chiave,
nessuna AI esterna automatizzata, nessuna installazione pesante** mentre
altri lavori girano. Ambiente misurato il 2026-12-31 (~04:50 CET): 4 CPU,
~8 GB RAM totali ma solo **~380 MB liberi** al momento della misura (coda in
corso), ~158 GB disco liberi. Per questo qui si integra cio' che e' gia'
presente e si preparano contratti onesti per il resto: nessun "pronto" finto.

Codice: `studio/software_studio_25d.py` · Test:
`python3 -m unittest studio.test_software_studio_25d` (20 test, mock) ·
Demo: `python3 studio/demo_software_25d.py`

```bash
python3 studio/software_studio_25d.py --tools-status           # tabella italiana
python3 studio/software_studio_25d.py --tools-status --json    # JSON completo
python3 studio/software_studio_25d.py --tools-status --phase animation
python3 studio/autonomous_25d.py --tools-status [--tools-json] # stesso, dal motore
```

Stati possibili: `PRONTO` (rilevato ora), `mancante`,
`presente ma troppo pesante ora` (RAM stimata minima > 80% della RAM libera:
il job viene rimandato, non avviato), `presente, da verificare` (GUI senza
CLI batch affidabile: mai scelto in automatico). La detection usa solo
`which`/`find_spec` e due controlli leggeri su ffmpeg (versione, filtro
flite): nessun import pesante, nessuna GUI avviata.

## Inventario misurato (RAM/disco = stime per scene piccole, non misure)

| Software | Stato | Fasi servite | Headless CLI | RAM stimata | Disco | Licenza | Costo |
|---|---|---|---|---|---|---|---|
| FFmpeg (+ffprobe) | **PRONTO** | Compositing/effetti, Montaggio/transizioni, Audio (mix/master), Export/codifica finale | ottimo | 80–600 MB | ~80 MB | LGPL/GPL a seconda della build (questa: GPL, --enable-gpl) | 0 € |
| FFmpeg filtro flite (TTS) | **PRONTO** | Voce (TTS offline) | ottimo | 60–200 MB | ~0 MB | CMU Flite (BSD-like) via ffmpeg | 0 € |
| Pillow + numpy (+scipy) | **PRONTO** | Storyboard (vignette/beat), Layout (inquadratura/camera), Sfondi/plate, Compositing/effetti | ottimo | 60–500 MB | ~120 MB | Pillow HPND / numpy+scipy BSD-3 | 0 € |
| Blender (3D/Grease Pencil, Eevee/Cycles) | **mancante** | Layout (inquadratura/camera), Sfondi/plate, Animazione personaggi, Compositing/effetti | buono (Cycles CPU; Eevee vuole contesto OpenGL/GPU) | 900–4000 MB | ~600 MB | GPL-3.0-or-later (output dell'utente libero) | 0 € |
| OpenToonz | **mancante** | Storyboard (vignette/beat), Layout (inquadratura/camera), Animazione personaggi | buono (tcomposer batch) | 600–2500 MB | ~500 MB | BSD-3-Clause | 0 € |
| Synfig Studio | **mancante** | Animazione personaggi | buono (CLI render) | 300–1200 MB | ~250 MB | GPL-3.0 | 0 € |
| Pencil2D | **mancante** | Storyboard (vignette/beat), Animazione personaggi | parziale (GUI-first, export CLI da verificare) | 200–800 MB | ~120 MB | GPL-2.0 | 0 € |
| Krita | **mancante** | Storyboard (vignette/beat), Layout (inquadratura/camera), Sfondi/plate | buono per export/batch, GUI per disegnare | 500–2000 MB | ~600 MB | GPL-3.0 | 0 € |
| Natron | **mancante** | Compositing/effetti | buono (NatronRenderer) | 600–3000 MB | ~400 MB | GPL-2.0 | 0 € |
| Kdenlive (MLT/melt) | **mancante** | Montaggio/transizioni | buono via melt (il motore MLT), GUI per montare | 500–2000 MB | ~700 MB | GPL-2.0-or-later | 0 € |
| Shotcut (MLT/melt) | **mancante** | Montaggio/transizioni | buono via melt, GUI per montare | 500–2000 MB | ~500 MB | GPL-3.0 | 0 € |
| Audacity | **mancante** | Audio (mix/master) | scarso (macro GUI, niente CLI batch affidabile) | 300–1000 MB | ~200 MB | GPL-3.0 | 0 € |
| GIMP | **mancante** | Storyboard (vignette/beat), Sfondi/plate | parziale (batch Script-Fu/Python, avvio lento) | 500–1800 MB | ~500 MB | GPL-3.0 | 0 € |
| Inkscape | **mancante** | Sfondi/plate | ottimo (export SVG->PNG/PDF da CLI) | 250–900 MB | ~350 MB | GPL-2.0-or-later | 0 € |
| ImageMagick | **mancante** | Sfondi/plate, Compositing/effetti | ottimo | 50–400 MB | ~60 MB | ImageMagick License (stile Apache) | 0 € |
| OpenCV (python headless) | **mancante** | Compositing/effetti, Animazione personaggi | ottimo (libreria) | 150–800 MB | ~90 MB | Apache-2.0 | 0 € |
| Manim Community | **mancante** | Animazione personaggi | ottimo (CLI render) | 300–1200 MB | ~400 MB | MIT | 0 € |
| Kokoro TTS (onnx) | **mancante** | Voce (TTS offline) | ottimo (libreria) | 300–900 MB | ~350 MB | Apache-2.0 (codice e modello) | 0 € |
| Piper TTS | **mancante** | Voce (TTS offline) | ottimo (CLI) | 100–400 MB | ~80 MB | MIT (voci: licenza per-voce, da controllare) | 0 € |
| eSpeak NG | **mancante** | Voce (TTS offline) | ottimo (CLI) | 20–80 MB | ~15 MB | GPL-3.0 | 0 € |
| SoX | **mancante** | Audio (mix/master) | ottimo (CLI) | 20–150 MB | ~10 MB | GPL/LGPL (per modulo) | 0 € |
| FluidSynth/TiMidity (MIDI->audio) | **mancante** | Audio (mix/master) | ottimo (CLI) | 50–300 MB | ~150 MB | FluidSynth LGPL-2.1 / TiMidity GPL-2.0 | 0 € |

## Routing per fase (Director/pipeline)

`plan_pipeline()`/`route_phase()` scelgono il primo tool **pronto** in ordine
di preferenza; se nessuno e' pronto dichiarano il fallback procedurale
interno. Il motore non si ferma mai per un tool assente, ma non finge.

| Fase | Scelto ora | Motivo |
|---|---|---|
| Storyboard (vignette/beat) | Pillow + numpy (+scipy) | primo tool pronto in ordine di preferenza (motore interno, non software esterno) |
| Layout (inquadratura/camera) | Pillow + numpy (+scipy) | primo tool pronto in ordine di preferenza (motore interno, non software esterno) |
| Sfondi/plate | Pillow + numpy (+scipy) | primo tool pronto in ordine di preferenza (motore interno, non software esterno) |
| Animazione personaggi | fallback interno: pupazzi 2.5D (cartoon_25d/film_25d/rig2d) | nessun tool esterno pronto per questa fase: il motore usa il modulo procedurale interno |
| Compositing/effetti | FFmpeg (+ffprobe) | primo tool pronto in ordine di preferenza |
| Montaggio/transizioni | FFmpeg (+ffprobe) | primo tool pronto in ordine di preferenza |
| Audio (mix/master) | FFmpeg (+ffprobe) | primo tool pronto in ordine di preferenza |
| Voce (TTS offline) | FFmpeg filtro flite (TTS) | primo tool pronto in ordine di preferenza (voce robotica, italiano scarso: valutare sottotitoli) |
| Export/codifica finale | FFmpeg (+ffprobe) | primo tool pronto in ordine di preferenza |

## Cosa e' integrato davvero (eseguito e misurato)

**FFmpeg/ffprobe 9.1** (`FFmpegAdapter`, esecuzione con guardie: allowlist
binari, niente shell, timeout, tetto thread, rifiuto se RAM stimata > 80%
della libera): encode frame PNG->MP4, concat, compositing chroma-key+overlay,
overlay in movimento, transizioni xfade, Ken Burns (zoompan), mix
voce+musica con loudnorm EBU R128, contact sheet QA (1 frame ogni N s),
thumbnail, sottotitoli libass, TTS flite, probe JSON ffprobe.

**Filtro flite**: rilevato nella build ffmpeg presente. Voce robotica,
inglese decente e italiano scarso: e' un fallback di emergenza, non la voce
dei personaggi. Finche' Kokoro/Piper mancano, sottotitoli + SFX restano la
scelta migliore per l'italiano.

**Pillow+numpy+scipy**: gia' il motore 2.5D e la suite Photoshop-like;
dichiarati nel routing come motore interno, non come software esterno.

Demo misurata (`aion-software-demo.mp4`, 480x270, 2,08 s, 59.658 byte,
plate+personaggio Pillow, overlay in movimento, voce flite, musica sine,
loudnorm, contact sheet): **0,85 s totali** (overlay 0,25 s, flite 0,12 s,
mix 0,20 s, sheet 0,14 s, probe 0,10 s). Costo trascurabile anche con
~380 MB RAM liberi.

## Cosa e' solo contratto (tool assenti, comando testato, esecuzione no)

`build_command(tool, job)` costruisce il comando batch e i test lo verificano
con mock, ma **nessuno di questi e' stato eseguito** perche' i tool non sono
installati: Blender (`-b scena.blend -E CYCLES -o out_#### -a`; Eevee vuole
contesto OpenGL/GPU, qui non garantito), OpenToonz (`tcomposer`), Synfig,
Pencil2D (export CLI da verificare), Krita (export `.kra`->PNG),
Natron (`NatronRenderer`), Kdenlive/Shotcut (render `.mlt` via `melt`),
GIMP (batch Python, avvio lento), Inkscape (SVG->PNG), ImageMagick, Manim,
Piper (testo da file, da verificare), eSpeak NG, SoX, FluidSynth.
Audacity **non** ha CLI batch affidabile: adapter rifiutato di proposito,
uso solo manuale; mix/master li fa ffmpeg. OpenCV/Kokoro/Pillow sono
librerie Python: si usano in-process, non via subprocess. `run_tool_job()`
rifiuta di eseguire tool non pronti e rimanda al fallback dichiarato.

## Rack / pannello / live-monitor

`software_rack_status()` produce JSON con le stesse chiavi base di
`progress_25d.py` (contratto `#engine-live`) piu' la sezione
`software_rack` (conteggi, sistema, tool con etichette italiane oneste,
routing fasi). `StudioRack.status()` la include gia' in
`rack.software`: il pannello puo' renderizzarla senza nuovi endpoint.
Nessuna modifica alla UI in questo giro (lavoro leggero): i dati ci sono,
l'etichetta nel pannello e' il passo successivo quando si tocca il sito.

## Ordine di installazione consigliato (quando RAM/coda lo permettono)

Tutto portable in `workspace/tools/` (tarball/AppImage estratta se FUSE non
e' disponibile), niente apt/sudo, uno alla volta con verifica adapter dopo
ognuno. Costo sempre 0 €; il costo vero e' download, RAM e tempo.

1. **Piper + una voce italiana** (~80 MB): voce offline vera, leggerissimo.
   Controllare la licenza della singola voce prima dell'uso pubblico.
   In alternativa eSpeak NG (~15 MB, robotico ma italiano).
2. **OpenCV headless nel venv** (~90 MB, gia' in `requirements.txt`):
   tracking/optical flow/scontorno/QA visiva. Installare a RAM libera.
3. **Inkscape portable** (~350 MB): asset vettoriali arena/loghi da SVG.
4. **Blender portable** (~600 MB): il salto di qualita' piu' grande
   (3D/Grease Pencil, camera/luci reali), ma il piu' pesante: provare
   Cycles CPU a bassa risoluzione su scene piccole, Eevee solo se il
   contesto OpenGL headless regge. Mai durante altri render.
5. **Krita portable** (~600 MB): schede/plate dipinti (anche dal PC Windows
   di Mirko, importando i PNG dal sito).
6. **Synfig o OpenToonz**: solo se passiamo ad animazione disegnata/vettoriale
   con editor vero. **Natron/melt**: solo per compositing/montaggio di clip
   importate complesse. **Manim**: solo per titoli/effetti grafici precisi.
   GIMP/ImageMagick/Audacity/SoX/FluidSynth: non prioritari, la suite
   interna + ffmpeg coprono gia' i bisogni del motore.

## Limiti onesti

- Oggi i tool esterni pronti sono solo ffmpeg (+flite): l'animazione resta
  pupazzi 2.5D interni. Blender/OpenToonz cambierebbero il livello, ma
  richiedono installazione e RAM che ora non ci sono.
- RAM/disco in tabella sono stime di ordine di grandezza; le uniche misure
  reali sono quelle ffmpeg/demo qui sopra.
- Le licenze sono quelle dichiarate dai progetti; per voci Piper e
  soundfont FluidSynth va verificata la licenza del singolo file.
- Nessuna installazione e' stata fatta in questo giro, di proposito.
