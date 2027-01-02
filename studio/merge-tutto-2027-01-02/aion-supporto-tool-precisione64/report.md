# SupportoTool — precisione filtri a 64 strati

Idea Mirko: aumentare i filtri a **64 strati, non 7**, così diventa più preciso.
Implementato e misurato sullo stesso frame arena v008.

## Come sono divisi i 64 micro-strati
8 gruppi × 8 strati, tutti in float32 senza clipping/quantizzazione intermedia:
1. **1–8** esposizione / white balance micro
2. **9–16** curva toni per 8 bande di luminanza
3. **17–24** saturazione per 8 settori tinta (oro/rosso spinti, ciano Aion frenato ×0,90)
4. **25–32** split-tone per 8 bande (ombre viola-blu, alte luci oro)
5. **33–40** contrasto locale multiscala (8 raggi)
6. **41–48** nitidezza multiscala protetta sui bordi forti (niente aloni)
7. **49–56** pulizia croma edge-aware (luminanza intatta)
8. **57–64** bloom, vignetta, spalle morbide alte/ombre, saturazione/contrasto micro, soft-gamut, dither anti-banding

Baseline di confronto: 7 filtri grossi equivalenti con clipping uint8 a ogni strato.

## Misure (gate PASS)
| Metrica | Prima | 7 strati grossi | **64 micro-strati** |
|---|---|---|---|
| Saturazione | 0,656 | 0,730 | **0,681** |
| Contrasto std | 0,247 | 0,275 | **0,272** |
| Dettaglio gradiente | 0,0199 | 0,0286 | **0,0285** |
| **Clipping totale** | 10,66% | 13,48% | **0,08%** |
| Clipping alte luci | 8,95% | 5,72% | **0,04%** |
| Deriva tinta p90 | — | 12° | **10°** |

Lettura onesta: a parità di dettaglio e quasi parità di contrasto, i 64 strati
**eliminano quasi tutto il clipping** (13,48% → 0,08%) e riducono la deriva
tinta. La saturazione sale meno dei 7 grossi perché non schiaccia i canali:
è precisione, non forza bruta. Dettaglio 0,0285 resta sotto benchmark Mecha
Cat 0,0562: i filtri non inventano geometria/acting, monitor film-3D FAIL.

## Gap / prossimi passi
- Tempo CPU per frame alto in VM contesa (misura non affidabile sotto carico
  parallelo): prima del volume video servono LUT 3D per toni/saturazione
  settori, piramide blur condivisa e maschere a mezza risoluzione.
- Applicare la stessa architettura 64 strati a movimenti (64 micro-curve),
  materiali (64 micro-variazioni) e suoni (64 micro-layer) come supporto
  alle altre tipologie, ognuna con gate prima/dopo.
- Nessun merge senza approvazione Mirko; nel merge raggruppato: modulo
  `precisione64.py` + gate + report, proof fuori repo. Zero spend.
