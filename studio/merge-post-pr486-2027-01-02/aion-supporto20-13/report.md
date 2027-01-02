# Supporto20-13 — supporta le attività, finire prima e meglio

Gate **PASS**, zero spend, niente carta, nessun merge, nessun sotto-agente.

Obiettivo: livello animazione **55.1/100 → 100 FILM-3D** (benchmark
Mecha Cat), 120 assurdo automatizzato. Assi deboli aiutati prima:
forme 45, ambienti 48, acting 52.

## Come supporta (invece di duplicare)
- **Help-pack per asse debole**: helper nominato + consiglio concreto già provato
  in AION + invarianti arena + soglie benchmark, prima della partenza.
- **Gate proxy al 5% del costo**: il debole si scopre presto, non a render
  finito; retry solo segmento bocciato max 3, poi escalation Mirko.
- **Dedup fingerprint**: il duplicato diventa cache/helper, mai lavoro rifatto.
- **Regole dure fail-closed**: niente carta/spesa, YouTube diretto in pausa,
  EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
- **Onde anti-contesa**: max 1 job pesante, RAM ≤5.200 MB con riserva chat,
  priorità 64 strati (regola Mirko), merge raggruppati ~5 task = 1 approvazione.

## Proof misurata (modello dichiarato VM 4 vCPU/7,8 GiB)
Backlog 85 task campi reali + duplicati + trappole →
pianificate **72** in **21 onde**, duplicati cache
**8**, vietate bloccate **5/5**,
help-pack **72/72**, RAM max onda
**4830 MB** (naive 84210 MB richiesti = OOM),
tempo modello 2228.1 → 994.7 min
(**speedup modello 2.24×**, baseline tutto-insieme con thrash,
da rimisurare su coda reale), brief −87.5%, approvazioni
85 → 15 gruppi merge, piano deterministico
(hash `6930945a36a67ad9`).

## Gap onesto
Supporto/pipeline: ordina, soccorre e decongestiona gli altri agenti per finire
prima e meglio, ma non crea sculpt/acting; monitor film-3D resta **FAIL** finché
forme/acting <85 e lo speedup è da modello, non da agenti veri misurati.
Prossimo: agganciare `pianifica()`/`help_pack()` alla coda dell'agente
indipendente AION Core e sezione `#gestione`. Nel merge raggruppato con
approvazione Mirko: modulo + proof + gate + report, PNG/piano fuori repo.
