# DisneyReplica8 — Mari + Photoshop replicati gratis dentro AION

Codice originale AION (`mari_photoshop_aion.py`, solo numpy BSD + Pillow HPND):
nessun codice/UI/asset proprietario, nessuna carta, zero spend, nessun merge.

## Photoshop-like
- Stack non distruttivo 8 livelli float32: adjustment curves/levels/hue-sat
  (maschera color-range teal, copertura 33,1%)/color-balance, pennello glow
  screen, pennello braci add, vignetta multiply con maschera, smart filter
  unsharp; blend normal/multiply/screen/overlay/softlight/add, opacità,
  maschere, selezione ellisse/color-range con feather, clone stamp, heal patch.
- Su frame arena reale v008: saturazione 0,326→0,471 (benchmark Mecha Cat
  0,337), dettaglio gradiente 0,0047→0,0072, contrasto 0,110→0,130
  (benchmark 0,155). Blend unit-check esatto, spegnere un livello cambia
  l'output (diff 0,0114): non distruttivo provato.

## Mari-like
- Pittura multi-canale albedo/roughness/bump/metalness su tile UDIM
  1001 (Aion: grigio-blu, ciocche oro criniera) e 1002 (rivale: pelo carbone,
  petto tan), pennelli con falloff per canale.
- Projection painting camera→UV (dente oro + occhio rosso, copertura UV
  1,59%), bleed/padding anti-seam +7,9% texel, bake curvature (std 0,044)
  e AO da height, triplanar nel modulo.
- Sfera texturizzata: saturazione 0,151→0,672, dettaglio 0,0029→0,0043.

## Gate
PASS (dettaglio su, blend esatto, projection>1%, bleed>2%, non distruttivo).
Video reveal 2s 360×640 24fps da 24 frame nativi 12fps duplicati dichiarati.

## Gap onesto
Replica dei meccanismi utili 2D/UV su CPU, non Mari/Photoshop veri: niente
sculpt/rig/acting nuovi, mesh primitive restano, monitor film-3D FAIL.
Prossimo: agganciare canali UDIM ai GLB v004 e stack livelli alla pipeline
finishing 64 strati, nel merge raggruppato con approvazione Mirko
(modulo + proof + gate + report; PNG/MP4 fuori repo).
