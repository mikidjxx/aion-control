# Supporto20-19 — finire prima e meglio

Modulo originale sola stdlib (`supporto20_19.py`), zero spend, niente carta, nessun merge, nessun sotto-agente.

Angolo: finisher, non altro lavoro. WIP limit (max 1 pesante + 3 leggeri/onda, RAM ≤5.200 MB con riserva chat), percorso critico priorità peso64 × gap asse debole / minuti (forme 45, ambienti 48, acting 52 prima di colori 74), kill criteria proxy-gate al 5% del costo con retry solo segmento bocciato max 3 poi escalation Mirko, salvage checkpoint, Definition of Done prima/dopo+gate+report+script, help-pack per asse debole con invarianti arena e benchmark Mecha Cat, dedup fingerprint (duplicato = cache), regole dure fail-closed (niente carta/spesa, YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile), merge raggruppati ~5 task.

## Proof (modello dichiarato, VM 4 vCPU/7,8 GiB)
Backlog 86 task campi reali AION: pianificate 70 in 48 onde, duplicati cache 8, bloccate regole 5/5, deboli cronici fermati al proxy 3, help-pack 70/70, RAM max onda 5.200 MB contro 150.600 MB richiesti naive (OOM), tempo modello 13.741 → 3.370 min (speedup modello 4,08×, baseline tutto-insieme con thrash, da rimisurare su coda reale), 14 gruppi merge, piano deterministico. Gate PASS.

## Gap onesto
Supporto/processo: ordina, chiude e decongestiona le attività, non crea sculpt/acting. Livello animazione resta 55,1/100, monitor film-3D FAIL finché forme/acting <85. Prossimo: agganciare `pianifica()`/`help_pack()` alla coda dell'agente indipendente AION Core e sezione `#gestione`, misurare su backlog reale. Nel merge raggruppato con approvazione Mirko: modulo+proof+gate+report, PNG/piano fuori repo.
