# ProgrammiUtili2 — applicazioni gratuite integrate dentro AION

Zero spend, niente carta, nessun merge senza approvazione Mirko (regola merge ogni 3 tool).

## 3 applicazioni installate e provate
1. **MoviePy 2.2.1 — MIT** — montaggio sequenziale/compositing/titoli/export dentro il motore.
   Fonte licenza: https://github.com/Zulko/moviepy
2. **pydub 0.25.1 — MIT** — taglio/fade/overlay/normalizzazione cue audio (ruggito/morso/slam).
   Fonte licenza: https://github.com/jiaaro/pydub
3. **watchdog 7.1.1 — Apache-2.0** — monitor cartella import: clip nuova rilevata → coda QA AION automatica.
   Fonte licenza: https://github.com/gorakhargosh/watchdog

Licenze permissive: uso commerciale output cartoon consentito, mantenere notice se si redistribuisce il software.
Dipendenze MoviePy installate: proglog, imageio, decorator, tqdm, python-dotenv (FFmpeg di sistema via FFMPEG_BINARY=ffmpeg, niente imageio-ffmpeg pesante).

## Proof misurata (gate PASS)
- MoviePy: montaggio sequenziale 3 beat arena (face-off → ruggito anelli oro → rivale avanza), 270×480, 12fps, 3,0s, audio AAC, ffprobe verificato.
- pydub: cue ruggito synth originale overlay a 1000ms con fade, normalizzato peak −1,0 dBFS, RMS −13,37 dBFS.
- watchdog: file `clip-nuova.mp4` creato in inbox rilevato automaticamente. Errore trovato e corretto: senza warmup inotify 0,8s il primo evento si perdeva (gate FAIL prima iterazione).
- Invarianti proof: Aion sinistra 1 dente oro, rivale destra solo occhio destro rosso/sinistro cicatrice, esattamente 1 megalodonte (pinna), niente testo in scena.

## Installazione riproducibile
Vendor fuori repo `~/workspace/aion-programmi-utili2/vendor`:
`pip install --target vendor --no-deps pydub moviepy watchdog proglog imageio decorator tqdm python-dotenv`
Modulo motore: `programmi_utili2.py` (registro licenze + monta_sequenza + mix_audio_cue + watch_import_once).

## Gap onesto
Proof schematica 2D di pipeline, non salto film-3D: il valore è montaggio/audio/auto-import automatizzati dentro AION senza GPU e senza carta. Workspace pieno (15GB): colour-science/scikit-image/fonttools non installati per ENOSPC, candidati dopo pulizia spazio. Nel merge raggruppato: programmi_utili2.py + proof.py + gate.json + report + requirements; vendor/video fuori repo.
