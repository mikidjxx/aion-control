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
