# Supporto20-7 — supportare le attività, finire prima e meglio

Settimo dei 20 agenti di supporto ordinati da Mirko. Non crea una proof
scollegata: aiuta le attività esistenti a finire prima (niente duplicati,
niente contesa/OOM, deboli soccorsi presto) e meglio (help-pack sull'asse
debole, proxy-gate, retry solo segmento bocciato).

- Obiettivo in barra: livello animazione **55,1/100 → 100 FILM-3D** (120 assurdo).
- Priorità 64 strati (regola Mirko), percorso critico forme 45 / ambienti 48 / acting 52.
- Dedup fingerprint (duplicato = cache), regole dure fail-closed: niente
  carta/spesa, YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan UE
  vietati, Kaggle mai pubblicabile.
- Onde anti-contesa max 1 job pesante, RAM ≤ 5.200 MB con riserva chat.
- Merge raggruppati ~5 task = 1 approvazione Mirko.

## Proof (modello dichiarato VM 4 vCPU / 7,8 GiB)

Backlog 86 task campi reali (72 valide + 8 duplicati + 5 vietate + 1 debole
cronico): pianificate **72 in 32 onde**, duplicati cache 8, vietate bloccate
5/5, escalation Mirko 1, RAM max onda **5.193 MB** contro 167.308 MB
richiesti naive, brief **−90,6%**, 15 gruppi merge, piano deterministico
(hash identico a doppia pianificazione). **Gate PASS.**

Speedup modello 7,52×: baseline naive tutto-insieme con thrash swap,
gonfiato e da rimisurare su coda reale — non è una misura su agenti veri.

## Gap onesto

Supporto/pipeline: ordina, soccorre e decongestiona le attività, non crea
sculpt/acting. Monitor film-3D resta **FAIL** finché forme/acting < 85;
livello resta 55,1/100 finché una proof unica fusa non sale davvero.

Prossimo: agganciare `pianifica()`/`help_pack()` alla coda dell'agente
indipendente AION Core e sezione `#gestione`. Nel merge raggruppato con
approvazione Mirko: modulo + proof + gate + report, PNG/piano fuori repo.
Zero spend, niente carta, nessun merge, nessun sotto-agente.
