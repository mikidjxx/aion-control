# OttimizzaAgenti4 — ottimizzazione degli altri agenti

Zero spend, nessun merge, nessun sotto-agente. Modulo originale
`ottimizza_agenti4.py` (stdlib pura, deterministico) che aiuta gli altri
agenti invece di aggiungere un altro campo di lavoro:

1. **Brief compattato** — invarianti AION sempre presenti, contesto tagliato
   a budget: nel backlog proof 42.084 → 15.421 caratteri (−63,4%). Meno
   contesto ripetuto = agenti che partono subito sul lavoro vero.
2. **Dedup** per hash campo+obiettivo+asset normalizzati: 2 duplicati
   rimossi su 21 task prima di consumare CPU.
3. **Gate pre-volo fail-closed** — 2 task vietate bloccate (carta,
   YouTube diretto) prima di partire, non dopo.
4. **Onde anti-contesa** — max 1 task pesante (render/sculpt) per onda,
   leggeri limitati dal carico reale (load ~20 su 4 core al momento della
   proof → 1 leggero/onda): 12 onde, minuti modello 308 → 197
   (speedup modello dichiarato 1,56×, non misurato su render veri).
5. **Retry mirato** — al FAIL si rigenera solo l'asse debole
   (es. dettaglio), il resto resta in cache; dopo 3 tentativi escalation
   a Mirko invece di loop infinito.
6. **Consegna standard** prima/dopo + gate.json + report.md + script,
   per il merge raggruppato senza inseguire file.

## Audit reale consegne
129 cartelle agente `aion-*` in your_files: 70 con gate JSON, 69 con
report MD. Quasi metà delle consegne è incompleta per il merge: la
checklist standard del brief è l'aiuto concreto per chiudere quel buco.

## Gate
PASS: deterministico (doppia pianificazione identica), max 1 pesante/onda,
2 duplicati e 2 vietate intercettati, brief −63,4%, retry con escalation.
Pianificazione 0,33s sotto contesa VM.

## Gap onesto
È ottimizzazione del lavoro degli agenti (ordine, dedup, contesto,
contesa), non qualità visiva: monitor film-3D resta FAIL finché sculpt/
acting non sostituiscono le mesh primitive. Lo speedup minuti è un
modello dichiarato (onda = task più lungo), da validare agganciando il
pianificatore alla coda reale dell'agente indipendente AION Core e alla
sezione `#gestione`, nel merge raggruppato con approvazione Mirko:
modulo + proof + gate + report, PNG/JSON fuori repo.
