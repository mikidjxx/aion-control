# GPUReplace1 — sostituire GPU con architettura CPU AION

## Idea
Non imitare una GPU pixel per pixel: **evitare il lavoro**. Plate arena costosa calcolata una volta, dirty tiles semantici solo dove personaggi/VFX cambiano, accumulo temporale leggero anti-flicker e precisione colore a **64 micro-strati** in float32.

## Misure proof
- Baseline shading completo: **44.90s** per 36 frame 270x480
- GPUReplace1 CPU: **4.28s**, speedup **10.49x**
- Dirty tile ratio: **42.9%**, pixel risparmiati **57.1%**
- Qualità vs baseline: MAE **0.227**, PSNR **43.74 dB**
- Saturazione **0.581**, dettaglio **0.0505**, contrasto **0.146**, motion **1.475**, frozen **0**
- Gate architettura: **PASS**

## Perché può dare risultati migliori della GPU ingenua
La GPU ricalcola tutto; AION riusa plate, pose, pattern e storia temporale, quindi spende CPU solo su volti, mani, VFX e tile cambiati. Il budget risparmiato va reinvestito in sculpt, shell fur, acting e 64 micro-strati, non in pixel statici ripetuti.

## Gap onesto
Proof stilizzata 2.5D: sostituisce costo/volume GPU, non crea sculpt/acting film-3D. Monitor semantico Mecha Cat resta FAIL finché plate/pose non sono GLB sculpt/strand o hero. Prossimo passo: agganciare a plate arena v008, pose cache rig, LightVault, TileReuse e Temporal Vault in un unico router 64 strati.
