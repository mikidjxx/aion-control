# EmissiveMaps3 — mappe emissive dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Codice originale
solo numpy/Pillow, nessun asset esterno.

## Cosa integra

- **4 mappe emissive procedurali tileable 256×256** (`maps/`): `lava_cracks`
  (ridged-noise affilato), `gold_sparkle` (scintille alta frequenza),
  `water_caustic` (doppio ridged), `iris_radial` (anelli+raggiera occhio).
- **Registro materiali emissivi** con colore, intensità HDR (meccanismo stile
  KHR_materials_emissive_strength, ricostruito), frequenza pulse e mappa:
  lava 2,6 · occhio rosso 3,2 · oro 1,8 · acqua 0,55 · torce 2,2.
- **Maschere da albedo** per materiale (regole colore: lava arancio, occhio
  rosso puro, oro saturo, acqua turchese) modulate dalle mappe: le crepe
  brillano dentro la lava, l'oro scintilla con sweep luminoso, l'occhio
  pulsa e si accende sul beat.
- **Rim emissivo oro** proxy-fresnel dai bordi (criniera/profili) con glint.
- **Bloom multi-scala** (raggi 2/6/16) + **spill** luminoso sui vicini +
  **soft-clip** anti-bruciatura. Pulse animato per canale + picco sul beat
  (t=1,0s) sincronizzato ad audio synth loudnorm −14 LUFS.

## Proof e gate (plate v009, frame picco)

- Saturazione 0,4187 → **0,4457** (benchmark Mecha Cat 0,337) PASS
- Dettaglio 0,0404 → **0,0415** (soglia monitor 0,025; benchmark 0,0562 =
  73,8%) PASS — metrica = somma gradienti, stessa calibrazione v009 (0,039)
- Contrasto 0,1536 → **0,1687** (benchmark 0,155) PASS
- Clipping 4,0% (<8%), emissive HDR max ~5,1, copertura maschere:
  lava 3,4% · oro 1,2% · occhio 0,21% · rim 0,66% · acqua 0% (plate senza
  fossato visibile in questo frame, dichiarato)
- Video 2,0s 540×960, 24 frame nativi 12fps, output 24fps duplicazione
  dichiarata, sorgente pingpong dichiarata, frozen 0, audio −14 LUFS.
  Minterpolate saltato: timeout ffmpeg con VM contesa (load >30).

Iterazioni oneste: v1 dettaglio sotto soglia con metrica dimezzata e
clipping 5,1% → crepe più fini/contrastate, bloom ridotto, rim oro aggiunto,
metrica corretta alla calibrazione monitor.

## Gap onesto

Monitor film-3D resta **FAIL**: emissive/bloom su plate mesh primitive,
forme/acting <85, livello animazione 55,1/100. Maschere da colore in
screen-space, non UV vere sui GLB; mappa acqua non provata su fossato.
Prossimo: bake maschere in UV su GLB v004 (dente oro, occhio, crepe arena),
emissive_strength in glTF/Godot, bloom da depth/AOV veri.

## Merge raggruppato (con approvazione Mirko)

`emissive_maps3.py` + `proof.py` + `gate_sheet.py` + `gate.json` +
`report.md` + `maps/*.png`; frame/video/audio fuori repo.
