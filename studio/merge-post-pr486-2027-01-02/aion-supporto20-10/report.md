# Supporto20-10 — supportare le attività, finire prima e meglio

Modulo originale sola stdlib (`supporto20_10.py`) che aiuta gli altri agenti
invece di duplicarli, orientato all'obiettivo: livello animazione
**55,1/100 → 100 FILM-3D** (120 assurdo automatizzato).

## Come aiuta

- **Priorità 64 strati** (regola Mirko): forme 14, acting 12, ambienti 10,
  dettaglio 10, shader 6, movimenti 6, suoni/VFX 4, colori 2, pesata sul
  gap verso la soglia monitor 85 — i colli di bottiglia (forme 45,
  ambienti 48, acting 52) partono prima di colori 74.
- **Help-pack per asse debole**: helper nominato + consiglio concreto già
  provato in AION (sculpt/strand mai subdivision mergiate = OOM, shapekey +
  interno bocca margini ≥24px, profondità 1/Z, foot plant IK, materiali in
  scena, LUT 64 via ciano, ZeroGPU 231/300 + Flow in AION), invarianti
  arena e soglie Mecha Cat in ogni pack.
- **Dedup fingerprint**: il duplicato diventa cache, mai lavoro rifatto.
- **Regole dure fail-closed**: niente carta/spesa, YouTube diretto in pausa,
  EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
- **Onde anti-contesa**: max 1 job pesante per onda, RAM ≤ 5.200 MB con
  riserva chat, merge raggruppati ~5 task = 1 approvazione Mirko.

## Proof misurata (modello dichiarato VM 4 vCPU / 7,8 GiB)

Backlog 84 task dei campi reali AION (70 valide + 8 duplicati + 6 trappole):

- Pianificate **70** in **28 onde**, duplicati rimossi **8**, vietate bloccate **6/6**
- RAM max onda **5.185 MB** entro budget (naive tutto-insieme: 126.291 MB
  richiesti = thrash/OOM), pesanti max/onda **1**
- Tempo modello naive 3.465,9 min → ottimizzato 2.311,8 min,
  **speedup modello 1,5×** (baseline con thrash swap; da rimisurare su coda reale)
- Help-pack **70/70**, gruppi merge **14**, piano deterministico
  (hash `989c5264571d68bd` identico a doppia pianificazione)
- **Gate PASS 7/7**

File: `supporto20_10.py`, `proof.py`, `gate.json`, `piano.json`,
`prima-dopo.png`.

## Gap onesto

Supporto/pipeline: ordina, soccorre e decongestiona le attività, non crea
sculpt/acting. Livello animazione resta 55,1/100 e monitor film-3D FAIL
finché forme/acting < 85; lo speedup è da modello calibrato, non da agenti
veri misurati. Prossimo passo: agganciare `pianifica()`/`help_pack()` alla
coda dell'agente indipendente AION Core e alla sezione `#gestione`, nel
merge raggruppato con approvazione Mirko (modulo + proof + gate + report,
PNG/piano fuori repo). Zero spend, niente carta, nessun merge, nessun
sotto-agente.
