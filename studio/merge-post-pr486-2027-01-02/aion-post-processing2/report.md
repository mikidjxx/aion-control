# PostProcessing2 — logiche app/software di post integrate in AION

Modulo originale `post_processing2.py` (numpy/Pillow, zero GPU, zero spend,
niente carta). Meccanismi generici delle app di riferimento ricostruiti
originalmente, nessun codice/asset proprietario:

- **Stack non distruttivo a nodi/livelli** (logica Nuke/After Effects/
  Photoshop): 8 famiglie di passate, ognuna disattivabile e con parametri.
- **Color page selettiva** (logica DaVinci): workflow lineare, tonemap
  filmico ACES approx, qualifier per tinta — ciano Aion spostato a
  grigio-blu, oro e rosso occhio rivale protetti/rinforzati.
- **Post-process volume** (logica Unreal/Unity): bloom a soglia con screen
  (lava/dente oro/occhio), atmosfera viola nelle ombre, vignetta,
  aberrazione cromatica radiale.
- **Dettaglio locale multi-scala** (3 raggi) + **finish film**: grana
  deterministica nei mezzitoni, dither anti-banding, limiter morbido
  anti-clipping.
- **64 micro-strati** (regola Mirko): 8 famiglie x 8 passi di
  interpolazione verso il target; passo massimo misurato
  2.69 LSB medi, contro i salti dei filtri grossi.

## Gate misurato (frame arena v009, benchmark Mecha Cat)

| metrica | prima | dopo | benchmark |
|---|---|---|---|
| saturazione | 0.3513 | 0.4617 | 0.337 |
| dettaglio (pre-grana) | 0.0079 | 0.0256 | 0.0562 |
| contrasto | 0.1307 | 0.2126 | 0.155 |
| clipping | 0.61% | 3.91% | <8% |

Gate pixel: **PASS** (controlli in `gate.json`).
Il dettaglio del gate e' misurato **prima** della grana, cosi' la grana
non gonfia la metrica.

## Iterazioni oneste

1. Prima versione: passate applicate 8 volte a 1/8 di forza -> clipping
   83%, saturazione crollata. Bocciata: le passate non lineari non si
   compongono cosi'. Corretta con interpolazione in 8 micro-strati.
2. Taratura sul gate + controllo visivo: prima versione troppo croccante
   (alone, frange, occhio bruciato) -> bloom/aberrazione/grana ridotti,
   qualifier oro ristretto (colpiva l'occhio arancio del rivale),
   dettaglio locale 2.6 con pesi multi-scala piu' gentili sui raggi larghi.

## Gap onesto

Monitor film-3D resta **FAIL**: e' post-processing su mesh primitive,
non crea sculpt/acting/strand. Dettaglio 0.0256 sopra la soglia
monitor ma sotto il benchmark pieno 0.0562. Proof video: push-in
dichiarato sul frame post, non animazione dei personaggi.
Prossimo: agganciare `applica_post()` come passata obbligatoria
pre-consegna del motore (cache per hash parametri 25f75b65a47b6590),
con bloom/atmosfera guidati da depth/AOV veri quando disponibili.
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate +
report, PNG/MP4 fuori repo.
