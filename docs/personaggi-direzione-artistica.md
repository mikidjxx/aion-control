# Personaggi e direzione artistica AION Level 2+

Modulo: `studio/art_direction_25d.py` — originale AION, nessuna IP copiata, zero spese.

## Bible personaggi
Cast principale: Astronauta, Criceto (protagonista prominente), AION, Alieno,
Robotino, Carota, Mostro Arena. Ognuno con:
- proporzioni proprie in teste e silhouette riconoscibile anche in nero;
- 3 viste: front, trequarti, profilo;
- 6 espressioni: felice, wow, preoccupato, determinato, stordito, innamorato
  (occhi con iride e highlight, sopracciglia, bocca, guance);
- 6 pose: idle, corsa, salto, saluta, pulsante, ballo;
- mani con dita articolate: aperta, indica, pugno, pollice, pizzico, saluta;
- materiali leggibili: pelo, metallo, vetro, tessuto, smalto, pietra;
- finitura Level 2+: gradiente verticale, ombra cel a mezzaluna, rim light,
  outline pulita, supersampling 2x.

## Art direction ambiente
Composizione a terzi, 3 piani di montagne (profondità/parallasse), pianeta con
anello, nebulose, cristalli con rim light, percorso, nebbia, vignetta.
4 palette armoniche: orbit-notte, candy-city, tramonto-eroe, menta-fresca.
3 rig luci sullo stesso personaggio: giorno, tramonto, notte neon.

## Retrieve-first
`register` aggiunge i record `art/*` (bible, viste, espressioni, pose, mani,
materiali, palette, ambiente) al manifest asset: il motore li cerca prima di
generare, come per pattern/layout e libreria asset.

## CLI
- `python3 studio/art_direction_25d.py sheets --out-dir DIR`
- `python3 studio/art_direction_25d.py proof --out video.mp4` (8s, 720x1280 nativo, 60fps)
- `python3 studio/art_direction_25d.py register`
- `python3 studio/art_direction_25d.py search "criceto espressione wow mani"`

## Gap onesto vs benchmark film-3D
Personaggi 2.5D dipinti procedurali: niente sculpting 3D, capelli/pelo non
simulati a ciocche, mani stilizzate, profilo semplificato. Il salto resta
cast 3D riggato su GPU gratuita (Kaggle/Wan) con questa bible come riferimento
di identità, espressioni e palette.
