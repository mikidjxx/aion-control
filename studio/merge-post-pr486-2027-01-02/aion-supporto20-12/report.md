# Supporto20-12 — supporto attività, finire prima e meglio

Gate PASS, zero spend, niente carta, nessun merge, nessun sotto-agente.

Modulo originale sola stdlib che aiuta le attività esistenti invece di duplicarle:
- dedup per fingerprint (duplicato mai rifatto)
- regole dure fail-closed: niente carta/spesa, YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile
- help-pack per asse debole con aiuto concreto (forme 45 sculpt/strand mai subdivision mergiate=OOM, ambienti 48 profondità 1/Z, acting 52 shapekey/margini ≥24px) + invarianti arena + benchmark Mecha Cat
- priorità 64 strati (regola Mirko, somma 64): i colli di bottiglia partono prima
- onde anti-contesa max 1 job pesante, RAM ≤5.200 MB con riserva chat
- retry solo segmento bocciato max 3 poi escalation Mirko; merge raggruppati ~5 task = 1 approvazione

## Proof (modello dichiarato VM 4 vCPU/7,8 GiB)
69 task campi reali → 60 pianificate in 19 onde, 4 duplicati rimossi, 5/5 vietate bloccate, help-pack 60/60, RAM max onda 4.550 MB (naive 74.050 MB = OOM/thrash), tempo modello 1.752,9 → 784,8 min (speedup modello 2,23×, baseline tutto-insieme con thrash, da rimisurare su coda reale), approvazioni 69 → 12 gruppi merge, piano deterministico.

## Gap onesto
Supporto/processo: ordina, aiuta e decongestiona le attività, non crea sculpt/acting. Livello animazione resta 55,1/100, monitor film-3D FAIL finché forme/acting <85. Prossimo: agganciare `pianifica()`/`help_pack()` alla coda dell'agente indipendente AION Core e sezione `#gestione`, misurare su backlog reale. Nel merge raggruppato con approvazione Mirko: modulo+proof+gate+report, PNG/piano fuori repo.
