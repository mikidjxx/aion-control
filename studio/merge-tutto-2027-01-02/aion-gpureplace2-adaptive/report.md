# GPUReplace2 — Adaptive Analytic Renderer (CPU, zero GPU)

## Idea
Una GPU applica lo shader a **ogni** pixel, anche dove l'immagine è liscia
(cielo, corpi, piattaforma). Il motore AION invece:
1. campiona una griglia grossa step 4 (1/16 dei pixel);
2. misura il gradiente: dove l'immagine cambia davvero (bordi, volti,
   dente oro, occhio rosso, crepe lava, pubblico) segna la zona;
3. ri-campiona a **piena risoluzione solo lì** (~25% dei pixel);
4. ricostruisce le zone lisce per interpolazione bicubica e fonde con
   maschera sfumata anti-seam.

È la versione "importanza visiva" del principio di Mirko: precisione dove
serve, niente lavoro sprecato dove non serve.

## Misure (12 frame 540×960, VM CPU contesa)
- Sample shader: 161.940/frame contro 518.400 pieni → **−68,8%**
- Speedup wall vs ground truth full-frame: **2,29×**
- PSNR vs ground truth: **28,99 dB**, MAE 1,75/255
- Baseline uniforme budget simile (metà risoluzione + upscale): 25,82 dB
  → adaptive **+3,2 dB migliore a parità di budget**
- Baseline quarto risoluzione + upscale: 22,77 dB
- Saturazione 0,544 (benchmark Mecha Cat 0,337), contrasto 0,157 (0,155),
  dettaglio gradiente 0,0113 (benchmark 0,0562: sotto, dichiarato)
- Frozen 0, motion medio 0,00488
- Invarianti: Aion sx 1 dente oro, rivale dx scala 1,615 solo occhio
  destro anatomico rosso, esattamente 1 megalodonte, niente testo

## Iterazioni / errori corretti
- Soglia gradiente 0,012: maschera 69% dei pixel, speedup 1,05× → FAIL,
  tarata a 0,06 senza dilatazione.
- Ricostruzione bilineare esatta misurata peggiore della bicubica
  (29,7 vs 34,8 dB a maschera larga): tenuta bicubica.
- Layout prima/dopo e pinna megalodonte coperta corretti.

## Gap onesto
- La proof dimostra il **renderer**, non la qualità film-3D: scena
  analitica stilizzata, personaggi primitivi, dettaglio sotto benchmark
  Mecha Cat. Monitor semantico resta FAIL.
- Speedup 2,29× è contro shading CPU full-frame ingenuo, non contro una
  GPU vera: il valore è evitare il lavoro, combinabile con TileReuse,
  cache pattern, LightVault e Temporal Vault (moltiplicativi).
- Prossimo passo: maschera di importanza su plate/sprite superiori
  (keyframe Flow, bake Blender, sculpt/strand) + budget 64 strati per
  zona (volti/mani più sample, fondo meno).
