# Supporto20-1 — supporto attività, finire prima e meglio

Modulo originale sola stdlib che aiuta gli agenti esistenti invece di duplicarli:
help-pack per asse debole (forme 45, ambienti 48, acting 52 prima), priorità
64 strati Mirko, dedup fingerprint, regole dure fail-closed (niente carta/spesa,
YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai
pubblicabile), onde anti-contesa max 1 pesante e RAM ≤5.200 MB con riserva chat,
retry solo segmento bocciato max 3 poi escalation Mirko, merge raggruppati ~5 task.

## Proof (modello dichiarato VM 4 vCPU/7,8 GiB)
83 task campi reali → 70 pianificate in 27 onde, 8 duplicati rimossi,
5 vietate bloccate, help-pack 70/70, RAM max onda 5.050 MB contro 102.050 MB
richiesti naive (OOM), 14 gruppi merge, piano deterministico, gate PASS.
Speedup modello 6,55× con baseline tutto-insieme in thrash swap: gonfiato,
da rimisurare su coda reale.

## Gap onesto
Supporto/processo: ordina, soccorre e decongestiona le attività, non crea
sculpt/acting. Livello animazione resta 55,1/100, monitor film-3D FAIL finché
forme/acting <85. Prossimo: agganciare `pianifica()`/`help_pack()` ad AION Core
indipendente e sezione `#gestione`. Nel merge raggruppato con approvazione Mirko:
modulo+proof+gate+report, PNG/piano fuori repo.
