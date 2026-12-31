# AION FILM v3 — motore episodi complessi + stato live

Modalità `film` del motore 2.5D autonomo (`studio/film_25d.py`): episodio
cartoon multi-scena con battaglia a squadre 3v3 nella stessa AION ARENA di
serie. Zero chiavi, offline, deterministico dal seme.

## Cosa fa

- **Personaggi riggati a strati**: scheletro FK (spalle/gomiti/anche/ginocchia/
  collo), 19 pose interpolate con anticipazione/overshoot, espressioni, blink,
  lip-sync a visemi sulle battute, capelli/mantelli/code con follow-through,
  cel-shading + rim-light, armi e accessori. Cast: Ugo, Luna, Milo contro
  Goro, Tigra, Drago.
- **Regia multi-shot**: 19 shot (title, establishing, tracking, low-angle,
  shot/reverse-shot in close-up, gag, wide di battaglia, duelli, insert trofeo,
  cliffhanger, outro), dolly/pan/zoom, slow-mo, freeze-frame, parallasse,
  profondità di campo sul foreground, letterbox, grana, vignetta.
- **Arco narrativo**: setup → escalation → climax → payoff → cliffhanger,
  color script giorno → tramonto → tempesta → alba → notte, meteo (pioggia,
  fulmini, braci, coriandoli), fisica cartoon (detriti balistici con rimbalzi,
  barili-ostacolo, proiettili con collisioni, onde d'urto).
- **Audio cinema**: partitura a strati (pad, taiko, basso, arpeggi, ottoni),
  leitmotiv per personaggio, riser pre-climax, SFX sincronizzati, blip vocali
  con formanti, loudness normalizzata (~-15 LUFS RMS, limiter).
- **Render parallelo a chunk** con cache incrementale: i chunk già renderizzati
  con gli stessi parametri vengono riusati.
- **Hook AI ibridi**: `--export-shotlist DIR` esporta shot-list JSON + frame di
  riferimento + prompt per combo manuali (Muse / Hugging Face Wan 2.2);
  `--composite DIR` ricompone le clip `shot-XX.mp4` restituite con didascalie
  e audio del motore (fallback procedurale per gli shot mancanti). Nessuna
  chiamata esterna automatica.

## Uso

```bash
python3 studio/film_25d.py --duration 60 --workers 3 \
  --thumbnail --storyboard --metadata --qa --out episodio.mp4
python3 studio/autonomous_25d.py --film-brief "epico: Il Ritorno del Drago 2" --out ep2.mp4
python3 studio/autonomous_25d.py --mode film --duration 60 --out episodio.mp4
python3 studio/film_25d.py --export-shotlist shotlist-ep1
python3 studio/film_25d.py --composite shotlist-ep1 --out episodio-ai.mp4
```

Onestà: resta animazione 2.5D procedurale — non parità con film IA/3D. Il
salto v3 è in regia, cast riggato, densità di scene e audio.

## Stato live del motore (monitor sul sito)

Durante il render la pipeline riporta lo stato al **monitor live**
`https://aion-control.mikistassi97.workers.dev/#engine-live`
(contratto server completo in `docs/motore-live.md`):

```bash
# token SOLO da variabile ambiente, mai nel repo (stesso valore del
# segreto Worker ENGINE_RUNNER_TOKEN o del token dashboard):
export AION_ENGINE_TOKEN='…'
python3 studio/autonomous_25d.py --mode film --duration 60 \
  --film-brief "epico: La Battaglia delle Tre Stelle" --out episodio.mp4
# equivalente diretto:
python3 studio/film_25d.py --duration 60 --workers 3 --out episodio.mp4
```

- Con `AION_ENGINE_TOKEN` (o alias `ENGINE_RUNNER_TOKEN`) in env il runner
  POSTa da solo ogni ~2 s a `POST /api/engine-live` sul Worker, senza
  altre flag. `--progress-endpoint URL` cambia destinazione,
  `--progress-endpoint off` (o env `AION_PROGRESS_ENDPOINT=off`) disattiva.
- `--progress-file stato.json`: in più, JSON locale aggiornato
  atomicamente (tmp+rename) circa ogni 0,5 s. `--preview-file anteprima.jpg`:
  miniatura JPEG leggera (max 270 px, qualità 62) dell'ultimo frame;
  senza flag va accanto all'output (`<out>.preview.jpg`).
- Errori di rete non bloccano mai il render. Overhead: update limitati da
  throttle (2000 update < 0,5 s nei test); anteprima ogni 48 frame.

### Payload POST (`/api/engine-live`, nomi campo esatti)

```json
{
  "job": {"id": "episodio", "title": "La Battaglia delle Tre Stelle"},
  "mode": "film",
  "template": "battaglia-squadre",
  "brief": "epico: La Battaglia delle Tre Stelle",
  "phase": "render",
  "scene": "Duello Luna vs Tigra, barili-ostacolo",
  "shot": 8,
  "frame": 612,
  "total_frames": 1440,
  "percent": 42.3,
  "eta_s": 54,
  "elapsed_s": 61.2,
  "workers": 3,
  "queue": [],
  "log": ["[04:31:02] Regia pronta: 19 shot, 1440 frame da disegnare"],
  "preview": {"frame": 612, "image": "data:image/jpeg;base64,/9j/…"},
  "updated_at": "2026-12-31T04:31:58+0100",
  "status": "running"
}
```

| Campo | Tipo | Significato |
|---|---|---|
| `job` | `{id, title}` | id stabile del job (azzera le anteprime se cambia) + titolo |
| `mode` / `template` / `brief` | string | modalità, template storia, brief/titolo |
| `phase` | string | `director` \| `storyboard` \| `render` \| `audio` \| `QA` \| `encode` \| `publish` (alias accettati dal server, vedi `docs/motore-live.md`) |
| `scene` / `shot` | string / int | scena leggibile e indice shot corrente |
| `frame` / `total_frames` | int | frame completati / totali |
| `percent` | float | avanzamento 0–100 (il render pesa il 90%) |
| `eta_s` / `elapsed_s` | int \| null / float | secondi stimati alla fine / trascorsi |
| `workers` | int | worker di render attivi |
| `queue` | array | prossimi job `[{id, title, mode}]` (vuoto se sconosciuta) |
| `log` | string[] | ultime righe in italiano semplice, con orario |
| `preview` | `{frame, image}` | thumbnail data-URL JPEG ≤ 45.000 caratteri (limite server) |
| `updated_at` / `status` | string | timestamp ISO / `running` \| `done` \| `error` |

Nel JSON locale (`--progress-file`) `job` è la stringa id, `queue` il
conteggio e `preview` il path della miniatura: il payload POST li converte
nel formato del monitor. La pagina dichiara «live» solo con report fresco
(≤30 s) e `status: "running"`: niente finti live.

## Director System (regia a regole)

Sopra il motore film vive il Director System (`studio/director_system_25d.py`,
modalita' `regia` del motore autonomo): immagini prima (schede personaggio,
plate vuota, keyframe inizio/fine), clip 5-10 s con una sola azione e max 2
protagonisti, beat a tempo causa->effetto, un solo movimento camera per clip,
fisica invece di aggettivi vuoti, vincoli espliciti (nessun testo in scena),
contact sheet ogni 2 s e rigenerazione del singolo segmento. Guida completa
e template: [regia-direttore.md](regia-direttore.md).
