# Completamento21-30 — ottimizzazione verso qualità ≥64

Modulo originale sola stdlib (`completamento21_30.py`): seleziona i
completamenti/fusioni dei moduli esistenti col miglior guadagno marginale
pesato (pesi = 64 strati, regola Mirko) per minuto, con colli di
bottiglia obbligatori per primi (forme/ambienti/acting sotto 60 bloccano
i completamenti cosmetici economici), prerequisiti rispettati, dedup
fingerprint, regole dure fail-closed (carta, YouTube diretto, EverX,
Kaggle pubblicabile bloccate), onde anti-contesa max 1 job pesante e
RAM ≤ 5.200 MB, chiusura obbligatoria con gate Monitor + barra rimisurata.

## Proof misurata (modello dichiarato)
- Livello iniziale pesato 55,05 (≈ barra 55,1) → **proiettato 64,61 ≥ 64**
- Assi proiettati: forme 45→62, acting 52→64, ambienti 48→67,
  movimenti 58, shader 62→68, suoni/VFX 55→60, colori 74
- 11 completamenti scelti, 860 minuti modello, 8 onde, RAM max onda
  4.800 MB, pesanti max/onda 1, duplicati rimossi 1, vietate bloccate 4/4
- Piano deterministico (doppia esecuzione identica), gate piano PASS
- Prima iterazione corretta: il greedy puro sceglieva completamenti
  economici e lasciava le forme a 51; aggiunta la priorità colli di
  bottiglia, forme proiettate 62.

## Gap onesto
È un piano di completamento ottimizzato, **non qualità visiva misurata**:
il livello reale resta 55,1/100 e il monitor film-3D resta FAIL finché
la proof unica fusa non rimisura gli assi ai valori del piano
(forme/acting < 85). Guadagni asse e minuti sono stime modello da
verificare a ogni consegna col gate Monitor; se un completamento rende
meno del previsto, il piano va rieseguito con gli assi rimisurati.

Prossimo: eseguire la coda scelta nell'ordine delle onde (fusione proof
unica per prima), rimisurare, poi merge raggruppato con approvazione
Mirko (modulo+proof+gate+report, PNG/piano fuori repo). Zero spend,
niente carta, nessun merge eseguito, nessun sotto-agente.
