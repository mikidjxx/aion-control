# MotoreMigliore3 — AION Engine Governor

## Diagnosi
Il motore non e' lento per mancanza di tool: e' lento perche' applica lavoro costoso
uniforme ovunque (64 strati per-pixel su tutto il frame), senza budget per importanza,
senza compilazione, senza backpressure quando la VM e' contesa, con duplicati e
proof deboli che arrivano a Mirko. Piu' agenti sullo stesso collo di bottiglia
peggiorano la contesa CPU/RAM.

## Soluzione (un governatore deterministico dentro AION, zero spend, nessuna carta)
1. **Budget precisione 64 strati per importanza**: volti 19, mani 13, personaggi 11,
   VFX 10, arena 5, pubblico 4, cielo/fondo 2 (totale 64). Precisione dove si guarda.
2. **Compilazione LUT**: la catena 64 micro-strati tonali viene compilata una volta
   in LUT 4096 livelli; a runtime e' una lookup, non 64 passaggi float per pixel.
3. **Dirty tiles semantici + cache LRU a budget byte**: ricalcola solo tile cambiati
   o importanti; RAM guard con tetto esplicito.
4. **Backpressure**: load alto -> solo hero, volume rimandato; disco quasi pieno -> hold.
   Mai abbassare la qualita' hero per fare volume.
5. **Gate fail-closed** pixel + asse debole nominato; FAIL rigenera solo il segmento.
6. **Regole dure in codice**: niente carta/spesa, niente YouTube diretto, EverX evitato,
   anti-duplicato per hash, merge raggruppati con approvazione Mirko.

## Proof misurata (22 frame reali arena 270x480, VM contesa)
- Baseline 64 strati/pixel: 64,20 s. Governor LUT+dirty: 8,60 s. **Speedup 7,47x**.
- Qualita' vs baseline: **PSNR 47,05 dB** (quasi identica).
- Tile ricalcolati 95,6% su questa proof molto mossa: il guadagno qui viene quasi
  tutto dalla LUT; i dirty tiles rendono di piu' su shot con fondo statico.
- Motion 11,45, **frozen 0**. Metriche: saturazione 0,567, dettaglio 0,0316,
  contrasto 0,208, clipping 0,062. **Gate pixel PASS**.
- Decisioni governatore verificate: hero run, volume defer sotto contesa,
  carta blocked, YouTube diretto blocked, duplicato bloccato.

## Gap onesto
Questo fa funzionare meglio il motore (velocita', ordine, niente sprechi), non crea
sculpt/acting film-3D: dettaglio 0,0316 resta sotto benchmark Mecha Cat 0,0562 e il
monitor semantico resta FAIL finche' le plate sono mesh primitive. Il budget liberato
va reinvestito in sculpt/strand/hero, non in piu' volume debole.
Prossimo passo: agganciare il Governor alla coda reale engine-live e a TileReuse/
LightVault/Temporal Vault, nel merge raggruppato con approvazione Mirko
(modulo + gate + report; PNG/MP4 fuori repo).
