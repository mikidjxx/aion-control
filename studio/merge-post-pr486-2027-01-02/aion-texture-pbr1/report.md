# TexturePBR1 — texture PBR procedurali tileable dentro AION

Codice originale (`texture_pbr.py`, solo numpy/Pillow), zero spend, niente
carta, nessun asset esterno, nessun merge.

## Cosa è stato integrato
6 materiali AION, ognuno con 6 mappe 256×256 perfettamente tileable
(rumore periodico a frequenze intere + voronoi con wrap, normal da height
con Sobel wrap): **albedo, normal, roughness, AO, emissive, ORM packed**
(R=AO, G=roughness, B=metallic, convenzione glTF) in `maps/` (36 PNG),
manifest con hash in `manifest.json`.

- `basalto_arena` — lastre voronoi + grana
- `lava_crepe` — ridged noise, crepe emissive (max 1,5)
- `pelle_squalo_aion` — scaglie fini, grigio-blu via ciano, roughness ~0,4
- `criniera_oro` — ciocche anisotrope, metallic 0,35
- `pelo_gorilla` — ciocche carbone anisotrope
- `acqua_turchese` — onde incrociate + schiuma, roughness bassa

Seam ratio massimo misurato 1,405 (gradiente sul bordo / gradiente interno:
le mappe sono periodiche per costruzione, il residuo è la nitidezza delle
crepe lava).

## Proof e gate
Sfere lookdev prima (colore piatto medio) / dopo (mappe + shading GGX-like,
fresnel, emissive), video luce rotante 2,0 s 540×960 (24 frame nativi
12 fps, output 24 fps duplicazione dichiarata, ffprobe verificato).

| metrica | prima | dopo | soglia monitor | benchmark Mecha Cat |
|---|---|---|---|---|
| saturazione | 0,5757 | **0,5703** | 0,30 | 0,337 |
| dettaglio | 0,0025 | **0,0430** | 0,025 | 0,0562 |
| contrasto | 0,1442 | **0,1539** | 0,14 | 0,155 |

**Gate pixel soglie monitor: PASS** (dettaglio 77% del benchmark pieno,
contrasto ~benchmark). Iterazioni oneste: dettaglio 0,0173 → 0,0247 →
0,0277 alzando ripetizione/normali; lava troppo gialla/densa corretta due
volte (soglia crepe 0,72 → 0,84, emissive 2,2 → 1,5).

## Gap onesto
Monitor film-3D resta **FAIL**: è lookdev su sfere, non materiali applicati
a corpi sculpt/strand in scena Godot/Blender; dettaglio sotto benchmark
pieno; basalto a ripetizione fitta legge quasi come scaglie. Prossimo:
mappe 512 hero sui GLB v004 (UV reali), anisotropia criniera/pelo,
env map arena. Nel merge raggruppato con approvazione Mirko: modulo +
proof + gate + report + manifest; PNG mappe/proof fuori repo o in LFS.
