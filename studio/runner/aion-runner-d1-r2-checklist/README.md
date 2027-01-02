# Pacchetto checklist runner D1/R2 + seed shot2

Zero spend, login rinviati, nessun merge/push/deploy da Agente 5.
- `CHECKLIST-MIRKO-IT.md` — passi Mirko/AION, nomi fissi, stop e rollback.
- `seed/manifest-shot2.json` — manifest job arena shot2 spec v3.
- `seed/0001_runner_store.sql` — schema D1 jobs/tokens/uploads.
- `seed/0002_seed_job_shot2.sql` — seed idempotente, nessun token.
- `seed/manifest-shot2.sha256` — hash atteso del manifest compatto.
- `src/` — store/handler copiati dal pacchetto store per test standalone.
- `tests/seed-shot2.test.mjs` — test locali SQLite/D1 fake + upload R2 fake.

Test: `node --test tests/seed-shot2.test.mjs`
