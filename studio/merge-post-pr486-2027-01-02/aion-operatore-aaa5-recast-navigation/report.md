# OperatoreAAA5 — Recast Navigation dentro AION

Integrazione originale (nessun codice copiato) dei meccanismi di Recast
Navigation (licenza zlib, recastnavigation) e Detour/DetourCrowd, in
`recast_navigation.py` (stdlib+numpy, zero GPU, zero spend, niente carta):

1. **Voxelizzazione** heightfield arena Ø42 m, cella 0,5 m (84×84 colonne):
   piattaforma r13, fossato r13–17 non camminabile, tribune r17–21 in salita,
   4 pilastri ostacolo.
2. **Filtro pendenza** walkable ≤42° + erosione raggio agente 0,45 m.
3. **Regioni** connesse flood-fill: 2 regioni (piattaforma 1.860 celle,
   tribune 1.496), separate dal fossato — come in Recast.
4. **Contorni**: 908 archi di bordo estratti; navmesh 3.356 poligoni quad /
   6.712 triangoli.
5. **Detour A\*** con guardia anti-taglio-angolo + **funnel/string-pulling**:
   rotta diagonale (-10,-3,5)→(10,6,5) che in linea retta attraversa un
   pilastro (22,36 m, collisione) viene deviata a 22,86 m con 3 waypoint
   (da 41 grezzi).
6. **Crowd steering** seek+separation reciproca: 60 agenti pubblico mostro
   sulle tribune raggiungono i nuovi posti (frazione 1,0), distanza minima
   0,918 m, zero sovrapposizioni. Esattamente 1 megalodonte nel fossato,
   Aion sinistra 2,6 m 1 dente oro cravatta oro, rivale destra 4,2 m
   scala 1,615 solo occhio destro anatomico rosso, niente testo in scena.

Proof: video 3,0 s 540×960, 36 frame nativi 12 fps, output 24 fps
duplicazione dichiarata, audio loudnorm −14 LUFS.

Gate: **navigazione PASS** (path evita ostacolo, crowd senza collisioni);
**pixel FAIL onesto** — saturazione 0,245 / dettaglio 0,0099 / contrasto
0,219 contro benchmark Mecha Cat 0,337 / 0,0562 / 0,155. Monitor film-3D
resta FAIL: proof schematica dall'alto, personaggi stilizzati, niente
sculpt/skinning/strand. La navigazione è vera e misurata, il look no.

Prossimo: navmesh da geometria GLB v004 vera (voxelizzazione mesh, non
heightfield analitico), crowd pubblico istanziato Godot, pathfinding
combattimento (Aion/rivale aggirano pilastri, megalodonte patrol nel
fossato), Recast vero via binding se serve dettaglio AAA.

Merge raggruppato con approvazione Mirko: modulo+proof+gate+report,
PNG/MP4 fuori repo.
