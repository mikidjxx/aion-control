# Supporto Grafica — filtri a 64 strati

Gate **PASS**. Stessa correzione totale, 7 vs 64 micro-bande tonali sovrapposte, accumulo float32, dither Bayer finale.

- Errore curva max: 7 strati 0.009916 → 64 strati 0.00024
- Salto derivata (banding): 0.0564 → 0.017
- Dettaglio gradiente: 0.01233 → 0.01226
- Saturazione: 0.583 → 0.586; clipping 1.039% → 1.055%
- Tempo CPU frame 540x960: 7 strati 2.71s, 64 strati 1.883s

Regola motore: 64 strati per precisione, non per forza. Ogni strato corregge una micro-banda (luce, colore, split-tone) con peso triangolare normalizzato; dettaglio locale separato e dosato. Gap onesto: proof su frame 2.5D, non film-3D; prossimo passo stack in scena e coerenza temporale su clip.
