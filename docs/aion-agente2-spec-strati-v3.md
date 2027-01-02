# Agente 2 — Spec v3 strati separati + correzioni shot2/shot4

## Errori corretti
- **Shot4 pan 71,6°/1,6s**: target vicino y=-12/-8 e camera sopra fossato (0,-16,2). Ora camera (0,-11,2.6) dentro r11, target pinna fossato lontano (-3.5,14,0.8)->(3.5,14,0.8), 35mm: **pan 15,9° in 1,6s = 9,9°/s**.
- **Shot2 crop rivale x1=777/720 + megalodonte assente**: ora 20mm (prima 24), camera truck (-0.6,-12.8,3.4)->(0.6,-12.8,3.4) dentro piattaforma, pinna fossato lontano (-5.8,14.2). Box proiettati: Aion [93,703,193,920], rivale [509,581,663,920] margine destro **57px**, pinna [87,509,174,560], scala **1,562** (target 1,615, tol 15%).

## Spec render 7 strati separati
Ordine far->near: cielo, vulcano, tribune, pubblico, fossato/megalodonte, piattaforma, foreground bordi.
- Blender: 7 View Layer/Collection, film transparent, Cryptomatte/Object Index per box, depth pass, arena scala 0.233.
- Godot: 7 SubViewport/RenderLayer camera sincronizzata, alpha, maschera object-id; foreground CanvasLayer screen-space ancorato agli angoli bassi, occlusione max 0,18, mai in mondo y=-15 (dietro camera).
- Compositing alpha-over far->near con offset **relativo soggetto** per shot dalla tabella in `aion-agente2-spec-strati-v3.json` (truck/arco: -dx*f_px*(1/Z-1/Z_soggetto); pan: relativo 0; dolly: scala Z), DOF da depth, grade unico. Niente warp su plate piatta.
- Pattern: 84 tile seamless materializzate, 3 varianti luce/strato.
- Gate px: frame singolo 720x1280 + box object-index, margine soggetti >=24px, scala 1,615+-15%, megalodonte esattamente 1 quando richiesto, fg<=0,18, nessun testo, asse Aion sx/rivale dx.

## Gate eseguito
`aion-agente2-camera-gate.py` su manifest v3: **2/2 PASS, exit 0** (frame singoli shot2/shot4 dopo, 720x1280, nessun testo).

## Nel merge raggruppato
`aion-agente2-spec-strati-v3.json/.md/.py`, proof prima/dopo, frame dopo shot2/shot4, manifest+gate report. Sostituisce shot2/shot4 della spec camera v2 nel render.

## Gap onesto
Proof schematico silhouette e box da proiezione spec, non render: la prova vera è il primo frame Godot/Blender a strati con box object-index misurati. Qualità ancora lontana dal film-3D finché mesh/texture/rig non salgono.
