# Design tools AION — Design Studio · Photo Lab · Drafting

Tre strumenti **nostri**, a spesa zero e senza account proprietari, per i
workflow AION: cover e poster, ritocco dei frame, blueprint dei set.
Sono equivalenti funzionali — per ciò che ci serve — di un editor di design
tipo Canva, di un editor fotografico a livelli tipo Photoshop e di un CAD 2D
tipo AutoCAD (nomi citati solo per spiegarsi: nel codice non c'è nessun
marchio proprietario).

Codice: `studio/design_tools/` · Test: `studio/test_design_tools_25d.py` ·
Sezione pannello: `#design` (snippet `design-section.html` da incollare in
`public/index.html`).

## Passaggio qualità: ambienti, superfici, profondità, toni cartoon

Regola di Mirko: niente ambienti fatti male, personaggi e superfici devono
migliorare, profondità vera, toni cartoon a **4–6 bande**. I tre strumenti
servono questo passaggio così:

1. **Toni a bande (4–6), mai tinta piatta né gradiente continuo.**
   - Photo Lab: `toon_banding(img, bands=5, outline=0.5)` quantizza la
     luminanza in bande nette conservando tinta e saturazione; azione pronta
     `toon_5_bande` (anche in batch su più frame).
   - Design Studio: `palette_shades("#FF5FA2", bands=5)` genera la scala
     ombra-viola → colore base → luce calda di ogni colore brand, così
     personaggio e ambiente nascono già coerenti. Regola in
     `BRAND["toni_cartoon"]`, bande del design in `Design.bande_tono`.
2. **Superfici/materiali definiti, non "colorati e basta".**
   - Photo Lab: `MATERIAL_PRESETS` + `apply_material(img, preset)` —
     `velluto_morbido`, `plastica_lucida`, `gomma_opaca`, `metallo_cartoon`,
     `legno_dipinto`, `tessuto_calzino`, `pelle_cartoon`, `vetro_bolla`:
     ognuno fissa bande, saturazione, contrasto, bloom e contorno.
   - Design Studio: `MATERIAL_SWATCHES` lega ogni elemento AION (calzini,
     lavatrice, montagne, astronave, bolla, pavimento) a colore brand +
     preset materiale + numero di bande.
   - `outline_layer(img)` estrae le linee di contorno come livello separato,
     da rinforzare sopra le bande.
3. **Profondità vera.**
   - `depth_gradient(size, horizon)` crea una mappa di profondità sintetica
     (0 = vicino in basso, 1 = lontano all'orizzonte) quando il motore non
     ne fornisce una vera; accetta anche depth map vere del motore.
   - `atmospheric_perspective(img, depth, fog_color, density)`: il lontano
     schiarisce verso la nebbia e perde contrasto, il vicino resta pieno.
   - `depth_of_field(img, depth, focus, blur_radius)`: nitido sul piano
     focale, sfocato progressivo vicino/lontano.
   - `split_depth_layers(img, depth, bands=3)`: livelli RGBA per fascia di
     profondità, pronti per multiplane/parallasse del motore 2.5D.
   - Drafting dà la profondità "di progetto": pianta quotata in mm con
     posizioni attore e coni camera, così primo piano/medio/sfondo sono
     decisi prima del render, non improvvisati.

Ordine consigliato per un frame: materiale per superficie → bande toon →
contorno → prospettiva atmosferica → DOF → vignettatura/grading.

## 1. Design Studio (`studio/design_tools/design_studio.py`)

- Modello editor `Project → Page → Element` (testo/immagine/sticker/badge/
  forma, coordinate normalizzate 0..1, stili) serializzabile in JSON;
  `episode_project(design)` crea cover 9:16 + card 1:1 + thumbnail 16:9.
- Template preset (`TEMPLATES`): cover verticale, thumbnail orizzontale, poster.
- Brand kit AION (`BRAND`): viola `#7B1FE0`, viola scuro `#2A0A4A`, rosa
  `#FF5FA2`, giallo `#FFD23F`, azzurro `#4FC3F7`, menta `#7CF5C8`; titolo
  maiuscolo con contorno nero e ombra; font del repo `studio/fonts/Baloo2.ttf`
  se presente, altrimenti font di sistema.
- Griglia layout con safe-area e colonne (`Grid`, debug visivo), tipografia
  con fit automatico (`fit_font`), stickers generati (calzino rosa/giallo/
  azzurro, stella, bolla).
- Rimozione sfondo (`remove_background`): GrabCut con OpenCV, oppure
  chroma-key; senza OpenCV ricade automaticamente su chroma.
- Magic resize (`magic_resize`): stesso design ri-ancorato in 9:16 / 1:1 /
  16:9 / poster — layout ricalcolato per formato, non stretch dell'immagine.
- Export PNG + cover animata MP4 con zoom (`export_mp4_cover`, richiede ffmpeg).
- Senza immagine hero usa `synthetic_hero()` generato: nessun asset binario
  da committare, demo e test girano ovunque.
- Gap: niente libreria stock/font premium né AI proprietaria; i PNG esportati
  si possono sempre caricare a mano in un account esterno per rifinirli.

## 2. Photo Lab (`studio/design_tools/photo_lab.py`)

- Pila livelli (`Document`/`Layer`) con blend normal/multiply/screen/overlay/
  soft-light, opacità, maschere, visibilità; `flatten()` compone tutto.
- Livelli di regolazione non distruttivi (`AdjustmentLayer`: colore, curve,
  filtri, split-tone, toon, materiale).
- Pennelli con durezza/feather, heal (inpainting OpenCV, fallback sfocatura
  guidata da maschera), timbro clone, selezioni rettangolo/lazo/bacchetta
  magica (fallback flood-fill senza OpenCV), filtri
  sharpen/blur/edge/posterize/bloom, vignettatura, effetti testo
  glow+contorno+ombra.
- Azioni registrate e batch (`run_action`, `batch_action`): `pop_cartoon`,
  `morbido_bolle`, `toon_5_bande`.
- Export progetto aperto (`export_layers`): PNG per livello + maschere +
  `manifest.json` con ordine/blend/opacità. Import in un editor a livelli:
  carica i PNG in pila nell'ordine del manifest, imposta blend/opacità dal
  JSON, maschere dai PNG `-maschera.png`.
- `metrics(prima, dopo)`: luminosità, saturazione, nitidezza, pixel cambiati
  (puro numpy).
- Gap: niente riempimento generativo né formati proprietari nativi.

## 3. Drafting (`studio/design_tools/drafting.py`)

- Modello 2D in mm (`SET`): palco, lavatrice-portale, montagne, pad bolle,
  segni attore, 3 camere con FOV; layer PALCO/LAVATRICE/MONTAGNE/CAMERE/
  ATTORI/QUOTE; blocchi riutilizzabili (CAMERA, SEGNO_ATTORE, CALZINO)
  inseriti come INSERT; template set pianeta/arena/gara (`SET_TEMPLATES`).
- Vincoli geometrici verificati (`check_constraints`, matematica pura,
  nessuna libreria geometrica): centratura, contenimento oblò, distanze
  bordo-bordo, corridoio eroe→oblò, posizioni camera — report OK/FAIL (14/14
  sul set Pianeta Calzini).
- Viste dallo stesso modello: pianta quotata, prospetto, isometrica
  (`draw_plan`/`draw_elevation`/`draw_iso`, `render_sheet`).
- Export **DXF** in mm (`export_dxf`): con ezdxf se installato (quote
  DIMENSION vere), altrimenti writer DXF interno con layer/blocchi/INSERT e
  quote come linee+testo. **SVG** generato internamente (`SvgCanvas`) e
  **PNG** blueprint (`PilCanvas`) dallo stesso disegno.
- Gap: niente DWG nativo né 3D parametrico completo; il DXF è la via
  standard di scambio (si apre in CAD liberi e commerciali).

## Comandi

```bash
# test (stessa forma della CI studio-25d)
python -m unittest discover -s studio -p 'test_design_tools_25d.py' -v

# demo dei tre strumenti (output in out/design-tools/, o $AION_DESIGN_OUT)
python studio/design_tools/design_studio.py --demo
python studio/design_tools/design_studio.py --immagine frame.png --formato 9:16
python studio/design_tools/photo_lab.py --demo [--immagine frame.png]
python studio/design_tools/drafting.py --demo

# da codice
python - <<'PY'
from design_tools import design_studio, photo_lab, drafting  # con studio/ in sys.path
PY
```

## Dipendenze e fallback

Obbligatorie: **Pillow + numpy** (già in `studio/requirements.txt` e in CI).
Opzionali, con fallback automatico già nel codice:

| Libreria | Serve a | Senza di lei |
|---|---|---|
| OpenCV (`opencv-python-headless`, già in CI) | GrabCut, heal Telea, bacchetta | chroma-key, heal a sfocatura+maschera, flood-fill numpy |
| ezdxf | DXF con quote DIMENSION | writer DXF interno (layer/blocchi/INSERT, quote linee+testo) |
| ffmpeg | cover animata MP4 | errore chiaro, tutto il resto funziona |

Nessuna dipendenza da shapely/svgwrite: vincoli e SVG sono interni.
Nessun asset binario nel repo: demo e test generano immagini sintetiche.
