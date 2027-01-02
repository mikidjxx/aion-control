# DisneyReplica7 — XGen replicato gratis dentro AION

Replica originale (da zero, nessun codice/asset Disney) dei meccanismi utili
di XGen, il sistema hair/fur grooming usato in ambito Disney/Pixar:
guide curve su patch scalp, interpolazione strand per guida, stack di
modificatori, maschera di densità, taper e colore radice→punta, LOD.

## Cosa fa il modulo `xgen_replica.py`
- **Patch + guide**: radici campionate ad anello sulla testa (criniera Aion,
  pelo rivale), direzione normale + gravità.
- **Modificatori in stack** (come una description XGen):
  `clump` (ciocche verso centri), `cut` (lunghezza variabile),
  `noise` (rumore crescente verso la punta), `coil` (arricciatura),
  `wind` (vento + secondary motion nel tempo).
- **Interpolazione**: ogni guida genera N strand con jitter radice e
  variazione lunghezza; LOD vicino/medio/lontano = 14/7/2 strand per guida.
- **Export** `groom.json`: curve guida esportabili verso Godot/Blender
  (MultiMesh strand / curve hair), formato `aion-groom-v1`.
- Seed deterministici: niente flicker tra frame, solo wind muove gli strand.

## Misure (gate.json)
- Guide: criniera 202, pelo rivale 254; strand renderizzati 3.648.
- Curvatura media guide: 0 → 0,0948 rad; varianza lunghezza 0 → 11,0 px
  (prima: parrucca dritta uniforme; dopo: ciocche naturali).
- Video proof 540×960, 18 frame 12fps, motion 0,74, 0 congelati.
- Saturazione 0,487 sopra benchmark Mecha Cat 0,337; contrasto 0,120
  sotto 0,155; dettaglio gradiente 0,0068 molto sotto 0,0562 — dichiarato:
  proof schematica 2D su sagome, il clumping riduce persino il gradiente.
- Gate PASS sui criteri groom (curvatura/varianza/motion), monitor
  film-3D resta FAIL.

## Prossimo passo
Agganciare `groom.json` alla scena Godot sculpt/strand (MultiMesh) e a
Blender (curve hair su GLB v004), con shell/strand veri sui corpi riggati.
Nel merge raggruppato con approvazione Mirko: modulo + gate + report;
proof PNG/MP4/JSON fuori repo.
