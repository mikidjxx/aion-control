# ClothSimulation1 — cloth simulation dentro AION

Solver XPBD originale (`cloth_simulation.py`, stdlib+numpy, nessun codice
copiato): griglia di particelle con vincoli strutturali, shear e bending
proiettati a passate sequenziali, gravità, vento a raffiche sincronizzato
col ruggito, pinning ad ancore mobili (collo/criniera seguono l'acting),
collisione sfera con push-out, substep fissi deterministici, clamp di
sicurezza velocità/posizioni. Riferimenti solo per ruolo/licenza: Bullet
cloth (zlib), NvCloth (BSD-3), XPBD (paper pubblico); Vellum/Marvelous
proprietari mai usati, replicati solo i meccanismi generici.

Applicato a: cravatta oro di Aion (50 particelle, macchie gazzella),
6 ciocche di criniera (96), panno in vita del rivale (40). Prima naive:
cravatta e criniera rigide, oscillazione punta 0 px.

## Gate misurato (gate.json)

- Stretch medio massimo **4,12%** (soglia 5%), picco 18,1% al ruggito
- Penetrazione corpo **0,0 px**
- Oscillazione punta cravatta **112,2 px** (naive 0)
- Pixel dopo: saturazione 0,626 / dettaglio 0,0114 / contrasto 0,175
  (benchmark Mecha Cat 0,337 / 0,0562 / 0,155: dettaglio FAIL)
- 36 frame nativi 12 fps, output 540×960 24 fps duplicazione dichiarata,
  motion 4,118, frozen 0, audio synth loudnorm −14 LUFS, ffprobe 3,0 s
- **Gate cloth PASS**; invarianti ok (Aion sinistra 1 dente oro cravatta
  oro, rivale destra scala ~1,615 solo occhio destro anatomico rosso,
  1 megalodonte, niente testo in scena)

Errori corretti iterando: scala accelerazione sbagliata (particelle
esplose, render bloccato), Jacobi globale instabile → passate sequenziali,
cloth dentro il collider torso → offset z davanti al corpo, iterazioni
14→22→34 per stretch sotto soglia.

## Gap onesto

Monitor film-3D resta FAIL: cloth vero e misurato ma plate stilizzata
con personaggi primitivi, dettaglio 20% del benchmark. Prossimo:
agganciare `ClothGrid` ai GLB v004 in Godot/Blender (cravatta/criniera/
mantello con collider capsule del rig, self-collision, tearing controllato).
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate +
report, PNG/MP4 fuori repo.
