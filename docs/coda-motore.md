# Coda motore 2.5D: chi la consuma davvero

Prima il sito accodava i job in `engine25d_jobs` e basta: nessun consumatore,
i job restavano `queued` per sempre. Ora il ciclo è completo e onesto.

## Il ciclo

1. Dal pannello (`#engine`) Mirko accoda il video: `POST /api/engine-25d`
   (token dashboard) crea il job `queued`.
2. Il **runner locale** sul computer reclama il job più vecchio:
   `POST /api/engine-25d {"action":"claim","runner":"<nome pc>"}`
   (token dashboard oppure segreto Worker `ENGINE_RUNNER_TOKEN`).
   Il job diventa `running`, `attempts` sale, lease di 120 secondi.
   I parametri vecchi/incompleti vengono normalizzati coi default `ENGINE25D`.
3. Il runner rende con `studio/autonomous_25d.py`, manda `heartbeat`
   ogni 10 secondi (rinnova il lease) e stato live a `/api/engine-live`
   (contratto in `docs/motore-live.md`): `#engine-live` mostra il lavoro vero.
4. Finito il render, il runner carica l'mp4 in **Libreria** con l'upload a
   pezzi esistente (`/api/video-imports` `open` + `/part`, scopo `archive`:
   nessuna pubblicazione automatica), poi chiude con
   `{"action":"complete","id":…,"import_id":…}` → job `done` con riferimento
   all'import. Da lì Mirko guarda il video e lo pubblica dal passo 3.

## Avviare il runner (un comando)

```bash
AION_ENGINE_TOKEN=… python3 studio/queue_runner.py
```

Token = valore del segreto Worker `ENGINE_RUNNER_TOKEN` (o token dashboard).
Mai nel repository, mai in chat: solo in env. Senza flag gira in loop e
controlla la coda ogni 10 secondi; `--once` processa un job, `--until-empty`
svuota la coda ed esce. Servono Python con Pillow/numpy e ffmpeg.

Se `ENGINE_RUNNER_TOKEN` non esiste ancora nei segreti del Worker, va creato
una volta su Cloudflare (Workers → aion-control → Settings → Variables and
secrets) con un valore lungo e casuale, e lo stesso valore va in
`AION_ENGINE_TOKEN` sul computer del runner.

## Guasti, senza finte

- Runner spento: il pannello lo dice («Runner locale: spento») con l'ultimo
  segnale; i job aspettano in coda, in ordine. Il sito da solo non rende.
- Runner morto a metà render: il lease scade (120 s) e il job torna in coda
  da solo, con il motivo scritto sul job.
- Render fallito: `{"action":"fail","error":…}` rimette il job in coda;
  dopo **3 tentativi** diventa `failed` con errore in italiano semplice e
  pulsante **Riprova** nel pannello (`{"action":"retry"}` azzera i tentativi).
- Il runner non può accodare job, riprovare, leggere la dashboard né
  pubblicare: con `ENGINE_RUNNER_TOKEN` può solo claim/heartbeat/complete/
  fail, aprire l'upload in Libreria e riportare lo stato live.

## IA gratuite: cosa è acceso e cosa no (onesto)

- **Workers AI brief → storyboard**: percorso pronto e limitato
  (`{"action":"storyboard","brief":…}`, solo dashboard, tetto giornaliero
  duro `AION_STORYBOARD_DAILY_CAP`, predefinito 10/giorno, modello
  `AION_AI_MODEL`), ma **spento di proposito**: il piano Cloudflare è paid e
  `safeAI()` in `src/worker.mjs` spegne Workers AI finché non c'è telemetria
  dei neuroni, quindi la quota gratuita non è verificabile e la zero-spesa
  non è garantita. Si accende a mano con `AION_STORYBOARD_AI=true` solo dopo
  quella verifica. Il pannello mostra il motivo, non un finto «pronto».
- **AI Horde / Hugging Face**: restano combo manuali di finalizzazione
  (schede/lastre/disegni) dal pannello, mai automatiche, mai da orologio.
  HF richiede `HF_TOKEN` già presente; Horde è in coda volontaria senza chiave.

Implementazione: `claimEngineJob`/`heartbeatEngineJob`/`completeEngineJob`/
`failEngineJob`/`retryEngineJob`/`engineRunnerState` in
`src/control-panel.mjs`, gate runner in `src/worker.mjs`, runner in
`studio/queue_runner.py`. Test: `tests/engine-queue.test.mjs`,
`studio/test_queue_runner.py`.

## Always-on gratuito (aggiornamento)

Ora un watchdog cloud (cron executor ogni 5 minuti, `src/engine-alwayson.mjs`)
sorveglia la coda anche a runner spento: recupera i lease scaduti e rende da
solo i job **leggeri** (presentazione breve) come SVG animato in Libreria,
con tetto giornaliero e stato onesto in `#engine-live`. I job pesanti
(arena/gara/cartone) restano al runner locale premium. Le API gratuite
alimentano le 8 fasi come carburante (combo manuali + fallback procedurale
+ cache): architettura, quote verificate e fonti in
`docs/always-on-gratuito.md`.
