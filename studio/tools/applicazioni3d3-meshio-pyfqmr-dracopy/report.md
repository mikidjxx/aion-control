# Applicazioni3D3 — 3 applicazioni 3D integrate in AION

Zero spend, nessuna carta, nessun merge (in attesa approvazione Mirko, regola merge ogni 3 tool).

## Tool integrati e licenze verificate
1. **meshio 5.3.5 — MIT**: I/O e conversione formati mesh (OBJ/PLY/STL/VTK e altri) dentro il motore: import asset esterni, scambio Blender/Godot, audit conteggi.
2. **pyfqmr 0.5.0 — MIT**: riduzione quadrica Fast-Quadric: LOD automatici arena/pubblico/props per CPU leggera e runner PC, bordi preservati.
3. **DracoPy 2.2.0 — Apache-2.0**: compressione geometria Draco (standard glTF): GLB/asset web molto più leggeri per sito e runner.

Uso commerciale in Italia consentito con notice di licenza. Nessun peso IA, nessun asset esterno: mesh proof originale AION.

Vendor fuori repo: `~/workspace/aion-applicazioni3d3/vendor` (107 MB, include numpy 2.6 dedicato: non mescolare con scipy di sistema che richiede numpy<1.28).

## Proof misurata (roccia-lava arena originale, 2.562 vertici / 5.120 triangoli)
- meshio roundtrip OBJ/PLY/STL: triangoli esatti 5.120/5.120, errore vertici 0.0.
- pyfqmr LOD25: 5.120 → 1.280 triangoli, errore volume 0,29%. LOD8: 408 triangoli, errore volume 1,14%, silhouette preservata nel prima/dopo.
- DracoPy mesh piena: 92.184 byte grezzi → 11.549 byte (**7,98×**), triangoli decodificati esatti, errore quantizzazione max 0,00010 (scala metri: ~0,1 mm). LOD25 compresso: 3.248 byte.
- Gate **PASS 7/7** (`gate.json`).

## Uso in AION
- Wrapper `applicazioni3d3.py`: `converti_mesh`, `lod_quadrico`, `draco_roundtrip`, `volume_mesh`.
- Prossimo passo: applicare LOD+Draco a GLB v004 arena/personaggi (pubblico e tribune LOD8, eroi LOD25 solo distanza, Draco per consegna web/runner), con gate identità/scala 1,615 invariati.

## Gap onesto
Proof tecnica reale su mesh originale stilizzata: pipeline 3D più leggera e interoperabile, non salto film-3D. Monitor benchmark resta FAIL finché sculpt/rig/acting non salgono. Nel merge raggruppato: wrapper + proof + gate + report + requirements; vendor e mesh binarie fuori repo.
