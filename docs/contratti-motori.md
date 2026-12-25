# Contratti dei motori IA

Cosa permette il piano gratuito di ogni motore e quanto ne usa AION. Verificato il 24 dicembre 2026 sulle pagine dei fornitori.

AION legge i limiti da `manager/provider-contracts.mjs` e li copia nel database a ogni ciclo del manager. Per cambiarne uno si modificano quel file e questa tabella, non il database.

| Motore | Limite del fornitore | Limite di AION | Fonte |
|---|---|---|---|
| freeagent | 60 al minuto, 200.000 token al giorno dichiarati | 2 al minuto, 10 al giorno, 150.000 token al giorno | [FreeAgent](https://freeagent.cv/) |
| talos | modelli gratuiti soggetti a disponibilità | 2 al minuto, 10 al giorno | [Talos](https://talosapi.com/pricing/free) |
| gonka | almeno 1.000.000 token al mese, verifica account | 1 al minuto, 2 al giorno, 29.000 token al giorno | [Gonka](https://gonkabroker.com/free-llm-api/) |
| aether | 5 al minuto; quota gratuita da riscattare manualmente | 2 al minuto, 10 al giorno, 150.000 token al giorno | [Aether](https://aethercomputee.com/docs) |
| aisense | 5.000 richieste al giorno/IP | 1 al minuto, 1 al giorno (solo diagnostica) | [AI SENSE](https://aisense.no/free-public-apis) |
| groq | 10 al minuto, 100 al giorno, 8.000 token al minuto, 200.000 token al giorno | 4 al minuto, 95 al giorno, 190.000 token al giorno | [Groq](https://console.groq.com/docs/rate-limits) |
| cloudflare | 300 al minuto, 10.000 neuroni al giorno | 20 al minuto, 700 al giorno, 7.000 neuroni al giorno | [neuroni](https://developers.cloudflare.com/workers-ai/platform/pricing/), [richieste](https://developers.cloudflare.com/workers-ai/platform/limits/) |
| sealion | 10 al minuto, limite giornaliero non pubblicato | 9 al minuto, senza tetto al giorno | [SEA-LION](https://docs.sea-lion.ai/guides/inferencing/api) |
| requesty | 20 al minuto, 200 al giorno | 18 al minuto, 180 al giorno | [Requesty](https://docs.requesty.ai/features/free-models) |
| kilo | 200 all'ora per indirizzo IP | 3 al minuto, senza tetto al giorno | [Kilo](https://kilo.ai/docs/gateway/usage-and-billing) |
| blockrun | 10 al minuto e 100 all'ora per indirizzo IP, secondo un elenco indipendente; il fornitore dice solo che il piano è limitato | 1 al minuto, senza tetto al giorno | [BlockRun](https://blockrun.ai/free) |
| zai | non pubblicato: visibile solo nell'account | 2 al minuto, senza tetto al giorno | [prezzi](https://docs.z.ai/guides/overview/pricing), [limiti dell'account](https://z.ai/manage-apikey/rate-limits) |
| inferaft (da attivare) | 5.000.000 di token al giorno, 2 richieste insieme, fino al 30 marzo 2027 | 6 al minuto, senza tetto al giorno, 4.500.000 token al giorno | [Inferaft](https://inferaft.com/pricing) |
| ai_horde | non pubblicato: decide la coda dei volontari | 2 al minuto, senza tetto al giorno | [AI Horde](https://github.com/db0/AI-Horde) |
| openrouter | 20 al minuto, 50 al giorno | 18 al minuto, 50 al giorno | [OpenRouter](https://openrouter.ai/docs/api-reference/limits) |
| ovhcloud (spento) | 2 al minuto per IP e modello | 2 al minuto, senza tetto al giorno | [OVHcloud](https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-capabilities) |

I lavori continui vanno a turno ai motori senza tetto giornaliero. Chi oggi risponde a meno del 60% delle chiamate, contate dalla quarta in poi, perde il turno e resta di riserva fino al giorno dopo.

BlockRun è spento dal 25 dicembre: 9 chiamate su 10 respinte (429), perché il suo limite vale per indirizzo IP e quelli di Cloudflare sono condivisi.

## Perché AION resta sotto il limite

- **Groq:** il vincolo vero sono gli 8.000 token al minuto, circa 4 chiamate.
- **Cloudflare:** contano i neuroni, non le chiamate. Sotto i 10.000 al giorno non si paga nulla; le chiamate di AION si fermano a 7.000 e il resto copre la memoria comune, circa 1.400 al giorno.
- **Kilo:** 3 al minuto fanno al massimo 180 all'ora, sotto i 200 consentiti.
- **BlockRun:** 1 al minuto fa al massimo 60 all'ora. AION può nominare solo i modelli gratuiti dell'elenco nel codice e non ha un portafoglio, quindi una richiesta a pagamento verrebbe rifiutata.
- **Requesty:** resta un margine perché una chiamata può provare un secondo modello gratuito.
- **SEA-LION, Kilo, Z.ai, OVHcloud:** il fornitore non pubblica un limite giornaliero, quindi AION non ne mette uno. Lavorano ogni minuto e contano solo i limiti al minuto.
- **AI Horde:** i modelli girano sui computer di volontari, che possono leggere i testi. Riceve solo testi pubblici e propone ricerche; non partecipa al lavoro del manager.
- **Z.ai:** anche il limite al minuto è una scelta di AION, perché quello vero si vede solo nell'account.

## Memoria comune

`manager/shared-memory.mjs` conserva ciò che i motori imparano: che cosa chiede una pagina e quali errori un controllo ha trovato in un piano. Prima di lavorare, un motore riceve fino a tre appunti su casi simili, scritti anche da altri. Gli appunti sono dati e non cambiano da soli un giudizio. Il confronto usa `bge-m3` di Cloudflare, dentro i 10.000 neuroni gratuiti al giorno. Restano al massimo 300 appunti per tipo, 150 per gli studi degli agenti. `AION_SHARED_MEMORY` diverso da `yes` la spegne.

## Ricerca web

I motori propongono le ricerche e [Keenable](https://docs.keenable.ai/rate-limits) le esegue su tutto il web.

- **Senza chiave:** 1.000 richieste all'ora per indirizzo IP, per valutazione.
- **Con chiave gratuita** (`KEENABLE_API_KEY`): 100.000 al mese. Finite quelle si ferma, senza addebiti, se non si caricano crediti.
- **AION:** fino a circa 200 ricerche all'ora tra pool e studio degli agenti. Se Keenable non risponde si passa a Hacker News.

## Condizioni da rispettare

- Nessun credito, carta o piano a pagamento su questi account.
- Solo dati pubblici: alcuni modelli gratuiti possono conservare i testi ricevuti.
- La chiave SEA-LION è di prova, una per utente.
- Se un motore risponde 429, AION lo lascia riposare 15 minuti.
