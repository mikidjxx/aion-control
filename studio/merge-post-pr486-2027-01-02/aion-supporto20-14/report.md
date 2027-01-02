# Supporto20-14 — finire prima e meglio

Supporto alle attivita' degli altri agenti: percorso critico sugli assi deboli
(forme 45, ambienti 48, acting 52), limite WIP anti-contesa, gate proxy al 5%
del costo, help-pack per asse debole con Definition of Done unica, dedup,
regole dure fail-closed, merge raggruppati ~5 task = 1 approvazione Mirko.

## Proof (modello dichiarato, VM 4 vCPU/7,8 GiB)
- Backlog 83 task campi reali + 8 duplicati + 5 trappole:
  pianificate 70, duplicati cache 8,
  vietate bloccate 5/5, onde 22.
- RAM max onda 5200 MB entro budget 5200
  (naive 111000 MB richiesti = thrash/OOM), pesanti max/onda
  1.
- Tempo modello 10522.0 -> 1869 min (speedup 5.63x,
  baseline tutto-insieme con thrash swap: da rimisurare su coda reale).
- Help-pack 70/70, approvazioni 83 ->
  14 gruppi merge, piano deterministico.
- Gate: PASS.

## Gap onesto
Supporto/processo: ordina, soccorre e decongestiona le attivita', non crea
sculpt/acting. Livello animazione resta 55,1/100, monitor film-3D FAIL finche'
forme/acting < 85. Prossimo: agganciare `pianifica()`/`help_pack()` alla coda
dell'agente indipendente AION Core e alla sezione `#gestione`, misurare su
backlog reale. Nel merge raggruppato con approvazione Mirko:
modulo + proof + gate + report, PNG/piano fuori repo.
