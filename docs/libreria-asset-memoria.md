# Memoria asset AION — libreria continua in stile

Mirko (2026-12-31): «Crea in maniera continua nella libreria ambienti,
sfondi, eccetera, personaggi sempre nel nostro stile, così già avendo una
memoria parte da qualcosa il motore».

## Cos'è

Una memoria di asset sempre nel nostro stile **Livello 2 medio cel
shading** (forme tonde, occhi grandi espressivi, 4 toni cel, contorni
puliti, palette firma rosa/viola/giallo/azzurro). Il motore **parte da
qualcosa**: descrivi e autonomia cercano prima in libreria
(retrieve-first) e riusano asset coerenti; solo ciò che manca viene
generato, controllato e aggiunto alla memoria.

## Contenuto seed (misurato)

- **476 record** nel catalogo versionato `studio/asset_library/manifest.json`
- **110 file PNG** generati in `~/workspace/aion-asset-library/` (fuori dal
  repo, per non gonfiare git con binari), 1,1 MB
- Personaggi 14 (astronauta, alieno, Robotino, AION, criceto, papera,
  cavernicolo, gorilla, carota vivente riferimento Livello 2, banana,
  fragola, pinguino, cipolla, cavaliere) × pose 6, espressioni 6, parti 6
- Ambienti 18 (10 pianeti ORBIT + arena, vulcano, savana, neon, spiaggia,
  caramelle, spazio, stazione) × strati sfondo far/mid/fg + 36 varianti
- Oggetti 24, effetti 18, rig luci 8, preset camera 12, gag/beat 16,
  palette 12, materiali 12

## Pipeline

```bash
python3 studio/scripts/libreria_asset.py seed            # semina libreria
python3 studio/scripts/libreria_asset.py grow --batch 24 # nuovi asset in stile
python3 studio/scripts/libreria_asset.py search "pianeta gelatina criceto"
python3 studio/scripts/libreria_asset.py qa              # coerenza + dedupe
python3 studio/scripts/libreria_asset.py sheet           # foglio campioni
python3 studio/scripts/libreria_asset.py stats
```

- Generazione procedurale in stile (plate ambiente a piani con parallasse,
  schede personaggio 4 toni, tile oggetti/effetti); le schede dipinte IA
  esistenti restano materia prima per pose/espressioni di finitura.
- QA: stile uniforme, id unici, hash SHA-256 dei file, dedupe per contenuto.
- Ricerca per tag: `asset_memory_25d.search` / `retrieve_for_plan` —
  collegata a `describe_25d.parse_description` e
  `autonomy_fast_lane_25d.parse_description` (campo `asset_memory` nel piano).

## Crescita continua

- `grow` crea varianti nuove (ora/luce/composizione) con dedupe: la
  libreria cresce senza duplicati.
- La ricerca settimanale programmata (lunedì) valuta nuovi asset/tool da
  aggiungere; ogni episodio può far crescere la memoria con `grow`.
- Sul sito: riepilogo `ASSET_MEMORY` in `src/control-panel.mjs`, pagina
  Libreria.

## Onestà qualità

Le plate/schede procedurali sono base coerente e riproducibile, non
finitura pittorica da film: servono come memoria di partenza (palette,
composizione, identità, strati) che renderer Godot/three.js/Blender e
schede dipinte portano al livello finale. Zero spesa, YouTube escluso.
