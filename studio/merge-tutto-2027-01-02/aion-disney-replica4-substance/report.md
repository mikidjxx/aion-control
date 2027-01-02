# DisneyReplica4 — Substance replicato gratis dentro AION

Replica originale (codice proprio, numpy+Pillow, zero spend, niente carta) dei
meccanismi utili di Substance Painter/Designer usati in ambito Disney/Pixar:
layer stack PBR con maschere, generatori curvature/AO/position/grunge,
smart material, export mappe tileable, lookdev sfere PBR GGX+fresnel.
Nessun asset o codice Adobe.

## Smart material AION (6)
pelle-squalo-aion, criniera-oro, smoking-battaglia, pelo-gorilla-rivale,
roccia-lava-arena (crepe emissive), acqua-turchese-fossato.
Ognuno: 4 layer (base, dettaglio, luce/bordo generatore, grunge/sporco).

## Export
42 mappe PNG 256px in `maps/<materiale>/`: albedo, roughness, metallic,
normal (da height Sobel), AO, emissive, height. Tileable: noise periodico
e frequenze ciocche a cicli interi; seam bordo/gradiente interno max 0,98
(<1 = nessuna cucitura visibile oltre il dettaglio normale).

## Gate (misurato, gate.json)
- Dettaglio gradiente 0,0029 → 0,0140 (**4,83×**)
- Saturazione 0,408 > benchmark Mecha Cat 0,337
- Contrasto 0,163 > benchmark 0,155
- Clipping alte luci 0,45% < 8%
- 42/42 mappe, seam max 0,98 → **PASS 6/6 criteri**

Errori corretti iterando: seam FAIL da frequenze ciocche non periodiche
(cicli interi), criniera zebra e lava troppo larga ammorbidite, bordo oro
smoking ridotto da puntini a accento raro.

## Gap onesto
Proof lookdev su sfere, non sui corpi GLB sculpt: criniera/pelo restano
strisce procedurali (non strand veri), dettaglio 0,014 sotto benchmark
pieno 0,0562, monitor film-3D resta FAIL su geometria/acting.
Prossimo: applicare le 42 mappe via loader32 a GLB v004 Godot/Blender,
512px su hero, maschere curvature/AO bake da mesh vera invece che da height.
Nel merge raggruppato con approvazione Mirko: substance_aion.py + gate +
report; mappe PNG fuori repo o rigenerabili dallo script.
