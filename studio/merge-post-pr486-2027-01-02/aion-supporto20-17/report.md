# Supporto20-17 — supporto attivita' finire prima e meglio

Gate **PASS 8/8**, zero spend, niente carta, nessun merge, nessun sotto-agente.

Obiettivo: livello animazione **55.1/100 -> 100 FILM-3D** (120 assurdo).
Supporta le attivita' esistenti invece di duplicarle: triage, dedup fingerprint
(duplicato = cache/helper), regole dure fail-closed (carta/spesa, YouTube diretto
in pausa, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile),
help-pack per asse debole con helper nominato e aiuto concreto, priorita' 64 strati
Mirko (colli di bottiglia forme 45/ambienti 48/acting 52 prima), onde anti-contesa
max 1 pesante e RAM <=5.200 MB con riserva chat, proxy-gate al 5% del costo,
retry solo segmento bocciato max 3 poi escalation Mirko, definition-of-done
prima/dopo+gate+report+script, merge raggruppati ~5 task = 1 approvazione.

## Proof (modello dichiarato VM 4 vCPU/7.8 GiB, non agenti veri)
- Backlog 27 task campi reali -> 20 pianificate
  in 8 onde, 2 duplicati cache,
  5 vietate bloccate
- RAM max onda 4700 MB contro 33200 MB naive
- Tempo modello 841.2 -> 570.0 min
  (speedup modello 1.48x, baseline tutto-insieme con thrash,
  da rimisurare su coda reale)
- Help-pack 20/20, gruppi merge 4,
  piano deterministico hash bd219e23d1db88ec

## Gap onesto
Supporto/pipeline: ordina, aiuta e decongestiona le attivita', non crea sculpt/acting.
Monitor film-3D resta FAIL finche' forme/acting <85; speedup da modello, non misura
su agenti veri. Prossimo: agganciare `pianifica()`/`help_pack()` alla coda
dell'agente indipendente AION Core e sezione `#gestione`, nel merge raggruppato
con approvazione Mirko (modulo+proof+gate+report, PNG/piano fuori repo).
