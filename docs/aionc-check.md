# Controllo di un sito pagato in AIONC di prova

`POST /api/aionc-check` (`src/aionc-check.mjs`), pagina `/aionc-check`. È una prova su Base Sepolia: gli AIONC di prova non hanno valore e nessun controllo conta come guadagno. È separata dalla vendita in USDC ([paid-api.md](paid-api.md)), che resta spenta.

1. Il browser crea un codice segreto e lo tiene per sé.
2. Chi paga consuma 1 AIONC con `burn`. In coda alla chiamata c'è l'impronta SHA-256 del codice: il contratto la ignora, AION la usa per sapere chi ha pagato.
3. Il browser manda ad AION la transazione, il codice e la pagina da controllare.
4. AION verifica sulla rete contratto, importo, impronta, esito e portafoglio, poi legge la pagina e consegna il rapporto.

Un pagamento dà un solo rapporto (`aionc_checks`). Chi lo richiede di nuovo riceve lo stesso rapporto. Se la pagina non si può leggere, anche perché richiede gli script, il pagamento resta valido, fino a 10 tentativi.

La prova accetta solo i due portafogli elencati in `BUYERS`, come impronte. Aprirla ad altri, o portarla su una rete reale, è una decisione di Master e richiede prima il parere legale indicato in [aionc/README.md](../aionc/README.md).

