# Revisione Sito1 — aion-control navigazione/sezioni/tasti (2027-01-02)

Zero spend, nessun merge, nessuna modifica al sito. Revisione su copia locale post-PR #477
(`public/index.html` 1.405.040 byte, stessa dimensione dichiarata del deploy live) +
fetch pagina live https://aion-control.mikistassi97.workers.dev/ (risponde, titolo AION Studio;
SPA JS, testo fetch minimale). Click reali in browser non eseguiti da questo agente: serve
verifica live interattiva del parent/Mirko per i tasti dietro login token.

## Struttura verificata
- 22 pagine in mappa `pages`: panel, engine, import, publish, library, flow, engine-live,
  design, home, activity, control, channels, music, archive, agents, log, manager, growth,
  roadmap, raptor, voice, pulse.
- Router hash con alias italiani (pubblica/crea/importa/libreria/canali/gpu/motore/disegna/
  studio/musica), fallback panel + notice "Pagina non trovata", `window.onhashchange=route`.
- Flusso principale 1 Crea (#engine) → 2 Importa → 3 Pubblica → 4 Libreria presente;
  #flow con QA e reimport #import; #engine-live, #design presenti.
- 65 button statici + dinamici, 1 listener click delegato, 16 valori data-do tutti con
  handler (menu, retry-data, logout, mic, voice, csv, compute-check, turso-check, ecc.),
  36 selettori data-* con handler (publish, flow-copy/done/qa, copy-*, manual-done, ecc.).
- Tasto Pubblica: handler data-publish presente (fix PR #474: feedback Accodamento,
  guard dati, pacchetto manuale connect_channel).
- Sintassi JS principale OK (`node --check`), test flow-section PASS, 0 TODO/FIXME,
  0 console.error, 0 alert, nessun getElementById statico mancante.
- API referenziate: /api/studio, /api/focus, /api/turso/diagnostic, /api/studio/control,
  /api/studio/release, /api/compute/, /api/video-imports/part (non chiamate: dietro token).

## BUG TROVATO (gate FAIL)
**#music e #raptor rompono il render.** Sono in mappa `pages` (music:'Console musicale',
raptor:'Chat Raptor', alias `musica:'music'`, link `#raptor` in voicePage) ma NON nella
mappa `view` di render(): `view` risulta undefined e `view()` lancia TypeError → pagina
vuota/rotta navigando a #music, #musica o #raptor. musicPage/raptorPage esistono ma non
sono collegate. Fix 1 riga: aggiungere `music:musicPage,raptor:raptorPage` alla mappa view
(o rimuovere le due pagine da `pages`+alias+link). Da includere nel prossimo merge raggruppato.

## Osservazioni minori
- id statici duplicati nei template: `avatar`, `wish-` (dinamici, verificare a runtime).
- data-* senza selettore dedicato (show, poster, provider, plat, video, version): letti
  presumibilmente via dataset nel click delegato; da confermare in verifica interattiva.
- index.html 1,4 MB con keyframe Flow data-URI incorporati: peso pagina alto su mobile.

## Gate
FAIL per bug #music/#raptor; resto navigazione/tasti staticamente coerente.
File: audit.py, audit.json in questa cartella.
