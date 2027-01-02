# AngolazioniRiprese1 — angolazioni, riprese, inquadrature, scenari, prospettive

Modulo originale `angolazioni_riprese.py` (stdlib+numpy, nessun codice copiato):
camera prospettica vera 1/Z con FOV e roll (dutch), shot list con un solo
movimento camera per shot, metriche di inquadratura (altezza soggetto % frame,
centro, margini px, depth) calcolate dalla proiezione, non stimate a occhio.

## 6 inquadrature (proof 3,0s, 72 frame nativi 24fps, 360×640 → upscale lanczos dichiarato 540×960, audio loudnorm −14 LUFS)
1. Wide establishing dall'alto: scenario intero arena/fossato/vulcani/pubblico (Aion 10,4% frame, rivale 17,1%)
2. Low hero Aion: angolazione bassa 0,8m, Aion 41,4% frame centrato
3. Close-up rivale: 77,2% frame, occhio destro anatomico rosso leggibile, cicatrice sinistra
4. Dutch tracking corsa: camera laterale −7→+7m, roll −9°→+7°, personaggi in corsa, margini ≥41,8px a metà shot
5. High/top prospettiva: geometria arena Ø, fossato, 1 megalodonte
6. Crane pullback finale: salita 2→10m + allontanamento, chiusura scenario

## Gate misurato vs benchmark Mecha Cat (sat 0,337 / dettaglio 0,0562 / contrasto 0,155)
- Saturazione 0,6606, dettaglio 0,0404 (sopra soglia monitor 0,025, sotto benchmark pieno), contrasto 0,1764
- Motion 13,81, frozen 0 → **gate pixel PASS, gate camera PASS** (margini soggetti principali ≥24px negli shot dedicati; negli shot singoli l'altro personaggio è fuori campo di proposito)
- Iterazioni oneste: v1 lati specchiati (base camera invertita) corretti; dettaglio 0,0082→0,0246 in scena (griglia/texture basalto, pubblico, scintillio fossato), poi unsharp locale dichiarato → 0,0404; pubblico foreground gigante corretto con culling depth
- Invarianti: Aion sinistra 2,6m 1 dente oro cravatta oro, rivale destra 4,2m scala 1,615 solo occhio destro anatomico rosso, esattamente 1 megalodonte, niente testo in scena

## Gap onesto
Monitor film-3D resta **FAIL**: proof 2.5D stilizzata, personaggi disegnati piatti,
niente sculpt/skinning/strand; la camera è vera e misurata, il look no (livello 55,1/100).
Saturazione sopra benchmark da dosare. Prossimo: stessa shot list e metriche su
GLB v004/sculpt in Godot/Blender, camera vicina sui picchi acting, margini ≥24px
verificati per frame. Nel merge raggruppato con approvazione Mirko: modulo+proof+gate+report,
PNG/MP4 fuori repo. Zero spend, niente carta, nessun merge eseguito.
