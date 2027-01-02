# Supporto20-5 — supporta le attività, finire prima e meglio

Modulo originale sola stdlib che aiuta gli agenti esistenti invece di duplicarli.

## Come aiuta
- Percorso critico prima: valore = gap asse verso 85 × peso 64 strati / minuti.
  Forme 45, ambienti 48 e acting 52 partono prima di colori 74.
- Help-pack per ogni task: helper concreto sull'asse debole, invarianti arena,
  gate proxy presto, retry solo segmento bocciato.
- Dedup fingerprint: il duplicato diventa cache/helper, mai lavoro rifatto.
- Regole dure fail-closed: niente carta/spesa, YouTube diretto in pausa,
  EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
- Onde anti-contesa: max 1 job pesante, max 4 task, RAM ≤5.200 MB con
  riserva chat; dipendenze rispettate; escalation a Mirko dopo 3 tentativi.
- Merge raggruppati circa 5 task = 1 approvazione.

## Proof misurata (modello dichiarato VM 4 vCPU / 7,8 GiB)
Backlog 84 task campi reali AION (70 valide + 8 duplicati + 5 vietate +
1 debole cronica):
- pianificate 70 in 29 onde, duplicati cache 8, vietate bloccate 5/5,
  escalation 1, help-pack 70/70;
- RAM max onda 4.550 MB contro 100.100 MB richiesti naive tutto-insieme;
- tempo modello 7.758,8 → 1.183,0 min, speedup modello 6,56×
  (baseline tutto-insieme con thrash swap: gonfiato, da rimisurare su coda reale);
- approvazioni Mirko 70 → 14 gruppi merge; piano deterministico.
- Gate PASS 9/9.

## Gap onesto
Supporto/pipeline: ordina, soccorre e decongestiona gli agenti, non crea
sculpt/acting. Livello animazione resta 55,1/100, monitor film-3D FAIL
finché forme/acting <85. Prossimo: agganciare `pianifica()`/`help_pack()`
alla coda dell'agente indipendente AION Core e alla sezione `#gestione`,
misurare su backlog reale. Nel merge raggruppato con approvazione Mirko:
modulo + proof + gate + report, PNG/piano fuori repo.
