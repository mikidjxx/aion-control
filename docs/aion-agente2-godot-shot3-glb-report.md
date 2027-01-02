# Agente 2 — Driving Godot shot 3 con GLB VERI (correzione Mirko: cartoon 3D vero)

Export **vero Godot 4.8** (llvmpipe, xvfb) con modelli GLB in scena, **zero
primitive schematiche**: Aion v003 riggato con animazione `giant_bite` seek
deterministico, rivale v003 riggato `idle`, arena v004 pulita scala
obbligatoria 0,23333, megalodonte v004 statico unico. 3 pass sincronizzati
beauty / id-map / depth, 540×960, 12fps, 17 frame, 1,42s (shot 3, 2.8–4.2s,
picco morso frame 10 ≈3.67s), push-in unico ~7%. Nessun testo in scena.
Login rinviati in coda, quota non bruciata, zero spend, niente YouTube.

## Errori trovati e corretti iterando sul gate
- Anello arena in primo piano occludeva le gambe (pilastri gialli) → arena
  arretrata z−9 e camera interna z10.6→9.9, fov 52.
- Rivale croppato a destra (box x=539) → rivale x0.95/z−2.2, camera indietro:
  margine destro 12px al picco.
- Megalodonte occluso/assente nei primi frame → alzato y1.5, traiettoria
  x−3.6→−2.8: id3 presente in tutti i 17 frame.
- Helper `Icosphere` senza materiale nei v003 nascosto in scena.

## Gate pixel su id-map: 8/8 PASS, exit 0
17 frame ×3 pass; asse Aion sx/rivale dx sempre; megalodonte id3 ogni frame;
arena id6 presente; depth Aion più vicino del rivale; motion mean diff 5,46,
min 0,93 (0 frame congelati); altezze apparenti picco Aion 302px / rivale
392px, ratio apparente 1,30 perché Aion è in foreground nel morso (altezze
mondo 2,6/4,2 = 1,615); margini soggetti ≥4px. Box da maschere id.
ffprobe: 3 mp4 540×960 12fps 17 frame 1,42s.

## File
- beauty/id/depth mp4: `aion-agente2-godot-shot3-glb-{beauty,id,depth}.mp4`
- contact beauty|id|depth senza testo: `aion-agente2-godot-shot3-glb-contact.png`
- gate+box per frame: `aion-agente2-godot-shot3-glb-gate.json`
- gate/encode riproducibile: `aion-agente2-godot-shot3-glb-gate.py`
- progetto Godot: `aion-agente2-godot-shot3-glb/` (main.gd importa i GLB da models/)

## Nel merge raggruppato (ogni ~5 task, non mergiato da me)
Progetto Godot GLB + gate/report come driving shot 3 di riferimento con
modelli veri; stessa scena base per gli altri 7 shot.

## Gap onesto
Forme 3D vere riggate e animate, ma **non ancora cartoon film-3D**: mesh
primitive-composed, Aion v003 troppo ciano saturo (correzione teal è nei
v004 statici senza rig), arena quasi invisibile dietro i soggetti e pavimento
vuoto scuro con personaggi che sembrano galleggiare, megalodonte di lato
poco leggibile, depth per-oggetto assegnata non depth buffer lineare.
Prossimo salto: rig sui v004 corretti, arena/pavimento leggibili in camera
interna, acting facciale, poi hero Wan/LTX quando Mirko farà i login in coda.
