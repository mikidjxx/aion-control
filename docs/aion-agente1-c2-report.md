# Agente 1 ciclo 2 — correzioni rendering (2027-01-02)

## Errori corretti
1. **Arena scala**: nodo `AION_ARENA_SCALE_42M` scale 0,23333 nel GLB v003; bbox Blender verificata Ø42 m (prima 180 unità).
2. **Texture GLB**: da 0 texture a texture procedurali 256×256 incorporate per materiale (Aion 10, rivale 9, megalodonte 6, arena 7): speckle, fibre criniera/pelo, vene lava, pietra. UV personaggi già presenti; box-projection aggiunta arena (7 primitive) + megalodonte (1). File v003 aion/rivale/megalodonte/arena in your_files, script `aion-agente1-c2-glb-v003.py` rigenerabile.
3. **Proof rotti sostituiti**: q04 originale moov mancante → `aion-agente1-c2-q04-materiali-proof-4s.mp4` valido ffprobe (720×1280, 30fps, 120 frame, 4,0s). q15 originale 0 byte → `aion-agente1-c2-q15-finishing-60fps-interpolato-4s.mp4` valido (720×1280, 60fps **interpolati minterpolate, non nativi**, 237 frame, 4,0s, loudness misurata −14,35 LUFS, TP −3,32).
4. **Camera occlusa bocciata da Agente 2**: rifatta shot 2 spec (24mm sensore verticale 24mm, camera (0,−13.8,3.2) metà truck, target (0.1,0.2,1.8), 720×1280). Arena piattaforma già z≈0 (il ground 2,01 includeva schermo oro: corretto). Box esportati `aion-agente1-c2-boxes-shot2.json`; verifica px Agente 2 **PASS**: Aion 253px vs 238 attesi (+6,3%), rivale 397 vs 384 (+3,4%), tolleranza 15%.

## Proof
- `aion-agente1-c2-frame-dopo-texture.png` frame reale Blender Cycles CPU 8 sample, v003 in arena scalata, Aion 2,6m sinistra, rivale 4,2m destra, piedi su piattaforma.
- `aion-agente1-c2-frame-prima-piatto.png` stessa scena texture scollegate (colore medio materiale).
- `aion-agente1-c2-contact-prima-dopo.png` affiancati, nessun testo.

## Va nel merge raggruppato (non mergiato da me)
4 GLB v003 + `aion-agente1-c2-glb-v003.py` + `aion-agente1-c2-render-blender.py` + `aion-agente1-c2-scena-spec.json` + boxes/report; aggiornare riferimenti asset arena v002→v003 in aion-control; sostituire riferimenti proof q04/q15 rotti con i nuovi file.

## Gap onesto film-3D
Frame reale ma lontano dal benchmark: personaggi primitive-composed, Aion troppo teal e criniera debole (identità da correggere Agente 4), rivale braccio destro croppato al bordo (box x1=777>720), arena con schermo oro fluttuante + cono sospeso da ripulire nella mesh, megalodonte fuori quadro in shot 2 (camera sopra il fossato), texture procedurali sottili a questa distanza, niente shell fur/normal map/acting. Prossimo: pulizia arena (schermo/cono), merge primitive per materiale, pose idle/roar applicate, poi frame Godot con gli stessi v003.
