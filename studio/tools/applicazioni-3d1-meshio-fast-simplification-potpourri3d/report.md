# Applicazioni3D1 — 3 applicazioni 3D integrate in AION

Zero spend, nessuna carta, nessun merge (merge ogni 3 tool con approvazione Mirko).

| Tool | Versione | Licenza | Uso in AION |
|---|---|---|---|
| meshio | 5.3.5 | MIT | I/O e conversione mesh OBJ/PLY/STL/VTK tra Blender/Godot/motore |
| fast-simplification | 0.2.0 | MIT | Decimazione quadrica LOD arena/pubblico/props, dieta RAM/render |
| potpourri3d | 1.4.0 | MIT | Distanze geodetiche heat-method: pesi skinning, gradiente shell fur radice→punta, falloff VFX sulla superficie |

Licenze MIT verificate da fonti ufficiali (repo GitHub/PyPI): uso commerciale
in Italia consentito con notice. Nessun peso IA, nessun asset esterno.

## Proof misurata (mesh originale scolpita 12.288 tris)
- meshio roundtrip OBJ/PLY/STL: 12.288/12.288 facce rilette in tutti e 3 i formati.
- fast-simplification LOD: 12.288 → 1.227 tris (−90,0%), errore area 0,09%,
  errore bbox max 0,0046: forma preservata con 1/10 dei triangoli.
- potpourri3d geodetica heat-method dalla cima: distanza max 4,078, media 2,139,
  tutta finita — pronta per pesi skinning e gradiente shell fur.
- Gate: PASS (vedi gate.json). Prima/dopo in prima-dopo.png.

## Runtime
Vendor fuori repo in `~/workspace/aion-applicazioni-3d1/vendor` (237 MB con
numpy/scipy). Eseguire con vendor in testa a PYTHONPATH (numpy vendor 2.x deve
precedere numpy sistema 1.26, altrimenti scipy vendor non carica):
`PYTHONPATH=~/workspace/aion-applicazioni-3d1/vendor python3 proof.py`

## Gap onesto
Proof tecnica su mesh procedurale, non salto film-3D: il valore è pipeline
(LOD veri per pubblico/arena senza GPU, conversioni formato, pesi geodetici).
Prossimo passo: applicare LOD+geodetica a GLB v004 (pubblico istanziato,
shell fur criniera/pelo) e gate monitor. Nel merge raggruppato: wrapper +
proof + gate + report + requirements; vendor e mesh proof fuori repo.
Nota: l'agente Applicazioni3D2 parallelo stava installando meshio+potpourri3d
con meshoptimizer — possibile duplicato parziale da deduplicare al merge.
