# Contratti dei motori IA

Cosa permette il piano gratuito di ogni motore e quanto ne usa AION. Riesaminato il 26 dicembre 2026 sulle pagine dei fornitori.

AION legge i limiti da `manager/provider-contracts.mjs` e li copia nel database a ogni ciclo del manager. Per cambiarne uno si modificano quel file e questa tabella, non il database.

| Motore | Limite del fornitore | Limite di AION | Fonte |
|---|---|---|---|
| freeagent | 60 al minuto, 200.000 token al giorno dichiarati da Regia, non riconfermati dalla fonte pubblica | 2 al minuto, 10 al giorno, 150.000 token al giorno | [FreeAgent](https://freeagent.cv/) |
| talos | modelli gratuiti soggetti a disponibilità, senza numeri pubblicati | 2 al minuto, 10 al giorno | [Talos](https://talosapi.com/pricing/free) |
| clod | 50 al giorno e 200.000 token al giorno sui tre modelli gratuiti; finita la quota risponde con un errore, mai a pagamento | 3 al minuto, 47 al giorno, 180.000 token al giorno | [CLOD](https://clod.io/pricing) |
| gonka | almeno 1.000.000 token al mese, verifica account | 1 al minuto, 2 al giorno, 29.000 token al giorno | [Gonka](https://gonkabroker.com/free-llm-api/) |
| aether | 5 al minuto, 5M token/giorno da riscattare manualmente, 50M/mese | 2 al minuto, 60 al giorno, 900.000 token al giorno | [Aether](https://aethercomputee.com/docs) |
| freeai | 60 al minuto, 30.000 token al giorno, 1.000 richieste al mese, solo modelli autonomi gratuiti | 1 al minuto, 20 al giorno, di cui 18 per i disegni (SDXL, circa 1.000 token l'uno), 27.000 token al giorno | [Free.ai](https://free.ai/developer/) |
| kitani | 200 al giorno e 20 al minuto per conto, senza carta; capacità condivisa | 19 al minuto, 190 al giorno | [Kitani](https://admin.kitani.ai/docs/free-tier) |
| freeaicom | nessun limite al minuto o al giorno pubblicato, disponibilità variabile, percorsi a 0 dollari | 4 al minuto, 1.000 al giorno | [FreeAI.com](https://www.freeai.com/docs) |
| dlnew | circa 10M token a settimana solo con il 95,5% di cache; senza cache circa 640.000; a quota finita si ferma, senza addebiti | 2 al minuto, 60 al giorno, 85.000 token al giorno | [dl.new](https://dl.new/free) |
| inferall (spento) | 25 chiamate gratuite riuscite al giorno senza carta | 1 al minuto, 23 al giorno | [InferAll](https://inferall.ai/docs/rate-limits) |
| modelscope | Quote a crediti gratuiti da attività, nessun saldo pagato ammesso; modello Qwen4 fisso | 1 al minuto, 2 al giorno (spento dal 27/12/2026: risponde 403 e l'uso commerciale non è confermato) | [ModelScope](https://www.modelscope.ai/models/Qwen/Qwen4-35B-A3B) |
| jina | Reader base anonimo: 20 richieste al minuto per IP, nessuna quota giornaliera pubblicata | 1 al minuto, 20 al giorno (pilota prudenziale senza chiave; prima diagnostica) | [Jina](https://jina.ai/pricing/) |
| tavily | 1.000 crediti al mese; ricerca base un credito | 1 al minuto, 20 al giorno | [Tavily](https://www.tavily.com/pricing) |
| lyrenth | 2.000 documenti/mese, piano Free; quota account verificata prima di ogni lettura | 1 al minuto, 61 al giorno (massimo 1.891 in 31 giorni; stop al 95% della quota account) | [Lyrenth](https://www.lyrenth.com/pricing) |
| firecrawl | 1.000 crediti al mese; scrape base di una pagina | 1 al minuto, 20 al giorno | [Firecrawl](https://www.firecrawl.dev/pricing) |
| browserbase_search | Free: 1.000 richieste/mese, 120 al minuto | 1 al minuto, 29 al giorno, 950 al mese | [Browserbase](https://docs.browserbase.com/account/billing/plans) |
| browserbase_fetch | Free: 1.000 richieste raw/mese, 300 al minuto | 1 al minuto, 29 al giorno, 950 al mese | [Browserbase](https://docs.browserbase.com/account/billing/plans) |
| pollinations | 20 al minuto, 2.000 in 24 ore sui modelli zero-price; saldo Quest positivo | 1 al minuto, 1 al giorno (spento dal 27/12/2026: nessun piano gratuito stabile; sola diagnostica, catalogo verificato prima della chiamata) | [Pollinations](https://gen.pollinations.ai/docs/tag/models) |
| aisense | 5.000 richieste al giorno/IP | 1 al minuto, 1 al giorno (solo diagnostica) | [AI SENSE](https://aisense.no/free-public-apis) |
| groq | 10 al minuto, 100 al giorno, 8.000 token al minuto, 200.000 token al giorno | 1 al minuto, 90 al giorno, 180.000 token al giorno (al massimo 8.000 per chiamata; una chiamata senza misura conta 1.500) | [Groq](https://console.groq.com/docs/rate-limits) |
| cloudflare | 300 al minuto, 10.000 neuroni al giorno | 20 al minuto, 700 al giorno, 7.000 neuroni al giorno | [neuroni](https://developers.cloudflare.com/workers-ai/platform/pricing/), [richieste](https://developers.cloudflare.com/workers-ai/platform/limits/) |
| sealion | 10 al minuto, limite giornaliero non pubblicato | 9 al minuto, senza tetto al giorno | [SEA-LION](https://docs.sea-lion.ai/guides/inferencing/api) |
| requesty | 20 al minuto, 200 al giorno | 19 al minuto, 190 al giorno | [Requesty](https://docs.requesty.ai/features/free-models) |
| kilo | 200 all'ora per indirizzo IP | 3 al minuto, senza tetto al giorno | [Kilo](https://kilo.ai/docs/gateway/usage-and-billing) |
| blockrun | 10 al minuto e 100 all'ora per indirizzo IP, documentati dal fornitore | 1 al minuto, senza tetto al giorno | [BlockRun](https://blockrun.ai/docs/api-reference/rate-limits) |
| zai | non pubblicato: visibile solo nell'account | 1 al minuto, 60 al giorno | [prezzi](https://docs.z.ai/guides/overview/pricing), [limiti dell'account](https://z.ai/manage-apikey/rate-limits) |
| inferaft | 5.000.000 token al giorno su DeepSeek V4.1 Flash (10.000.000 fino all'8 gennaio 2027), 4.000.000 in 5 ore, 2 richieste insieme, senza carta | 4 al minuto, 1.000 al giorno, 4.500.000 token al giorno | [Inferaft](https://inferaft.com/pricing) |
| ai_horde | non pubblicato: decide la coda dei volontari | 2 al minuto, senza tetto al giorno | [AI Horde](https://github.com/db0/AI-Horde) |
| openrouter | 20 al minuto, 50 al giorno | 19 al minuto, 47 al giorno | [OpenRouter](https://openrouter.ai/docs/api-reference/limits) |
| ovhcloud (spento) | 2 al minuto per IP e modello | 1 al minuto, senza tetto al giorno | [OVHcloud](https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-capabilities) |

I lavori continui privilegiano capacità, affidabilità e disponibilità. Il tasso di risposta inferiore al 60% dopo almeno quattro tentativi riduce la preferenza del motore; una volta concluso il cooldown può essere usato come riserva, nel rispetto dei limiti e della diagnostica.

BlockRun è spento dal 25 dicembre: 9 chiamate su 10 respinte (429), perché il suo limite vale per indirizzo IP e quelli di Cloudflare sono condivisi.

## Perché AION resta sotto il limite

- **Groq:** una sola chiamata al minuto, che pesa al massimo 8.000 (byte UTF-8 delle istruzioni e input + token di output), in media circa 1.500 token. Una chiamata senza misura conta quanto la media.
- **Cloudflare:** contano i neuroni, non le chiamate. Sotto i 10.000 al giorno non si paga nulla; sul piano Paid il binding resta bloccato perché oltre la quota l'inferenza è fatturata separatamente.
- **Kilo:** 3 al minuto fanno al massimo 180 all'ora, sotto i 200 consentiti.
- **BlockRun:** 1 al minuto fa al massimo 60 all'ora. AION può nominare solo i modelli gratuiti dell'elenco nel codice e non ha un portafoglio, quindi una richiesta a pagamento verrebbe rifiutata.
- **Requesty:** una prenotazione corrisponde a una sola richiesta esterna, senza fallback a pagamento; solo una lista fissa verificata e un conto senza credito.
- **SEA-LION, Kilo, OVHcloud:** il fornitore non pubblica un limite giornaliero, quindi AION applica un massimo tecnico finito pari alla cadenza al minuto per 1440. Assenza di quota pubblicata non significa gratuità illimitata.
- **AI Horde:** i modelli girano sui computer di volontari, che possono leggere i testi. Riceve solo testi pubblici e propone ricerche; non partecipa al lavoro del manager.
- **Z.ai:** anche il limite al minuto è una scelta di AION, perché quello vero si vede solo nell'account.

## Memoria comune

`manager/shared-memory.mjs` conserva ciò che i motori imparano: che cosa chiede una pagina e quali errori un controllo ha trovato in un piano. Prima di lavorare, un motore riceve fino a tre appunti su casi simili, scritti anche da altri. Gli appunti sono dati e non cambiano da soli un giudizio. Il confronto usa `bge-m3` solo quando il binding AI è autorizzato; sul piano Paid resta disabilitato dal Budget Guardian. Restano al massimo 300 appunti per tipo, 150 per gli studi degli agenti. `AION_SHARED_MEMORY` diverso da `yes` la spegne.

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

### Verifiche del 28 dicembre

- **Kitani:** `https://api.kitani.ai/v1/chat/completions`, modello gratuito fisso `qwen/qwen4-35b-a3b`; 200 richieste al giorno e 20 al minuto per conto; 32.768 token in ingresso e 4.096 in uscita per richiesta; a quota finita risponde 429 con `Retry-After`. Con il piano gratuito invia il testo delle conversazioni a OpenAI per il controllo dei contenuti, quindi solo dati pubblici. L'adattatore genera al massimo 1.800 token di risposta e tronca l'ingresso: resta dentro i 4.096 dichiarati.
- **FreeAI.com:** `https://www.freeai.com/api/v1/chat/completions`, percorsi fissi `auto/chat:free`, `auto/coding:free` e `auto/reasoning:free`, tutti a 0 dollari per token in ingresso e in uscita. Non pubblica limiti al minuto o al giorno; disponibilità variabile. È un'altra azienda rispetto a Free.ai: `FREEAI_API_KEY` è la sua chiave e non viene mai inviata a Free.ai.
- **dl.new:** `https://api.dl.new/v1/chat/completions`, modello `deepseek/deepseek-v4.1-flash-1214`; reset ogni lunedì alle 00:00 UTC; i circa 10M di token a settimana valgono con il 95,5% di input in cache, contato al 2%. Le chiamate di AION non hanno cache: il tetto scelto, 85.000 token al giorno, sta dentro il limite senza cache (circa 640.000 a settimana). A quota finita le richieste si fermano, senza addebiti. I termini non autorizzano la rivendita di un piano gratuito e chiedono di non eludere i limiti con più conti: AION usa un conto solo.
- **InferAll:** `https://api.inferall.ai/v1/chat/completions`, modello gratuito NVIDIA NIM `nvidia/nemotron-3-ultra-550b-a55b`, `X-Inferall-Routing: exact` per non farsi sostituire il modello. 25 chiamate gratuite riuscite al giorno senza carta, reset alle 00:00 UTC. A quota finita risponde 402: AION lo interpreta come blocco per costi e lo spegne. Resta spento finché la gratuità non è verificata sull'account.
- **Svara, Lyrenth, Tinker, LightCanvas, Sogni, Vercel, OpenCode, Deepgram, AssemblyAI:** restano candidati, senza chiave né attivazione, in attesa di endpoint, quote e condizioni verificati. Le voci precedenti non cambiano.

## Altre infrastrutture – esito revisione

| Motore | Esito | Fonte |
|---|---|---|
| Gemini | Spento: per chi sta nell'Unione europea i termini chiedono i servizi a pagamento | https://ai.google.dev/gemini-api/terms |
| Cerebras | Solo trial $5/30 giorni, non ricorrente: sospeso | https://inference-docs.cerebras.ai/support/rate-limits |
| SambaNova | Free: 20 RPM, 20 RPD, 200k TPD, ma i modelli sono indicati per sola valutazione: sospeso | https://docs.sambanova.ai/docs/en/models/rate-limits |
| Hugging Face | Free senza crediti mensili Inference Providers: sospeso | https://huggingface.co/docs/inference-providers/pricing |
| Together | Crediti acquistati necessari: sospeso | https://docs.together.ai/docs/quickstart |
| DeepInfra | Nessun free ricorrente verificato: sospeso | https://deepinfra.com/pricing |
| Fireworks | Nessun free ricorrente verificato: sospeso | https://docs.fireworks.ai/getting-started/quickstart |
| Mistral | Free senza uso API: sospeso | https://docs.mistral.ai/admin/billing-usage/usage-limits |
| NVIDIA | API gratuita solo per prototipi, prove e ricerca; per produrre serve la licenza AI Enterprise: spento | https://forums.developer.nvidia.com/t/nvidia-nim-faq/300317 |
| AIHubMix | 10 prove in tutto per un conto nuovo, poi serve una ricarica di almeno 1 dollaro: spento | https://aihubmix.com/blog/top-up-1-on-aihubmix-which-free-models-does-it-unlock |
| Ollama, llama.cpp, vLLM, LM Studio, LocalAI, SGLang | Locali: nessuna tariffa API esterna se realmente self-hosted, limiti da valutare su hardware, host e quota D1; non abilitati automaticamente |

Il riepilogo è distinto da consumi reali, limiti personalizzati, finestre di rinnovo e condizioni commerciali. Non si acquista credito né si usa un modello se la gratuità non è confermata.


### Integrazioni pilotate del 27 dicembre
Master ha confermato che i cinque nuovi conti non hanno carta, crediti acquistati o pagamenti a consumo attivi. Le variabili ZERO_SPEND registrano questa attestazione, non l'esito di un test. I nuovi connettori vengono iscritti nel registro D1 senza scavalcare blocchi precedenti; serve diagnostica verificata prima dell'uso. Free.ai usa solo auto (GPU proprie, niente premium); ModelScope usa il modello Qwen4 fisso (crediti gratuiti, niente chiamate video nel pilota). Tavily usa ricerca basic; Firecrawl una sola pagina in markdown con proxy basic, e solo se la lettura ordinaria non basta. I due servizi mantengono 20 chiamate/giorno (massimo 620 nel mese di 31 giorni), senza attivare ricerche avanzate o crawl. Pollinations usa unicamente una domanda pubblica fissa, dopo controllo del catalogo free=true; nessun prompt privato o generazione media. Una risposta 402 blocca il provider. Nessun limite Cloudflare viene aumentato.


### Nuove capacità e professioni · 29 dicembre 2026

L'assegnazione indica il mestiere appropriato, non l'avvenuto collaudo di un servizio. I tool specializzati non sono inseriti nel pool LLM. Restano separati i controlli di licenza, quota, account, capacità e diagnostica.

| Servizio | Professione | Uso e stato di ammissione |
|---|---|---|
| Browserbase Search / Fetch | Ricercatore, analista | Adattatori reali, solo fonti pubbliche, D1 e diagnostica obbligatori. Free attestato da Master: 1.000 Search + 1.000 Fetch/mese, 2/s e 5/s rispettivamente. AION: 29/giorno, 1/minuto, 950/mese per capacità; il tetto giornaliero mantiene al massimo 928 chiamate in 32 giorni. |
| Browserbase sessioni | Controllore, ricercatore | 60 minuti/mese, 3 esecuzioni Agent, 5 USD Model spend indicati nel pannello; non si avviano sessioni o agenti finché minuti e fatturazione modello non sono verificabili. |
| Browserless | Controllore, ricercatore | Browser e QA; piano/unità, limiti e modalità ammesse da verificare. |
| Daytona / E2B | Sviluppatore, controllore | Sandbox di test; credito computazionale residuo e fatturazione da verificare. E2B Hobby: 10 concorrenti, sessioni di 1h indicate nel pannello; non equivalgono a credito residuo. |
| Cohere | Ricercatore, analista | Embedding e reranking; chiave trial e licenza di produzione da verificare. Nessun uso commerciale del trial. |
| YouTube Data API | Pubblicatore, analista | Metadati/metriche pubbliche; verificare quota progetto e restrizioni API. Nessuna pubblicazione automatica. |
| Shotstack / Sandbox | Montatore, controllore | Render finale / prova tecnica; verificare origine e saldo dei crediti e limiti di sandbox. |
| Tripo | Disegnatore, animatore | Modelli 3D originali; API wallet separato dai crediti Studio. Il controllo live del 29/12 ha indicato tripo_api_no_credit. Non effettuare acquisti. |

Browserbase: fonte ufficiale https://docs.browserbase.com/account/billing/plans, https://docs.browserbase.com/platform/search/overview e https://docs.browserbase.com/platform/fetch/overview. Il progetto Free visualizzato da Master indicava 0/1.000 Search e 0/1.000 Fetch, rinnovo 1 gennaio 2027. Usare esclusivamente `BROWSERBASE_API_KEY` (o alias `AION_BROWSERBASE_KEY`), senza Project ID per Search/Fetch; `AION_BROWSERBASE_ZERO_SPEND=confirmed` solo finché il progetto è realmente Free. Ricerca Parallel Fast e lettura raw, mai proxy, Extract, Exa deep, Agents, Model Gateway o sessioni browser. L'account può avere consumi esterni non visibili a D1: verificare sul pannello prima di cambiare piano o usare la quota fuori da AION. Nessuna modifica alle quote AI di Cloudflare.

Il ricercatore prova Search come alternativa a Tavily, e Fetch come alternativa alla lettura diretta/Reader/Firecrawl; prenotazioni e risultati sono contabilizzati separatamente. La modalità Solo produzione non viene interrotta per fare ricerca non necessaria.
