# Revisione Sito 4 — backend/API/sicurezza/token/prestazioni Cloudflare

Data: 2027-01-02 · Main verificato: `65d1d024d933a92cceed989a26f9231e90dade77` (PR #477) · Zero spend · Nessuna modifica, nessun merge.

## Verdetto gate: FAIL (sicurezza/prestazioni), PASS disponibilità

Live: `/api/health` risponde. Cloudflare Analytics ultime 24h: 3.744 invocazioni, 0 errori Worker, 37 clientDisconnected; CPU p50 4,3 ms / p99 27,9 ms; wall p50 0,37 s / p99 3,36 s. Deployment live 2027-01-02T04:47:58Z, CPU limit 100 ms, usage model standard, observability attiva.

Nota metodo: clone locale segnalato dal controllo sicurezza esecuzione; codice letto solo come testo, nessun test/build/import eseguito. Controlli live solo lettura (health, settings/deployments Cloudflare, analytics GraphQL).

## P1 — correggere prima

1. **Query string nei log Cloudflare**: observability live ha `redact_query_string=false`, sampling 1, log persistenti e invocation logs. Gli URL video firmati portano firma/scadenza in query e l'upload parti porta `version`; chi legge i log può riusare link validi fino a scadenza. Fix: `redact_query_string=true`, sampling ridotto, retention minima; valutare rotazione token vista.
2. **Nessun rate limit applicativo** su login/token, health, video/frame firmati, runner e rotte esenti paid/aionc (ora spente). Auth prima di D1 è buona, ma brute force e flood restano possibili e consumano invocazioni. Fix: Cloudflare Rate Limiting/WAF sulle rotte API e auth, risposte 429 con Retry-After; verificare inclusione piano senza spendere.
3. **SSRF/risposta illimitata import URL**: `validateImport` accetta qualsiasi URL https; `importChunkReader` segue redirect e, se Range viene ignorato, carica intero `arrayBuffer` senza tetto effettivo. Fix: bloccare host privati/riservati e credenziali/porta, redirect manuale con rivalidazione, streaming con cap byte e timeout totale.
4. **CSP debole + token in memoria pagina**: `_headers` consente `script-src 'unsafe-inline'`; `public/index.html` è 1.405.040 byte con molto `innerHTML`. Un XSS ruberebbe il token dashboard tenuto in variabile JS. Positivo: token non in local/sessionStorage. Fix: script esterno/hash CSP, sanitizzazione sistematica dei dati D1/provider, test XSS.

## P2 — importanti

5. **Token unico onnipotente**: `AION_VIEW_TOKEN` autentica dashboard, firma URL video e deriva chiavi vault; confronti Bearer con uguaglianza normale in più punti. Fix: segreti separati auth/signing/vault, confronto hash a tempo costante, sessione breve HttpOnly/Secure/SameSite o token ruotabile con scadenza.
6. **Superficie segreti ampia**: settings live mostrano circa 55 binding `secret_text`, inclusi provider non usati e segreti YouTube mentre direct è in pausa. Nessun pattern segreto trovato nel repo (scan 0 file). Fix: inventario owner/uso/rotazione, rimuovere binding morti, least privilege.
7. **Schema D1 a ogni richiesta control**: `ensureControlSchema` esegue batch 6 CREATE + 11 ALTER tentati a ogni snapshot/import/job; `metered` scrive usage a ogni API/cron e su paid legge budget prima della rotta. Questo spiega wall alto e consuma D1. Fix: migrazioni versionate una tantum, cache schema per isolate, usage aggregato/campionato.
8. **Cron eccessivi**: 5 trigger = 2.592 invocazioni/giorno potenziali; in direct-video-only la maggior parte ritorna dopo budget/focus D1. Fix: lasciare solo cron utili o consolidare, mantenendo executor 5 minuti.
9. **Payload iniziale**: index 1,4 MB, keyframe Flow data-URI incorporati, nessun Cache-Control esplicito in `_headers`. Fix: asset separati lazy per Flow, cache immutable con hash, compressione verificata, budget performance.
10. **Limiti body incoerenti**: JSON letto interamente prima del controllo lunghezza; runner 1,5 MB dopo `request.text`; scene si fida di Content-Length prima di `arrayBuffer`. Import parti invece esatto e buono. Fix: streaming reader con cap prima/durante lettura ovunque.

## P3 — errori/osservabilità

11. Errori API generici 503 senza request-id; log `console.warn` troncati e non strutturati. Fix: correlation id in risposta/log, codici errore stabili, alert su 5xx/budget.
12. Health paid dichiara `database:not_checked`: ottimo per non consumare D1, ma non è readiness. Tenere liveness pubblica e aggiungere readiness autenticata separata.

## Punti forti verificati

- Auth fail-closed se token assente e prima di D1 per quasi tutte le API; runner locale limitato ad azioni proprie.
- Pass workshop runner: hash SHA-256 in D1, scadenza max 6h.
- URL video HMAC-SHA256 con scadenza, confronto firma quasi costante, Range supportato.
- Paid API e AIONC spenti in config; Workers AI neutralizzato su piano paid senza telemetria neuroni (`safeAI`).
- Budget guard D1 paid fail-closed; header nosniff/frame deny/referrer/permissions presenti.
- Upload parti: dimensione esatta, version random 128 bit, stato idempotente.

## Ordine fix consigliato

1. Redact query + sampling log; rate limit auth/API.
2. SSRF/stream cap import; body cap streaming.
3. Separazione segreti e rimozione binding morti.
4. Migrazioni D1 una tantum + riduzione cron/usage write.
5. CSP senza unsafe-inline, split index/Flow, cache asset.
6. Request-id/readiness e gate automatico sicurezza/prestazioni.
