# OttimizzaAgenti1 — ottimizzazione degli altri agenti

Gate **PASS**, zero spend, nessun merge, nessun sotto-agente.

## Diagnosi
Il motore non e' lento per mancanza di agenti: e' lento per contesa.
Decine di agenti in parallelo su VM 4 vCPU / 7,8 GiB si rubano CPU/RAM,
rifanno duplicati, scoprono i FAIL a render finito e rischiano OOM e chat
bloccata. Aggiungere agenti senza ottimizzatore moltiplica lo spreco.

## Soluzione (modulo `ottimizza_agenti.py`, solo stdlib)
Dedup esatta + quasi-duplicati (il duplicato diventa helper), regole dure
fail-closed (carta, YouTube diretto, EverX, modelli vietati UE, Kaggle
pubblicabile), cache per hash, gate proxy anticipato con asse debole,
punteggio 64 strati (8 famiglie x 8) con priorita' valore/minuto +
percorso critico + aging, admission control (riserva chat 0,8 core +
2,6 GB, max 1 pesante, budget 3,2 core / 5.200 MB), helper pairing sui
colli di bottiglia, merge raggruppati 3 tool / ~5 task, piano deterministico
con hash `8fdc93e317514eba`.

## Proof misurata (backlog 80 task campi reali, simulazione a eventi
discreti calibrata VM: processor sharing, thrash swap x0,35 oltre RAM fisica,
concorrenza naive max 12 agenti)
- Tempo totale: 2065.5 -> **828.5 min**
  (speedup **2.49x**)
- Picco RAM richiesta concorrente: 22836 -> **3594 MB**;
  job a rischio OOM 13 -> **0**
- Duplicati rimossi 7 (CPU sprecata naive
  99.3 min), cache hit 6,
  deboli fermati al proxy 6, bloccati regole
  5, rinviati dipendenza 1
- Helper assegnati ai pesanti: 11
- Violazioni regole 5 -> **0**;
  approvazioni Mirko 80 -> **13**
- Valore qualita' per ora CPU: 1.071 ->
  **1.569**
- Pianificazione 1.000 task in 0.530s, piano deterministico
  (hash identico su doppia pianificazione)

## Gap onesto
Simulazione calibrata, non render: ottimizza ordine, contesa e sprechi degli
altri agenti, non crea sculpt/acting film-3D; monitor semantico resta FAIL
finche' le plate sono mesh primitive. Prossimo passo: agganciare
l'ottimizzatore all'agente indipendente AION Core (coda reale engine-live,
sezione `#gestione`) e far leggere a ogni agente il proprio helper/ruolo dal
piano, nel merge raggruppato con approvazione Mirko: modulo + proof + gate +
report, PNG/JSON fuori repo.
