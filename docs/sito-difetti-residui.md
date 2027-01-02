# Sito: difetti residui corretti (audit main PR #465)

Verificati leggendo il codice live, non a memoria. Upload sempre manuale di
Mirko, zero spese, nessun numero inventato.

## Difetti trovati

1. **Statistiche shape mismatch** — il backend manda `channels[].service` e
   `posts[].metrics.views`; la pagina cercava `c.id` e `post.views`: card e
   prestazioni mostravano segnaposto anche con dati veri presenti.
2. **Snapshot hardcoded come live** — TikTok 17 mi piace / YouTube 1 Short
   (1 gen 2027) accanto alle card senza etichetta di vecchiaia; YouTube reale
   al 2 gen: 11 video, 784 visualizzazioni nel feed pubblico.
3. **UI morta** — campanella e aiuto in topbar senza `data-do`: click a vuoto.
   Lo switch 7/30 giorni cambiava stato ma il grafico restava vuoto fisso.
4. **Controlli Pubblica fuorvianti** — "Metti in coda sui canali", "parte da
   solo", wording Buffer (21 menzioni) contro la regola upload manuale;
   "caricato a mano" solo in localStorage e reversibile con un tap accidentale
   (rischio doppia pubblicazione); Instagram accodato in automatico di default.
5. **D1 consumata senza auth** — richieste `/api/*` non autenticate passavano
   dal wrapper `metered()` (scrittura usage su D1 a ogni richiesta) prima che
   l'handler le rifiutasse; il gate preventivo copriva solo un sottoinsieme
   di rotte e solo sul piano paid.

## Correzione (`src/site-honesty.mjs`, puro, test 7/7)

- `normalizeStats`: una sola shape onesta service→id, totali da
  `metrics`, prestazioni ordinate per `metrics.views`, serie giornaliera
  tagliata dal range scelto; assente = `null` (—), snapshot solo datato ed
  etichettato "non è il dato live", mai riempito come live.
- `UI_ACTIONS` + `auditDeadUi`: campanella→Pubblica, aiuto→guida 4 passi;
  audit che blocca bottoni senza azione.
- `transitionManual`/`publishControl`: stati ready→pacchetto pronto→caricato
  a mano, idempotente, sblocco solo esplicito, chiave anti-doppio per
  video+canale, `autoQueue:false` sempre (Instagram incluso).
- `wordingIsHonest`: vieta promesse Buffer/automatiche nei testi Pubblica.
- `authDecision`: ogni `/api/*` richiede il token di visualizzazione prima di
  toccare D1, su entrambi i piani; eccezioni strette: `/api/health` (niente
  D1), URL video/frame firmati, token runner solo sulle sue rotte non-GET.

## Innesto in 3 tocchi (merge coordinato)

1. `public/index.html`: `statsPage()` usa `normalizeStats(chan,{rangeDays:statsRange,known})`;
   topbar `data-do="notifications|help"`; pulsanti Pubblica da
   `publishControl()` con wording manuale; rimozione testi Buffer/auto.
2. `src/worker.mjs`: prima di `metered(...)`, `authDecision(...)` → 401
   immediato senza D1; sostituisce il gate parziale paid-only.
3. `src/channel-stats.mjs`: nessuna modifica shape richiesta; aggiungere
   `youtubeSnapshot` pubblico ogni 3 ore (pacchetto già pronto) come fonte
   `known` datata finché la lettura canali non fornisce i numeri.

Gap onesto: il nucleo è provato e mergiabile da solo; l'innesto nei tre file
sopra va fatto nel merge coordinato perché il clone scaricato ha avuto una
segnalazione di sicurezza e, per regola di Mirko, non si forza con
approvazioni speciali.
