# OperatoreAAA7 — Animazioni AAA dentro AION

Integrazione dei meccanismi di animazione AAA (repo AAA citati da Mirko:
texture/animazioni/modelli 3D/terreno procedurale/motore personalizzato),
ricostruiti originalmente, nessun codice copiato. Riferimenti solo per
ruolo/licenza: Godot AnimationTree/BlendSpace (MIT), ozz-animation (MIT),
ACL compression (MIT); concetti motion matching / inertialization.

## Modulo `animazioni_aaa.py` (stdlib + numpy, deterministico)

- Clip keyframe + easing, blend tree pesato, state machine sui beat di regia
  (idle → crouch anticipazione → lunge/morso → roar → victory;
  rivale idle → recoil → chest-beat)
- Inertialization delle transizioni (offset a molla smorzata)
- Curve filter zero-phase in baking (avanti/indietro, niente lag)
- Motion matching: database 900 frame, feature velocità root/facing/piedi/
  crouch/mascella, query nearest pesata
- Foot lock anti-slide, root motion warping sul bersaglio
- Layer additivi: respiro, blink, secondary spring criniera/cravatta
- Compressione pose quantizzata + delta + zlib con errore misurato

## Proof misurata (3 s, 72 frame nativi 24 fps, 540×960, audio −14,2 LUFS)

- Slide piede piantato: naive lineare **1,389 m** → AAA foot lock **0,0 m**
- Jerk root: naive 604,8 → AAA **430,2** (−29%); jerk mascella 516,0 → **313,7** (−39%)
- Compressione pose: 6.912 B → **1.155 B (5,98×)**, errore max 0,00025
- Root warp: errore residuo 0,0 m; costo motion matching medio 1,696
- Frozen 0, motion diff media ~5,4
- Pixel vs benchmark Mecha Cat (sat 0,337 / dettaglio 0,0562 / contrasto 0,155):
  saturazione 0,509, dettaglio 0,032 (sopra soglia monitor 0,025, sotto benchmark
  pieno 0,0562), contrasto 0,174 → gate pixel monitor PASS
- Invarianti: Aion sx 2,6 m, 1 dente oro, cravatta oro; rivale dx 4,2 m,
  scala 1,615, solo occhio destro anatomico rosso, sinistro cicatrice;
  esattamente 1 megalodonte; niente testo in scena

## Iterazioni oneste

1. Crossfade tra beat: jerk AAA 1.358 peggiore del naive (lag + recupero) →
   rimosso, le clip sono già continue agli estremi.
2. Dettaglio 0,0198 sotto soglia → micro-dettaglio materiali in scena;
   prima taratura troppo rumorosa a vista, ridotta e rimisurata.
3. Curve filter zero-phase aggiunto in baking: jerk sotto naive con
   deviazione max ~0,11 m; foot lock ri-ancorato e riverificato dopo il filtro.

## Gap onesto

Monitor film-3D resta **FAIL**: sistema di animazione vero e misurato, ma
proof stilizzata 2.5D — niente sculpt/skinning/strand veri, personaggi
schematici, dettaglio sotto benchmark pieno. Livello animazione resta
55,1/100 finché forme/acting < 85 e la proof unica fusa non sale.
Prossimo: stessi clip/blend/motion-matching sul rig GLB v004 in
Godot/Blender (AnimationTree + SkeletonIK foot lock), database motion
matching dai beat arena reali, compressione ACL sulle curve bone.

Nel merge raggruppato con approvazione Mirko: modulo + proof + gate +
report, PNG/MP4/frame fuori repo. Zero spend, niente carta, nessun merge.
