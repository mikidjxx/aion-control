# Pipeline painted 2.5D (sprite dipinti veri)

`studio/painted_pipeline_25d.py` — personaggi **dipinti fuori dal motore**
(modello immagine o mano), ritagliati da foglio chroma-key e animati come
pupazzi classici pose-to-pose sopra plate di sfondo a parallasse.
Complementare a `painted_sprites_25d.py` (pittura procedurale sui rig
geometrici): qui la qualita' visiva la fanno gli asset, il motore fa
regia/movimento/compositing. Zero spesa, zero chiavi, solo PIL + numpy +
ffmpeg. YouTube escluso come sempre.

## Flusso in 3 passi

```bash
# 1) foglio pose su chroma -> sprite RGBA + manifest
python3 studio/painted_pipeline_25d.py --make-assets foglio-aion.png \
    --character aion --poses idle,run1,run2,jump,attack,hit,victory,ko

# 2) (opzionale) plate di sfondo a strati
python3 studio/painted_pipeline_25d.py --add-plate arena-far.png \
    --background arena --layer far
python3 studio/painted_pipeline_25d.py --add-plate arena-mid.png \
    --background arena --layer mid

# 3) render scena / demo / QA
python3 studio/painted_pipeline_25d.py --render-scene scena.json --out out.mp4
python3 studio/painted_pipeline_25d.py --demo --out demo.mp4
python3 studio/painted_pipeline_25d.py --qa scena.json --out contact.png
python3 studio/painted_pipeline_25d.py --list-assets
```

Asset di default in `~/workspace/aion-assets-painted/manifest.json`,
override con `--assets DIR` o env `AION_PAINTED_ASSETS`. La demo usa gli
asset veri se presenti (aion/hamster/duck), altrimenti forme procedurali
in palette AION: gira sempre, anche senza asset.

## Come generare i fogli pose (layout atteso)

- **Chroma verde puro `#00FF00`**, sfondo piatto e uniforme, niente
  gradienti/ombre sul fondo. Verde perche' il magenta mangerebbe il rosa
  AION e il blu l'azzurro; evitare verdi saturi nel costume.
- **Griglia regolare** (es. 4x2), una posa per cella, personaggio intero
  visibile, **spazio vuoto generoso tra le pose** (almeno ~8% della
  larghezza foglio): le pose non devono toccarsi, altrimenti diventano un
  unico sprite. Ordine di lettura: righe dall'alto, sinistra->destra;
  `--poses` assegna i nomi in quell'ordine.
- Stessa scala e stesso personaggio in tutte le pose (character sheet),
  piedi circa alla stessa altezza nella cella: l'ancora e' (0.5, 1.0),
  cioe' centro-basso dello sprite ritagliato.
- Pose consigliate: `idle, run1, run2, jump, attack, hit, victory, ko`
  (alias accettati: stand->idle, run/walk->run1/run2,
  celebrate/proud/clap->victory, lunge/battle/roar->attack, dizzy->ko).
- Risoluzione: foglio >= 2048px sul lato lungo; sprite finali ~400-600px
  di altezza reggono bene un frame 1280x720.
- Niente testo, firme, watermark, cornici o linee di griglia nel foglio.
- Espressioni/bocche: fogli separati ritagliati allo stesso modo e
  registrati nel manifest sotto `expressions`/`mouths` (opzionali).

Plate: immagini larghe (16:9 o piu' larghe), `far` = cielo/architettura
lontana, `mid` = arena/pavimento, `near` = elementi in primo piano con
trasparenza al centro. Un singolo plate (anche verticale) funziona: viene
usato come `mid` e il `far` e' derivato sfocato/scurito.

## Manifest

```json
{"version": 1,
 "characters": {"aion": {"anchor": [0.5, 1.0],
   "poses": {"idle": "aion/idle.png", "victory": "aion/victory.png"},
   "expressions": {"felice": "aion/exp-felice.png"},
   "mouths": {"a": "aion/mouth-a.png"}}},
 "backgrounds": {"arena": {"far": "arena/far.png", "mid": "arena/mid.png",
                            "near": "arena/near.png"}}}
```

Accettato anche lo schema gia' presente in `aion-assets-painted`:
pose come `{"file": ..., "w": ..., "h": ...}` e plate sotto `"plates"`.

## Scena JSON

Coordinate in frazioni del frame; `y` = ancora a terra del personaggio.

```json
{"width": 1280, "height": 720, "fps": 30, "duration": 3.0,
 "background": {"name": "arena", "procedural_near": true},
 "motion_blur": 3,
 "camera": {"keys": [{"t": 0, "x": -0.03, "zoom": 1.0},
                     {"t": 3, "x": 0.03, "zoom": 1.1}]},
 "characters": [
   {"id": "hamster", "height": 0.42, "ground_y": 0.9, "rim": true,
    "bob": {"amp": 0.01, "freq": 3.0},
    "timeline": [
      {"t": 0,   "pose": "run1", "x": 0.15, "y": 0.9,
       "ease": "anticipate_overshoot", "blend": 0.08},
      {"t": 1.5, "pose": "jump", "x": 0.5, "y": 0.9, "arc": 0.16,
       "squash": -0.1, "ease": "overshoot", "blend": 0.1},
      {"t": 2.2, "pose": "victory", "x": 0.5, "y": 0.9, "squash": 0.12},
      {"t": 3.0, "pose": "victory", "x": 0.5, "y": 0.9}]}]}
```

Chiavi timeline: `t, pose, x, y, scale, rot, squash, arc, ease, blend`.
Easing: `linear, in, out, in_out, anticipate` (va indietro prima di
partire), `overshoot` (supera e si assesta), `anticipate_overshoot`,
`elastic, bounce`. `arc` = altezza arco parabolico; `squash` positivo
schiaccia (volume conservato), negativo allunga; dopo ogni chiave c'e' un
settle elastico automatico. `blend` = secondi di dissolvenza tra pose.

## Cosa fa il renderer

- Parallasse far/mid/near (0.25/0.55/1.15) con camera pan/zoom inseguita
  da molla quasi criticamente smorzata: niente scatti.
- Ombra di contatto ellittica morbida che si restringe/sbiadisce con
  l'elevazione del salto; rim-light azzurro e glow rosa opzionali
  (`"rim": true`, `"glow": true` o colori `[r,g,b]`).
- Bob secondario + sway per le pose tenute; ordinamento per profondita'
  (y); flip orizzontale per personaggio.
- Motion blur per accumulo (`"motion_blur": N` sotto-frame mediati).
- Export MP4 via pipe ffmpeg (libx264, yuv420p, crf 18), 30fps default.
- QA: contact sheet + punteggi non-vuoto, identita' palette AION
  (rosa/viola/giallo sole/azzurro), movimento medio, esposizione.
  `--qa` accetta scena JSON o MP4; exit code 1 se QA fallisce.

## Limiti onesti

- E' animazione **pose-to-pose con pupazzi piatti**: tra una posa e
  l'altra non c'e' in-between disegnato, solo trasformazioni
  (spostamento/arco/squash/rotazione/dissolvenza). Con 8+ pose ben
  scelte e timing curato l'effetto e' classico e leggibile; non e'
  fluidita' Disney frame-by-frame ne' 3D.
- Il chroma-key soffre su capelli/pelliccia fini, trasparenze (vetro,
  fumo) e colori vicini al verde; despill+feather aiutano ma un foglio
  pulito conta piu' di ogni soglia.
- Coerenza personaggio = coerenza del foglio generato: se le pose
  cambiano volto/proporzioni, il motore non puo' correggerlo.
- Espressioni/bocche sono caricabili da manifest ma non ancora composte
  sul volto (servirebbe un punto di ancoraggio per posa).
- Velocita': ~0,2 s/frame a 640x360 con asset veri su questa macchina;
  un 1280x720 da 10s richiede alcuni minuti. Motion blur moltiplica.
- Il fallback procedurale e' un segnaposto per demo/test, non il livello
  qualitativo obiettivo.

Test: `python3 -m unittest studio.test_painted_pipeline_25d`
(o dalla cartella `studio/`: `python3 -m unittest test_painted_pipeline_25d`).
