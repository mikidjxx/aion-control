# SaltoQualita1 — sculpt + acting (Mirko: "ancora male")

Base: raymarcher SDF Grafica3D1 (forme organiche smooth-min), spinto su leggibilità acting.
Iterazioni oneste: v2 criniera a casco + pelo leopardato + solchi dita a goccia -> corretti in v3/v4 prima del render pieno.

## Salto
- Acting leggibile al picco: brow a V spesse scure, testa thrust avanti/alto, mascella aperta denti (1 oro), artiglio alzato; rivale recoil dal ruggito, brow pesante, jaw thrust, chest-beat.
- Sculpt: pinna squalo su Aion, pecs separati rivale, criniera ciocche radiali con droop laterale 2 strati, bump fine 24x.
- Camera bassa push-in unico, soggetti più grandi, meno pavimento vuoto.
- Post: micro-dettaglio 3 scale, vibrance con freno ciano, bloom emissivi, split-tone viola/oro.
- Audio synth originale sync: ruggito 0.38s, thump 0.95/1.22s, -14.25 LUFS.

## Gate vs Mecha Cat (sat 0.337 / dettaglio 0.0562 / contrasto 0.155)
- Prima Grafica3D1: sat 0.3781, dettaglio 0.0108, contrasto 0.1124
- Dopo: sat 0.3902 PASS, dettaglio 0.0243 (2.25x prima, sotto soglia monitor 0.025 FAIL), contrasto 0.1544 ~benchmark PASS
- Motion 18.187, 0 congelati, 18 frame nativi 270x480 12fps, output 540x960 24fps minterpolate dichiarato

## Gap onesto — monitor film-3D resta FAIL
Acting e leggibilità migliorati davvero, ma: criniera ancora a sole, occhi gufo, pecs a cerchi, dettaglio post croccante sul pelo, occhio rosso meno leggibile sotto brow, niente strand/skinning veri. Non è film-3D.
Prossimo: render nativo 540 su PC Mirko/WebGPU, criniera groom XGen su SDF, dettaglio in scena non in post.
Merge raggruppato con approvazione Mirko: sdf3d_v2.c + post_gate.py + gate + report, proof fuori repo.
