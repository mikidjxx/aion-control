# Sprite dipinti, movimento e software libero (Milestone 2)

Personaggi piu' realistici/dettagliati e movimenti migliori, senza YouTube,
senza spesa, senza chiavi. I rig esistenti (arena/cartone) restano gli
stessi: sopra ci va un livello di pittura + recitazione procedurale.

## Stili personaggio (`sprite_style`)

| Stile | Cosa fa |
|---|---|
| `geometrico` | originale film v3, invariato (default motore) |
| `dipinto` | gradiente direzionale, AO, pennellate per materiale, rim doppia, dettaglio viso/materiale |
| `dipinto_premium` | come dipinto, piu' pennellate/rim/saturazione/volume |

Selezione: pannello `#engine` (default `dipinto` per i nuovi job dal sito),
CLI `--sprite-style`, parametro job `sprite_style`. Asset factory:
`--asset-pack DIR --sprite-style dipinto_premium` genera pose, espressioni
(neutro/grinta/colpito/vittoria/ko/sorpresa) e model sheet JSON/PNG.

## Model sheet e coerenza

Una scheda per personaggio (`studio/painted_sprites_25d.py: MODEL_SHEETS`):
palette dal cast, materiale (armatura/pelliccia/scaglie/stoffa/pelle),
capelli, iride, rim, firma visiva, seme pennellate fisso. Stessa scheda in
ogni scena = identita' coerente; le pennellate sono in cache deterministica
(niente bollitura tra frame) e la silhouette non cambia mai.
Series bible (`studio/series_bible_25d.py`): voce, guardaroba, frasi
tipiche, relazioni, continuita' AION ARENA, libreria pose/espressioni/
camera/gag per il director, QA di coerenza prima del render.

## Movimento e recitazione (`studio/motion_acting_25d.py`)

- Peso/inerzia: lean dalla velocita' dell'affondo, anticipazione prima
  dell'azione, overshoot+settle (molla smorzata) dopo gli impatti.
- Moto secondario: catene molla-massa per capelli/ciuffi (approssimazione
  cloth/hair), inseguono il corpo con ritardo elastico.
- Viso: blink naturale, gaze verso l'avversario, sopracciglia per
  emozione, lip-sync da ampiezza (visemi semplificati).
- Parallasse camera-matched per profondita'.
- Rotoscope/riferimento: tracking Lucas-Kanade OpenCV di un clip di
  riferimento -> curva di drive riusabile; fallback numpy senza OpenCV.

## Software libero: cosa gira davvero qui

Misurato 2026-12-31 su questa macchina (RAM ~8GB quasi piena):

| Software | Stato |
|---|---|
| OpenCV headless 4.14 | **Installato e funzionante** in `~/workspace/tools/pydeps` (`pip install --target`, wheel gratuita): rotoscope, QA blur/edge |
| ffmpeg/ffprobe | Presenti di sistema: encode/probe |
| Pillow+numpy | Presenti: pittura, compositing Photoshop-equivalente |
| ImageMagick | Installazione apt tentata: **timeout, non installato**. Bridge pronto (`software_bridge_25d.imagemagick_cleanup`) se compare il binario |
| Inkscape/GIMP/Krita | Non installati (pesanti per la RAM libera): solo contratto |
| Blender | Non installato; prova piccola solo con >=2.5GB RAM libera (`blender_feasible()`), mai destabilizzare |

`studio/software_bridge_25d.py: status()` dichiara running vs contract-only.

## Fuel inputs: API gratuite/manuali alimentano il motore

Il motore accetta carburante gia' generato fuori (schede personaggio,
keyframe, plate da API immagine gratuite con quota o combo manuali
OpenArt/ChatGPT/Claude/editor): `--fuel-sheet FILE`, `--fuel-plate FILE`,
`--fuel-keyframe FILE`, `--fuel-source etichetta`. I file vengono ingeriti,
cachati con hash+provenienza (`ingest_fuel`), scontornati/ripuliti con la
suite Photoshop-equivalente e dipinti secondo la model sheet; se mancano o
sono illeggibili: **fallback procedurale automatico**. Il report/monitor
dichiara la fonte fuel per fase (`fuel_report`). Generazione sempre
manuale o gratuita con quota dichiarata: da qui nessuna chiamata a
pagamento, nessuna chiave, nessuno spreco automatico.

## QA frame e rigenerazione segmento

`score_frame`: nitidezza, esposizione, contrasto, saturazione, rumore ->
punteggio 0-100 + tassonomia difetti (blur, sotto/sovraesposto, desaturato,
contrasto_basso, vuoto, rumore). `qa_segments` decide la rigenerazione;
`regenerate_until_ok` la esegue con max tentativi dichiarati.

## Demo / campione

```bash
python3 studio/demo_painted_25d.py --out-dir ~/workspace/your_files
```

Video arena verticale 16s `dipinto_premium`, prima/dopo, contact sheet
ogni 2s, thumbnail, model sheet, composite su plate con ombra di contatto,
report JSON (QA, OpenCV, rotoscope, software, fuel, tempi misurati).

## Limiti onesti

- 2.5D dipinto procedurale: piu' volume/dettaglio del geometrico, **non**
  fotorealismo ne' mesh 3D; anatomia resta quella dei rig geometrici.
- Cloth/hair = approssimazione molla-massa, non simulazione fisica completa.
- Rotoscope = tracking punti, non mocap scheletrico.
- Pittura a meta' risoluzione + upscale per velocita' (dettaglio viso a
  piena risoluzione); tempi render misurati nel report demo.
