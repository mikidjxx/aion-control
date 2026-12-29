# AION — registro centrale quote e limiti (2026-12-29)

Consolidamento delle revisioni già presenti nel repository; non è una nuova verifica delle condizioni commerciali. Nessun valore proposto modifica il runtime. Saldi account sconosciuti salvo evidenza D1. Politica: massimo 95% della quota gratuita verificata, tutti i limiti simultanei, nessun acquisto o overage. I limiti D1 più restrittivi prevalgono.

| Provider | Quota documentata nelle revisioni | Tetto proposto / condizione | Stato noto |
|---|---|---|---|
| Kitani | 200/giorno UTC, 20/min | 190/giorno, 18/min prudenziale | Verificare D1 |
| InferAll | 25 successi/giorno UTC | 23 tentativi/giorno | Verificare D1 |
| FreeAI.com | Nessun tetto numerico pubblicato nella revisione | Non assumere 1000/giorno come entitlement | Immagini HTTP 403 |
| dl.new | Settimanale, lunedì UTC, cache ponderata | 95% dei token contabilizzati verificati | Saldo da verificare |
| Lyrenth | 2000 crediti/mese, 1 req/s | 1900/mese, 1 req/2s | Da verificare |
| Svara | 100000 caratteri/mese, 2 stream | 95000/mese, 2 stream | TTS verified in D1 |
| Sogni | 400 Spark/mese per account idonei | 380 Spark/mese proposti; capacità 3 distinta dal costo Spark | Preventivo strutturato, non verificato |
| Deepgram | $200 credito introduttivo | Solo saldo promozionale verificato, no rinnovo presunto | Autenticato, credito ignoto |
| AssemblyAI | $50 credito audio, 5 job paralleli, 60 poll/min/job | Max 4 job, 57 poll/min/job; credito da verificare | Autenticato, credito ignoto |
| Modal | $30/mese compute, 10 GPU, 250 container, 1 TiB egress | $28.50 compute, 9 GPU, 237 container; no model APIs a pagamento | Entitlement da verificare |
| AIHubMix | 10 trial lifetime; condizioni funded separate | Max 9 trial, nessun top-up | Da verificare |
| Tinker | Free Inkling 2 Mini rate-limited; storage separato | Nessun job finché billing/entitlement verificati | Da verificare |
| NVIDIA | Endpoint gratuiti di sviluppo | Nessuna quota inventata; verificare licenza produzione | Da verificare |
| SiliconFlow | Modelli con pricing differenziato | Solo modello a prezzo zero e hard stop | Da verificare |
| Hugging Face | Documentazione discordante sui crediti hosted | Zero allocazione hosted finché entitlement verificato | Da verificare |
| Novita | Saldo in 1/10000 USD; creditLimit non gratuito | Nessuna generazione senza credito gratuito | no_credit in D1 |
| Vercel | Non verificato | Nessuna generazione | no_credit in D1 |
| Replicate | Non verificato | Nessuna generazione senza entitlement | Autenticato, quota ignota |
| Agnes | Non verificato | Conservare protezioni esistenti | HTTP 503 |
| Saturn | 150 ore storiche, jobs/deploy Pro | Nessun avvio a pagamento | Da verificare |
| OpenCode | Immagini escluse dal free | Bloccare immagini | Testo da verificare |
| LightCanvas | Non verificato | Bloccato | Da verificare |

## Altri secret e route da censire
Cloudflare Workers AI, OpenRouter, Groq, Gemini, ZAI, InferAft, Requesty, SEA-LION, CLOD, BlockRun, Kilo, OVHcloud, Horde, AI Gateway, Talos, ModelScope, Pollinations, Firecrawl, Tavily, Jina, Turso, Buffer. Per ciascuno leggere il limite effettivo D1 e il contratto account; nessun nuovo numero inventato. ModelScope/Pollinations restano non attestati zero-spend. Le credenziali non sono incluse.

## Query operative
```sql
SELECT * FROM aion_provider_health ORDER BY category,provider;
SELECT * FROM aion_provider_issues ORDER BY category,provider;
SELECT provider,daily_limit,minute_limit,reviewed,evidence_ref,reviewed_at FROM ai_provider_limits ORDER BY provider;
```
Le prime due richiedono le viste in docs/provider-health-views.sql. internal_remaining è residuo del contatore AION, non saldo provider. Nessuna query effettua chiamate esterne.

## Fonti interne e stato
- provider-quota-review-2026-12-28.md
- quota-policy-95-percent.md
- studio-audio-provider-review.md
- studio-inference-provider-review.md
- studio-multimedia-provider-review.md
- studio-compute-provider-review.md
- studio-remaining-provider-review.md

Le revisioni contengono i link alle fonti pubbliche. Stato D1 riportato dai risultati operatore del 29 dicembre, non monitoraggio live. Sogni: 15 unità interne riservate, nessun workflow registrato; non equiparare unità a Spark. Ultima correzione ee06bb639663c527d6eb7f2f85c92d552510d9c8 da collaudare. Nessuna modifica scheduler, nessuna attivazione o spesa autorizzata.

## Registro dei motori già integrati — confronto con il codice runtime

Fonte: manager/provider-contracts.mjs e manager/scout-providers.mjs, letti il 29 dicembre. Valori effettivamente dichiarati nel codice, non conferma di entitlement live. Giornaliero/minuto; quando il contratto locale non specifica il giorno, D1 usa minuto × 1440, non una quota concessa dal provider.

| Route | Quota riportata nel contratto | Tetto locale giorno/minuto | Altri limiti locali |
|---|---|---|---|
| groq | 100/day, 10/min, 200k token/day | 90/1 | 180k token/day, 1500/call |
| cloudflare | 300/min, 10000 neurons/day | 700/20 | 7000 neurons/day, 10/call |
| sealion | 10/min | 12960/9 | tetto giornaliero derivato |
| requesty | 200/day, 20/min | 180/10 | — |
| kilo | 200/hour | 4320/3 | 180/hour a ritmo costante |
| blockrun | 100/hour, 10/min | 1440/1 | 60/hour a ritmo costante |
| zai | nessun numero pubblico nel contratto | 60/1 | locale, non entitlement |
| inferaft | 5M token/day, 2 concorrenti | 1000/4 | 4.5M token/day, 2000/call; concorrenza da verificare |
| ai_horde | non numerico | 2880/2 | locale |
| openrouter | 50/day, 20/min | 45/10 | osservazione quota account necessaria |
| ovhcloud | 2/min | 1440/1 | locale |
| freeagent | 60/min, 200k token/day | 10/2 | 150k token/day, 14000/call |
| talos | non numerico | 10/2 | locale |
| gonka | 1M token/month | 2/1 | 29000 token/day, 14000/call |
| aether | 5/min, 5M token/day, 50M/month | 60/2 | 900k token/day, 14000/call |
| freeai (free.ai) | 60/min, 30k token/day, 1000 req/month | 20/1 | 18 drawings, 27000 token/day, 1000/call |
| modelscope | non numerico | 2/1 | non attestato zero-spend |
| clod | 50/day, 200k token/day | 47/3 | 180k token/day, 2500/call |
| kitani | 200/day, 20/min | 190/19 | precedente proposta 18/min non è runtime |
| freeaicom (freeai.com) | non numerico | 1000/4 | tetto locale non entitlement |
| dlnew | settimanale ponderato | 60/2 | 85000 token/day, 2500/call |
| inferall | 25/day | 23/1 | routing exact |
| aisense | 5000/day | 1/1 | servizio, non LLM |

### Anomalie da verificare prima di cambiare valori
- Non confondere free.ai e freeai.com: route, quote e chiavi distinte.
- Kitani: 19/min effettivamente dichiarato, coerente con 95% di 20; 18/min era una proposta prudenziale.
- OpenRouter: variabili operatore 50/day e 20/min non coincidono con contratto D1 45/10; verificare precedenza effettiva.
- Gonka: 29000 token/day non garantisce il 95% mensile su 31 giorni se altri usi condividono l'account. Verificare contatore mensile.
- InferAft: rate/min non equivale a limite di concorrenza.
- Cloudflare: neuronsCall=10 è stima, non misura effettiva; verificare contabilizzazione reale e hard stop.
- Non aumentare automaticamente limiti conservativi al 95%; è un massimo, non un minimo.
- Verificare quote aggregate account e finestre mensili, settimanali e orarie; i limiti D1 giorno/minuto da soli non dimostrano copertura completa.
- Gemini, altri provider bloccati, servizi complementari e compute richiedono inventario live; nessun valore inventato.

Nessun parametro operativo modificato in questa revisione. Per riconciliare il runtime effettivo usare aion_provider_health e ai_provider_limits; per le condizioni pubbliche usare le fonti dei contratti e verificare aggiornamenti.

## D1 operator snapshot — 2026-12-29, observations through 02:09 UTC
42 registry rows. OpenRouter observed 50/day, 49 remaining; local 45/day, 44 remaining. Cloudflare ready registry but billing_guard_paused observation: preserve guard. Other account quotas not numerically observed. Historical errors are not proof of current outage.

| Route | Local remaining | Last error / observation | Next action |
|---|---:|---|---|
| groq | 84 | input_too_large | inspect prompt/token admission |
| clod | 26 | input_too_large | inspect prompt/token admission |
| dlnew | 59 | input_too_large | inspect prompt/token admission |
| kitani | 185 | input_too_large | inspect prompt/token admission |
| freeai | 18 | input_too_large | inspect prompt/token admission |
| freeaicom | 999 | input_too_large | inspect prompt/token admission |
| inferaft | 997 | HTTP 429 | inspect concurrency/backoff |
| blockrun | 1439 | HTTP 429 | inspect shared rate window |
| ovhcloud | 1436 | HTTP 429 | inspect shared rate window |
| zai | 57 | HTTP 429 | inspect backoff |
| requesty | 177 | timeout | inspect deadline/fallback |
| jina | 19 | HTTP 401 | inspect credential configuration, no secret logging |
| talos | 10 | HTTP 502 | bounded retry/backoff |
| inferall | 23 | empty_response | inspect response contract |
| lyrenth | 60 | invalid_response | inspect response contract |

Sogni operator balance: 125 Free Spark, zero Premium Spark; account UI evidence, not live API measurement. Commit 37b7384 pending generation verification. No quota increases or scheduler changes based solely on snapshot.

## Verifica diretta fonti ufficiali — 29 dicembre 2026
Questa sezione prevale sulle precedenti revisioni in caso di conflitto. Le quote non pubblicate restano sconosciute; non equivalgono a zero né a illimitato.

| Provider | Limite ufficiale letto | Modello / condizioni | Fonte |
|---|---|---|---|
| Groq | 10 RPM, 100 RPD, 8000 TPM, 200000 TPD | openai/gpt-oss-120b; contesto 131072, output max 65536; quota organizzazione da confermare | https://console.groq.com/docs/rate-limits ; https://console.groq.com/docs/model/openai%2Fgpt-oss-120b |
| OpenRouter | 20 RPM, 50 RPD | openrouter/free o :free; tentativi falliti contano; niente plugin a pagamento; tier finanziato escluso | https://openrouter.ai/docs/api_reference/limits |
| Cloudflare | 10000 neurons/day, reset 00:00 UTC | Workers Paid fattura eccedenze a $0.011/1000 neurons; mantenere guardia economica | https://developers.cloudflare.com/workers-ai/platform/pricing/ |
| SEA-LION | 10 RPM per utente | nessuna quota giornaliera numerica nella pagina consultata | https://docs.sea-lion.ai/guides/inferencing/api |
| Requesty | accesso free senza carta, limite giornaliero non numerico nella quickstart; body chat 50 MB | solo modello free esplicito, limite modello separato | https://docs.requesty.ai/quickstart ; https://docs.requesty.ai/features/request-size-limits |

### Inventario residuo D1
Cerebras, DeepInfra, Fireworks, Gemini, Mistral, SambaNova, Together: quota account/modello da verificare; nessun entitlement attestato. Ollama, llama.cpp, LM Studio, LocalAI, SGLang, vLLM: software locale, nessuna quota cloud gratuita implicita; host mancante. Firecrawl, Tavily, Jina, Turso, Buffer, AI Gateway: limiti specifici servizio da verificare. Tutti gli altri valori delle tabelle precedenti sono ereditati dalle revisioni interne, non riconfermati in questa sessione.

## Verifica ufficiale supplementare — 29 dicembre 2026
| Provider | Quota pubblicata e condizioni | Fonte ufficiale |
|---|---|---|
| Kitani | 200/day UTC, 20/min per account; 32768 input, 4096 output per call; shared capacity | https://admin.kitani.ai/docs/free-tier |
| InferAll | 25 successful open-model calls/day UTC unpaid, shared keys/models; initial 25 trial included in daily count; burst/network limits | https://inferall.ai/docs/rate-limits |
| InferAft | temporary 10M tokens/day and 4M/5h through Jan 8 UTC, 2 concurrent, first 25000 workspaces; standard limits resume Jan 9; DeepSeek V4.1 Flash only | https://inferaft.com/pricing |
| CLOD | 50 text, 5 images, 3 videos/day; model eligibility must be checked before media calls | https://clod.io/pricing |
| DL.new | 10M equivalent tokens/week at 95.5% cache; cached tokens weighted 2%, fresh input/output full; DeepSeek V4.1 Flash | https://dl.new/free |
| Free.ai | 30000 tokens/day self-hosted pool; 1000 requests/month/key, 60/min; premium external models excluded | https://free.ai/developer/ |
| FreeAI.com | free chat models via models endpoint; numerical quota not established from API reference | https://www.freeai.com/docs |
| Kilo | billing page does not substantiate 200/hour; paid requests may take balance negative; free models only | https://kilo.ai/docs/gateway/usage-and-billing |
| BlockRun | nine free OSS models, no wallet/key; 100/hour not established from page | https://blockrun.ai/free |
| ZAI | GLM-4.7-Flash, GLM-4.5-Flash, GLM-4.6V-Flash free; numeric quota not established from pricing; search/images/video paid | https://docs.z.ai/guides/overview/pricing |
| Requesty | 200/day, 20/min new organizations, shared free models; zero input/output price; no automatic paid fallback | https://docs.requesty.ai/features/free-models |
| Firecrawl | 1000 credits/month, 500 searches or 1000 scraped pages, 2 concurrent; extra credits paid | https://www.firecrawl.dev/pricing |
| Jina | 10M introductory tokens shared across APIs, human-created key; no recurring renewal established | https://jina.ai/api-dashboard/pricing/ |

Do not treat temporary InferAft promotion as permanent or increase runtime quota without account eligibility. CLOD media quotas are not yet integrated. Previous local caps remain unchanged. Other provider reviews remain pending direct revalidation.

## Audit diretto fonti — 2026-12-29
- Cloudflare: 10000 neurons/day UTC, target 9500; paid overage $0.011/1000; https://developers.cloudflare.com/workers-ai/platform/pricing/ . Model-specific billing eligibility must be checked.
- SEA-LION: 10 RPM/user, target 9; one key/user; model roster from authenticated GET /v1/models; https://docs.sea-lion.ai/guides/inferencing/api . No official daily cap established here.
- Kitani: 200 requests/account/UTC day, 20 RPM, 32768 input and 4096 output tokens/request; targets 190,19,31129,3891; shared capacity after paid traffic; https://admin.kitani.ai/docs/free-tier .
- InferAll: unpaid 25 successful open-model calls/day UTC shared across keys/models, target 23; higher Free tier requires $5 purchase and is excluded; https://inferall.ai/docs/rate-limits .
- OpenRouter and Requesty official pages reopened; exact numerical rate-limit paragraphs still need extraction before marking revalidated.
No runtime changes. Audit incomplete.

## Audit ufficiale supplementare — 2026-12-29 (fonti riaperte)
- Groq Free, openai/gpt-oss-120b: 10 RPM, 100 RPD, 8000 TPM, 200000 TPD; target 9/95/7600/190000. Account limits may differ; enforce lower actual limits. Whisper large v3 and turbo: 10 RPM, 100 RPD, 1800 audio seconds/hour, 7200/day; targets 9/95/1710/6840. https://console.groq.com/docs/rate-limits
- Requesty new organizations: 200 RPD, 20 RPM shared across free models; targets 190/19. Check both token prices zero via models endpoint, pin model, disallow paid fallback. https://docs.requesty.ai/features/free-models
- Tavily Researcher: 1000 API credits/month, target 950 credits (not requests). https://www.tavily.com/pricing
- Firecrawl Free: 1000 credits/month, target 950; equivalent 475 searches or 950 scraped pages, not additive; concurrency 2, target 1. Numerical RPM not established. https://www.firecrawl.dev/pricing
- Modal Starter: $30 compute/month target $28.50; 10 concurrent GPUs target 9, 250 containers target 237; 1 TiB monthly egress target 0.95 TiB. Model APIs billed from first token, excluded. Workspace budget and actual usage verification required before execution. https://modal.com/pricing
- Z.AI GLM-4.7-Flash zero token price confirmed; numeric request quota not established from pricing. Paid search, image and video excluded. https://docs.z.ai/guides/overview/pricing
- OpenRouter page reopened; exact free numerical limits not extracted in this pass. Do not mark revalidated.
No runtime changes; remaining providers pending.

## Audit media e ricerca — 2026-12-29
- Sogni: 400 free Spark/month, target 380; 800 free balance accumulation cap (not consumption quota); verified payment method required. Free Spark API/SDK restricted to Krea 2 Turbo; reference 1024px/8 steps 2.43 Spark, about 156 images at 380 Spark, not guaranteed. https://docs.sogni.ai/pricing/ . Do not alter pending test.
- Jina: 10M initial free tokens shared across APIs, target 9.5M, no recurring renewal established. Reader 500 RPM (475 target), Search 100 RPM (95), embeddings/rerank 100 RPM and 100000 TPM (95 and 95000); page also lists generic free key 100 RPM/100000 TPM, enforce stricter applicable combined limit until clarified. Search starts at 10000 tokens/request. https://jina.ai/api-dashboard/pricing/
- AssemblyAI: $50 introductory credit advertised, target $47.50 if entire credit actually available; recurring credit not established. https://www.assemblyai.com/pricing
- Deepgram pricing inaccessible in this audit; no new confirmation. OpenRouter official limits page reopened but exact free numeric paragraph not extracted. No runtime changes.

## Revalidation of uncertain providers — 2026-12-29
- OpenRouter: official 50 RPD and 20 RPM for unfunded free tier, target 47/19. Failed attempts count. GET /api/v1/key exposes free_model_daily_requests. Higher purchased-credit tier excluded. Use openrouter/free or exclusively :free variants, no paid plugins or fallbacks. https://openrouter.ai/docs/api_reference/limits ; https://openrouter.ai/pricing/ ; https://www.openrouter.ai/docs/guides/routing/model-variants/free
- BlockRun: free chat models with billing_mode free, 10 RPM and 100 requests/hour per source IP, targets 9 RPM and 95/hour; no wallet or payment. Both windows must be enforced; shared egress can reduce available capacity. https://blockrun.ai/docs/api-reference/rate-limits
- Z.AI: GLM-4.7-Flash, GLM-4.5-Flash, GLM-4.6V-Flash free input/output/cache; numerical quota unresolved. Search, image and video priced separately. https://docs.z.ai/guides/overview/pricing
- Deepgram: official rate limits per project, endpoint and region; multiple keys do not increase capacity. Credit amount and exact applicable free account concurrency not confirmed in this pass. https://developers.deepgram.com/reference/api-rate-limits
- Kilo: no sufficient official numeric evidence retrieved in this pass. Remains unresolved.
No runtime changes.

## Official revalidation: Deepgram, Kilo, Lyrenth, SiliconFlow — 2026-12-29
- Deepgram: $200 initial non-expiring credit, no card required to start, target $190 if fully unused; not recurring. Aura-2 $0.030/1000 characters; theoretical 6.33M characters at $190, shared with other services. Actual free balance and billing guard required. https://deepgram.com/pricing
- Kilo: 200 free requests/hour per IP shared by authenticated and anonymous calls, target 190/hour; enforce actual hourly window, not merely minute pacing. Only :free models. https://github.com/Kilo-Org/kilocode/blob/main/packages/kilo-docs/pages/gateway/usage-and-billing.md
- Lyrenth: 2000 credits/month target 1900; 1 request/sec, local target 57/min with original per-second cap; normal read 1 credit, forced refresh 2, failed fetches free; 429 at cap. https://www.lyrenth.com/pricing
- SiliconFlow international: $1 initial credit target $0.95 if available; postpaid pricing, explicit billing guard required. https://www.siliconflow.com/pricing . Chinese documentation confirms account/model-specific fixed free limits and identity verification, but these must not be transferred to international accounts. https://siliconflow-37161621.mintlify.app/cn/userguide/rate-limits/rate-limit-and-upgradation . Exact free model limits unresolved.
- Svara: search surfaced a different voice-note service, not verified as configured TTS provider. No quota recorded from that result.
No runtime changes.

## Official revalidation: Tinker, NVIDIA, Novita — 2026-12-29
- Tinker: free checkpoint storage up to 100 GB OR 100 checkpoints per organization, targets 95 GB and 95 checkpoints; verify actual free storage plan (existing orgs may be paid). Paid storage bills all stored GB at $0.10/GB/month. https://tinker-docs.thinkingmachines.ai/administration/checkpoint-storage-pricing/
- Tinker free training/sampling model thinkingmachines/Inkling-2-Mini:peft:65536:free, zero prefill/sample/train price, rate limit and balance requirement apply; numerical rate not established. Production Serving is per-token paid and excluded. https://tinker-docs.thinkingmachines.ai/changelog/ ; https://tinker-docs.thinkingmachines.ai/tinker/models/models_and_pricing/ ; https://tinker-docs.thinkingmachines.ai/tinker/serving/overview/
- NVIDIA Build advertises free serverless APIs for development; no production entitlement or numerical quota established. https://build.nvidia.com/explore/discover?modal=api-key
- Novita requires sufficient account credit; official API supports balance and billing queries. No recurring free credit established. https://docs.novita.ai/guides/introduction ; https://docs.novita.ai/api-reference/api-reference-overview
No runtime changes. AIHubMix search did not return sufficient official evidence in this pass.

## Official audit: AIHubMix and Turso — 2026-12-29
- AIHubMix official free catalog updated 2026-12-28: 41 zero-price models, 10 lifetime trial calls shared before first top-up, target 9 total. Recurring quotas require at least $1 top-up: 100 weighted requests/day, 10/min, 1M shared tokens/day (95/9/950000 targets, conditional only; some models have higher weights). No new top-up authorized. https://aihubmix.com/models/free
- Turso Free: 100 databases, 5 GB storage, 500M rows read/month, 10M rows written/month, 3 GB sync/month; targets 95 databases, 4.75 GB, 475M reads, 9.5M writes, 2.85 GB sync. One-day point-in-time restore is a feature, not a consumption quota. Disable overages and verify account plan. https://turso.tech/pricing
- Gemini: search did not retrieve direct official Developer API pricing/rate-limit pages; CLI quotas are not interchangeable with API project quotas. No numerical API quota revalidated in this pass.
Documentation only; no runtime changes.

## Direct official audit: Gemini, HF, Replicate, OVHcloud — 2026-12-29
- Gemini API limits per project/model, not key; daily reset midnight Pacific. Active limits in AI Studio. Published Gemini Transcribe 1 free tier 30 RPM, 100000 input TPM, 300 RPD; targets 28,95000,285. Other model quotas require project evidence. https://aistudio.google.com/docs/rate-limits
- Hugging Face Inference Providers: free accounts receive no monthly credits; purchases required. Keep paid inference blocked; Hub/model downloads are distinct. https://huggingface.co/docs/inference-providers/main/pricing
- Replicate pricing is usage-based, no recurring free API quota established from pricing. Keep production blocked pending verified free entitlement. https://replicate.com/pricing
- OVHcloud AI Endpoints: anonymous 2 RPM per IP/model (target 1); authenticated 400 RPM per project/model (target 380, NOT verified free). Default payload 2 MB, VLM 10 MB. No usage cap does not imply free. Anonymous pricing eligibility requires separate confirmation. https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-capabilities
No runtime changes.

## Direct source revalidation — InferAft, CLOD, DL.new, Free.ai (2026-12-29)
- InferAft https://inferaft.com/pricing : temporary free DeepSeek V4.1 Flash 10M tokens/day and 4M in any rolling 5h through 2027-01-08 UTC, targets 9.5M and 3.8M. First 25000 workspaces, capacity dependent, Google sign-in. Free concurrency 2 shared per workspace, target 1. Standard limits resume Jan 9; revalidate before expiry; do not assume permanent quota or use paid credits.
- CLOD https://clod.io/pricing : free daily 50 text calls, 200000 tokens, 5 images, 3 videos; targets 47,190000,4,2. Free text request max 8000 input/2000 output, targets 7600/1900. Also 5 premium images lifetime, target 4, not recurring. Free requests never charged; select explicitly eligible free models, exclude paid fallback. Reset timezone not established.
- DL.new https://dl.new/free : 10M weekly advertised tokens at assumed 95.5% cache hit, 95% target 9.5M at same mix, NOT guaranteed fresh-token allowance. Cached tokens weighted 2%, fresh input/output full. Weekly reset Monday 00:00 UTC, no overage. API model deepseek/deepseek-v4.1-flash-1214. Exact metered allowance must be confirmed before implementing weighted counter; shared CLI/API pool.
- Free.ai https://free.ai/developer/ : 30000 daily tokens shared web/API self-hosted pool, 1000 monthly requests per free key, 60 RPM per pricing table; targets 28500/950/57. FAQ less explicit about throttling; enforce published table. auto model family self-hosted, premium excluded, API video requires token balance or plan; usage beyond free pool can debit purchased tokens. Do not enable paid fallback.
- Hugging Face ZeroGPU: user-reported account snapshot 1 of 8 turns used, 137 GPU seconds remaining; not official universal quota, reset and automated access unverified. Keep separate from Inference Providers.
Documentation only. No runtime changes.

## Direct audit: Gonka Broker, AetherComputee, FreeAgent — 2026-12-29
- Gonka Broker (configured proxy.gonkabroker.com): at least 1M tokens/month equivalent, target 950000 at most expensive model; shared value-based grant, exact model allowance dashboard, resets first calendar day. Paid balance automatically takes over if present; require free balance guard. Numeric RPM not published here. https://gonkabroker.com/free-llm-api/
- AetherComputee (configured api.aethercomputee.com): Free $0, 5M daily tokens manually claimed in console, 50M monthly cap, 5 RPM and 5 concurrent; targets 4750000/day,47500000/month,4 RPM,4 concurrent. GET /api/get-balance for live telemetry; response quota headers only planned. Current free-tier catalog GLM 5.3 Flash, DeepSeek V4.1 Flash, MiMo 2.6 Flash; configured qwen-4-35b absent from documented catalog, verify GET /v1/models before changing. Provider claims not independent model provenance verification. https://aethercomputee.com/docs
- FreeAgent configured freeagent.cv (not accounting freeagent.com): official page inaccessible, prior 60 RPM/200000 TPD remain unconfirmed in this pass. No quota increase.
Documentation only; no runtime changes.

## Official audit — FreeAI.com and Agnes (2026-12-29)
- FreeAI.com https://www.freeai.com/free-ai-api and https://www.freeai.com/docs : no fixed RPM or RPD, zero input/output price, no card/deposit, free token does not charge Cheaper Inference balance. Only free IDs, auto/coding:free, dynamic GET /api/v1/models. Respect Retry-After and capacity; no numeric 95% quota derivable. Some providers train on prompts; exclude confidential data. Existing local caps are local policy, not official quota.
- Agnes official https://github.com/AgnesAI-Labs/AgnesAI-Models/blob/main/docs/TOKEN_PLAN_FAQ.md and MODEL_CATALOG.md: reference dated 2026-06-28, console final authority. Free public/executable RPM text 30/20, image 1K 30/20, 2K 20/10, 3K 2/1, 4K 1/1, video 2/1. Targets based on executable capacity: 19 text, 19 image 1K, 9 image 2K; for 1 RPM use one request per at least 64 seconds as conservative pacing (strict integer floor would disable). Free daily video seconds quota unspecified; 500 seconds/day is paid Token Plan only. Current video polling uses video_id at GET https://apihub.agnes-ai.com/agnesapi?video_id=...; do not assume legacy task_id. Verify actual account and model before production.
- Svara search returned voice-note send API, not established as configured TTS. Talos and LightCanvas unresolved. No runtime changes.

## SiliconFlow follow-up — 2026-12-29
Official China documentation https://docs.siliconflow.cn/docs/userguide/faqs/rate-limit-and-upgradation confirms free models after identity verification, account-level and per-model limits, with dynamic throttling for selected models. International official homepage https://www.siliconflow.com/ lists positive prices for featured text, image and video models. Do not transfer China quotas to international account or assume trial credit is recurring. Exact international zero-price model IDs and limits remain unverified. FreeAgent, Talos, Svara and LightCanvas search did not establish matching official numerical evidence in this pass. No runtime changes.

## Official revalidation — ZeroGPU, Pollinations, Saturn (2026-12-29)
- HF ZeroGPU https://huggingface.co/docs/hub/spaces-zerogpu : Free authenticated 300 GPU seconds/day, target 285; anonymous 120, PRO 2400 (not authorized purchase). Reset exactly 24h after first usage. large 48GB costs 1x, xlarge 96GB 2x. Free eligible personal accounts can host 2 spaces. Official CLI `hf spaces zero-gpu quota --format json` reads remaining seconds/reset; https://huggingface.co/docs/huggingface_hub/package_reference/cli . User-reported 8 turns is separate account telemetry, not a universal documented turn limit. Verify actual quota and automation terms.
- Pollinations https://gen.pollinations.ai/docs/tag/models and https://enter.pollinations.ai/help : GET /v1/models?free=true filters zero price/no surcharge, excludes agents and paid-only. Positive eligible balance required. Shared account 20 RPM token bucket (one slot per 3s), 2000 rolling 24h requests, targets 19 and 1900. Model-specific lower limits apply. Quest-only key, verify price and safety fees; no paid fallback, no disabling required safety. First key $0.25 Quest credit, not recurring. Keep disabled until guard verified.
- Saturn https://saturn-cloud.io/plans/hosted/ : paid hourly resources and storage, Free access for familiarization; no verified recurring production GPU quota. Keep blocked.
- OpenCode official provider overview retrieved but no numeric free API quota established. ModelScope unresolved. No runtime changes.

## Official audit — ModelScope, AI Horde, OpenCode (2026-12-29)
- ModelScope platform post updated 2026-10-20 https://modelscope.cn/posts/1409 advertises up to 2000 cumulative free API calls/day (target up to 1900), text/multimodal/image models. Account eligibility, exact model quota and reset timezone remain unverified. Keep zero-spend guard unchanged.
- AI Horde official https://github.com/Haidra-Org/AI-Horde/blob/main/README.md and https://github.com/Haidra-Org/AI-Horde/blob/main/docs/how-to/send_text_generation_requests.md : free volunteer inference, text/image/upscaling, variable worker availability and kudos priority; dry_run estimates kudos without queueing or charge. Anonymous clients share concurrency limits. No guaranteed numerical production quota established. Respect model licenses and service terms. Repository rate-limit defaults are not proof of deployed limits.
- OpenCode official https://opencode.ai/it/docs/console/api/inference : free chat models restricted to OpenCode client; external clients receive 403 even with API key. Do not route AION Worker directly to free console inference or circumvent restriction. No external free API quota.
Documentation only; no runtime changes.

## Account quota telemetry follow-up — 2026-12-29
- Hugging Face official SDK HfApi.get_zero_gpu_quota() returns base, remaining, resets_at, overquota_used; https://huggingface.co/docs/huggingface_hub/main/en/package_reference/space_runtime . Free 300 GPU seconds, target 285, shared account, 24h reset after first use; https://huggingface.co/docs/hub/main/en/spaces-zerogpu . User-reported turn count remains separate. Enforce both applicable limits.
- Google official cost controls https://blog.google/innovation-and-ai/technology/developers-tools/more-control-over-gemini-api-costs/ : AI Studio per-project/model RPM, TPM, RPD dashboard; paid spend caps have approximately ten-minute enforcement delay and are not a zero-spend guarantee. Keep free project only. Text model numerical limits still require direct project evidence; no increase authorized.
No runtime changes.

## Closing unresolved quota audit — 2026-12-29
- Svara Kenpath Labs official https://docs.kenpathlabs.com/rate-limits : pay-as-you-go includes 100000 free characters/calendar month, 2 concurrent streams, 3 custom voices, 10 dictionaries per organization; targets 95000 characters, 1 stream, 2 voices, 9 dictionaries. Confirm configured host api.kenpathlabs.com and free lots before synthesis; paid overage not authorized. Account endpoints GET /v1/user and /v1/user/subscription documented at https://kenpathlabs.com/developers .
- TalosAPI official https://talosapi.com/it/pricing : 137 free models listed, zero input/output prices including configured llama-3.3-70b:free; availability and rate limits not guaranteed. No numerical official quota; retain conservative local pacing and adaptive backoff. Introductory credit inconsistent across official pages ($1 vs $5), do not count until account verified. No paid fallback.
- FreeAgent and LightCanvas: matching official numerical evidence not retrieved; no quota increase. SiliconFlow international model-level free entitlement and Gemini text project limits remain account-dependent/unverified. Mark these as account verification required rather than inventing quotas. No runtime changes.

## Additional provider reconciliation — 2026-12-29
- Vercel AI Gateway: official https://vercel.com/docs/ai-gateway/pricing confirms $5/month free credits per team, target $4.75; eligible models only, per-model rate limits, no BYOK on free tier. Purchased credits remove recurring free allowance. Budgets are soft and crossing request can finish; require free account verification and pre-reservation. No auto top-up.
- WaveSpeed https://wavespeed.ai/pricing : eligible new accounts $1 initial credit, target $0.95 if unused, not recurring. Some premium models excluded; failed LLM requests can charge input tokens.
- Kie.ai https://kie.ai/pricing : pay-as-you-go, no recurring free allowance established. Keep blocked pending free entitlement.
- PiAPI unresolved in this pass. Jina configured adapter is anonymous, not authenticated. No runtime changes; independent full revalidation remains incomplete.


## Phase 2 — staged credentials and live observation (2026-12-29)
Live Control read at 23:11 Rome: 36 AI catalogued, 17 configured, 18 enabled, 17 tested, 12 ready, 690 useful responses / 214 errors today (dashboard counters, not billing evidence). One confirmed media capability. Studio waits for a verified image generator in The Seed's Scream. Workers AI paused by billing guard; ZeroGPU 0/8 turns; never override these protections on the basis of registry counts. Main at 6ed1463ec487b1339645a79834293e4dd727add4, push CI 52592870025 successful before this change. Deployment SHA not independently verified.

| Staged provider | Operator/public evidence (not live entitlement) | Activation |
|---|---|---|
| Browserbase | Operator: 60 browser minutes, 3 runs, 1000 search, 1000 fetch, $5 model credit. Proposed 57/2/950/950/$4.75; verify reset and hard cap. | Blocked pending account/terms |
| Browserless | Official Free: 1000 units/month, rejects new requests after allowance. Maximum 950 units if account confirmed; sessions/proxy/CAPTCHA share units, no CAPTCHA workaround. https://docs.browserless.io/overview/unit-consumption | Blocked pending account |
| Daytona | Account credit, cost, reset and hard cap unknown. | Blocked |
| Cohere | Official trial 1000 calls/month; chat 20 RPM, rerank 10 RPM. Targets 950/month, 19/min chat, 9/min rerank; trial for development, production key paid. https://docs.cohere.com/docs/rate-limits ; https://docs.cohere.com/docs/going-live | No production |
| YouTube | Standard 10000 units/day hypothesized in roadmap; exact project entitlement and key restrictions unverified. Read-only metadata only; no upload. | Blocked |
| E2B | Public Hobby advertises one-time credit, not a recurring entitlement; check actual balance, overage and sandbox cost. https://e2b.dev/pricing | Blocked |
| Shotstack | Operator: 10 production credits, maximum 9 conditional on free origin and no billing. | Blocked |
| Shotstack Sandbox | Separate key; watermark/entitlement and licensing to verify. No paid AI functions. | Blocked |
| Tripo3D | Studio 200 credits/month reported by operator, maximum 190 in Studio only. API separate pay-as-you-go. https://www.tripo3d.ai/help/api-plugins/tripo-studiotripo-api ; https://developers.tripo3d.ai/en/pricing ; https://developers.tripo3d.ai/en/docs/billing | Account GET only; never generates or treats positive balance as free. |

`/api/infrastructure` (existing authenticated endpoint) now reports staged service binding presence, not credential values, as a separate `stagedServices` field. No staged service enters routing or AI-ready counters. Tripo account-only diagnosis uses the documented global v3 wallet endpoint, existing bounded daily scheduler, and stores only a reason code. All remaining adapters, account quota/licence checks and live verification are pending. No new spend or publication authorized.
