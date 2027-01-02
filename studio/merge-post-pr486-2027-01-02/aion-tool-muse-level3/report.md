# ToolMuseLevel3 — strumenti livello Muse dentro AION

Terzo blocco dei 5 agenti ordinati da Mirko il 2027-01-02: inserire in AION
gli strumenti per arrivare a una tecnologia livello Muse (agente moderno).
Originale, sola stdlib Python, zero spend, niente carta, nessun merge.

## Strumenti inseriti (`tool_muse_level3.py`)
1. **Registro tool + schema JSON fail-closed** — ogni tool dichiara required/
   type/enum/min/max; argomenti invalidi non vengono mai eseguiti.
2. **Memoria locale BM25** — indicizza i report AION veri e cerca per
   pertinenza, invece di rileggere tutto il contesto ogni volta.
3. **Pianificatore DAG** — dipendenze rispettate, onde anti-contesa
   (max 1 job pesante, leggeri limitati), niente OOM da parallelo selvaggio.
4. **Gate permessi** — regole dure in codice: carta/spesa, YouTube diretto,
   EverX, MiniMax/Hunyuan, Kaggle pubblicabile bloccati prima di partire;
   merge raggruppati ~5 task = 1 approvazione Mirko.
5. **Checkpoint/resume + log catena hash** — salvataggio atomico; se la chat
   si blocca si riparte dallo stato, registro integro verificabile.

## Proof misurata (`proof.py`, gate PASS)
- Tool reali registrati: gate_pixel (soglie monitor), barra_crescita,
  render_shot (pesante). Chiamate valide 3/3 OK, invalide **4/4 bloccate**
  (fuori range, campo mancante, enum, tipo sbagliato, tool inventato).
- Memoria: **105 documenti** indicizzati; 3/3 ricerche con risultati,
  top1 corretto su sculpt/strand e camera/shotlist.
- Backlog 15 task campi reali + 3 trappole: pianificate 15, **bloccate 3**,
  5 onde, max pesanti/onda **1**, gruppi merge **3**.
- Checkpoint: resume da disco con hash identico verificato.

## Gap onesto
È il sistema nervoso strumenti dell'agente, non qualità visiva: livello
animazione resta **55,1/100**, monitor film-3D **FAIL** finché forme/acting
< 85. Non è Muse vero: niente LLM dentro, decide/esegue strumenti con
regole deterministiche; un cervello gratuito (Groq/OpenRouter) può proporre
le chiamate tool, il gate resta autorità finale.
Prossimo: agganciare registro+memoria+DAG alla coda dell'agente indipendente
AION Core e sezione `#gestione`; registrare i tool veri degli altri blocchi
(gate monitor, filtri64, GPUReplace, fix crea-video) nello stesso registro.

Nel merge raggruppato con approvazione Mirko: `tool_muse_level3.py` +
`proof.py` + `gate.json` + `report.md`; PNG/checkpoint fuori repo.
