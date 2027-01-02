# GraficaSup2 — shader, materiali e luci superiori

Base: frame v008 acting/occhio, 12 nativi 360×640. Pipeline originale CPU
leggera, zero spend, nessuna GPU, niente subdiv (regola RAM).

## Tecniche applicate
- Grade filmico selettivo: ombre viola, alte luci calde, S-curve;
  saturazione oro/rosso su, ciano Aion giù verso grigio-blu squalo.
- Micro-dettaglio materiali: normal map bake32 tileate (criniera oro, pelo
  rivale, smoking, pelle squalo, basalto) mascherate per classe colore e
  modulate in luce come bump + rumore multi-scala originale.
- Luci superiori: key calda animata con sweep sx→dx, fill viola nelle
  ombre, rim fresnel direzionale (oro lato Aion, rosso-viola lato rivale),
  SSS wrap caldo nei mezzitoni, speculare sparkle sulle alte luci.
- Bloom emissivo screen a doppio raggio (oro, occhio rosso, lava),
  vignette, grana fine.

## Export motore (integrazione, non solo proof)
- `aion-graficasup2-shader-materiali-luci.gdshader`: shader Godot 4
  toon-PBR originale, rim direzionale per lato mondo, SSS wrap, sheen
  pelo/criniera, micro-normal due scale, saturazione selettiva.
- `aion-graficasup2-shader-materiali-luci-spec.json`: luci (key 3200K,
  fill viola, rim oro/rosso, occhio, lava), materiali Principled Blender
  con mappe bake32, compositing filmic/bloom/grade.
- `aion-graficasup2-shader-materiali-luci.py`: pipeline riusabile su
  qualsiasi frame motore.

## Gate (benchmark Mecha Cat sat 0,337 / grad 0,0562 / contrasto 0,155)
- Prima: sat 0,323, grad 0,0198, contrasto 0,119, ciano 0,0029.
- Dopo: sat 0,464 (138% benchmark), grad 0,0243 (43% benchmark, +23%
  sul prima), contrasto 0,147, ciano 0,0013 (dimezzato), rosso emissivo
  più leggibile. Diff media 5,27, 0 congelati.
- Output 540×960 upscale dichiarato, pingpong luci, 24fps da 12 nativi.

## Gap onesto (monitor FAIL film-3D)
Salto visibile di luce/colore/materiali, ma geometria invariata: mesh
primitive v008 sotto, dettaglio gradiente ancora 43% del benchmark,
sfondo vuoto viola, niente arena/pubblico in questo frame. Il prossimo
salto è applicare .gdshader/spec in scena Godot/Blender su arena v008+
con sculpt/strand, non in post. Nessun merge senza approvazione Mirko.
