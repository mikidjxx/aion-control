# Supporto20-16 — supporta le attività, finire prima e meglio

Modulo originale sola stdlib (`supporto20_16.py`), nessun sotto-agente, zero spend, niente carta, nessun merge.

## Come aiuta
- Dedup fingerprint: il duplicato non viene rifatto.
- Regole dure fail-closed: carta/spesa, YouTube diretto, EverX, MiniMax/Hunyuan UE, Kaggle pubblicabile bloccati prima di consumare CPU.
- Help-pack per asse debole con aiuto concreto (forme 45 sculpt/strand mai subdivision mergiate=OOM; ambienti 48 profondità 1/Z; acting 52 shapekey/margini ≥24px; shader materiali in scena; audio −14 LUFS), invarianti arena e benchmark Mecha Cat in ogni pack.
- Priorità 64 strati (regola Mirko, somma 64) pesata sul gap verso 85: i colli di bottiglia partono prima.
- Onde anti-contesa: max 1 job pesante, RAM ≤5.200 MB con riserva chat, merge raggruppati ~5 task = 1 approvazione Mirko.

## Proof misurata (modello dichiarato VM 4 vCPU/7,8 GiB)
Backlog 85 task campi reali (72 valide + 8 duplicati + 5 trappole): pianificate 72 in 28 onde, duplicati rimossi 8, vietate bloccate 5/5, RAM max onda 1.950 MB contro 40.500 MB richiesti naive (OOM evitato), pesanti max/onda 1, help-pack 72/72, 15 gruppi merge, piano deterministico. Speedup modello 8,28× è gonfiato dal baseline tutto-insieme con thrash: da rimisurare su coda reale, non è una misura su agenti veri.

## Gap onesto
Supporto/processo: ordina, soccorre e decongestiona le attività, non crea sculpt/acting. Livello animazione resta 55,1/100, monitor film-3D FAIL finché forme/acting <85. Prossimo: agganciare `pianifica()` alla coda dell'agente indipendente AION Core e sezione `#gestione`. Nel merge raggruppato con approvazione Mirko: modulo+proof+gate+report, PNG/piano fuori repo.
