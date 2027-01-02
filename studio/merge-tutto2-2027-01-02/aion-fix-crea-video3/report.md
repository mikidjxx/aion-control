# FixCreaVideo3 — creazione video: tasti rotti e interfaccia brutta

Zero spend, nessun merge, nessun sotto-agente. Patch staging deterministica su
`public/index.html` (copia corrente post-PR #477 in `aion-flow-merge-work`),
applicabile con `build-fix.py <sorgente> <uscita>`; ogni sostituzione combacia
esattamente una volta o abortisce.

## Bug veri trovati e risolti
1. **Chip esempi morti**: il click salvava l'esempio in `describeState.text` ma
   `describePreviewCall()` rileggeva la textarea (vuota/vecchia) → notice
   «scrivi una descrizione» o piano del testo precedente. Ora il testo
   dell'esempio viene passato esplicitamente.
2. **Select Stile mai letto**: `describe-style` non veniva mai letto nel submit
   e si resettava a ogni render. Ora letto in `overrides.style` e preservato.
3. **Nessun feedback**: CTA e pulsante coda solo `disabled` muto. Ora testi
   «Capisco la tua idea…» / «Accodamento…» + `aria-busy`.
4. **Doppio click / re-entry**: guard `busy` in preview, chip piano e coda;
   `finally` resetta sempre lo stato.
5. **Contatore caratteri fermo**: ora `id` + aggiornamento live a ogni tasto.
6. **Chip piano/domanda/coda/IA** erano dentro il guard del form descrizione:
   spostati fuori, funzionano anche se il form manca.
7. **Form manuale motore**: niente feedback, crash se dati non pronti, NaN nei
   numeri. Ora disable+testo, guard `cp?.engine`, fallback al default.
8. **Retry job**: feedback immediato anti doppio click.
9. **Focus perso** sulla textarea a ogni re-render/refresh 30s: preservato
   con posizione cursore, come già per altri campi.
10. **Vuoto**: notice + focus automatico sulla textarea.

## Bellezza / mobile
CTA oro gradiente grande con ombra, textarea 132px/17px, select e input
50px/16px (niente zoom iOS, tocchi facili), plan-card con bordo viola e
sfondo gradiente, chip con hover, disabled leggibile, scene 3 colonne anche
su mobile, footer che va a capo.

## Gate
18/18 PASS (`gate.py`): bug presenti prima/assenti dopo, `node --check` OK,
test funzionale Node con DOM finto — esempio con textarea vuota invia
«gara nel vulcano, vince il criceto», vuoto non invia e mette focus,
busy blocca il doppio invio. Nessun segreto nel file.

## Gap onesto
Staging non applicato al sito live: serve merge raggruppato con approvazione
Mirko, poi verifica click reali dietro login. Il backend deve accettare
`overrides.style` (se lo ignora, lo stile resta solo visivo nel piano).
Nel merge: `build-fix.py` + `gate.py` + `gate.json` + `report.md`;
`index-patched.html` (1,4 MB) e PNG fuori repo.
