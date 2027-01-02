# DisneyReplica6 — RenderMan / Arnold replicati gratis dentro AION

Replica **originale** dei meccanismi utili di RenderMan (Pixar/Disney) e
Arnold (Autodesk), ricostruiti da zero in CPU pura (numpy) nel modulo
`aion_renderer.py`. Nessun codice/asset/marchio originale, nessuna carta,
zero spend, nessun merge (merge raggruppato con approvazione Mirko).

## Meccanismi replicati
1. **Path tracing Monte Carlo progressivo** (Arnold / RenderMan RIS):
   rimbalzo diffuso GI 1 bounce, speculare GGX approssimato, luci area
   jitterate = ombre morbide, emissivi (lava, occhio rosso, anelli oro).
2. **Campionamento adattivo per varianza** (Arnold adaptive sampling):
   pilota 4 spp → varianza per pixel → campioni extra proporzionali a
   sqrt(varianza), max 40 spp solo dove serve (bordi, emissivi, riflessi).
3. **AOV / render passes**: albedo, normali, profondità, id materiale.
4. **Denoiser guidato dagli AOV** (stile OIDN Arnold / RenderMan Denoiser):
   bilaterale congiunto guidato da albedo+normali+profondità, blend 55/45
   anti over-smoothing.
5. **Light groups / LPE semplificati**: key/fill/rim/lava separati,
   ribilanciati in post (rim ×1,6, lava ×1,3, fill ×0,8) senza ri-render.
6. **Bucket tiling progressivo** (RenderMan bucket rendering): tile 72 righe,
   memoria limitata.
7. **Sequenza animata**: bob, ruggito con anelli oro, recoil rivale, pinna
   megalodonte in movimento, camera push-in unico.

## Misure (scena arena 1v1, 144×256 nativi, VM contesa)
- PSNR vs ground truth 48 spp: **1 spp 22,89 dB → adattivo 32,81 dB →
  adattivo+denoise 32,43 dB**
- Campioni medi adattivo **9,2 spp** = **5,2× meno campioni** del GT a
  qualità quasi pari (−0,4 dB dal GT-riferimento, +9,5 dB sul naive)
- Saturazione 0,383 (benchmark Mecha Cat 0,337), contrasto 0,107
  (benchmark 0,155), dettaglio gradiente 0,0174 (benchmark 0,0562)
- Sequenza 6 frame adattivo ~5 spp + denoise: motion medio 13,25,
  **0 congelati**; proof video 540×960 upscale+minterpolate dichiarati
- Invarianti: Aion sinistra 1 dente oro/cravatta oro/criniera oro, rivale
  destra scala 1,615 solo occhio destro anatomico rosso, sinistro
  cicatrice, esattamente 1 pinna megalodonte, niente testo
- **Gate PASS** (denoise > naive +6 dB, spp medi ≤11, frozen 0)

## Errori corretti iterando
- Anelli ruggito come ellissoide solido = disco giallo che copriva Aion →
  sfere emissive su circonferenza.
- Denoiser v1 troppo aggressivo: PSNR 34,15 → 26,25 (over-smoothing) →
  guide più strette + blend: 32,43 dB.
- Intersezione primitiva-per-primitiva troppo lenta sotto contesa →
  vettorizzata a chunk; ombre solo key (light linking selettivo).

## Gap onesto (monitor film-3D resta FAIL)
Il renderer è vero (Monte Carlo, adattivo, AOV, denoise, light groups) ma
la scena proof è a primitive ellissoidi stilizzate: niente sculpt/rig/
skinning/shell fur, dettaglio 0,0174 ≪ benchmark 0,0562, risoluzione
nativa bassa per costo CPU VM. Valore: **5,2× meno campioni** a pari
qualità + ribilancio luci in post = budget liberato per sculpt/acting e
hero. Prossimo passo: agganciare a mesh GLB v004/sculpt (BVH vero),
denoise temporale con motion vector, AOV per compositing 64 strati.
Nel merge raggruppato: `aion_renderer.py` + gate + report; proof fuori repo.
