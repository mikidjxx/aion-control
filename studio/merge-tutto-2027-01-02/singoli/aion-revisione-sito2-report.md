# Revisione Sito2 — import / publish / library / flow / runner / upload / pacchetti

Data: 2027-01-02. Zero spend, nessun merge, nessuna pubblicazione.
Base audit: snapshot PR #477 `public/index.html` (1.405.040 byte, stessa dimensione
verificata live dal merge) + backend `src/control-panel.mjs` / `studio-release.mjs`.
Sito live raggiungibile (titolo AION Studio); click reali non verificabili senza
browser live + token dashboard: audit statico codice + test esistenti.
Test: `node --test tests/flow-section.test.mjs` PASS 1/1.

## OK verificati
- **Publish**: handler `[data-publish]` prima di `if(!d)return`, guard `cp?.imports`,
  pulsante disabilitato "Accodamento…", notice esito/errore, stato `connect_channel`
  copia pacchetto manuale e apre checklist (fix PR #474 presente).
- **Flow**: route `#flow` in nav, 5 shot, keyframe data-URI scaricabili, prompt
  copiabili, checkbox/QA localStorage con try/catch, handler prima di `if(!d)`.
- **Upload import**: chunked 5 MB/part, retry 3 per pezzo, timeout 120 s, progress bar,
  resume dai pezzi mancanti, server max 100 MB (`MOST_BYTES`), bitmask pezzi ok (max 20).
- **Library**: tab Video/Serie/Asset/Lavori, filtri stato, ricerca, inspector,
  Pubblica/Scarica/Riprendi per video selezionato.
- **Pacchetti**: copy completo con fallback clipboard textarea, download .txt,
  copy caption/hashtag/campo singolo, checklist manuale + segno "caricato a mano".

## Errori / gap trovati
1. **ALTA — Caption modificabile persa**: in Pubblica "Caption (modificabile)" è una
   textarea senza id; Approva invia solo `import_id` + canali. La modifica di Mirko
   non viene letta né salvata: perdita silenziosa.
2. **MEDIA — Click morti residui**: handler resume, copy-*, download-package e
   manual-done stanno DOPO `if(!d)return`. Se i dati studio non sono pronti, click
   senza alcun feedback (stessa classe del bug Pubblica, già fixata solo per
   publish/flow).
3. **MEDIA — Pacchetto fragile**: `packageText` accede a `m.platforms.youtube.*`,
   `m.audience`, `m.schedule` senza guard; metadata parziale = throw, e gli handler
   copy/download non hanno try/catch: nessun messaggio all'utente.
4. **MEDIA — Upload senza pre-check client**: nessun controllo dimensione/tipo in
   `chosen()` (accept solo sul picker, drop libero). File >100 MB o non-video
   falliscono tardi con errore server tecnico "Invalid bytes" in inglese.
5. **BASSA — manual-done localStorage senza try/catch** (flow invece protetto):
   storage bloccato = click rotto.
6. **BASSA — Runner assente dal sito**: nessuna route `#runner`; solo status runner
   in Crea video + `#engine-live`. Runner PC WebGPU resta spec fuori sito.
7. **BASSA — "Rifiuta" finto**: in Pubblica è solo un link a #library, non rifiuta
   né archivia il video; pannello approva sempre il primo video publish in lista.

## Fix consigliati (in ordine)
1. Salvare caption editata (id textarea + campo nel publish o endpoint update).
2. Spostare tutti gli handler data-* prima di `if(!d)` o notice "dati non pronti".
3. Guard `packageText` con optional chaining + try/catch con notice negli handler.
4. Pre-check client: tipo video + max 100 MB con messaggio italiano chiaro.
5. try/catch localStorage manual-done; Rifiuta vero (archivia); sezione #runner
   quando il runner PC viene integrato.
