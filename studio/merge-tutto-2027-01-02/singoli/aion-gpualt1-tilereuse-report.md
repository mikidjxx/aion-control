# GPUAlt1 — AION TileReuse CPU Renderer

Funzionalità inventata dentro AION per sostituire lavoro GPU con memoria + CPU:
1. **Plate bake**: sfondo arena con shading procedurale per-pixel (equivalente CPU di uno shader) cotto una sola volta e riusato per tutti i frame.
2. **Pose cache**: personaggi pre-ombreggiati (gradiente radiale, rim light, ombra contatto) renderizzati una volta per posa.
3. **Dirty tiles 64×64**: ogni frame ricompone solo i tile toccati da elementi dinamici; il resto è copia del frame precedente.

## Proof (540×960, 48 frame, 24fps, audio sintetizzato ruggito/morso)
- Pixel **identici** al compositing completo (verifica max-diff = 0 su tutti i frame).
- Tile ricomposti in media 60,1/135 (44,5%); il 55,5% del frame è riusato gratis.
- Frozen 0, motion medio 1,578, scala rivale/Aion 1,615, esattamente 1 megalodonte.
- Gate PASS (`aion-gpualt1-tilereuse-gate.json`).

## Tempi — onestà sul carico VM
VM sotto carico estremo durante i test (load 24–34, molti agenti paralleli), quindi i tempi assoluti oscillano:
- Run 1, ingenuo **misurato per intero**: 88,0s contro 9,9s TileReuse = **×8,87**.
- Run successivi, ingenuo stimato da campioni plate misurati: ×17,6 e ×46,6 (plate campionata nei picchi di carico).
- Valore prudente da citare: **almeno ×8** a parità di pixel, da rimisurare a VM scarica.

## Errori trovati e corretti
- Grana film con RNG non deterministico rendeva ogni plate diversa → pixel-exact FAIL; seed fisso nella plate.
- /tmp pieno (512MB) ha troncato il primo video; frame di lavoro spostati in workspace.
- Pinna megalodonte disegnata sopra i personaggi; riordinata dietro.

## Gap onesto
La proof dimostra il **renderer**, non la qualità film-3D: personaggi 2D stilizzati, saturazione picco 0,178 e gradiente 0,0163 sotto benchmark Mecha Cat (0,337 / 0,056). Il valore è strutturale: plate bake + pose cache + dirty tiles si applicano anche a plate/sprite di qualità superiore (keyframe Flow, bake Blender, pattern/layout) e moltiplicano i frame producibili su CPU senza GPU e senza carta. Prossimo passo: collegare TileReuse alle plate arena v008 e alle pose cache del rig, tile 32×32 per soggetti piccoli, cache LRU pose quantizzate.

Zero spend, nessuna GPU, nessun merge (in attesa approvazione Mirko per merge raggruppato).
