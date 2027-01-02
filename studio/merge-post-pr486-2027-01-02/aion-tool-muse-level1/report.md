# ToolMuseLevel1 — strumenti livello Muse dentro AION

**Gate PASS 15/15 · zero spend · niente carta · nessun merge · nessun sotto-agente.**

Obiettivo Mirko: inserire in AION tutti gli strumenti che servono per arrivare a
una tecnologia di livello Muse. Qui sono replicati **originalmente i meccanismi**
agentici (nessun codice/asset proprietario, solo stdlib Python, zero dipendenze),
pronti da agganciare a coda engine-live + agente indipendente AION Core + `#gestione`.

## Strumenti inseriti (`aion_muse_level.py`)

1. **ToolRegistry** — 14 strumenti registrati con campo, descrizione, costo CPU,
   RAM, flag pesante e permessi; chiamata validata fail-closed: tool sconosciuto
   bloccato, argomenti che violano le regole dure bloccati prima di partire.
2. **Planner** — obiettivo → DAG di 8 task shot (forme → acting → shader →
   ambienti → movimenti → colori → suoni → dettaglio) con dipendenze e priorità
   64 strati (dettaglio 14, acting 12, forme 10, shader 8, movimenti 8,
   ambienti 5, suoni 4, colori 3).
3. **Memory** — memoria persistente fatti richiamabili per pertinenza (fallimenti
   reali: subdivision OOM, doppia scala arena, occhio rivale, ciano Aion, quota
   ZeroGPU, tasto Pubblica) + registro decisioni append-only con catena hash
   verificabile; salvataggio atomico.
4. **ContextPack** — brief compatto: invarianti arena/benchmark/regole una volta
   sola + delta mirato per task con helper sull'asse debole.
5. **Verifier** — gate proxy economico (il debole si scopre prima del render
   pieno, asse debole nominato + helper concreto) e gate pixel fail-closed
   contro benchmark Mecha Cat (saturazione/dettaglio/contrasto).
6. **Scheduler** — onde anti-contesa: max 1 job pesante, max 3 leggeri, budget
   RAM 5.200 MB con riserva chat, dipendenze rispettate.
7. **Executor** — pipeline completa: regole dure → dedup per fingerprint
   (duplicato = cache/helper, mai rifatto) → proxy/helper rescue mirato
   (max 3 tentativi poi escalation Mirko) → onde → gruppi merge.
8. **Checkpoint/resume** — stato atomico: se la chat si blocca si riparte dal
   piano senza rifare lavoro, stessa identità/coda.
9. **MergePlanner** — merge raggruppati ~5 task = 1 approvazione Mirko.
10. **Regole dure in codice** — niente carta/spesa, YouTube diretto in pausa,
    EverX evitato, MiniMax/Hunyuan vietati UE, Kaggle mai pubblicabile,
    niente trucchi quota/multi-account.

## Proof misurata (`proof.py`, backlog 77 task campi reali AION)

- 64 pianificate/completate, **8 duplicati rimossi**, **5 trappole bloccate**
  (carta, YouTube diretto, EverX, MiniMax, Kaggle pubblicabile),
  **24 soccorse da helper** sull'asse debole, 0 fermate definitive al proxy.
- **19 onde**, picco RAM **4.500 MB** entro budget 5.200 (naive tutto-insieme:
  66.200 MB richiesti = OOM certo su VM 7,8 GiB).
- Tempo modello backlog 2.022,8 → **228,2 min (speedup modello 8,86×)**:
  baseline naive con fattore contesa/thrash dichiarato, da rimisurare su coda
  reale — non è una misura wall-clock di render veri.
- Contesto brief 66.176 → **8.385 caratteri (−87,3%)** a parità di invarianti.
- Approvazioni Mirko 77 → **13 gruppi merge**.
- Memoria: recall corretto su subdivision OOM / occhio rivale / quota ZeroGPU;
  catena decisioni integra; piano deterministico (hash identico a rerun);
  checkpoint/resume verificato.
- Grade LUT64 su frame sintetico dichiarato: saturazione 0,4303 → **0,4868**
  (benchmark 0,337), dettaglio 0,0093 → **0,0448** (soglia monitor 0,025
  superata, benchmark pieno 0,0562 non raggiunto), contrasto 0,0729 → **0,1662**
  (benchmark 0,155). Gate pixel PASS. Prima iterazione FAIL onesta
  (dettaglio 0,0143, poi contrasto 0,118) corretta iterando contrasto su sola
  luminanza + micro-dettaglio a 2 scale.

## Gap onesto

È il **sistema nervoso agentico** di livello Muse (pianifica, ricorda, chiama
strumenti, verifica, decongestiona, riprende), **non un LLM e non qualità
visiva**: livello animazione resta **55,1/100** (barra crescita), monitor
semantico film-3D resta **FAIL** finché forme/acting < 85 su sculpt/strand veri.
Il frame proof è sintetico: il grade va dosato su plate reali v008/v009.
Prossimo passo: agganciare `esegui()` + `registry_aion()` alla coda
dell'agente indipendente AION Core e alla sezione `#gestione`, far proporre i
task a un cervello LLM gratuito (Groq primario, OpenRouter riserva, cap
fail-closed) con gate/regole qui dentro come autorità finale, misurare speedup
su backlog reale.

## Nel merge raggruppato (con approvazione Mirko)

`aion_muse_level.py` + `proof.py` + `gate.json` + `report.md`;
PNG, `memoria.json`, `checkpoint.json` e `__pycache__` fuori repo.
