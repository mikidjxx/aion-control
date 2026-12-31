# Motore always-on gratuito: le API libere alimentano le 8 fasi

Obiettivo di Mirko: «qualche API online gratuita che ce la rende pure funzionante
sempre» e «devono alimentare il motore». Risposta onesta: **non esiste un servizio
gratuito che renda i nostri MP4 premium 24/7** (niente ffmpeg/GPU illimitata gratis;
chi la offre chiede carta o crediti). Esiste però un'architettura always-on vera a
spesa zero con ciò che abbiamo già: Cloudflare (cron/D1/KV) + runner locale +
API gratuite come **carburante delle fasi**, con fallback procedurale sempre pronto.

## Architettura

```
Mirko accoda job (#engine)
        │
        ▼
engine25d_jobs (D1) ── classificazione automatica ──┐
        │                                            │
  LEGGERO (presentazione ≤15 s)                PESANTE (arena/gara/cartone,
        │                                       lungo, premium)
        ▼                                            ▼
Watchdog cloud ogni 5 min                    Runner locale (autostart)
(cron executor esistente, nessun             claim → MP4 premium ffmpeg
 cron nuovo: free max 5 trigger)             → Libreria; heartbeat/lease
        │                                            │
        ├─ runner libero online? → lo lascia a lui (MP4 migliore)
        ├─ runner spento/occupato → render cloud SVG animato
        │  procedurale → Libreria (etichetta "cloud leggero",
        │  Riprova = promuove a MP4 premium)
        └─ quota cloud del giorno finita → aspetta, detto chiaro

Watchdog: lease scaduti recuperati ogni 5 min anche senza claim;
#engine-live e #engine mostrano modo always-on, code light/heavy,
quota cloud usata/rimasta, livelli carburante e avvisi.
```

Implementazione: `src/engine-alwayson.mjs` (classificazione, fuel-router, render
SVG, watchdog, stato, planner serie, audience check, budget storage), agganciato
al cron executor in `src/worker.mjs`, snapshot in `src/control-panel.mjs`,
pannello in `public/index.html` (`#engine`, `#engine-live`).
Test: `tests/engine-alwayson.test.mjs`.

## Il carburante per fase (fuel-router)

| Fase | Carburante gratuito | Modo | Fallback nostro |
|---|---|---|---|
| 1 Scrittura/storyboard | Workers AI testo (10.000 neuroni/giorno) | manuale, spenta finché quota non verificabile | battute/template direttore |
| 2 Musiche/dialoghi | — (voci esterne solo combo) | manuale | musica/SFX procedurali |
| 3 Animatic | Cloudflare cron + render SVG cloud | **automatico** | animatic locale |
| 4 Layout/model sheet/plate | Pollinations Classic, AI Horde, Workers AI immagini | manuale | personaggi procedurali |
| 5 Animazione/motion | HF ZeroGPU (5 min/giorno), runner locale | manuale / automatico locale | pupazzi 2.5D |
| 6 Background | Pollinations Classic, AI Horde, Workers AI | manuale | fondali procedurali |
| 7 Compositing/VFX | runner ffmpeg; cloud SVG per i leggeri | automatico | compositing procedurale |
| 8 Esportazione | runner MP4; cloud SVG leggero | automatico | — |

Regole: generazione esterna **solo combo manuale** (mai spreco automatico);
ogni asset esterno si **cachea** per chiave deterministica
(`fuelCacheKey(fase, input)`: stesso personaggio/ambiente = stesso asset,
quota non bruciata due volte); quota finita = si aspetta o fallback,
mai completamento finto. Il job completato registra nel `result.fuel`
quale fonte ha alimentato ogni fase; `#engine-live` mostra i livelli.

## Quote verificate (ricerca 2026-12-31, fonti sotto)

| Servizio | Gratis vero | Limite che conta | Verdetto |
|---|---|---|---|
| Workers Free | 100k richieste/giorno, 5 cron/account, CPU 10 ms/invocazione | CPU minuscola: niente encode video | watchdog + SVG leggero (misurato ~3 ms) |
| Workers AI | 10.000 neuroni/giorno, reset 00:00 UTC | piano account **paid**: oltre quota si paga; telemetria neuroni assente → zero-spesa non verificabile | manuale e spenta finché non verificata |
| D1 free | 5M righe lette + 100k scritte/giorno, 5 GB | — | coda/stato/contatori: abbondante |
| KV free | 100k letture, 1k scritture/giorno, 1 GB | scritture poche | SVG leggeri (pochi KB) con tetto nostro 20/giorno |
| Queues free | 10k operazioni/giorno (~3,3k messaggi), retention 24 h | retention corta | non adottata: la coda D1 esistente è migliore |
| R2 | 10 GB-mese, 1M op. A + 10M op. B/mese, egress gratis | **oltre quota fattura, non blocca** | non adottata per zero-spesa |
| HF Inference Providers | account free: **nessun credito mensile** | si paga o PRO 9 $/mese | non è carburante gratuito |
| HF ZeroGPU | 5 min GPU/giorno (2 senza login), max 2 Space propri | minuti, non ore; solo Gradio | combo manuale motion |
| AI Horde | gratis senza chiave, kudos non acquistabili | coda volontaria, timeout, prompt visibili ai volontari | combo manuale plate/disegni |
| Modal Starter | 30 $/mese di credito compute | **carta obbligatoria**, oltre-credito addebitato | bloccato: viola zero-spesa |
| Pollinations Classic | immagini senza account | 1 ogni 45 s/IP, modello base, watermark | combo manuale plate/keyframe |
| GitHub Actions | runner standard illimitati su repo pubblico | regola di progetto: mai video su Actions | escluso dal motore |

Fonti: limiti Workers <https://developers.cloudflare.com/workers/platform/limits/>;
Workers AI <https://developers.cloudflare.com/workers-ai/platform/pricing/>;
D1/KV/R2/Queues (riepilogo da docs Cloudflare) <https://freetiertracker.com/cloudflare/>;
HF free/ZeroGPU <https://mizanstack.com/guides/huggingface-free-tools>;
AI Horde <https://freellmapihub.com/p/ai-horde>;
Modal <https://devshot.co/blog/modal-pricing>;
Pollinations <https://no-lang.com/en/learn/pollinations-ai-free-image-generation>;
GitHub Actions <https://www.runners.io/blog/is-github-actions-free>.

## Cosa deve fare Mirko una volta sola

1. **Niente per l'always-on cloud**: parte col deploy (cron e binding esistono già).
   Facoltativo: `AION_CLOUD_LIGHT_DAILY_CAP` in `wrangler.jsonc` (default 20).
2. **Runner pesanti senza avvio manuale** (consigliato): autostart.
   - Linux/systemd: `studio/aion-queue-runner.service` (istruzioni nel file;
     token in `~/.config/aion/runner.env`, chmod 600, mai nel repo).
   - Windows: Utilità di pianificazione → attività all'accesso →
     `python studio\queue_runner.py`, token nella variabile utente
     `AION_ENGINE_TOKEN`. Il PC deve restare acceso per i pesanti: il cloud
     copre i leggeri e sorveglia la coda comunque.
3. **Workers AI** (solo se vuoi storyboard/plate automatici in combo):
   prima verifica in dashboard Cloudflare → Workers AI l'uso neuroni e che
   il piano non addebiti oltre i 10.000/giorno; solo dopo
   `AION_STORYBOARD_AI=true`. Finché non è verificato resta spenta di proposito.

## Extra: implementato vs in coda

Implementato ora:
- **Dashboard quota/costi**: livelli carburante, quota cloud usata/rimasta,
  avvisi (quota finita, pesanti in attesa runner) in `#engine`/`#engine-live`;
  contatori giornalieri in D1 (`engine_fuel_usage`).
- **Planner serie** (`planSeries`): slate episodi, catena cliffhanger→payoff,
  idee sondaggio, calendario che rispetta budget render (pesanti/giorno,
  quota cloud leggeri). Funzione + test; UI calendario dedicata: in coda.
- **Audience loop** (`audienceCheck`): hook primi 2 s, ritmo battute,
  varianti titolo A/B + thumbnail consigliata, usando solo statistiche già
  in casa (Buffer). Pubblicazione varianti: manuale, in coda come UI.
- **Budget storage/versioni** (`storageBudget`): % budget KV, avvisi,
  politica una versione cloud + una premium, cache fuel anti-duplicati.

In coda (non finto): UI calendario serie persistente, pannello A/B con numeri
reali per variante, accensione Workers AI dopo verifica quota, eventuale
plate-cache KV quando le combo manuali produrranno asset da riusare.

## Limiti onesti

- Il cloud rende **SVG animati**, non MP4: per TikTok/Instagram serve l'MP4
  del runner (Riprova promuove il job). Arena/gara/cartone restano locali.
- Latenza leggeri: fino a 5 minuti (giro del cron), non istantanea.
- Se il budget-guard D1 paid scatta, anche il watchdog si ferma (protezione costi).
- Nessun servizio esterno nuovo collegato, nessuna chiave nuova, spesa 0.
