# Supporto20-6 — supporto attività, finire prima e meglio

Modulo originale sola stdlib che aiuta le attività esistenti invece di duplicarle:
help-pack per asse debole con aiuto concreto AION, priorità 64 strati (regola Mirko),
dedup fingerprint, regole dure fail-closed (niente carta/spesa, YouTube diretto in pausa,
EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile), onde anti-contesa
max 1 job pesante e RAM ≤5.200 MB, rescue proxy-gate al 5% con retry solo segmento
bocciato max 3 poi escalation Mirko, merge raggruppati ~5 task.

## Proof (modello dichiarato VM 4 vCPU/7,8 GiB)
83 task campi reali → 70 pianificate in 26 onde, 8 duplicati rimossi, 5 vietate bloccate,
help-pack 70/70, RAM max onda 4.752 MB contro 83.165 MB richiesti naive (OOM),
tempo modello 2.703,8 → 1.612 min (speedup modello 1,68×, baseline tutto-insieme con
thrash, da rimisurare su coda reale), 14 gruppi merge, piano deterministico. Gate PASS.

## Gap onesto
Supporto/pipeline: ordina, soccorre e decongestiona le attività, non crea sculpt/acting.
Livello animazione resta 55,1/100, monitor film-3D FAIL finché forme/acting <85.
Prossimo: agganciare `pianifica()`/`help_pack()` ad AION Core indipendente e `#gestione`,
nel merge raggruppato con approvazione Mirko (modulo+proof+gate+report, PNG/piano fuori repo).
Zero spend, niente carta, nessun merge, nessun sotto-agente.
