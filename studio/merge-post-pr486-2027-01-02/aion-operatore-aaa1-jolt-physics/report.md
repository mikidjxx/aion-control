# OperatoreAAA1 — Jolt Physics dentro AION

Integrazione dei meccanismi di Jolt Physics (libreria MIT, motore fisico di
Horizon Forbidden West e Death Stranding 2 secondo lo screenshot di Mirko)
ricostruiti originalmente in `jolt_physics_aion.py`, nessun codice copiato:
broadphase spatial-hash, narrowphase a impulsi con attrito Coulomb e
restituzione, substep fissi 192 Hz (CCD-lite anti-tunneling), sleeping dei
corpi fermi, collision layer, clamp suolo per capsule personaggio.

## Proof misurata (3 s, 72 frame nativi 24 fps, 540×960, audio loudnorm −14 LUFS)
- 38 corpi rigidi detriti arena con rimbalzo/rotolamento/pila stabile
- Broadphase: 125.054 coppie candidate contro 404.928 naive (−69,1%)
- Penetrazione suolo: naive senza collisioni cade attraverso la piattaforma
  → con fisica penetrazione residua finale **0,0 m**
- 17/38 corpi dormienti a fine clip (sleeping funzionante)
- Deterministico: doppia simulazione, hash di stato identico
- Frozen 0, motion medio 2,368, scala rivale/Aion 1,615
- Pixel: saturazione 0,582 / dettaglio 0,0264 / contrasto 0,1634
  → gate pixel PASS (soglie monitor 0,30/0,025/0,14);
  benchmark Mecha Cat 0,337/0,0562/0,155: dettaglio al 47% del benchmark pieno
- Invarianti: Aion sinistra 2,6 m, 1 dente oro, cravatta oro; rivale destra
  4,2 m, solo occhio destro anatomico rosso, sinistro cicatrice;
  esattamente 1 megalodonte; niente testo in scena

## Gap onesto
Monitor film-3D resta **FAIL**: proof schematica 2.5D che prova la fisica,
non il look — niente sculpt/skinning/strand, personaggi disegnati piatti.
Prossimo: agganciare corpi/impulsi/sleeping ai GLB v004 in Godot (Jolt è il
motore fisico integrato in Godot 4) per ragdoll KO, detriti istanziati e
character controller vero. Nel merge raggruppato con approvazione Mirko:
modulo + proof + gate + report, PNG/MP4 fuori repo. Zero spend, niente carta.
