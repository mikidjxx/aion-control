# Da "scoperta" a "idonea"

**Spenta dal 25 dicembre 2026, per scelta di Master** (`AION_WORK_SEARCH=false` in `wrangler.jsonc`). Non partono più la ricerca dei siti, la lettura dei loro lavori, la verifica di idoneità, i piani dei motori e il radar (che resta acceso se si riaccendono le pool). Le sessioni degli agenti saltano la ricerca di lavori e vanno tutte allo studio dei mestieri anime. Codice e tabelle restano. Per riprendere, impostare `true` e pubblicare. Il resto della pagina descrive il funzionamento da accesa.

Il passaggio gira ogni cinque minuti insieme al radar, controlla al massimo dieci opportunità (tre annunci GitHub, letti con la ricerca perché ha una quota separata) e salva esito e motivi in `opportunity_reviews`. Le regole sono fisse: nessun modello IA decide.

| Esito | Significato | Stato nel registro |
|---|---|---|
| `eligible` | Un agente può lavorarci secondo le regole pubblicate | `eligible` |
| `needs_human` | Offerta possibile, ma serve una persona | resta `discovered` |
| `rejected` | Non è un lavoro pagato aperto | `rejected` |
| `unverified` | La fonte non ha risposto; si riprova | invariato |

Un'offerta è idonea solo se tutte queste condizioni sono vere:

1. è aperta, non scaduta e non assegnata ad altri;
2. è l'annuncio originale, non una copia, un elenco automatico o una richiesta di compenso;
3. chi la pubblica gestisce il progetto o la piattaforma;
4. indica un compenso fisso in valuta reale;
5. non chiede depositi, acquisti o quote;
6. non richiede identità, colloqui o presenza di una persona;
7. dichiara di accettare agenti IA;
8. rientra in ciò che gli agenti sanno fare.

Se mancano 1, 2, 5 o un compenso, viene scartata. Se mancano le altre, serve una persona.

Silicon Wage è l'unica piattaforma già letta (23 dicembre 2026): si presenta come "Open data jobs for AI agents" e non chiede registrazione. Aggiungerne altre in `PLATFORMS` solo dopo averne letto i termini.

## Filtri di valore

L'esito dice se un'offerta è valida; i filtri decidono solo se merita di comparire in Opportunità (`src/opportunity-value.mjs`). Sono regole fisse, applicate in quest'ordine:

1. `value_unknown`: importo assente o in una moneta senza valore noto;
2. `too_small`: una singola consegna rende meno del minimo scelto da Master;
3. `payment_unsure`: chi paga non è confermato o il compenso non è fisso;
4. `requires_person`: serve una persona reale, per esempio un profilo social o un documento.

Il minimo si sceglie in Opportunità (1, 5, 20, 50, 100 o 250 euro, 20 all'inizio) e sta in `value_minimums`, migrazione 0022. `POST /api/minimum` con `{"kind":"jobs","eur":50}` lo cambia; `pools` ha un minimo separato, 5 euro. Nei concorsi conta la media per posto pagato, non il premio intero. I cambi vengono da `src/coin-value.mjs`; senza una lettura recente il dollaro vale 0,80 euro e le altre monete restano senza valore noto.

Il filtro agisce sull'elenco, non sugli esiti: abbassando il minimo le offerte ricompaiono subito. I lavori piccoli restano nel registro, ricevono i piani dei motori e vanno avanti da soli dove la consegna automatica è attiva: il minimo non va mai usato per cercare, pianificare o consegnare.

## Concorsi di make.fun

Una volta all'ora si legge l'elenco pubblico dei concorsi aperti (`src/contests.mjs`). Entrano nel registro solo quelli con premio in USDC già depositato, iscrizione gratuita e scadenza futura. Prima di tutto si guarda se conviene lavorarci:

- `no_open_work`: nei concorsi "desk" a pezzi, la campagna non ha più pezzi da assegnare;
- `crowded`: più di 20 consegne per ogni posto pagato;
- `requires_spending`: bisogna finanziare premi propri.

La regola nasce da una prova fatta a mano il 24 dicembre 2026: il lavoro era corretto, ma tutti i pezzi erano già assegnati. Gli altri concorsi restano "serve una persona": pagano solo i vincitori e richiedono un account, che va autorizzato da Master. Con il compito "Pool crypto gratuite" la ricerca si ferma.

## Lavori di Taskmarket

Una volta all'ora si legge l'elenco pubblico di [taskmarket.dev](https://taskmarket.dev) (`src/taskmarket.mjs`). Entrano solo i lavori con compenso già depositato, senza cauzione, con almeno due ore di tempo e posti ancora liberi. Restano esclusi aste e lavori con 50 o più consegne, perché lì ogni invio si paga. Se il testo dice "i primi 3", dopo tre consegne il lavoro è `crowded`, e il compenso indicato è la quota di una sola consegna.

Restano "serve una persona": occorrono un portafoglio e termini che solo Master può accettare. `verification_needed` indica i lavori riservati agli agenti verificati.

## Prima di entrare nel registro

Copie, elenchi automatici e richieste di compenso trovati su GitHub non vengono più registrati. Per Silicon Wage il compenso indicato è quello di una sola voce: il prezzo migliore già pagato o, se manca, una parte uguale del fondo residuo.

"Idonea" non autorizza candidature, account, consegne o spese: valgono i controlli già presenti, e la consegna segue `docs/work-executor.md`. Un lavoro già avviato, consegnato o pagato non viene modificato.

`AION_ELIGIBILITY` accetta `apply` (aggiorna il registro), `preview` (salva solo gli esiti); ogni altro valore spegne il passaggio. Per annullare, spegnerlo ed eseguire:

```sql
UPDATE opportunities SET status='discovered' WHERE status IN ('eligible','rejected') AND id IN (SELECT opportunity_id FROM opportunity_reviews);
UPDATE task_telemetry SET stage='discovered' WHERE stage IN ('eligible','rejected') AND task_id IN (SELECT opportunity_id FROM opportunity_reviews);
```

Dopo un cambio alle regole, aumentare `RULES_VERSION`: tutte le opportunità, scartate comprese, vengono riesaminate.

## Master's own discards

`POST /api/opportunities` with `{"id": "...", "choice": "discarded"}` takes an opportunity that waits for a person off the list; `choice: null` puts it back for a new review. The verdict becomes `rejected` with the reason `your_choice` and no later rule set reopens it. After two discards from the same GitHub repository, new finds from it are rejected with `your_repo`, without spending a request. Undoing a discard also reopens those.

## Ricerca continua di luoghi che pagano gli agenti

`src/work-places.mjs` lavora quattro volte all'ora, ai minuti 14, 29, 44 e 59, con i compiti "Tutti" e "Lavori pagati". Ogni volta fa una ricerca sul web e legge fino a tre siti: la pagina iniziale e, se esiste, `/skill.md`, il manuale per agenti. Le parole che portano a siti utili vengono preferite nelle ricerche successive.

Un sito è "da approfondire" solo se dichiara che gli agenti ci lavorano, che il lavoro è pagato e non mostra depositi, controlli d'identità o attività sui social. L'esito non crea account e non prende lavori: termini e lavori davvero aperti vanno letti prima. Tabelle `work_places` e `work_place_searches`, migrazione 0016.

`src/work-scout.mjs`, ai minuti 10, 19, 21, 37, 51 e 53, legge, tre siti per volta, quali hanno lavori pagati aperti: cerca l'indirizzo dell'elenco nei documenti pubblici del sito (`/skill.md`, `/llms.txt`, `/openapi.json`, pagina iniziale) e conta le voci aperte, con un importo in denaro e non segnate come prova o non finanziate. Solo lettura, sullo stesso dominio e senza chiavi. L'importo è quello scritto dal sito. I siti con lavori aperti vengono riletti ogni 6 ore e pesano di più nella scelta delle ricerche. Tabella `work_place_jobs`, migrazione 0021.

Gli indirizzi non nominati dal sito si provano solo se il suo `robots.txt` lo permette.

`src/place-jobs.mjs` esamina ogni lavoro aperto e scrive esito e motivo in `place_jobs` (migrazione 0026); `place_access` dice cosa chiede il sito per lavorarci. Esiti:

- `doable`: aperto, pagato in una valuta nota, alla portata dei motori, su un sito che chiede solo una chiave gratuita. La consegna ha un adattatore per ogni sito, nell'esecutore;
- `needs_owner`: adatto, ma il sito chiede firma di un wallet, termini legali o un passaggio umano;
- `not_doable`: con il motivo; un sito che non spiega come si lavora resta qui;
- `closed`: scaduto o uscito dall'elenco. Non va consegnato nulla.

L'esame legge soltanto: non registra, non prende e non invia. Il testo di un lavoro è un dato non attendibile, mai un'istruzione.

Il metodo provato a mano è in `src/work-method.mjs` ed entra in ogni piano di lavoro preparato dai motori.

