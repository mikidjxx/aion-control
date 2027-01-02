# FixCreaVideo1 — pagina 1 Crea video sistemata (staging, nessun merge)

Base: `public/index.html` post-PR #485, 1.405.040 byte (copia locale identica
in dimensione al main `9612db3`). Patch riproducibile: `build-fix.py`.
Zero spend, niente carta, YouTube diretto non toccato.

## Bug veri trovati (perché i tasti sembravano morti)
1. **Chip esempio morti**: il click salvava il testo in `describeState` ma
   `describePreviewCall` rileggeva il textarea (vuoto) → notice "scrivi una
   descrizione". L'esempio non partiva mai.
2. **Select Stile morto**: `describe-style` renderizzato ma mai letto in
   submit; la scelta benchmark/level2 veniva buttata e non persistiva.
3. **Contatore fermo**: `x / 500` statico, `oninput` non lo aggiornava.
4. **Nessun feedback busy**: pulsante principale, form manuale e Riprova
   restavano attivi durante la richiesta (fino a 24 s) → doppi click = doppi job.
5. **Crash render**: `j.params.title`, `e.parameters`, `p.default.join` senza
   guard: un job/param malformato rompeva l'intera pagina Crea.
6. **Esempi assenti = pagina muta** se il backend non manda `describe.examples`.

## Fix applicati dalla patch
- Esempio: riempie textarea + contatore e chiama `describePreviewCall({text})`,
  testo esplicito con precedenza sul textarea; fallback 3 esempi AION.
- Stile: letto in submit, in `overrides.style`, select persistito al render.
- Contatore vivo `describe-count` a ogni input.
- Feedback: "Sto preparando il piano…", "Accodamento…", "Rimetto in coda…",
  chip/queue/AI disabilitati da busy, anti doppio invio describe/engine/retry,
  guard queue senza piano con messaggio chiaro, ripristino pulsante su errore.
- Crash-proof: optional chaining/array guard su job, parameters, lines;
  numeri form NaN → default.
- Polish scoped: focus giallo visibile, touch 52px, chip hover/active,
  CTA con ombra, plan-card leggibile, mobile tasti a tutta larghezza.

## Proof / gate
- Patch applicata a copia base: 1.405.040 → 1.408.203 byte, `node --check`
  sullo script estratto OK (un errore parentesi in prima iterazione corretto).
- `gate.py` su index patchato: **15/15 PASS** (`gate.json`).
- `create-video.test.mjs` (da mettere in `tests/` al merge): **4/4 PASS**.
- Prima/dopo: `prima-dopo.png`.

## Gap onesto
Staging: non ancora live. Click reali dietro login token da verificare dopo
il merge raggruppato con approvazione di Mirko (insieme ai fix sito staging
già pronti). Il backend deve onorare `overrides.style`; se lo ignora, lo stile
resta salvato lato client ma va agganciato in `engine-25d`.
