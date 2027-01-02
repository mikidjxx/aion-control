# Pacchetto patch store D1/KV + routing shell runner — pronto merge raggruppato

Zero spend, login rinviati, nessun push/merge da Agente 5. Estende la patch
sezione #runner precedente (`aion-runner-section-patch`): store in memoria
sostituito da store persistente, routing shell incluso.

## File
- `src/runner-store.mjs` — interfaccia async unica: D1 primario (consume token
  atomico), KV fallback dichiarato non atomico, memory per test,
  `storeFromEnv()` fail-closed (null senza binding).
- `src/runner-async.mjs` — handler jobs/upload su store async; video solo verso
  `videoSink` privato, 501 fail-closed senza sink/store, token non consumato
  sugli errori di validazione, quarantena QA sempre.
- `src/worker-routing.mjs` — `createRouter()`: `/api/runner/*` prima del
  fallback SPA, `/runner` shell+fragment, asset dal sito niente CDN,
  header sicurezza, R2 sink da binding `RUNNER_R2`.
- `migrations/0001_runner_store.sql` — schema D1 jobs/tokens/uploads.
- `wrangler.bindings.example.toml` — binding esempio con ID placeholder.
- `docs/SPEC-STORE-D1-KV.md` — decisione D1/KV/sink e gap.
- `tests/store.test.mjs` — 7 test Node, fake D1 su SQLite vero.

## Integrazione nel merge (passi per chi mergia)
1. Creare D1 `aion-runner` + bucket R2 quarantena (dopo login Mirko, free),
   applicare migrazione, inserire ID reali nei binding.
2. Copiare `src/*.mjs`, nel Worker: `createRouter({authDashboard, shellHtml,
   runnerFragment, assets, fallback})` come fetch handler.
3. Seed job shot2 dal manifest; promozione upload solo dopo gate QA hero.
4. Benchmark reale sul PC di Mirko, poi render v003 vero nel runner.

## Test locali eseguiti
`node --test tests/store.test.mjs` → **7/7 PASS**: D1 persistenza+consume
atomico monouso, token solo hash+cleanup, hash errato 422 senza consumo,
KV fallback stesso contratto, fail-closed 501 senza store/sink, routing
shell api/fragment/asset/header, binding D1+R2 da env. `node --check` ok.

## Gap onesto
Verificata in locale, non deployata: binding reali, migrazione applicata e
benchmark GPU PC dopo login. KV resta fallback non atomico dichiarato.
Render pagina ancora sintetico 2.5D, non film-3D.
