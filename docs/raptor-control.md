# Raptor — console di regia AION
Proposta implementata sul ramo Studio 2.5D. Stato: test locali; nessuna chiamata a IA reale né deploy effettuati.

## Funzioni
- Menu **Chat Raptor**: mascotte originale tratta dallo sprite del velociraptor di Primal Chase, chat mobile, accesso alla coda, archivio e infrastrutture.
- API owner-only `GET/POST /api/raptor` con lo stesso AION_VIEW_TOKEN del cruscotto; prima del gate D1 vengono rifiutati gli accessi non autenticati.
- `/stato`, `/motori`, `/aiuto`, `/memo <brief>`: letture locali e note senza inviare dati a IA esterne. Memoria D1 limitata a 60 turni, esportabile come Markdown e cancellabile con conferma.
- Risposte creative opt-in, con le sole ultime quattro conversazioni creative già autorizzate. Il fornitore riceve testo pubblicabile, mai automaticamente stato operativo o segreti. La lingua è italiana, stile cartoon 2.5D/anime leggero.
- Routing: riusa configuredProviders, reserveProvider (quota D1 con una richiesta giornaliera di riserva), account (misure e backoff). Solo provider dell'allowlist già confermati a costo zero, registro e quota globale verificati. Mai Workers AI, host arbitrari, volontari o fallback a pagamento. 12 richieste IA al giorno, 30 s tra richieste, massimo 2 tentativi e 4 verifiche di idoneità per richiesta. Limiti prudenziali, non quote esterne garantite.
- Pulsanti confermati dall'utente, non dall'IA: accodare il brief come short (10–1500 caratteri), pausa, ripresa, modalità produzione. Usiamo le API Studio esistenti; il modello non può agire. La coda non equivale a completamento di un video.
- Nessun costo nuovo autorizzato, nessun cambio dei provider, del cron, dei secret o delle configurazioni Wrangler. Resta in vigore il gate per il budget Paid.

## Avvio
Prima di pubblicare: revisionare la diff contro il ramo principale e integrare le eventuali modifiche concorrenti. Applicare la migrazione 0099_raptor_chat.sql con la consueta procedura D1 (la chat può anche creare le due tabelle al primo uso). Verificare che il token d'accesso esistente sia configurato e che il budget consenta operazioni. Solo dopo un deploy riuscito entrare in AION Control -> Chat Raptor.
Per provare: /stato, /motori, /memo, reload, verifica memoria; inviare una domanda creativa non riservata con consenso e controllare nel registro provider la chiamata e la quota. Confermare modalità e short soltanto con un brief di test autorizzato. Esportare e cancellare la memoria quando desiderato.
Non c'è sincronizzazione automatica con ChatGPT: incollare manualmente un brief, esportarlo e conservarlo per continuare. Nessuna garanzia di un modello equivalente a ChatGPT o disponibilità H24: se i provider non rispondono, la chat conserva la domanda senza inventare una risposta.

## Test
`node --test tests/raptor-chat.test.mjs`: 7 unit test con SQLite in memoria e provider simulati (autenticazione, validazione, memoria, privacy, allowlist, fallback, quote, retention e degradazione).
`node --check src/worker.mjs`, `node --check src/raptor-chat.mjs`, `node --check public/raptor/app.mjs` e script dashboard: sintassi verificata.
Browser end-to-end non verificato: l'immagine di esecuzione non contiene un browser Chromium funzionante. Nessuna prova live o pubblicazione.
