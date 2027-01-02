# TexturePBR2 — texture PBR tileable originali AION

Zero spend, niente carta, nessun merge, nessun sotto-agente, nessun asset esterno.

## Cosa è stato fatto
Generatore originale (`texture_pbr2.py`, numpy/Pillow) di texture PBR
**tileable esatte**: rumore periodico via FFT (fasi casuali, decadimento 1/f),
quindi i bordi combaciano per costruzione e il campionamento è bilinear con wrap.

6 materiali AION × 7 mappe 256×256 = **42 PNG** in `maps/`:
pelle-squalo, criniera-oro, pelo-gorilla, basalto-arena, lava-emissiva,
acqua-turchese. Canali: albedo, normal (da height periodica), roughness,
AO (da height sfocata con wrap), metallic, emissive (lava), height.
Strie direzionali periodiche per criniera/pelo.

Proof: 6 sfere lookdev con shading diffusivo + speculare GGX semplificato,
F0 metallico colorato, fresnel rim viola, emissive lava; prima = colore
piatto medio, dopo = texture complete (repeat 4,5).

## Gate misurato (540×960)
- Prima: saturazione 0,390 / dettaglio 0,0028 / contrasto 0,187
- Dopo: **saturazione 0,315 / dettaglio 0,0414 / contrasto 0,149**
- Soglie monitor: 0,30 / 0,025 / 0,14 → **gate pixel PASS 3/3**
- Benchmark Mecha Cat: 0,337 / 0,0562 / 0,155 → dettaglio 74% del benchmark,
  saturazione e contrasto vicini ma sotto.
- Seam: rapporto salto bordo/salto interno 0,79–1,04 per materiale
  (nessuna cucitura visibile: il bordo si comporta come l'interno).
- Dettaglio prima→dopo: **×14,8**.

Iterazioni oneste: v1 gate FAIL 3/3 (fondo scuro, sfere piccole), v2 dettaglio
0,0186 FAIL, v3 PASS ma pattern troppo ripetitivo (repeat 9) e fondo rosso
eccessivo → corretto a repeat 4,5 con dettaglio in mappa più fine;
pelo/basalto troppo scuri → palette schiarite e rimisurate.

## Gap onesto
Monitor film-3D resta **FAIL**: lookdev su sfere, non materiali su corpi GLB
sculpt/strand; pattern procedurale ancora leggibile a repeat alto; niente
anisotropia vera per criniera/pelo, niente env map arena. Livello animazione
resta 55,1/100 finché forme/acting < 85.

Prossimo passo: applicare le 42 mappe ai GLB v004 in Godot/Blender (UV reali,
triplanar per arena), mappe 512px per gli hero, anisotropia strand.

Nel merge raggruppato con approvazione Mirko: `texture_pbr2.py` + `gate.json`
+ `report.md`; PNG mappe/proof fuori repo (rigenerabili dal seed).
