# Controllo di accessibilità di un sito

Servizio da vendere a nome di Master: si esamina un sito e si consegna un rapporto con i problemi, chi li incontra e come correggerli.

## Primo esame, dalla dashboard

Pannello "Controllo accessibilità di un sito" nella pagina Attività (`src/site-check.mjs`, `GET` e `POST /api/sites`). AION legge una pagina pubblica alla volta, solo quando Master lo chiede, e salva l'esito in `site_checks`. Un secondo controllo dello stesso indirizzo mostra anche il numero precedente. Non usa motori IA.

Vede solo il codice della pagina. Non misura contrasto e tastiera, non esegue script e conta anche gli elementi dentro parti nascoste. Una pagina quasi vuota viene segnalata, non dichiarata corretta.

## Controllo completo

Serve un computer o una sessione con Playwright e axe-core 4, installati fuori da questo repository.

1. Avere l'accordo del proprietario e l'elenco delle pagine: di solito home, elenco prodotti, scheda prodotto, carrello e contatti.
2. `AXE=/percorso/axe.min.js node scripts/site-audit.cjs risultato.json https://sito/ https://sito/pagina`
3. Guardare le pagine a mano: gli elementi in `review`, il senso dei testi alternativi, l'ordine di lettura, i messaggi di errore dei moduli. Togliere i falsi positivi.
4. `node scripts/site-report.cjs risultato.json rapporto "Nome del sito"` crea HTML e PDF. Se compare una regola senza testo italiano, il comando si ferma: aggiungerla a `RULES`.
5. Master legge il rapporto e lo invia. Nessun agente contatta clienti o invia rapporti.
6. Dopo le correzioni si ripete il controllo e si confrontano i numeri.

## Limiti da dire sempre

- Le prove automatiche trovano solo una parte dei problemi.
- Il rapporto non è una certificazione, una dichiarazione di conformità o un parere legale.
- Il guadagno si registra solo quando il pagamento è arrivato.

`tests/site-check-sample.html` è un negozio inventato con errori noti: serve a verificare che i due controlli li trovino.

