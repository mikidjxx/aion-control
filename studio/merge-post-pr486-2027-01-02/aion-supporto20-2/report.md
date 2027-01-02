# Supporto20-2 — supporto attività, finire prima e meglio

Gate PASS, zero spend, niente carta, nessun merge, nessun sotto-agente.

Modulo originale sola stdlib (`supporto20_2.py`) che aiuta gli agenti esistenti invece di duplicarli:
- Priorità collo di bottiglia: gap asse × peso 64 strati (regola Mirko, somma 64) / costo — forme 45, ambienti 48, acting 52 partono prima di colori 74.
- Help-pack per ogni task: helper nominato + consiglio concreto già provato in AION, invarianti arena, soglie benchmark Mecha Cat, retry solo segmento bocciato max 3 poi escalation Mirko.
- Dedup fingerprint: duplicato = cache/helper, mai rifatto.
- Regole dure fail-closed: niente carta/spesa, YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
- Onde anti-contesa: max 1 job pesante, RAM ≤5.200 MB con riserva chat, merge raggruppati ~5 task = 1 approvazione.

## Proof (modello dichiarato VM 4 vCPU/7,8 GiB, backlog 70 task campi reali + 8 duplicati + 5 trappole)
- Pianificate 70 in 21 onde, duplicati cache 8, vietate bloccate 5/5, help-pack 70/70.
- RAM max onda 4.990 MB contro 86.400 MB richiesti naive (thrash/OOM evitato).
- Tempo modello 2.217,9 → 1.007 min, speedup modello 2,20× (baseline tutto-insieme con thrash, da rimisurare su coda reale).
- Piano deterministico (hash identico doppia pianificazione), 14 gruppi merge.
- Livello animazione 55,1/100 → film-3D 100 (120 assurdo automatizzato).

## Gap onesto
Supporto/processo: ordina, soccorre e decongestiona gli altri agenti, non crea sculpt/acting; monitor film-3D resta FAIL finché forme/acting <85 e lo speedup è da modello, non da agenti veri misurati. Prossimo: agganciare `pianifica()`/`help_pack()` alla coda dell'agente indipendente AION Core e sezione `#gestione`, misurare su backlog reale. Nel merge raggruppato con approvazione Mirko: modulo+proof+gate+report, PNG/piano fuori repo.
