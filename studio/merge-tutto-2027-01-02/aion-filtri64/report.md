# AION Filtri64 — 64 micro-strati, non 7

Idea Mirko (2027-01-02): aumentare i filtri a 64 strati invece di ~7,
così la correzione è più precisa. Implementato e misurato sullo stesso
frame arena v008, confronto diretto 7 operazioni forti vs 64 micro-passi.

## Struttura: 8 gruppi × 8 strati = 64
1. WB adattivo micro (medie ricalcolate a ogni strato)
2. Curva tonale S micro + lift neri graduale
3. Vibrance selettiva per 8 bande di tinta (protezione già saturi)
4. Split-tone per 8 zone di luminanza (ombre viola-blu, alte oro)
5. Dettaglio multi-scala moltiplicativo su luminanza (tinta intatta)
6. Denoise/bloom/vignetta micro
7. Highlight rolloff soft-knee su luminanza + recupero ombre in scala
8. Polish: gamma fine, cap saturazione, dither anti-banding, guard clipping

Guard anti-clipping soft-knee a fine di ogni gruppo. Registro completo
dei 64 strati con delta medio in `registro-64-strati.json`.

## Misure (frame v008 beauty_014)
| Metrica | Prima | 7 strati | 64 strati |
|---|---|---|---|
| Delta medio per passo (LSB) | — | 5,51 | **0,66** |
| Delta max per passo (LSB) | — | 11,61 | **3,67** |
| Dettaglio gradiente | 0,0199 | 0,0292 | **0,0305** |
| Clipping alte luci % | 8,95 | 6,54 | **6,15** (≤8 soglia supervisore) |
| Hue shift medio | — | 5,58° | **4,82°** |
| Saturazione | 0,656 | 0,677 | 0,673 |
| Contrasto std | 0,247 | 0,272 | 0,268 |

Video: 12 frame veri 540×960 corretti a 64 strati, frozen 0.
Tempo frame in VM contesa (load ~30): 64 strati ~12,4 s vs 7 strati
~3,6 s — in VM scarica entrambi molto più rapidi; costo ~3,5× per
precisione ~8× più fine per passo.

## Errori corretti iterando
- Prima versione gate FAIL: dettaglio per-canale spostava tinta
  (hue shift 9,4°) e clippava → dettaglio/rolloff/guard passati a
  luminanza moltiplicativa, tinta preservata.
- Scale grandi dettaglio accumulavano delta 15,7 LSB → forza decrescente
  per scala + cap tanh anti-overshoot.
- Saturazione scendeva → vibrance bande rafforzata, cap saturazione
  allentato, rolloff più deciso solo sulle alte luci.

## Gap onesto
Filtri più precisi non trasformano mesh primitive in film-3D (monitor
resta FAIL semantico). Costo CPU ~3,5× la pipeline 7: per episodi lunghi
usare su keyframe/hero o con cache; volume resta a GPUAlt3/PC runner.
Nel merge raggruppato (approvazione Mirko): filtri64.py + proof.py +
gate.json + registro + report; PNG/MP4 fuori repo.
Zero spend, nessuna carta, nessun merge eseguito.
