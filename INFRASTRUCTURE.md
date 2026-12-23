# AION · Contabilità delle infrastrutture

Il cron principale con AION_D1_ROUTING=yes inizializza il catalogo e i registri D1. La pagina Monitor IA legge GET /api/infrastructure con la stessa autenticazione del centro operativo. Manager e Contabilità mostrano il riepilogo UTC.

- provider_quota registra prenotazioni. Un errore non restituisce quota.
- ai_daily_usage registra esiti e misure dichiarate dalla risposta a partire dal rilascio. Le somme possono essere parziali. Nessuna conversione da token a neuroni.
- ai_daily_costs accetta un totale documentato per fornitore e giorno UTC YYYY-MM-DD. Usare valuta ISO a tre lettere, amount_micros in milionesimi e un riferimento alla prova. Un importo zero richiede prova. Nessuna modifica a pagamenti o AIONC.
- L’osservazione OpenRouter scade dopo dieci minuti o al cambio giorno. La quota effettiva è limitata anche dalle prenotazioni successive alla lettura. Non condividere la quota con altri client senza un limite rigido lato fornitore.
- Gli altri motori usano limiti D1 verificati dall’operatore. Quote in token o unità di calcolo richiedono un blocco di spesa esterno prima dell’abilitazione. Un contatore di richieste da solo è insufficiente.

## Configurazione

Nel Worker, sezione Runtime variables and secrets, AION_PROVIDER_OPENAPI accetta una mappa JSON di frammenti OpenAPI 3. Esempio ridotto per un nuovo servizio locale.

```json
{"local_demo":{"openapi":"3.1.0","info":{"version":"1.0"},"paths":{"/v1/chat/completions":{"post":{"responses":{"200":{"headers":{"X-RateLimit-Remaining":{}}}}}}}}}
```

Il cron salva versione, autenticazione riconosciuta e nomi degli header di quota. Non scarica URL e non importa credenziali. Il nuovo fornitore nasce disabilitato. I nomi local_ usano il connettore locale, gli altri richiedono un adattatore cloud esplicito. Rimuovere una specifica non elimina lo storico.

Per ciascun motore locale associare in Bindings un servizio privato AION_<NOME>_HOST che espone POST /v1/chat/completions e gestisce internamente l’autenticazione. Impostare AION_<NOME>_MODEL. Solo dopo verifica di compatibilità e blocco costi sono ammessi i rispettivi suffissi _COMPATIBILITY e _ZERO_SPEND con valore confirmed. I nomi delle variabili sono maiuscoli. Il manager richiede almeno due fornitori idonei, AION_GLOBAL_QUOTA_REVIEWED=yes e AION_SCHEDULER_ENABLED=yes. Nessun servizio locale viene pubblicato su Internet.

Verificare ai_infrastructure.enabled e zero_cost_verified, ai_provider_limits.reviewed, daily_limit, minute_limit, evidence_ref e reviewed_at per ogni fornitore. Non abilitare in massa. Prima del rilascio eseguire node --test tests/*.test.mjs con Node 24.

## Diagnostica del Monitor IA

Wrangler imposta AION_D1_ROUTING=yes. Al primo cron il registro crea i record mancanti disabilitati. Prima del passaggio da limiti nelle variabili a D1, verificare che i limiti autorizzati siano registrati. I record privi di riferimento o data restano esclusi.

Il riepilogo distingue idoneità D1, canali pronti e fornitori con almeno un esito positivo oggi UTC. Pronto indica che la configurazione consente di tentare una richiesta. Le chiamate dipendono anche dai lavori disponibili. Il manager rispetta AION_PAUSED e usa la stessa chiave OpenRouter della sonda. In caso di chiavi diverse resta disponibile solo il pool verificato. Il dettaglio di ciascuna voce elenca i blocchi e i canali senza mostrare chiavi o riferimenti alle fatture.
