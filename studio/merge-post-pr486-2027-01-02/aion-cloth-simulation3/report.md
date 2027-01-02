# ClothSimulation3 — cloth simulation dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Integrato
Modulo originale `cloth_simulation3.py` (solo numpy): cloth Verlet con vincoli
distanza strutturali + shear + bend, solver Jacobi rilassato (0.30, 24 iterazioni,
4 substep/frame), pin sulle spalle che seguono l'ancora del personaggio, vento a
raffiche con turbolenza deterministica per-particella, gravità, collisione sfera
(corpo) dentro il loop vincoli e piano suolo. Meccanismi generici ricostruiti
originalmente; riferimenti solo per ruolo/licenza: Blender cloth GPL (processo
esterno), Godot SoftBody MIT, Bullet btSoftBody zlib, Rapier Apache-2.0.

Proof: mantello oro Aion (sinistra, 2,6 m, 1 dente oro, cravatta oro) e mantello
rosso rivale (destra, 4,2 m, scala 1,615, solo occhio destro anatomico rosso),
griglie 16×20, arena vulcano con fossato turchese e 1 megalodonte, niente testo.
36 frame nativi 540×960 @12fps, output 24fps duplicazione dichiarata, 3,0 s ffprobe.

## Gate misurato
- Residuo vincoli medio **1,61%**, stretch p99 **1,148** (gate cloth PASS)
- Punta mantello spostata **64,3 px** dalla posa rigida (follow-through vero)
- Motion 1,58, **frozen 0**
- Saturazione 0,551 (benchmark Mecha Cat 0,337 PASS), contrasto 0,142 (0,155 FAIL vicino),
  dettaglio 0,0049 (0,0562 FAIL)
- Iterazioni oneste: solver Jacobi senza rilassamento esplodeva (NaN), corretto;
  stretch p99 3,22 da transitorio iniziale, corretto con warmup + collisione nel loop.

## Gap onesto
Monitor film-3D resta FAIL: proof schematica con personaggi primitivi, cloth 2.5D
shading per pieghe approssimato, niente self-collision né spessore. Prossimo:
agganciare pin/vento ai GLB v004 in Godot/Blender (mantello, cravatta, criniera
come cloth secondario), self-collision hash, normali vere per le pieghe.
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate + report,
PNG/MP4 fuori repo.
