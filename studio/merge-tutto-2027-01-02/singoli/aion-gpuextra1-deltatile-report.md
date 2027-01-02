# CampoGPUExtra1 — DeltaTile Semantic Reuse (DTSR)

Invenzione anti-GPU per AION, zero spend, nessun merge.

## Idea
Una GPU ri-shadera ogni pixel a ogni frame. Un cartoon no: cielo, vulcano,
tribune, fossato e piattaforma sono quasi statici, si muovono solo i
personaggi. DTSR divide la scena in layer semantici:

1. **Layer statico costoso** (noise per-pixel, crepe lava, pubblico, onde):
   calcolato **una volta** e cachato.
2. **Tile sporchi**: a ogni frame le bounding box semantiche dei personaggi
   (dal rig), della pinna megalodonte e dei VFX marcano i tile 30×30 da
   ricalcolare; tutto il resto viene riusato dalla cache.
3. **Invalidazioni intelligenti** (da portare nel motore vero): camera ferma
   o push-in lento = cache valida con warp; lava/pubblico animati = loop
   cachati a basso fps per layer; cambio shot = nuova cache.

## Misura (36 frame, 270×480, CPU VM sotto contesa)
- Baseline full-frame shading ogni frame: **21,42 s**
- DTSR (statico da cache + tile sporchi): **1,61 s**
- **Speedup 13,28×**, MAE vs baseline **0,0** (resa identica, pixel-exact)
- Tile ricalcolati: 50,6/144 medi = **35,1%** → **64,9% pixel risparmiati**
- Saturazione 0,552, motion medio 0,993, **0 frame congelati**
- Invarianti: Aion sx 1 dente oro, rivale dx scala 1,618, solo occhio
  destro rosso, esattamente 1 megalodonte. **Gate PASS.**

## Onestà / limiti
- Lo speedup è contro lo shading CPU full-frame ingenuo, **non contro una
  GPU vera**: è la prova che il motore può evitare il lavoro, non che la
  CPU batte la GPU a parità di lavoro.
- Proof schematica 2D: personaggi primitivi, niente acting/sculpt.
  Non è un salto film-3D e non va presentata come tale al Monitor.
- Tempi assoluti gonfiati dalla contesa VM; il rapporto è misurato in
  sequenza nelle stesse condizioni.
- Nel motore vero il guadagno dipende dalla quota statica dello shot:
  two-shot arena ~65% risparmiato, close-up faccia molto meno.

## Prossimo passo nel motore
Applicare DTSR ai frame GLB veri: plate arena cachata per shot, maschere
alpha personaggi dal rig come sorgente tile sporchi, layer parallasse
cachati separati per profondità, loop lava/pubblico a 6–8 fps riusati.
Combinabile con cache pattern/layout e LightVault degli altri GPUAlt.
