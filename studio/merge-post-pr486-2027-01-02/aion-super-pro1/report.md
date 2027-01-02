# SuperPro1 — super agente pro che aiuta gli altri agenti

Obiettivo Mirko: livello animazione **55,1/100 → 100 FILM-3D** (benchmark Mecha Cat), 120 assurdo automatizzato.
Monitor film-3D **FAIL** finché forme/acting < 85. Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Cosa fa (aiuta, non duplica)
- **Help-pack per asse debole**: ogni task riceve helper nominato + aiuto concreto già provato in AION
  (forme→Grafica3D1/DisneyReplica3 sculpt+strand, mai subdivision mesh mergiate=OOM;
  acting→Qualità2/Agente4 shapekey+interno bocca, margini ≥24px;
  ambienti→RenderProsp profondità 1/Z; shader→32 materiali in scena; GPU→ZeroGPU 231/300 + Flow in AION).
- **Priorità 64 strati** (regola Mirko): forme 14, acting 12, ambienti 10, dettaglio 10, shader 6,
  movimenti 6, suoni/VFX 4, colori 2 — valore/minuto pesato sulla distanza dalla soglia 85.
- **Prima**: dedup fingerprint (duplicato = cache/helper, mai rifatto), regole dure fail-closed
  (carta/spesa, YouTube diretto, EverX, MiniMax/Hunyuan UE, Kaggle pubblicabile), brief compatto con invarianti arena.
- **Durante**: onde anti-contesa max 1 pesante + 3 leggeri, RAM ≤5.200 MB con riserva chat,
  proxy-gate al 5% del costo (debole scoperto presto), helper soccorre task debole −25% costo.
- **Dopo**: retry solo segmento bocciato max 3 poi escalation Mirko, consegna standard
  prima/dopo+gate+report+script, merge raggruppati ~5 task = 1 approvazione.

## Proof misurata (modello dichiarato, VM 4 vCPU/7,8 GiB)
Backlog 85 task campi reali AION (72 + 8 duplicati + 5 trappole):
- Pianificate **70** in **27 onde**, max pesanti/onda **1**, help-pack **70/70**
- Duplicati cache **8**, vietate bloccate **5/5**, proxy escalation **2**
- RAM picco onda **3.150 MB** (budget 5.200) vs naive **78.300 MB** richiesti
- Makespan modello **1.476 min** vs naive tutto-insieme con thrash **3.638 min** → speedup modello **2,46×**
- Brief agenti **−64,9%** caratteri, pacchetti merge **14**, piano deterministico (hash identico doppia pianificazione)
- Gate **8/8 PASS**

## Gap onesto
Supporto/pipeline: ordina, soccorre e decongestiona gli altri agenti verso l'obiettivo, ma non crea
sculpt/acting — livello resta 55,1/100 e monitor film-3D FAIL finché forme/acting < 85.
Speedup da modello calibrato, da rimisurare su coda reale agganciando `pianifica()`/`help_pack()`
alla coda dell'agente indipendente AION Core e sezione `#gestione`.
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate + report, PNG/piano fuori repo.
