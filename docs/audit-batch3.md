# Audit Batch 3 — stati veri, queue/runner, publish (2027-01-02)

Base: main 59ae426 (PR #440). Zero spese, niente fake-live.

## Riverifica live (read-only / free)
- CLoD: usage HTTP 200, costo $0. Card sito mancante -> aggiunta. Video free non provato: da-attivare.
- Vaaya: chat vaaya/free HTTP 200, ~199.941 token free rimasti. Assente dal sito (0 menzioni) -> card aggiunta.
- Gemini: catalogo modelli HTTP 200. Card con data riverifica.
- Tesser: verificato 2027-01-02 ($5 grant, $0 spesi, overage off, box test rimossa).
  Gap onesto: org id non salvato nei doc locali -> riverifica richiede org id dashboard.
- Lightning: catalogo HTTP 200 ma wallet 0,00, nessuna carta -> BLOCCATO zero-spese.
  Router: nodi Lightning gia inattivi via ledger, ma testo quota stale "5 crediti signup" corretto.
- qBraid: balance/usage HTTP 200, piano Free, crediti 0, autoSwitchToCredits OFF, QIR 99/100.
  Doc connettore custom.qbraid ancora template da compilare (fuori repo).

## Queue/runner reliability
- Server: heartbeat/complete/fail ora verificano runner proprietario (runner stale non
  chiude/fallisce/ rinnova job altrui -> niente doppioni).
- Runner: timeout render (AION_RENDER_TIMEOUT_S o max(900s, durata*60)), kill se lease perso,
  upload streaming (mai tutto mp4 in RAM) con retry 3x per pezzo, backoff claim fino a 120s,
  --once esce 1 se job fallito.

## Publish metadata English/manual
- Titolo specifico per pianeta/episodio in inglese (Magnet Planet | Ep. 11, Umbrella Planet...),
  niente titoli generici duplicati. Validazione aggiunge: inglese, upload manuale
  YouTube/TikTok pronto, hashtag entro limiti (8/10). Instagram handle resta vuoto/onesto.

## Performance sito
- index.html ~333 KB (JS inline ~279 KB), polling gia hidden-guarded (engine-live 3s, refresh 30s).
- Pagine statiche pulse/design: refresh completo al massimo ogni ~110s invece di 30s.
- Badge card: verificati=ok, bloccato/0 crediti/quarantena/solo-test=warn.

## Test
- Node: tests/publish-metadata + tests/engine-queue 11/11.
- Python: studio test_queue_runner + test_free_ai_router_25d 16/16.
- node --check sullo script inline del sito: OK.
