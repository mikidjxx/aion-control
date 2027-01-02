# SupportoSito — precisione 64 check

Score **59.4%** PASS 38/64 FAIL 23 non verificati 3 (click dietro login). Gate **FAIL** onesto, zero spend, nessun merge.

- **Navigazione** PPPPPPFF 75.0% — 22 pagine/router hash ok; #music #raptor rotti
- **Pubblica** PPPPFFFF 50.0% — handler/guard/Accodamento ok; caption persa, click morti, Rifiuta=link
- **Import/Upload** PPPPFFPU 62.5% — chunked resume ok; no pre-check dimensione/tipo
- **Flow** PPPPPPPU 87.5% — #flow live prompt/keyframe/QA; generazione manuale
- **Libreria** PPPPPFPU 75.0% — tab/filtri/ricerca ok; packageText senza guard
- **Mobile/Design** PPPPFFFF 50.0% — cartoon/chiarezza ok; touch 35px, testi 11px, contrasto viola, 1.4MB
- **Backend/Sicurezza** PPFFFFFF 25.0% — auth fail-closed ok; log URL firmati, no rate-limit, SSRF import, CSP inline
- **Prestazioni** PPPPFFFF 50.0% — 0 errori Worker; wall p99 3.36s, index 1.4MB, schema ogni req, 5 cron

Fix priorità:
1. route #music/#raptor
1. salvare caption Pubblica
1. handler prima guard dati
1. touch>=44px testi>=12.5px contrasto viola AA
1. redact_query_string + rate limit + cap import URL
1. ridurre index 1.4MB data-URI
