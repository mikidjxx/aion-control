# Grafica fluida e stile classico animato AION

Mirko: «miglioralo ancora per far sì che diventi una grafica ancor più fluida»,
«Deve avere una grafica stile cartoni Disney», «però mantenendo sempre le
nostre caratteristiche cartonesche».

## Fluidità (`studio/fluid_25d.py`)

Preset selezionabili da CLI/JSON/descrizione (`--fluid-preset`):

| Preset | fps | Motion blur | Anti-tremolio | Note |
| --- | --- | --- | --- | --- |
| `cinema` | 24 nativi | no | no | look classico a scatti morbidi |
| `fluido` (default) | 30 nativi | shutter 180°, 2 sub-frame | TAA 0.15 | equilibrio coda/qualità |
| `fluido60` | 60 nativi | shutter 180°, 2 sub-frame | TAA 0.10 | il più fluido, render più lungo |
| `interpolato60` | 30 nativi → 60 | shutter 180° | TAA 0.15 | interpolazione ottica ffmpeg `minterpolate` (mci), fallback blend `tmix` |

- Gli fps sono **veri**: il motore disegna ogni frame, non li duplica.
- Motion blur ad accumulo: i sub-frame dentro l'otturatore vengono mediati
  come in una camera vera; `--blur-samples 1-6`, `--shutter-deg`.
- TAA con tetto 0.45: smorza il tremolio senza scie (ghosting).
- Easing `smootherstep` (C2) e camera a molla criticamente smorzata a dt
  fisso: niente overshoot, niente judder; offset sub-pixel fino al disegno.
- Override: `--fps 24|30|60`, `--interpolation ottica60|blend60|nessuna`.

## Stile classico animato AION (`visual_style: classico-animato-aion`)

Appeal da film animato classico applicato ai **nostri personaggi originali**
(riferimento di stile soltanto, nessuna copia di personaggi altrui): forme
tonde, occhi grandi e acting facciale, linea pulita con cel shading morbido,
sfondi dipinti con smoothing pittorico, colore caldo cinematografico, squash
& stretch, sprite dipinti.

Identità AION sempre presente (regola in series bible, QA palette su frame):
mascotte squalo-leone con dente d'oro, smoking e cravatta gazzella; criceto e
papera protagonisti; AION ARENA sempre la stessa; cavernicoli; contorni bold;
palette rosa/viola/giallo-sole/azzurro; comicità assurda; DNA
geometrico-cartoon evoluto, non cancellato.

Nella descrizione basta scrivere «in stile Disney» o «classico animato»: il
piano capito seleziona il preset, sprite dipinti e fluidità `fluido`.

## Misure (stessa scena arena dipinta 540×960, questa VM)

- `cinema` 24fps: 8 s, 192 frame, 3,85 MB.
- `fluido` 30fps + otturatore accumulo + TAA: 6 s, 180 frame, 4,26 MB,
  render 149 s (~1,2 frame/s disegnati: il costo per frame è invariato,
  si pagano solo i frame in più; l'accumulo col frame precedente evita il
  raddoppio dei sub-frame).
- Interpolazione a 60fps: blend `tmix` 12,4 s per 6 s di clip (360 frame,
  4,69 MB); ottica `minterpolate` 23,3 s per soli 2 s di clip — più bella
  ma lenta su CPU: opt-in, mai default in coda.
- `classico-animato-aion` 30fps: file più leggero a parità di scena
  (smoothing pittorico comprime meglio); QA identità palette AION: ok
  (rosa/viola/giallo-sole/azzurro tutti presenti nel frame campione).
