# Applicazioni3D2 — 3 applicazioni 3D integrate in AION

Zero spend, nessuna carta, nessun merge (in attesa approvazione Mirko, regola
merge ogni 3 tool). Vendor fuori repo in `~/workspace/aion-applicazioni3d2/vendor`
(29 MB). Proof su mesh reale Aion `aion_fighter_v002.glb` fusa in bind pose:
16.550 vertici, 24.552 triangoli, altezza 2,993 m (criniera inclusa).

## 1. meshoptimizer 0.2.30a0 — MIT
LOD, vertex-cache e compressione indici per render piu' leggero senza GPU.
- LOD globale 50%: 24.552 -> 12.276 tris esatti.
- LOD forte **per-parte** (104 parti, mesh saldata 24.504 tris): -> **7.569 tris
  (-69,1%)**, errore bbox **2,7 mm**, area superficiale preservata **96,8%**.
  Iterazione onesta: la semplificazione globale al 25% cancellava la punta
  della criniera (bbox err 0,223 m, gate FAIL) -> metodo per-parte, parti
  sotto 24 tris tenute intere (artigli/dente oro salvi).
- Vertex-cache: ACMR **0,712 -> 0,159**, cache miss 17.473 -> 3.895 (-77,7%).
- Index buffer: 294.624 -> **61.233 byte (4,81x)**, decode con insieme di
  triangoli identico.
- I vertici restano gli originali: skinning/morph/UV validi a ogni LOD.

## 2. meshio 5.3.5 — MIT (dipendenza rich, MIT)
Conversione mesh tra formati per motore/Blender/Godot/tool esterni.
Roundtrip sul LOD per-parte (7.569 tris), triangoli e bbox identici (err 0,0):
PLY 399.431 B, OBJ 889.125 B, STL 2.309.710 B, VTK 573.473 B, OFF 864.033 B.
Consegnato `aion-lod-per-parte.ply`.

## 3. potpourri3d 1.4.0 — MIT
Distanze geodetiche heat-method **per-parte** sulla mesh saldata
(12.533 vertici, 24.504 tris, 104 parti primitive scollegate):
**104/104 parti OK**, campo finito 100%, range 0..1, media 0,520,
area totale 26,32 m2. Campo pronto per lunghezza ciocche shell-fur,
falloff pesi skinning e gradienti materiali lungo la superficie
(visibile nel terzo pannello del prima/dopo).

## Gate
**PASS 12/12** (`gate.json`): ratio LOD, bbox, area, ACMR, compressione
indici, decode identico, 5 formati meshio, geodesica completa, licenze MIT x3.

## Gap onesto
Sono applicazioni di pipeline/geometria, non un salto film-3D: la mesh resta
primitive-composed (104 parti scollegate, visibili nel render) e il monitor
semantico resta FAIL finche' sculpt/rig/hero non sostituiscono i personaggi.
Valore reale: -69% triangoli a silhouette invariata, -78% cache miss e campo
geodetico per fur/pesi rendono ogni render successivo piu' leggero e guidato.
Prossimo passo: applicare LOD per-parte + cache-optimize a GLB v004/arena e
usare il campo geodetico per shell-fur e pesi in scena Godot/Blender.
Nel merge raggruppato con approvazione Mirko: `applicazioni3d2.py`, `proof.py`,
`gate.json`, `registro.json`, `requirements.txt`, `report.md`;
vendor/PNG/PLY fuori repo.
