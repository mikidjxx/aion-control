# Supporto20-15 — finire prima e meglio

Finish-line coach per gli altri agenti AION (obiettivo: livello animazione
55,1/100 → 100 FILM-3D, 120 assurdo automatizzato). Zero spend, niente carta,
nessun merge, nessun sotto-agente.

## Come aiuta a finire prima e meglio
- **Percorso critico**: parte prima ciò che sblocca più lavoro a valle
  (es. moduli → fusione proof unica → merge raggruppato), pesato sul gap
  dell'asse debole (forme 45, ambienti 48, acting 52 prima di colori 74).
- **WIP limit anti-contesa**: max 1 job pesante + 3 leggeri per onda,
  RAM ≤ 5.200 MB con riserva chat (VM 4 vCPU / 7,8 GiB, load osservato >20).
- **Definition of Done prima di partire**: prima/dopo + gate.json + report.md
  + script motore + gap onesto; niente consegne incomplete da rifare.
- **Gate proxy al 5% del costo**: il debole si scopre presto, retry solo
  segmento bocciato (15%) invece di redo intero (60% nel naive).
- **Scope-cut**: a scadenza stretta si taglia il cosmetico a basso valore,
  mai forme/acting/ambienti.
- **Dedup + regole dure fail-closed**: duplicato = cache; bloccate carta/spesa,
  YouTube diretto, EverX, MiniMax/Hunyuan UE, Kaggle pubblicabile.
- **Help-pack per asse debole** con consiglio concreto già provato in AION e
  invarianti arena (Aion sx 2,6m 1 dente oro; rivale dx 4,2m scala 1,615 solo
  occhio destro rosso; 1 megalodonte; niente testo).

## Proof misurata (modello dichiarato, non agenti veri)
Backlog 81 task campi reali AION (68 valide + 8 duplicati + 5 trappole):
- Pianificate 68 in 17 onde, RAM max onda 4.200 MB (naive picco 6.900 MB richiesti)
- Tempo backlog modello: 2.353 → 853 min (speedup modello 2,76×, baseline
  tutto-insieme con contesa: gonfiato, da rimisurare su coda reale)
- Redo naive 294 min → retry solo segmento 98 min; difetti sfuggiti 14 → 0
- Scope-cut a 600 min: 48 task cosmetiche tagliate, colli di bottiglia protetti
- Piano deterministico (doppia pianificazione identica), gate PASS 6/6
- Iterazione onesta: prima versione FAIL (fingerprint troppo grossolano
  scartava 44 task legittime come duplicati), corretta e riverificata.

## Gap onesto
Supporto/processo: ordina, sblocca e fa finire prima gli altri agenti, ma non
crea sculpt/acting; monitor film-3D resta FAIL finché forme/acting < 85 e lo
speedup è da modello calibrato. Prossimo: agganciare `pianifica()`/`help_pack()`
alla coda dell'agente indipendente AION Core e alla sezione `#gestione`,
misurare su backlog reale. Nel merge raggruppato con approvazione Mirko:
modulo + proof + gate + report, PNG/piano fuori repo.
