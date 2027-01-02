# GraficaSup4 — Ambienti profondità superiore

Proof originale arena vulcano AION, zero spend, CPU leggera, nessun merge.

## Sistema profondità (7 strati, parallasse 1/Z vera)
| Strato | Z | Parallasse px (camera −1→+1) |
|---|---|---|
| Cielo/luna | 120 m | 6 |
| Vulcano lontano | 80 m | 9 |
| Vulcano medio | 55 m | 13 |
| Tribune/pubblico | 34 m | 21 |
| Fossato/megalodonte | 20 m | 36 |
| Piattaforma | 12 m | 60 |
| Foreground rocce | 5 m | 144 |

Cue applicate: parallasse 1/Z, prospettiva atmosferica (lontano freddo/desaturato),
DOF blur lontano 2,2 px e foreground 5 px, occlusione rocce vicine, scala
prospettica pubblico (file lontane piccole) e increspature fossato, riflesso luna,
anello oro piattaforma, crepe lava, braci, vignetta. Esattamente 1 megalodonte,
nessun testo nella scena.

## Gate
- Prima piatto: gradiente dettaglio 0,0074 → dopo 0,0086 (+16%)
- Video 540×960, 12 fps nativi, 3 s, motion media 5,175, 0 frame congelati
- Gate sistema profondità: PASS (parallasse monotona con 1/Z)

## Gap onesto
Ambiente procedurale 2.5D a strati, non render 3D GLB; pubblico ancora a
silhouette semplici, vulcani grafici. Benchmark film-3D Mecha Cat resta FAIL:
serve trapianto di questo sistema strati/parallasse/DOF sulla scena Godot/Blender
con sculpt e hero GPU. Nel merge raggruppato: script + gate come modulo
ambienti-profondità del motore, proof fuori repo.
