# ToolMuseLevel2 — strumenti livello Muse dentro AION

Ordine Mirko 2027-01-02: 5 agenti per inserire tutti gli strumenti che servono
per arrivare a una tecnologia a livello Muse dentro AION. Questo è il pacchetto 2:
lo **strato strumenti/orchestrazione** (il "sistema nervoso" da agente moderno),
reimplementato originalmente in sola stdlib Python, zero spend, nessun merge.

## Cosa è stato inserito (`tool_muse_level2.py`)

1. **Registro tool con schema** (`RegistroTool`): 10 tool AION registrati
   (`gate_benchmark`, `memoria_cerca`, `memoria_ricorda`, `pianifica_task`,
   `quota_prenota`, `skill_seleziona`, `contesto_compatta`, `audit_consegne`,
   `merge_raggruppato`, `render_hero`). Validazione tipi/parametri obbligatori,
   tool sconosciuto o parametro fuori schema rifiutati, tool a rischio alto
   (merge) solo con approvazione Mirko, segreti redatti nei log.
2. **Policy fail-closed** (regole dure in codice): niente carta/spesa, niente
   YouTube diretto, EverX evitato, MiniMax/Hunyuan vietati UE, Kaggle mai
   pubblicabile, mai segreti in chiaro. Le trappole vengono bloccate prima di
   consumare CPU/quota, con motivo nominato.
3. **Memoria persistente** (`Memoria`): stato salvato atomicamente, log decisioni
   append-only con hash-chain verificabile, dedup note, ricerca per pertinenza.
   Sopravvive al riavvio senza chat, stessa identità/coda.
4. **Skill loader** (`SkillLoader`): carica skill markdown con frontmatter
   nome/descrizione e seleziona quelle pertinenti al task.
5. **Quota ledger fail-closed** (`QuotaLedger`): piano hero reale ZeroGPU
   231/300s (LTX ruggito 156 + Wan morso 75) con riserva QA 69s protetta;
   oltre la riserva o risorsa sconosciuta = bloccato.
6. **Registro connettori onesto** (`RegistroConnettori`): mai fingere una
   connessione; connettore in pausa/ignoto bloccato con motivo.
7. **Pianificatore DAG** (`Pianificatore`): dedup per fingerprint, dipendenze,
   priorità valore/minuto, onde anti-contesa max 1 job pesante e budget RAM
   5.200 MB con riserva chat, merge raggruppati ~5 task = approvazioni contate.
8. **Compattazione contesto** (`compatta_contesto`): invarianti AION sempre in
   testa (identità, scala 1,615, 1 megalodonte, regole), righe informative
   fino a budget, segreti redatti.
9. **Audit consegne** (`audit_consegne`): completa solo con
   gate.json+report.md+script+prima-dopo, come richiesto dai supervisori.

## Proof misurata (`proof.py`, gate 30/30 PASS)

- Tool valido eseguito; sconosciuto/mancante/tipo errato/fuori schema rifiutati;
  merge senza ok Mirko bloccato, con ok passa; trappola carta bloccata;
  segreto redatto nei log.
- Memoria: dedup, ricerca pertinente (megalodonte), sopravvive al riavvio,
  hash-chain integra.
- Skill: selezione pertinente corretta su 3 skill.
- Quota: 156+75 prenotati, oltre riserva QA bloccato, risorsa ignota bloccata.
- Connettori: connesso ok, in pausa e ignoto bloccati.
- Piano su backlog 53 task (48 campi reali + 2 duplicati + 3 trappole):
  48 pianificate, 2 duplicati rimossi, 3 trappole bloccate, 19 onde,
  max 1 pesante/onda, RAM onda max 5.200 MB, 10 approvazioni Mirko,
  piano deterministico (hash identico a rerun).
- Contesto: 23.145 → 2.956 caratteri (−87,2%) con invarianti preservate.
- Audit reale: 150 cartelle agente campionate in `your_files`, 81 complete.

## Gap onesto

È infrastruttura strumenti/orchestrazione: rende AION capace di lavorare come
un agente moderno (tool, memoria, skill, quota, approvazioni, audit), ma **non
crea sculpt/acting**: livello animazione resta 55,1/100 (barra crescita) e il
monitor film-3D resta FAIL finché forme/acting < 85. La ricerca memoria è a
parole chiave (niente embedding/LLM locale), i connettori sono registro+policy
(le chiamate vere restano ai connettori già collegati), il pianificatore usa
costi dichiarati da rimisurare sulla coda reale.

## Prossimo passo / merge

Agganciare `registro_aion()` + `Pianificatore` + `Memoria` alla coda
dell'agente indipendente AION Core e alla sezione `#gestione` del sito, così
ogni agente parte con tool/schema/policy invece che a mano. Nel merge
raggruppato con approvazione Mirko: `tool_muse_level2.py` + `proof.py` +
`gate.json` + `report.md` (+ `piano.json`); PNG fuori repo.
