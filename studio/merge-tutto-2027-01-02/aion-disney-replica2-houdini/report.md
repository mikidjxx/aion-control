# DisneyReplica2 — Houdini replica originale dentro AION

Meccanismi Houdini replicati gratis e originalmente (nessun codice/asset Houdini,
Houdini è proprietario a pagamento: non comprato, non copiato):
- Grafo nodi DAG con cook ricorsivo e cache per hash (come il cook Houdini)
- Scatter su geometria, noise displacement procedurale
- Attribute wrangle stile VEX (@Cd ramp da @P.y, @pscale da noise)
- POP particles: braci con gravità, drag, swirl, vita/respawn
- Pyro volume: blob densità fumo advetti sopra cratere
- Fracture/RBD-lite: shard balistici dal bordo cratere
- Merge nodi, rete arena FX pronta (8 nodi)

Proof: 48 frame 540x960 24fps 2,0s, 2.682 punti/frame, motion 2,303,
0 congelati, saturazione 0,651, contrasto 0,160, cache hit recook verificati.
Gate architettura PASS.

Gap onesto: dettaglio gradiente 0,0041 molto sotto benchmark Mecha Cat
0,0562 e personaggi placeholder schematici: monitor film-3D FAIL.
È il motore procedurale FX da agganciare a scena Godot/Blender sculpt/strand
(punti -> istanze MultiMesh, pyro -> volume shader), non il salto visivo.
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate + report,
PNG/MP4 fuori repo. Zero spend, niente carta.
