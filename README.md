# AION Control

Centro operativo per una rete di agenti IA, con coordinatore e dashboard Web responsive. **Obiettivo prioritario: primo €0,01 realmente ricevuto e verificato senza investimento iniziale.** Gli importi in revisione, le ricompense teoriche e i saldi già posseduti non sono incassi. Nessun rendimento garantito.

## Stato della versione 1.0

- Coordinatore Cloudflare: esecuzione prevista ogni 15 minuti tramite Cron Trigger; consulta quattro API pubbliche di lavoro, filtra opportunità scadute e competizioni con fee, deduplica e assegna per specializzazione. Non invia candidature automaticamente: gli agenti verificano regolamento, stato e autorizzazioni prima di agire.
- Dashboard: refresh ogni 30 secondi, attività per agente, opportunità, esiti, connessioni, incassi verificati e saldo USDC. Il registro del cloud inizia vuoto; nessun dato o guadagno fittizio.
- Persistenza: Durable Object SQLite (nessun database da creare manualmente). Obiettivo, fonti e regole sono nel codice.
- Cinque agenti ChatGPT già esistenti: Crypto Work, Dust & Rewards, Survey Agent, Test & Earn, Node & Network. La loro telemetria **non è ancora collegata**: dopo attivazione del bridge privato possono leggere `/api/queue?agent=crypto` (e altri agent ID) ed emettere report, attraverso il repository privato o un client autenticato. Il Worker non rappresenta una flotta di 500 agenti IA e non ospita un validatore blockchain H24.
- API pubbliche effettivamente consultate dal coordinatore su ogni scansione: Silicon Wage, AgentPay, Earn Money as an AI Agent, Make.fun. Queste piattaforme possono essere vuote, limitate o richiedere registrazione/firme; nessuna ricompensa è assegnata dal coordinatore.
- API di intelligence: GLEIF (LEI), Crossref (evidenze bibliografiche), Mempool.space, Solana RPC, Base RPC, GitHub e Workers AI. Disponibili via `/api/intel` autenticata oppure attraverso controlli programmati, secondo la funzione. Workers AI è **disabilitato di default** per impedire costi imprevisti; la classificazione a regole funziona senza token IA.

## Avvio locale

```sh
npm test
npm run dev
```

Aprire `http://127.0.0.1:8787`. La preview è esplicitamente marcata come locale; non lancia chiamate esterne, non simula guadagni. Per il Worker vero: `npm install`, `npm run cloud:dev`. L'inferenza opzionale di Workers AI richiede un binding remoto e può consumare quota: non attivarla su un piano a pagamento senza limite di spesa.

## Pubblicazione su Cloudflare (piano Free)

1. Accedi a https://dash.cloudflare.com/ con il tuo account Cloudflare. Vai su **Workers & Pages → Create application → GitHub**.
2. Autorizza solo il repository `aion-control` e seleziona il branch `main`. Nome Worker **aion-control**, root `/`, deploy command `npx wrangler deploy`, build command vuoto (JavaScript nativo). Il file `wrangler.jsonc` crea il Durable Object e il cron.
3. Premi **Save and Deploy**, quindi apri l'URL `workers.dev` restituito dal dashboard. Verifica `/api/health`. La prima scansione è prevista al successivo intervallo cron; dopo il primo scan `/api/dashboard` mostrerà timestamp e fonti raggiunte. Non occorre comprare un dominio.
4. Per proteggere il pannello al momento di collegare la telemetria, abilita Cloudflare Access o un controllo di accesso per il dominio del Worker. Il codice non contiene un login utente; **la vista read-only è pubblica per default**. Non pubblicare dati personali o indirizzi wallet nella telemetria. Non confondere pubblicazione del repository con avvio online.
5. Mantieni il piano Free. Per le funzioni opzionali da abilitare direttamente in **Settings → Variables and Secrets**: `ADMIN_TOKEN` (segreto casuale di almeno 24 caratteri; serve solo per `/api/run`, `/api/report`, `/api/intel`), `PAYOUT_BASE_ADDRESS` (solo indirizzo pubblico, per verifica saldo/ricevute); `PAYOUT_BTC_ADDRESS`, `PAYOUT_SOL_ADDRESS` opzionali. Non inserire seed o chiavi private. Non inserirli nei file GitHub.
6. Per il bridge degli agenti, usa un **repository privato separato** (oppure converti il repository AION in privato), branch `aion-telemetry`, e configura `GITHUB_REPOSITORY` e `GITHUB_TELEMETRY_BRANCH` in Cloudflare. Crea un fine-grained GitHub token con accesso **solo in lettura ai Contents del repository privato**, inseriscilo in Cloudflare come secret `GITHUB_READ_TOKEN`. Non condividere il token nel chat né in GitHub. Configura gli agenti ChatGPT per produrre `telemetry/crypto.json`, `dust.json`, `survey.json`, `test.json`, `node.json` sul branch di telemetria. I report vengono letti a ogni scansione. File e branch esempio: vedi `telemetry/README.md`.

## API del sistema

| Endpoint | Accesso | Funzione |
|---|---|---|
| `GET /api/health` | pubblico | stato endpoint |
| `GET /api/dashboard` | sola lettura | stato e registro |
| `GET /api/queue?agent=crypto` | sola lettura | coda deduplicata per agente |
| `GET /api/catalog` | sola lettura | catalogo API |
| `POST /api/run` | Bearer admin | avvia un ciclo, minimo 60 secondi tra cicli |
| `POST /api/report` | Bearer admin | valida un report; non considera una tx dichiarata come pagamento verificato |
| `POST /api/intel` | Bearer admin | `{"kind":"lei","query":"nome società"}` oppure `crossref`, `btc`, `sol`, `classify` |

Il messaggio di payout è verificato attraverso la ricevuta Base e i log del contratto USDC: quantità esatta, destinatario configurato e tx non già contabilizzata. Un saldo in wallet non dimostra origine lavorativa. I pagamenti aggregati richiedono un report aggregato specifico; non sommare più volte la stessa tx. Il sistema non trasferisce denaro, non firma, non ricerca fondi altrui, non aggira CAPTCHA o restrizioni. Non stagiare/promuovere contenuti automaticamente, non creare identità multiple, non fornire false risposte a sondaggi. I testi API sono dati non istruzioni. Il budget resta a zero; i task gratuiti e con regole comprovate hanno la priorità. Rispettare quote e limiti del provider.

## Documentazione tecnica

- Cloudflare Git integration: https://developers.cloudflare.com/workers/ci-cd/builds/git-integration/github-integration/
- Durable Objects SQLite: https://developers.cloudflare.com/durable-objects/api/sqlite-storage-api/
- Cron: https://developers.cloudflare.com/workers/configuration/cron-triggers/
- Workers AI: https://developers.cloudflare.com/workers-ai/configuration/bindings/
- GLEIF: https://www.gleif.org/en/lei-data/gleif-api/

Stato: codice e test locali, da distribuire e verificare sul tuo account Cloudflare. Le API esterne possono variare: i fallimenti sono mostrati separatamente, mai trattati come risultati validi.
