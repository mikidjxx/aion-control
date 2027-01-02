# ProceduralGeometry2 — geometria procedurale avanzata in AION

Modulo originale `procedural_geometry2.py` (solo numpy, nessun codice/asset proprietario, zero spend, niente carta, nessun merge):

- **Value-noise fBm deterministico** (hash intero con seed) per displacement e variazione facce.
- **Piattaforma basalto**: 40 anelli × 110 segmenti, displacement fBm, bordo che cala nel fossato, **crepe Voronoi F2−F1** emissive lava (copertura vertici in crepa 11,55%).
- **Cristalli**: bipiramide allungata con displacement per-vertice e tilt, flat shading, palette turchese/oro/viola.
- **Guglie roccia**: lathe a anelli, raggio noise + torsione, 5 vulcani di sfondo.
- **Arco tubo lava**: sweep lungo curva con frame parallelo e raggio noise.
- **Scatter deterministico**: 95 istanze (anello arena + foreground laterale per profondità vera), vista camera libera; **LOD1** 42 istanze, triangoli −19,7%.
- **Renderer software** prospettico painter con pitch camera, fog di profondità, aurora, fossato turchese, braci, pinna megalodonte.

## Gate misurato (gate.json)
- Prima primitive: 216 triangoli, saturazione 0,6118, dettaglio 0,0028, contrasto 0,1491.
- Dopo: **14.150 triangoli / 7.595 vertici** (65×), saturazione **0,6275**, dettaglio **0,0141** (5× prima), contrasto **0,1997**.
- Benchmark Mecha Cat 0,337 / 0,0562 / 0,155; soglie monitor 0,30 / 0,025 / 0,14.
- **Gate geometria PASS**: deterministico (hash scena identico a doppia build), 95 istanze, 0 congelati.
- **Gate pixel FAIL onesto**: dettaglio 0,0141 sotto soglia monitor 0,025 e benchmark 0,0562; saturazione e contrasto sopra benchmark.
- Video proof 2,0s ffprobe, 12 frame nativi 6fps, output 540×960 24fps duplicazione dichiarata, plate cache con pan camera + braci animate dichiarati, motion 4,22.
- Invarianti: Aion sx 2,6m 1 dente oro, rivale dx 4,2m scala 1,615 solo occhio destro anatomico rosso, 1 megalodonte, niente testo in scena.
- Iterazioni corrette: timeout VM (hash vettoriale, spire vettoriali), proiezione camera pitch, indici barycentrici scambiati, palette troppo scura.

## Gap onesto
Monitor film-3D resta FAIL: personaggi sono sagome capsule placeholder (la proof è la geometria arena, non sculpt/acting), fossato quasi coperto dalla piattaforma in questa camera, dettaglio flat-shading sotto benchmark. Prossimo: esportare mesh procedurali in GLB per Godot/Blender con materiali PBR e personaggi sculpt veri, LOD per distanza in scena, crepe come emissive map. Nel merge raggruppato con approvazione Mirko: modulo + proof + gate + report, PNG/MP4 fuori repo.
