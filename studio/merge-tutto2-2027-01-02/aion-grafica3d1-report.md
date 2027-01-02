# Grafica3D1 — raymarcher SDF organico dentro AION

Intensificazione grafica 3D con tecnica nuova per il motore: personaggi e arena
non sono più mesh primitive composte né plate 2.5D, ma **forme SDF a
smooth-min** (metaball scolpite) renderizzate da un raymarcher CPU originale
in C/OpenMP, zero GPU, zero asset esterni, zero spend.

## Cosa c'è dentro
- Anatomia scolpita: cranio/muso affusolato/guance/arcate Aion, cresta/brow/
  muso prognato rivale, torso/petto/spalle/braccia/pugni con nocche, mani
  grandi con artigli, criniera a ciocche coniche, ciocche pelo spalle.
- Shading filmico: ombre morbide SDF, AO, bump noise procedurale, strie
  anisotrope pelo/criniera, rim fresnel oro (Aion) / rosso-viola (rivale),
  SSS finta pelle/pelo, speculare, glow lava dal basso, nebbia atmosferica,
  aurora, luna, stelle, tonemap filmico, vignetta, grade + braci in post.
- Animazione: ruggito Aion (mascella, crouch, braccio alzato, criniera flare),
  chest-beat rivale alternato, occhio rosso pulsante, pubblico che salta,
  megalodonte che nuota, push-in unico, audio synth ruggito/thump loudnorm -14 LUFS.

## Gate misurato (540x960)
- Prima flat (niente ombre/AO/bump/rim/grade): saturazione 0,298,
  dettaglio gradiente 0,0061, contrasto 0,091.
- Dopo full: saturazione **0,378** (benchmark Mecha Cat 0,337 PASS),
  dettaglio 0,0108 (benchmark 0,0562 **FAIL**), contrasto 0,112
  (benchmark 0,155 **FAIL**).
- 12 frame nativi 240x427 @9fps CPU contesa, output 540x960 24fps
  minterpolate dichiarato, 1,125s, motion medio 14,25, **0 congelati**.
- Invarianti: Aion sinistra 2,6m 1 dente oro cravatta oro via ciano,
  rivale destra 4,2m scala 1,615 solo occhio destro anatomico rosso,
  sinistro cicatrice, esattamente 1 megalodonte, niente testo.

## Gap onesto
Salto vero di forme/materiali/luci rispetto alle primitive, ma monitor
film-3D resta FAIL: dettaglio gradiente basso (shading morbido + upscale
da 240px), contrasto sotto benchmark, criniera ancora "sole" stilizzata,
acting facciale limitato, niente strand veri. Prossimo: render 540px
nativo su PC Mirko/WebGPU o VM scarica (qui ~5s CPU/frame a 270px,
ma 35-55s wall per contesa agenti), dettaglio micro-superficie più fine,
criniera a ciocche cadenti raggruppate.

Nel merge raggruppato con approvazione Mirko: `sdf3d.c` + `post_gate.py`
+ gate + report; frame/video fuori repo.
