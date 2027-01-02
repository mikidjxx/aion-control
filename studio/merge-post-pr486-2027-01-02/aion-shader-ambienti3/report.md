# ShaderAmbienti3 — shader ambientazioni dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Modulo originale
CPU (`shader_ambienti3.py`, numpy+Pillow), nessun codice/asset proprietario.

## Stack shader ambiente
- Cielo: gradiente viola, aurora animata a bande noise (verde/viola), stelle
  scintillanti, luna con alone.
- Vulcani 2 strati parallasse con crepe lava emissive pulsanti (noise FBM).
- Fossato turchese: shimmer speculare animato + riflesso lava, 1 megalodonte.
- Piattaforma basalto prospettica: anelli, giunti radiali, crepe lava, rim oro.
- Nebbia di profondità, god rays approssimati, bloom additivo, braci
  particellari 3 strati parallasse, rim light personaggi oro/rosso.
- Micro-dettaglio in scena (grana roccia/basalto HF), tonemap filmico ACES
  approx, grade viola/oro, vignetta. Unico push-in lento.
- Prima = stessa geometria piatta senza shader.

## Gate misurato (benchmark Mecha Cat sat 0,337 / dettaglio 0,0562 / contrasto 0,155)
- Saturazione 0,4352 → **0,4627 PASS**
- Dettaglio 0,0014 → **0,0182** (13×, ma sotto soglia monitor 0,025: **FAIL**)
- Contrasto 0,1064 → **0,1750 PASS**
- 24 frame nativi 12fps 540×960, output 24fps duplicazione dichiarata,
  ffprobe 48 frame/2,0s con audio, motion 3,175, **0 congelati**,
  audio synth RMS −14,63 dBFS.
- Invarianti: Aion sx 1 dente oro cravatta oro, rivale dx scala 1,615 solo
  occhio destro anatomico rosso (sx cicatrice), 1 megalodonte, niente testo.
- Iterazioni: timeout VM contesa (load ~20/4 core) → proof ridotta 48→24
  frame, JPG+ultrafast; dettaglio spinto 0,0058→0,0094→0,0182 con grana in
  scena, fermato prima del rumore statico eccessivo.

## Gap onesto
Monitor film-3D **FAIL**: shader ambiente vero e animato, ma personaggi
silhouette stilizzate (niente sculpt/strand/acting), dettaglio sotto soglia,
grana basalto già al limite del rumore. Prossimo: trapiantare lo stack come
shader Godot/Blender su scena sculpt v004 con materiali PBR, dettaglio da
geometria/texture vere non da grana. Nel merge raggruppato con approvazione
Mirko: modulo + gate + report, proof fuori repo.
