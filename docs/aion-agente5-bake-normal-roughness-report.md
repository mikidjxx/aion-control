# Agente5 — Bake normal/roughness subset + salto visibile

Gate PASS (misure mascherate sulle isole bake). CPU leggera, zero spend, nessun merge, login non toccati.

- Subset 6 materiali: criniera oro, pelle squalo, smoking, pelo rivale, basalto, lava.
- Bake Cycles reale 256px: normal tangent-space + roughness per materiale (12 PNG), su layer BakeUV smart-project; basalto con cube-project (smart dava roughness bimodale nera, errore trovato e corretto; cube su lava invece rompeva, tenuto smart).
- Normal XY std min 0,0172; roughness masked errore medio max 0,119 vs target preset; scala 1,615; Aion sinistra.
- Prima/dopo stessa camera stretta 432×768: diff media pixel 0,0224. Visibile: grana pelo rivale, criniera oro testurizzata, pavimento basalto granuloso, smoking/pelle con variazione.
- OOM subdivision in VM (2 tentativi): rimossa, dichiarato.

Gap onesto: salto di superficie vero ma NON film-3D: personaggi croppati ai bordi in questa camera, criniera legge come roccia oro, tribune piatte, primo piano scuro, mesh primitive senza sculpt/shell fur. Prossimo: applicare mappe bake ai GLB Godot, camera con margini, sculpt teste/mani.
