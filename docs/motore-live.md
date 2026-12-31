# Monitor live del motore (`#engine-live`)

Mirko vuole **vedere il cartone mentre nasce**: la pagina `/#engine-live` mostra job corrente,
modalità/template, brief, fase, scena/inquadratura, barra di progresso con % ed ETA, tempo
trascorso, worker paralleli, coda, ultime righe di log e le thumbnail degli ultimi frame.
Si aggiorna da sola ogni ~3 secondi. AION presenta l'avanzamento.

## Onestà: niente finti live

Il Worker **non** esegue il motore: il render gira nel runner locale sul computer.
La pagina dice «● Live adesso» solo se l'ultimo report del runner è arrivato da **≤30 secondi**
e lo stato è `running`. Altrimenti dice chiaramente «Nessun runner attivo adesso» (o «Non live»)
con l'ora dell'ultima attività. Se nessun runner ha mai riportato, lo dice e mostra la coda dei
job richiesti dal sito (`engine25d_jobs` in stato `queued`).

## Contratto per il runner (motore v3)

Il runner riporta lo stato con una POST ogni **2–5 secondi** (e a ogni cambio di fase/frame
importante) a:

```
POST https://aion-control.mikistassi97.workers.dev/api/engine-live
Authorization: Bearer <token>
Content-Type: application/json
```

Token: quello della dashboard (`AION_VIEW_TOKEN`) oppure, meglio, un segreto dedicato
`ENGINE_RUNNER_TOKEN` aggiunto ai segreti del Worker su Cloudflare. **Mai nel repository,
mai in chat.** La lettura (`GET /api/engine-live`) richiede sempre il token dashboard.

### Campi JSON

| Campo | Tipo | Note |
|---|---|---|
| `job` | `{id, title}` o stringa | Job corrente. Un `id` nuovo azzera le anteprime accumulate. |
| `mode` | stringa | Es. `gara`, `arena`, `cartone`. |
| `template` | stringa | Template storia, es. `caccia`, `inseguimento`. |
| `brief` | stringa | Brief/idea del video, in italiano semplice. |
| `phase` | stringa | Una di: `regista`, `storyboard`, `render`, `audio`, `qa`, `encode`, `pubblicazione`, `completato`, `errore`, `in-attesa`. Alias inglesi accettati (`director`, `rendering`, `sound`, `quality`, `encoding`, `publish`, `done`, `error`, `waiting`). |
| `status` | stringa | `running` / `idle` / `done` / `error`. Se manca si ricava dalla fase. |
| `scene`, `shot` | stringa/numero | Scena e inquadratura in render. |
| `frame`, `total_frames` | numeri | Frame corrente e totale: la % si calcola da questi se `percent` manca. |
| `percent` | numero 0–100 | Facoltativo se ci sono frame/total_frames. |
| `eta_s`, `elapsed_s` | numeri (secondi) | Tempo stimato rimanente e trascorso. |
| `workers` | array o numero | `[{name, state, detail}]` per i worker paralleli, oppure il conteggio. |
| `vgpu` | oggetto | Stato scheda video virtuale (`vgpu_25d.rack_status()`): `backend`, `gpu_reale`, `encoder`, `encoder_hardware`, `cpu_core`, `ram_disponibile_mb`, `worker_consigliati`, `workers`, `quality` (`draft`/`standard`/`premium`), `cache`, `verdetto_it`. Il pannello Motore live lo mostra come «Scheda video virtuale»; onesto: senza GPU fisica dichiara software-GPU su CPU ed encoder `libx264`. Vedi `docs/scheda-video-virtuale.md`. |
| `queue` | array | Prossimi job: `[{id, title, mode}]`. |
| `log` | array di stringhe | Ultime righe in italiano semplice (il server tiene le ultime 30). |
| `preview` | `{frame, image}` | Thumbnail dell'ultimo frame (vedi limiti sotto). |
| `previews` | array | Alternativa: più thumbnail in un report. |
| `updated_at` | stringa ISO | Ora del runner (informativa: la freschezza si misura sull'arrivo al server). |

Tutti i campi sono facoltativi tranne `phase`. Valori fuori limite vengono tagliati, non
rifiutati in blocco; una `phase` sconosciuta è l'unico errore di validazione (`400`).

### Anteprime frame (leggere, con limiti)

- `image` è una data-URL `data:image/jpeg;base64,…` (anche `png`/`webp`), **thumbnail piccola**
  (consigliati ~320 px di larghezza, qualità JPEG ~70).
- Limite server: **45.000 caratteri** per thumbnail (~33 KB); quelle più grandi vengono scartate.
- Il server conserva **al massimo le ultime 6** anteprime per job, in **una sola riga** D1
  (`engine_live`, sovrascritta a ogni report): niente crescita KV/D1.
- Il runner può mandare una sola `preview` per report: il server accumula la striscia degli
  ultimi frame dello stesso job.

### Esempio

```json
{
  "job": {"id": "job-42", "title": "Gara vulcano episodio 2"},
  "mode": "gara", "template": "gara",
  "brief": "8 piloti, fotofinish papera vs criceto",
  "phase": "render", "status": "running",
  "scene": 3, "shot": "sorpasso in curva",
  "frame": 412, "total_frames": 750,
  "eta_s": 95, "elapsed_s": 140,
  "workers": [{"name": "render-1", "state": "attivo", "detail": "frame 412"}],
  "queue": [{"id": "job-43", "title": "Arena: cavernicolo vs gorilla", "mode": "arena"}],
  "log": ["Regista: 6 inquadrature pronte", "Render scena 3: sorpasso in curva"],
  "preview": {"frame": 412, "image": "data:image/jpeg;base64,/9j/…"},
  "updated_at": "2026-12-31T03:30:00Z"
}
```

Risposta: `{"ok": true, "updated_at": <ms server>, "previews": <n conservate>}`.
Payload massimo 400 KB per report.

### Lettura (pagina)

`GET /api/engine-live` (token dashboard) restituisce
`{live, state, last_activity_at, age_s, queuedJobs, server_at, hint}` dove `live` è vero solo
con report fresco e `status: "running"`, e `hint` è la frase onesta da mostrare a Mirko.

### Runner film v3 (comando pronto)

Il motore FILM v3 (`studio/film_25d.py`, `studio/progress_25d.py`,
`docs/film-25d.md`) riporta già in questo formato: basta il token in env.

```bash
export AION_ENGINE_TOKEN='…'   # stesso valore di ENGINE_RUNNER_TOKEN (o token dashboard)
python3 studio/autonomous_25d.py --mode film --duration 60 \
  --film-brief "epico: La Battaglia delle Tre Stelle" --out episodio.mp4
```

Senza altre flag POSTa a `/api/engine-live` (anteprima data-URL inclusa);
`--progress-endpoint off` disattiva, `--progress-file stato.json` aggiunge
il JSON locale.

Implementazione: `validateEngineLive` / `reportEngineLive` / `engineLiveSnapshot` in
`src/control-panel.mjs`, rotta in `src/worker.mjs`, pagina `engineLivePage` in
`public/index.html`. Test: `tests/engine-live.test.mjs`.
