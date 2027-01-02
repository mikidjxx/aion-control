# AION runner — store persistente D1/KV + routing shell (spec)

Zero spend, login rinviati da Mirko: nessuna risorsa Cloudflare creata da questa
patch, nessun push/merge. Pronta per il merge raggruppato ciclo 3.

## Decisione: D1 primario, KV fallback, video fuori da entrambi
- **D1 (RUNNER_DB)** per jobs/tokens/uploads: `consumeToken` è un UPDATE
  condizionale atomico → token monouso vero anche con upload concorrenti.
  Token salvato solo come hash SHA-256, scadenza ≤15 min, cleanup scaduti.
- **KV (RUNNER_KV)** solo fallback se D1 non è disponibile: stessa interfaccia,
  ma eventually consistent → consume non atomico, finestra di doppio uso
  dichiarata. Utile come cache manifest/lettura, non come autorità token.
- **Byte video mai in D1/KV** (limiti dimensione/valore): vanno a un video sink
  privato via hook `videoSink.put()` — binding R2 `RUNNER_R2` se presente,
  chiave `runner-quarantine/<job>/<sha256>.mp4`. Senza sink: **501
  fail-closed**, token non consumato. In D1 resta metadata+sha256+stato QA.
- Senza store configurato: **501**, mai memoria volatile in produzione
  (si perderebbe job/token a ogni restart dell'isolate).

## Schema
`migrations/0001_runner_store.sql`: `runner_jobs` (manifest JSON+hash+stato
pending/qa_quarantine/promoted/rejected), `runner_tokens` (hash, job, hash
manifest, scadenza, used_at), `runner_uploads` (sha256, byte, report, sink_key,
stato QA). Indici su stato job e scadenza token.

## Routing shell
`src/worker-routing.mjs` → `createRouter(deps)`:
1. `/api/runner/*` instradato prima del fallback SPA, header sicurezza
   (nosniff, no-referrer, no-store), token solo Bearer mai in URL.
2. `/runner` (alias server di `#runner`): shell esistente con fragment runner
   iniettato al marker `<!--RUNNER-->`; la shell resta una sola.
3. Asset runner (`runner.js`, `mp4-muxer.js`) serviti dal sito, niente CDN.
4. Tutto il resto: fallback SPA esistente invariato.

## Binding (da creare nel merge, dopo login)
Vedi `wrangler.bindings.example.toml`: `RUNNER_DB` (D1), opzionale
`RUNNER_KV`, `RUNNER_R2`. ID placeholder da sostituire con quelli reali
creati in dashboard/wrangler; piano free sufficiente per job/token/metadata.
Nessun segreto in repo: auth resta il login dashboard esistente.

## Promozione QA
Upload accettato = `qa_quarantine` sempre. Promozione solo dopo gate QA hero
Agente 4 (identità/scala/megalodonte/frozen/flash/contact): transizione stato
job+upload `qa_quarantine → promoted|rejected`, mai automatica all'upload.

## Gap onesto
Patch verificata in locale con fake D1 su SQLite vero e fake KV: non deployata,
binding reali e benchmark GPU PC restano da fare dopo login Mirko. Render pagina
ancora sintetico 2.5D shot2 finché i modelli v003 non entrano nel runner.
