# DettagliGrafica2 — dettagli e grafica amplificati

Pipeline originale CPU su frame v009 shapekey/dettaglio, zero spend, nessun merge, nessun sotto-agente.

## Cosa aggiunge
- Piramide dettaglio 4 scale (Laplacian boost protetto sulle alte luci).
- Microtexture fbm deterministica mascherata per classe materiale (forte su pelo/criniera/lava saturi, debole sul cielo scuro) + strie anisotrope sulle zone calde oro/pelo.
- AO cavity/crest: scurisce le valli locali, schiarisce le creste.
- Rim direzionale dai bordi: oro a sinistra, rosso-viola a destra.
- Grade: rolloff alte luci, split-tone ombre viola / luci oro, vibrance selettiva, freno ciano Aion.
- Sweep luce calda animato, vignetta profondità, 42 braci salenti.

## Gate misurato (media 12 frame nativi 216×384)
| metrica | prima | dopo | benchmark Mecha Cat |
|---|---|---|---|
| saturazione | 0,419 | 0,477 | 0,337 |
| dettaglio gradiente | 0,0351 | 0,0550 | 0,0562 |
| contrasto | 0,165 | 0,200 | 0,155 |
| clipping alte | 0% | 3,64% | soglia ≤8% |

Gate pixel PASS (dettaglio ≥0,040 soglia monitor, saturazione ≥0,30, contrasto ≥0,14, clipping ≤8%, frozen 0).
Video: 12 frame nativi 12fps pingpong, output 540×960 24fps, upscale lanczos e duplicazione dichiarati, 1,83s, motion medio 9,87, 0 congelati, ffprobe verificato 44 frame.

Errori corretti iterando: prima versione dettaglio 0,062 ma clipping 4,9% e braci a quadrati visibili → guadagni ridotti, braci 90→42 puntiformi; frozen 1 al turnaround pingpong → sequenza senza frame duplicato.

## Gap onesto
Monitor semantico film-3D resta FAIL: è amplificazione dettagli/grafica in post su mesh primitive v009, non sculpt/acting nuovi; occhio rosso resta una macchia glow, criniera a blocchi, fondale grafico. Dettaglio pixel vicino al benchmark non equivale a qualità film-3D. Prossimo passo: applicare microtexture/rim/AO in scena Godot/Blender su sculpt/strand veri. Nel merge raggruppato con approvazione Mirko: script + gate + report, proof fuori repo.
