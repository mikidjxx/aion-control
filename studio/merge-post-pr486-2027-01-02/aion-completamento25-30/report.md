# Completamento25-30 — ottimizzazione qualità ≥64

Modulo originale `completamento25_30.py` (numpy/Pillow, zero GPU, zero spend,
niente carta, nessun merge, nessun sotto-agente): passata di completamento
unica a **64 micro-strati** (regola Mirko: 8 famiglie × 8 passi — esposizione,
bilanciamento, lift/gamma/gain, qualifier ciano→grigio-blu con oro/rosso
protetti, vibrance selettiva, dettaglio locale multi-scala anti-alone, bloom
selettivo, finish vignetta/grana/dither) con campi precalcolati in cache
(maschere/dettaglio/bloom una volta sola: ~5× più veloce, decisivo su VM
contesa) e **ricerca su griglia** dei parametri contro il benchmark Mecha Cat.
Resume per-frame in `proof.py`: frame già calcolato mai rifatto, frame
troncato da timeout rigenerato da solo.

## Gate misurato (18 frame nativi SaltoQualita1, 540×960)

Score qualità trasparente 0-100 vs benchmark Mecha Cat
(sat 0,337 / dettaglio 0,0562 / contrasto 0,155):
dettaglio 40 + saturazione 25 + contrasto 25 + clipping 10.

- Prima: score **72,42** — sat 0,3902, dettaglio 0,0243 (sotto soglia
  monitor 0,025), contrasto 0,1544, clipping 0,15%
- Dopo: score **82,59 ≥ 64 PASS** — sat 0,4453, dettaglio **0,0362**
  (64% del benchmark pieno, sopra soglia monitor), contrasto 0,179,
  clipping 0,36%
- Gate pixel monitor PASS 3/3, frozen 0, motion media 24,573
- Video 1,375s ffprobe verificato, 540×960 24fps minterpolate da 12 nativi
  dichiarato, audio loudnorm −14 LUFS
- Invarianti ok: Aion sx 2,6m 1 dente oro cravatta oro, rivale dx 4,2m
  scala 1,615 solo occhio destro anatomico rosso, 1 megalodonte, niente testo

Iterazioni oneste: griglia piena su frame intero in timeout su VM contesa
(load ~31) → ottimizzazione su campione ridotto + cache campi + resume.

## Gap onesto

Monitor film-3D resta **FAIL**: è completamento/post su base SDF primitiva,
non crea sculpt/skinning/strand/acting nuovi. Lo score ≥64 è qualità pixel
di completamento, **non** il livello animazione (barra ~58,6/100, forme/
acting <85). Saturazione sopra benchmark da dosare per shot.
Prossimo: stessa passata come finishing obbligatorio pre-consegna su plate
sculpt/strand Godot-Blender e keyframe hero, dosaggio dal gate Monitor.
Nel merge raggruppato con approvazione Mirko: modulo+proof+gate+report,
PNG/MP4/frame fuori repo.
