# Prima integrazione dei servizi trovati da Regia (25/12/2026)

Cinque connettori, nessun servizio a pagamento. AI SENSE è uno strumento pubblico, non un LLM.
I quattro motori sono disabilitati all'inizio. Nessun acquisto di crediti, carta, ricarica, auto-recharge o fatturazione a consumo.
Usare solo account dedicati al progetto e verificare piano, condizioni di uso commerciale, trattamento dei dati, modello gratuito e assenza di fatturazione.
Non inviare chiavi a chat, repository, D1 o registri. Le prove usano dati pubblici/sintetici.

| Motore | Modello fisso | Limite pilota AION | Fonte |
| --- | --- | --- | --- |
| FreeAgent | fa-smart | 10 richieste/giorno, 2/min | https://freeagent.cv/ |
| CLOD | clod/gemma-4-31b-it | 45/giorno, 3/min | https://clod.io/pricing |
| TalosAPI | llama-3.3-70b:free | 10/giorno, 2/min | https://talosapi.com/pricing/free |
| Gonka Broker | deepseek-ai/DeepSeek-V4-Flash-0731 | 2/giorno, 1/min | https://gonkabroker.com/free-llm-api/ |
| AetherComputee | qwen-4-35b | 60/giorno, 2/min | https://aethercomputee.com/docs |
| AI SENSE | UUID pubblico (GET senza parametri) | 1/giorno per diagnostica | https://aisense.no/free-public-apis |

I limiti pilota sono intenzionalmente molto più bassi di quelli pubblicizzati. Il limite dell'input è 12.000 byte incluse le istruzioni e l'output è al massimo 1.800 token; byte e token non sono la stessa unità, perciò l'effettivo consumo va verificato nel pannello del fornitore. Gonka rinnova mensilmente e può richiedere verifica telefonica; nessun deposito o credito postpagato. Aether richiede il claim manuale giornaliero previsto dal suo piano.
Non si tenta di aggirare tali vincoli. Le quote effettive e i consumi di altri client non sono deducibili dalle prenotazioni di AION.

## Attivazione dopo il deploy

1. Creare le chiavi gratuite nei pannelli dei fornitori. Non confermare finché non è stata esclusa ogni possibilità di addebito e verificato l'ID del modello.
2. Cloudflare Workers & Pages → aion-control → Settings → Variables and Secrets. Il test esistente rileva 64 binding: verificare i binding reali e liberare con cautela uno slot se necessario (solo dopo aver verificato una variabile realmente inutilizzata). Non eliminare chiavi o variabili operative.
3. Aggiungere **un solo Secret** chiamato AION_SCOUT_KEYS. Esempio non reale, includere solo i provider verificati:
   ```json
   {"freeagent":{"key":"CHIAVE_GENERATA","freeOnly":true},"talos":{"key":"CHIAVE_GENERATA","freeOnly":true}}
   ```
   In alternativa, coppie AION_FREEAGENT_KEY + AION_FREEAGENT_ZERO_SPEND=confirmed, analoghe per TALOS, GONKA, AETHER. Nessuna configurazione di URL/modello arbitraria.
4. Con routing D1 e quota globale confermati, il cron registra automaticamente le righe nuove e abilita soltanto gli account esplicitamente confermati, ancora mai testati e non bloccati. Non serve più l'UPDATE manuale per le nuove righe. Sono riconosciuti anche `TALOSAPI_API_KEY`, `GONKABROKER_API_KEY`, `GONKA_BROKER_API_KEY`, `AETHERCOMPUTEE_API_KEY`; serve sempre la rispettiva conferma `AION_<PROVIDER>_ZERO_SPEND=confirmed`. Alias in conflitto non selezionano una chiave a caso.
5. Il cron diagnostico esegue un problema aritmetico fisso; la prenotazione atomica vieta uso ordinario fino al risultato esatto, con lo stesso modello. AI SENSE usa un GET UUID validato, senza chiave e senza inviare dati dell'agente. Risultato in Monitor IA / diagnostica. Un HTTP 402 disabilita immediatamente il nuovo motore.
6. Verificare anche la fatturazione effettiva nel pannello del provider. Non interpretare il test riuscito come una prova dei costi o della qualità avanzata; prima di scalare, provare attività più complesse e quote reali. I motori non si devono usare con dati confidenziali senza ulteriore valutazione.

## Monitoraggio

```sql
SELECT i.provider,i.enabled,i.zero_cost_verified,i.status,i.successful_calls,i.failed_calls,
       d.status AS diagnostica,d.model,d.error,d.finished_at
FROM ai_infrastructure i LEFT JOIN ai_provider_diagnostics d USING(provider)
WHERE i.provider IN ('aisense','freeagent','talos','gonka','aether');
```

Per interrompere un nuovo provider impostare enabled=0 e revocare/rimuovere la relativa chiave. Non riattivare automaticamente righe già testate o bloccate. L'allenamento conserva atomicamente fino a due chiamate giornaliere per la produzione, una nel caso del pilota da due chiamate. I limiti locali si aggiornano dal codice; non alzarli direttamente in D1. Nessuna modifica alle quote dei motori precedenti.
