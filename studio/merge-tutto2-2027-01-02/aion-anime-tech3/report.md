# AnimeTech3 — tecnologie anime dentro AION

Zero spend, nessuna carta, nessun merge (merge raggruppato con approvazione Mirko).

## Software anime gratis utili (licenze verificate web 2027-01-02)
- OpenToonz BSD-3: xsheet, livelli, studio anime (customizzato Ghibli), commerciale libero.
- Krita GPL-3: pittura frame-by-frame + timeline.
- Synfig GPL-3: vettoriale tweening + ossa.
- Pencil2D GPL-2: disegno a mano leggero.
- Blender Grease Pencil GPL-3: 2D nel 3D + line art.
- Tahoma2D BSD-3: fork OpenToonz.
- Da evitare comprando: CACANi/Live2D/Spine/Moho proprietari; replicare solo meccanismi (inbetween automatico, deform mesh) originalmente.

## Codici integrati (anime_tech.py, originali, CPU numpy/PIL)
cel_shade bande tonali, ink_lines contorno Sobel, impact_frame silhouette sakuga,
speed_lines radiali, smear movimento, on_twos timing 12 disegni/s, line_boil, mouth_flap 3 pose.

## Proof misurata su frame v009
- Prima: saturazione 0,419, dettaglio 0,0184 FAIL soglia 0,025, contrasto 0,1526.
- Dopo anime: saturazione 0,4094, dettaglio 0,0281 PASS soglia, contrasto 0,1507. Gate pixel PASS.
- 13 disegni (12 + 1 impact al picco), on-twos hold2, pingpong dichiarato, 52 frame 540x960 24fps 2,17s ffprobe verificato, disegni congelati 0, motion media disegni 27,6.
- Errori corretti: speed_lines loop 110 esponenziali full-frame troppo lento in VM contesa (timeout) -> vettorializzato a settori angolari; proof a 270x480 nativi upscale lanczos dichiarato.

## Gap onesto
Tecniche anime in post su mesh primitive v009: bande cel/ink/impact leggibili e dettaglio sopra soglia monitor, ma dettaglio 0,0281 meta benchmark Mecha Cat 0,0562 e monitor semantico film-3D resta FAIL (sculpt/acting invariati). Prossimo: cel/ink in shader Godot/Blender su sculpt/strand, impact+speed solo picchi azione, on-twos per volume episodi a costo meta.
Nel merge raggruppato: anime_tech.py + proof.py + gate.json + report.md; PNG/MP4 fuori repo.
