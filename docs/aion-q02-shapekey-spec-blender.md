# Spec shape-key Blender da curve q02 (Agente 4 ciclo 2)

Sorgente: `aion-q02-facial-acting.py` KEYS, proof 60fps 8s.
Target rig q09: morph esistenti `blink, grin_gold_tooth, jaw_giant, muscle_bulge, roar_open, squash`.
Da creare: `brow_angry_V_L/R, brow_raise_L/R, brow_down_L/R, eyelid_angry_L/R, mane_flare`.
Dizzy spirale = texture/rotazione occhio, non morph. Eye-look/head = bone, non shape key.

| t | frame60 | browV | eyelid | jaw | roar | grin | mane | squash |
|---|---|---|---|---|---|---|---|---|
| 0.0 | 1 | 0.118 | 0.0 | 0.02 | 0.0 | 0.35 | 0.0 | 0.0 |
| 1.4 | 85 | 0.118 | 0.0 | 0.02 | 0.0 | 0.35 | 0.0 | 0.0 |
| 2.0 | 121 | 0.765 | 0.28 | 0.1 | 0.0 | 0.05 | 0.188 | 0.03 |
| 2.8 | 169 | 0.882 | 0.35 | 0.14 | 0.0 | 0.0 | 0.313 | 0.04 |
| 3.3 | 199 | 1.0 | 0.45 | 1.0 | 1.0 | 0.0 | 1.0 | -0.05 |
| 4.4 | 265 | 0.882 | 0.4 | 0.85 | 0.727 | 0.0 | 0.75 | -0.02 |
| 5.0 | 301 | 0.0 | 0.1 | 0.35 | 0.0 | 0.1 | 0.0 | 0.02 |
| 6.0 | 361 | 0.0 | 0.1 | 0.3 | 0.0 | 0.15 | 0.0 | 0.01 |
| 6.6 | 397 | 0.0 | 0.0 | 0.25 | 0.0 | 1.0 | 0.5 | -0.04 |
| 8.0 | 481 | 0.0 | 0.0 | 0.18 | 0.0 | 1.0 | 0.25 | -0.01 |

Interpolazione BEZIER auto-clamped; blink eventi separati (vedi JSON), mai durante ruggito.
Gap: q09 senza skinning e senza canali morph animati — applicare su .blend sorgente, riverificare nomi v002.
