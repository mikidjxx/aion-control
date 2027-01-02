# GraficaSup5 — Colori, filtri, correzione superiori

Pipeline originale CPU (zero spend, nessun merge): white balance gray-world con cap, filmic S-curve, vibrance selettiva (satura gli spenti, protegge i saturi), split-tone ombre viola-blu / alte luci oro, boost selettivo hue oro-rosso occhio-teal Aion, grigi pelo rivale riscaldati, contrasto locale DoG, unsharp mascherato, bloom alte luci, vignetta leggera. LUT `.cube` 33 esportata dalla parte puntuale per riuso motore (ffmpeg `lut3d`, Blender, Godot).

## Gate (soglie monitor)
- Saturazione 0,321 → **0,434** (benchmark Mecha Cat frame 0,351; soglia ≥0,30) PASS
- Dettaglio gradiente 0,0134 → **0,0255** (soglia ≥0,025) PASS, quasi raddoppiato
- Contrasto std 0,138 → **0,201** (soglia ≥0,14) PASS
- Clipping alte luci 1,02% (max 2%) PASS; basse 0,42%
- **Gate pixel PASS.** Semantico film-3D resta FAIL: mesh primitive/acting, come dice il monitor.

## Errori corretti iterando
Prima passata troppo carica (saturazione 0,485, pavimento giallo, aloni): vibrance, split-tone, teal e warm-gray ridotti; dettaglio recuperato con contrasto locale/unsharp fino a gate PASS senza ricaricare il colore.

## Gap onesto
Riflesso giallo pavimento ancora forte, rivale resta grigio-verdastro (serve materiale pelo vero, non solo grade), saturazione sopra benchmark: da dosare per scena con preset. Prossimo: applicare LUT+spaziale su clip intera con coerenza temporale (niente flicker) e preset per shot.
