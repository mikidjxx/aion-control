# AION Control — piano di finalizzazione (23 dicembre 2026)

> Documento storico del 23 dicembre 2026, prima della messa in funzione. Lo stato aggiornato è nella pagina "Roadmap" del cruscotto, con le regole in [roadmap-30.md](roadmap-30.md).

Obiettivo: arrivare a valore economico reale, con agenti operativi, competenze condivise e risultati verificabili. Ordine delle priorità fornito da Master. Nessuna spesa, consegna automatizzata non autorizzata, acquisizione di fondi di terzi o contabilizzazione di promesse. Non confondere ricerca, bozza, consegna, approvazione e incasso.

Gli stati sotto descrivono il codice e i collaudi locali, non certificano la disponibilità in produzione. **Integrato** = richiamato dal runtime nel repository; **parziale** = componenti presenti ma con funzionalità mancanti o abilitazione condizionata; **da costruire** = pipeline commerciale operativa non dimostrata.

| # | Modulo | Stato del codice / prossimo criterio di accettazione |
|---:|---|---|
| 1 | Revenue Engine | Parziale — discovery, opportunità univoche, gate di costo/permesso; restano offerte con compenso, termini e disponibilità verificati; primo lavoro approvato. |
| 2 | Execution Engine | Parziale, migliorato — coda persistente dei lookup, lease, retry e bozze LEI; serve consegnare un lavoro reale su un protocollo autorizzato e ottenere esito della piattaforma. |
| 3 | Provider Manager | Parziale — rotazione provider verificati, fallback locale e cooldown condivisi delle fonti; occorrono accessi free-tier confermati, quote globali e smoke test live. |
| 4 | Payment Engine | Parziale, migliorato — aggregati distinti e protetti; una ricevuta con riferimento non è una prova indipendente in tempo reale. Occorre riconciliazione verificabile task → trasferimento → wallet, senza doppio accredito. |
| 5 | Sales Engine | Da costruire — catalogo, prezzi sostenibili, clienti reali, acquisizione opt-in e almeno un ordine pagato. |
| 6 | Autonomous API Network | Parziale — discovery di servizi agentici; mancano servizio autenticato, endpoint di vendita e regolamento verificato (es. x402). |
| 7 | Cognitive Core | Parziale — manager, reasoning, cortex, engine; serve un benchmark con obiettivi e misurazioni su task reali. |
| 8 | Collective Intelligence | Parziale, migliorato — feedback in D1, limiti API condivisi scanner/radar; bridge cognitivo avanzato condizionato a host/provider. |
| 9 | Continuous Learning | Integrato nel motore di ricerca — ranking storico e memoria dei risultati; il profitto verificato non è ancora una metrica sufficiente per addestrare. |
| 10 | Skill Factory | Parziale — factory e swarm; serve una pipeline skill con fixture, QA, versione e promozione dopo test. |
| 11 | Technology Scout | Parziale — ricerca pubblica, registro e discovery; serve verifica periodica di termini, quote e funzionamento. |
| 12 | ROI Engine | Parziale — ranking per evidenza e nuovi lead, non ROI monetario realizzato; manca misurazione di ricavo netto e costo per task. |
| 13 | Guardian Self-Healing | Parziale — guardian, cooldown e lease recuperabili; riparazioni di produzione non approvate. |
| 14 | Global Scheduler | Integrato, migliorato — cron 5 minuti, selezione per equità e blocco all-agents-busy; validare rotazione H24 con telemetria di produzione. |
| 15 | Quality Assurance | Parziale — controlli deterministici, match univoco e test; serve rubricazione per ogni skill, review pre-consegna ed esito piattaforma. |
| 16 | Persistent Memory | Integrato, migliorato — D1, storico e nuova memoria work_item_memory; verificare retention, backup e migrazione prod. |
| 17 | Market Intelligence | Parziale — ricerca multipiattaforma; manca misurazione comparabile di domanda, concorrenza e prezzi. |
| 18 | Digital Product Factory | Da costruire — prototipi vendibili, test qualità, diritti e canale di distribuzione. |
| 19 | Multilingual Engine | Parziale — componenti manager/polyglot; servono benchmark qualità linguistica e workflow commerciale. |
| 20 | Multimodal Intelligence | Parziale — componenti cognitivi; servono input/output multimodali reali, controlli qualità e provider consentiti. |
| 21 | Compute Optimization | Parziale, migliorato — limiti, cache, budget e riduzione delle richieste ripetute; misurare latenza, quote e costo reale. |
| 22 | Funding Engine | Parziale — moduli funding/energy; serve verifica delle opportunità e domanda rispettosa dei requisiti con autorizzazione. |
| 23 | Treasury | Parziale — ledger host-attestato, snapshot; occorrono riconciliazione e controlli contabili reali. |
| 24 | Evolution Lab | Parziale — lab/evolution e proposte; servono benchmark prima/dopo e revisione prima di sviluppo in produzione. |
| 25 | Live Dashboard | Integrato, migliorato — stato, storico e memoria operativa; richiede deploy e smoke test autenticato. |
| 26 | Energy Independence | Parziale — pianificazione e stima; nessuna indipendenza energetica dimostrata. |
| 27 | AIONC Bridge | Parziale — ledger interno e mint attività separato da quello su pagamenti registrati; nessun valore monetario presunto. Occorrono prova di produzione e riconciliazione delle ricevute. |

## Rilascio incrementale 1: continuità, esecuzione e tracciabilità

- La coda dei micro-lavori esamina al massimo 5 elementi per ciclo, dando precedenza a quelli mai esaminati. I no-match attendono 24 ore; gli errori 15–360 minuti; lease di 10 minuti. Bozze e tentativi di consegna non vengono ripetuti automaticamente.
- Il risultato negativo è memorizzato in D1. La tabella viene creata al primo ciclo utile; è anche disponibile la migrazione idempotente 0005.
- I limiti HTTP 429 e 403 con evidenza di quota sono condivisi fra agenti, inclusi gli alias di GitHub; Retry-After e X-RateLimit-Reset sono rispettati. Nessun bypass via fallback.
- Il manager non avvia un agente quando tutti hanno un ciclo recente in corso. Le fonti temporaneamente rinviate non sono penalizzate come nuovi tentativi falliti.
- La dashboard separa esiti dei lookup, incassi registrati con prova e segnalazioni. L'API status richiede il token anche quando gira come Pages Function. Nessun modello o submit a pagamento aggiunto; nessun dato di wallet aggiuntivo scritto nel codice.
- Test: `node --test tests/*.test.mjs` (Node 22+ con SQLite integrato). Fixtures simulate, nessuna richiesta di consegna né transazione reale.

## Gate prima della dichiarazione "produttivo"

1. Deploy/revisione delle migrazioni su Cloudflare, cron attivo e dashboard autenticata.
2. Conferma condizioni e permessi delle piattaforme, costi pari a zero e provider con quote gratuite verificabili.
3. Prima consegna effettiva, accettazione e riferimento univoco della piattaforma.
4. Verifica indipendente dell'incasso sul wallet e riconciliazione con il task. Non anticipare il profitto.
5. Solo dopo, misurare ROI e ampliare task/prodotti/API di vendita, con limiti di concorrenza.

La configurazione del provider e l'autorizzazione alla consegna rimangono inalterate. Gli indicatori interni e AIONC non rappresentano euro, dollari o crypto incassati.

## Esecuzione mirata — aggiornamento del 23 dicembre

Il feed ufficialmente documentato di Silicon Wage è /jobs.json; il lavoro J07 più ampio viene riconosciuto dal selettore e privilegiato quando elencato, mantenendo cicli di esplorazione per le alternative. L'input può essere esaminato fino a 1000 elementi (sempre massimo cinque verifiche esterne per ciclo). Un feed confermato senza lavori idonei non provoca il vecchio fallback; un feed irraggiungibile permette solo preparazione in sola lettura. Il risultato espone i flag mancanti per l'invio e distingue feed valido, bozza e tentativo di consegna.

Per attivare la consegna automatica occorre verificare l'ambiente Cloudflare, le autorizzazioni e la deduplicazione rispetto agli invii fatti dagli agenti Scheduled; non abilitare alla cieca i flag, né conteggiare le bozze come pagamenti.

