# PaletteColori1 — palette colori dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Cosa è stato integrato
Modulo originale `palette_colori.py` (sola stdlib):
- **1.152 palette generate e tutte uniche**: 24 tinte base × 8 armonie
  (complementare, analoga, triadica, split, tetradica, monocromatica,
  caldo/freddo, neon notte) × 6 mood (notte, giorno, tramonto, tempesta,
  fiesta, horror).
- Ogni palette ha **8 ruoli scena**: fondo, ambiente, superficie,
  protagonista, accento, pericolo, luce, testo — così si applica diretta
  a shot/episodi senza rimappare a mano.
- **Contrasto WCAG misurato**: 1.152/1.152 palette con testo su fondo
  ≥ 4,5 (AA leggibile), calcolato da luminanza relativa vera.
- **6 palette canoniche AION** pronte: arena_vulcano (viola/oro/turchese/
  lava, protagonista grigio-blu via ciano), orbit_pianeta, racing_giorno,
  horror_ombra, caramella, deserto_tramonto.
- Export `palette.json` (canoniche + campione catalogo) e `palette.css`
  (variabili CSS per sito/runner).

## Proof misurata
Stessa scena arena prima grigia piatta → dopo palette arena_vulcano:
- Saturazione 0,142 → **0,677** (benchmark Mecha Cat 0,337)
- Contrasto 0,097 → **0,178** (benchmark 0,155)
- Dettaglio 0,0008 → 0,0704 **con grana in scena dichiarata**; pre-grana
  0,0039: la palette da sola non crea dettaglio, serve sculpt/texture.
- Video 2,0s 540×960 24fps (12 nativi duplicazione dichiarata), ciclo
  transizione tra le 6 palette canoniche, audio loudnorm −14 LUFS.
- Invarianti: Aion sinistra 1 dente oro cravatta oro, rivale destra scala
  1,615 solo occhio destro anatomico rosso + cicatrice, 1 megalodonte,
  niente testo in scena (etichette solo nella striscia swatch del
  prima/dopo, fuori dalla scena).

## Gap onesto
Monitor film-3D resta **FAIL**: scena schematica piatta, niente
sculpt/skinning/strand/acting; livello animazione resta 55,1/100.
Le palette sono pronte da applicare a plate sculpt/GLB v004 e al color
script per episodio (una palette per pianeta Orbit / mood arena).

## Merge raggruppato (con approvazione Mirko)
Modulo + proof + gate + report + palette.json/css; PNG/MP4 fuori repo.
