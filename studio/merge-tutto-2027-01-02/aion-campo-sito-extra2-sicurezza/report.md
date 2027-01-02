# CampoSitoExtra2 — fix sicurezza extra aion-control

Data: 2027-01-02. Zero spend, nessun merge, nessun sotto-agente.
Base: blocker Revisione Sito4 backend (gate FAIL sicurezza/prestazioni).

## Consegnato (staging pronto per merge raggruppato)
Modulo originale zero-dipendenze `security-extra.mjs` + gate eseguibile `gate.mjs`:

1. **Rate limit** token-bucket per chiave IP/route (capacity/refill configurabili, retryAfter).
2. **SSRF import URL**: solo https pubblico, credenziali in URL bloccate, host privati/localhost/metadata 169.254 bloccati.
3. **Cap body**: Content-Length fail-closed + lettura a chunk con tetto (niente arrayBuffer illimitato).
4. **Redazione query log**: URL firmati/version/token mai nei log.
5. **Token constant-time**: confronto via SHA-256 a tempo costante.
6. **Header sicurezza API**: CSP `default-src 'none'` senza unsafe-inline, nosniff, no-referrer, no-store.

## Gate
`node gate.mjs` → **PASS 20/20**, exit 0. Dettagli in `gate.json`, proof visiva `prima-dopo-sicurezza.png`.

## Gap onesto
- Rate limit in memoria isolate = best-effort, non limite duro globale: per quello serve Cloudflare Rate Limiting o Durable Object (config lato Mirko/merge).
- Host da ri-validare dopo ogni redirect nel Worker; DNS rebinding residuo dichiarato.
- CSP pagina HTML con `unsafe-inline` resta finché lo script inline non migra a nonce/hash: non risolto da questo modulo.
- Modulo non ancora integrato nel Worker live: integrazione nel prossimo merge raggruppato con approvazione Mirko, poi verifica live.
