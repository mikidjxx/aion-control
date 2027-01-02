# Pacchetto patch sezione #runner — pronto per merge raggruppato

Zero spend, login rinviati (nessun account toccato), nessun push/merge fatto da Agente 5.
Base verificata localmente; da applicare su main attuale nel merge raggruppato ciclo 3.

## File
- `src/runner.mjs` — endpoint Worker: `GET /api/runner/jobs`,
  `GET /api/runner/jobs/:id` (manifest + token monouso ≤15 min legato a job+hash),
  `POST /api/runner/upload` multipart (Bearer token, hash manifest, max 200 MB,
  content-type + ftyp check, quarantena `qa_quarantine` fino a gate QA hero).
  Risposte 401/404/409/413/422 come spec. Store in memoria per test: in produzione
  sostituire con D1/KV con stessa interfaccia (jobs/tokens/uploads), token salvato
  solo come hash SHA-256.
- `public/runner-section.fragment.txt` — sezione `#runner` da includere nella shell.
- `public/runner.js` — benchmark WebGPU/WebCodecs, scarica job, render 7 strati
  shot2, encode H.264 AVCC con backpressure, upload con token solo in memoria
  (mai storage/URL, azzerato dopo invio).
- `public/mp4-muxer.js` — muxer MP4 faststart **vendorizzato originale**,
  niente CDN/dipendenze: sample AVCC + avcC → ftyp/moov/mdat, stco verificato.
- `tests/runner.test.mjs` — 6 test Node.
- `docs/manifest-shot2.json` — manifest job esempio spec v3.

## Integrazione nel merge (passi per chi mergia)
1. Copiare `src/runner.mjs`, instradare `/api/runner/*` a `handleRunner()` con
   `authDashboard` esistente e store D1/KV persistente.
2. Servire `mp4-muxer.js` + `runner.js` dal sito, includere il fragment come `#runner`.
3. Seed job shot2 dal manifest; upload promosso solo dopo gate QA hero Agente 4.
4. Benchmark reale sul PC di Mirko → profili GPU tarati; poi render v003 vero
   sostituisce `disegna()` mantenendo encode/mux/upload.

## Test locali eseguiti
`node --test tests/runner.test.mjs` → **6/6 PASS**: muxer faststart/stco, auth jobs,
upload quarantena + token monouso, hash errato 422 senza consumo, 413/non-MP4 422,
token scaduto 401. `node --check` su tutti i JS. Grep CDN/storage: pulito.

## Gap onesto
Patch verificata in locale, non deployata: store persistente D1/KV, routing nella
shell attuale e benchmark sulla GPU reale del PC restano da fare nel merge/uso vero.
Render pagina ancora sintetico 2.5D shot2: dimostra pipeline completa, non film-3D.
