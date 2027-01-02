# DisneyReplica5 — Nuke replicato gratis dentro AION (AION Comp Node)

Replica **originale** dei meccanismi utili di compositing a nodi stile Nuke
(pipeline Disney/Pixar), senza codice/asset proprietari, zero spend, nessuna carta.
Solo numpy+Pillow gia' nel motore.

## Cosa fa
- Grafo DAG di nodi: Read, Constant, Grade (lift/gamma/gain/saturazione),
  Blur, Sharpen, Keyer luminanza, Roto ellisse con feather, Transform,
  Shuffle canali, Premult, Merge (over/plus/screen/multiply), Glow composto.
- Pipeline float32 lineare (sRGB->lineare->nodi->sRGB), come un comp professionale.
- Cache per hash contenuto+parametri: stesso grafo ricalcola **0 nodi**;
  cambiando 1 parametro a valle ricalcola **1 nodo su 8** (dirty-propagation).
- Proxy 0.5 per anteprima veloce; script `.aioncomp` JSON salva/ricarica
  con diff medio **0.0** (roundtrip esatto).

## Proof misurata (plate arena v008 vera, 12 frame)
- Grafo: Read1 -> Grade1 -> Glow1 -> Sharpen1 -> Merge1(+Constant/Roto vignetta) -> Grade2
- Saturazione 0,3223 -> **0,4495** (benchmark Mecha Cat 0,337)
- Dettaglio gradiente 0,0107 -> **0,0135** (benchmark 0,0562: ancora sotto, dichiarato)
- Contrasto std 0,1116 -> 0,1057 (vignetta/glow ammorbidiscono: dichiarato)
- Video 540x960, 12 frame nativi 12fps, output 24fps minterpolate dichiarato,
  motion medio 2,659, **0 frozen**, glow animato da parametro.
- Gate PASS (cache/dirty/roundtrip/saturazione/dettaglio/frozen).

## Gap onesto
Compositing a nodi vero e riusabile su ogni plate/shot del motore, ma non crea
sculpt/acting: monitor semantico film-3D resta FAIL finche' le plate sono
mesh primitive. Prossimo: nodi ZDefocus da depth Godot, ID-mask da id-map,
aggancio alla coda engine-live e merge raggruppato con approvazione Mirko
(modulo + proof + gate + report; PNG/MP4 fuori repo).
