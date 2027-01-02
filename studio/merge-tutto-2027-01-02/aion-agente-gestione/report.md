# AgenteGestione AION — agente interno di gestione

Agente interno deterministico originale (zero spend, nessuna chiamata esterna,
nessun LLM): gestisce AION dall'interno come richiesto da Mirko il 2027-01-02.

## Cosa gestisce
- **Backlog e priorità**: punteggio precisione 64 strati (8 famiglie x 8:
  impatto visibile, asse debole monitor, costo CPU, dipendenze, campo,
  riusabilità tool, zero spend, invarianti arena). L'asse dettaglio pesa di
  più perché è il collo di bottiglia verso il benchmark Mecha Cat.
- **Regole dure fail-closed**: niente carta, niente YouTube diretto,
  EverX/MiniMax/Hunyuan/Kaggle-pubblicabile bloccati con motivo nominato.
- **Dedup** per hash contenuto: niente task doppie.
- **Dipendenze e budget CPU VM**: ordine topologico, tetto minuti/giorno,
  overflow slitta invece di saturare la VM.
- **Merge raggruppati**: gruppo chiuso a 3 tool oppure ~5 task =
  1 approvazione Mirko, come da sua regola.
- **Gate monitor** prima della consegna: saturazione >=0,30, dettaglio
  >=0,025 (target 0,0562), contrasto >=0,14, frozen 0, scala 1,615,
  audio -14 LUFS, semantico film-3D; FAIL torna all'agente con asse debole
  nominato e rigenerazione solo del segmento bocciato.
- **Audit deterministico**: hash del piano, stesso backlog = stesso piano.
- **Stato dashboard** JSON pronto per una futura sezione `#gestione` del sito.

## Proof misurata (backlog 48 task, campi reali attivi)
- Pianificate 32, duplicati rimossi 6, bloccate regole 5, in attesa 5
  (budget CPU/dipendenza fantasma).
- Approvazioni Mirko 11 (FIFO ingenuo, 1 per tool) -> **7 gruppi merge**.
- CPU backlog 696 -> 468 min (**228 min risparmiati**, dedup+blocchi+budget).
- Violazioni regole 5 -> **0**. Pianificazione x2 in 0,018s, hash identico.
- Gate: proof debole (dettaglio 0,018) FAIL con asse debole "dettaglio";
  proof forte PASS. Gate complessivo PASS 5/5.

## Gap onesto
Gestione/pipeline: ordina, blocca, raggruppa e respinge lavoro debole, ma
non crea sculpt/acting — monitor semantico film-3D resta FAIL finché i
campi grafici non chiudono il gap. Prossimo passo: collegare il manager
alla coda reale del sito/engine-live e alla sezione `#gestione`, nel merge
raggruppato con approvazione Mirko: modulo + proof + gate + report,
PNG/JSON proof fuori repo.
