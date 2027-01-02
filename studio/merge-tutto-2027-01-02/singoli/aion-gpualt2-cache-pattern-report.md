# GPUAlt2 — Pattern/Layout Cache sostituisce GPU

Invenzione originale AION: le tile costose (cielo, vulcano, pubblico,
piattaforma/fossato, Aion, rivale) si renderizzano una volta e si cachano
per hash della ricetta layout (LRU a budget byte). L'animazione cambia solo
trasformazioni: offset parallasse, squash-stretch, bob pubblico, anelli VFX.
Niente re-render per frame, niente GPU, riuso totale tra shot con stessa ricetta.

## Misure (36 frame 540x960, CPU VM)
- Naive re-render/frame: 41.834s
- PLC primo shot: 12.501s (speedup 3.35x)
- PLC secondo shot riuso: 8.661s (speedup 4.83x)
- Hit rate cache: 0.9861, miss 6, byte 4656000
- Diff pixel naive vs cache: 0.0/255 (stessi pixel, solo noise tile)
- Motion medio 5.458, congelati 0
- Saturazione 0.25, gradiente 0.0343
- Gate: PASS

## Come scala nel motore
1. Ricetta layout = hash(strati+parametri quantizzati): 69k ricette esistenti diventano chiavi cache.
2. Dirty-tile: si ricompone solo lo strato cambiato; pose personaggi = tile per posa, non per frame.
3. Budget LRU in byte (dieta RAM): eviction automatica, working set prevedibile.
4. Shot successivi stessa arena: costo marginale = sola ricomposizione.

## Gap onesto
Proof 2.5D a tile dipinte: sostituisce il costo GPU di re-render per
ambienti/pubblico/pose ripetute, non crea sculpt/acting film-3D nuovi.
Tile nuove (pose, ambienti) vanno comunque generate una volta (hero/PC).
