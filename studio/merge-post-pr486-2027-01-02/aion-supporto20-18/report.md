# Supporto20-18 — supportare le attività, finire prima e meglio

Modulo originale sola stdlib (`supporto20_18.py`), nessun sotto-agente,
zero spend, niente carta, nessun merge.

## Come aiuta (invece di duplicare)
- **Percorso critico DAG**: parte prima ciò che sblocca il resto
  (lunghezza cammino a valle + priorità 64 strati pesata sul gap asse:
  forme 45, ambienti 48, acting 52 prima di colori 74).
- **Onde anti-contesa**: max 1 job pesante, max 4 task, RAM ≤ 5.200 MB
  con riserva chat — niente OOM, chat reattiva.
- **Help-pack per asse debole**: helper nominato + consiglio concreto già
  provato in AION (sculpt/strand mai subdivision mergiate, shapekey +
  margini ≥24px, dettaglio in scena ≥0,040→0,056, audio −14 LUFS…),
  invarianti arena e soglie Mecha Cat in ogni pack; task debole soccorsa
  −25% costo, mai redo intero.
- **Dedup fingerprint**: duplicato = cache/helper, mai lavoro rifatto.
- **Regole dure fail-closed**: niente carta/spesa, YouTube diretto in
  pausa, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
- **Gate proxy presto** al 5% del costo; retry solo segmento bocciato
  max 3, poi escalation Mirko. Merge raggruppati ~5 task = 1 approvazione.

## Proof misurata (modello dichiarato, VM 4 vCPU / 7,8 GiB)
Backlog 85 task campi reali AION (72 valide + 8 duplicati + 5 trappole):
- pianificate **72 in 31 onde**, duplicati cache **8**, vietate bloccate **5/5**
- help-pack **72/72**, dipendenze rispettate, piano deterministico
- RAM max onda **5.200 MB** (budget), max 1 pesante/onda
- tempo modello: naive seriale FIFO senza aiuto **2.668 min** →
  onde+help **1.314,7 min**, **speedup modello 2,03×**
- gruppi merge: 15 approvazioni invece di 72
- **gate PASS 8/8** (`gate.json`)

## Gap onesto
Supporto/pipeline: ordina, soccorre e decongestiona le attività, non crea
sculpt/acting. Livello animazione resta **55,1/100**, monitor film-3D
**FAIL** finché forme/acting < 85. Speedup da modello dichiarato
(naive seriale vs onde parallele), da rimisurare su coda reale.
Prossimo: agganciare `pianifica()`/`help_pack()` alla coda dell'agente
indipendente AION Core e sezione `#gestione`. Nel merge raggruppato con
approvazione Mirko: modulo + proof + gate + report, PNG/piano fuori repo.
