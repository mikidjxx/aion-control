# VolumetricFog1 — volumetric fog dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Cosa è stato integrato
Modulo originale `volumetric_fog1.py` (numpy/PIL, CPU, zero GPU), meccanismi
generici ricostruiti originalmente, nessun codice copiato. Riferimenti solo
per ruolo/licenza: Godot fog/volumetric (MIT), Blender volumetrics (GPL,
solo processo esterno), OpenVDB (MPL-2.0), three.js (MIT).

- Ray-marching a 14 passi lungo il raggio camera→superficie (depth proxy):
  i personaggi occludono il volume davanti a loro.
- Height fog: densità `rho0 * exp(-y/H)` + strato extra basso sul fossato,
  modulata da rumore fbm animato con drift vento e parallasse con la distanza.
- Estinzione Beer-Lambert `T = exp(-∫σ ds)`, integrazione front-to-back.
- In-scatter: ambiente viola + luna/torce/lava con fase Henyey-Greenstein
  (forward scattering) + 3 coni shaft volumetrici (luna, 2 torce con flicker).
- Volume a 1/3 risoluzione + upsample bilineare (tecnica standard giochi),
  ricomposto a piena risoluzione: costo CPU basso, niente GPU.

## Iterazioni oneste
1. v1 a piena risoluzione: timeout VM contesa (load >13, decine di agenti)
   e in-scatter bruciato bianco (luci troppo forti) — bocciata a vista.
2. v2: intensità luci/shaft ridotte ~3×, sigma ridotto, volume 1/3 res,
   rumore precalcolato per frame: fog leggibile senza bruciare i personaggi.

## Gate misurato (frame centrale, benchmark Mecha Cat sat 0,337 / dett 0,0562 / contr 0,155)
- Prima: saturazione 0,5535, dettaglio 0,0076, contrasto 0,1796
- Dopo: saturazione **0,4063 PASS**, dettaglio 0,0098 (**FAIL** soglia monitor
  0,025 e benchmark 0,0562; la nebbia ammorbidisce, +29% vs prima grazie a
  shaft/glow), contrasto **0,1566 PASS** (≈ benchmark)
- Video 2,0s ffprobe verificato: 16 frame nativi 8fps (VM contesa),
  output 540×960 24fps duplicazione dichiarata, motion media 3,633, frozen 0
- Invarianti: Aion sinistra 2,6m, 1 dente oro, cravatta oro; rivale destra
  4,2m scala 1,6156, solo occhio destro anatomico rosso, sinistro cicatrice;
  esattamente 1 megalodonte; niente testo in scena

## Gap onesto
Monitor film-3D **FAIL**: volumetria vera e misurata, ma su plate stilizzata
con depth proxy dipinta, niente sculpt/skinning/strand veri; dettaglio sotto
soglia. Prossimo: depth reale da Godot/Blender su GLB v004/sculpt, densità
OpenVDB esterna per fumo vero, shaft occlusi dai personaggi in scena.

## Merge raggruppato (con approvazione Mirko)
`volumetric_fog1.py` + `proof.py` + `gate.json` + `report.md`;
PNG/MP4/frame fuori repo.
