# Ottimizzazione1/50 — tutto verso qualità ≥ 66,4

Livello attuale misurato (barra fusione): **58,6/100**. Target Mirko: **66,4**.
Gap: 7,8 punti. Monitor film-3D resta **FAIL** (forme 45, acting 52 < 85):
66,4 è una tappa intermedia, non il benchmark Mecha Cat (100).

## Cosa ho ottimizzato e misurato
- **Stack 64 micro-strati compilato in LUT 4096**: speedup misurato ×593
  contro baseline naive 64 pass float per-pixel (baseline lenta, VM contesa:
  il numero va rimisurato a macchina libera, il vantaggio LUT resta strutturale).
- **Grade adattivo su frame fusione f009**: dettaglio 0,0396 → **0,0521**
  (benchmark 0,0562, 93%), contrasto 0,1653 → **0,1862** (sopra benchmark
  0,155), saturazione 0,4216 (sopra benchmark 0,337), clipping 7,41% < 8%.
- **Audit reale**: 278 cartelle agente, 172 complete gate+report+prima/dopo,
  27 gruppi stem duplicati da deduplicare prima dei merge.

## Piano assi per 66,4 (guadagno pesato +8,66 → proiettato 67,26)
Forme 45→57 (peso .22), Acting 52→62 (.18), Ambienti 56→66 (.15),
Movimenti 64→70 (.15), Shader 68→74 (.15), Suoni/VFX 62→70 (.08),
Colori 76→80 (.07). Il livello sale **solo** quando ogni guadagno è provato
da proof fusa con gate Monitor reale: la proiezione non è qualità misurata.

## Gate
PASS 6/6 (dettaglio migliora, saturazione/contrasto sopra benchmark,
clipping <8%, LUT più veloce, piano ≥66,4). Zero spend, niente carta,
nessun merge: file leggeri nel merge raggruppato con approvazione Mirko,
PNG fuori repo.

## Gap onesto
Post-processing su frame esistente: non crea sculpt/acting. I colli veri
restano forme e acting; senza quelli 66,4 non si raggiunge davvero.
