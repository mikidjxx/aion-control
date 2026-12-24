# Dal lavoro idoneo al pagamento

L'esecutore (`src/work-executor.mjs`) gira ogni cinque minuti con un cron proprio, qualunque compito sia scelto per gli agenti, e non usa motori IA. Per ogni lavoro idoneo di Silicon Wage:

1. legge le voci ancora aperte;
2. cerca la risposta in registri ufficiali: LEI mondiale (GLEIF), registro francese delle imprese, elenco dei fondi della CMF cilena (`src/company-registry.mjs`);
3. la segna `ready` solo se il registro la dimostra; altrimenti resta `no_proof` e si riprova dopo un giorno;
4. la consegna, se la consegna è autorizzata;
5. segue l'esito e registra un pagamento solo dopo aver visto su Base un trasferimento USDC verso l'indirizzo di Mirko.

| `AION_SILICON_SUBMIT` | Effetto |
|---|---|
| `false` | Prepara soltanto |
| `once` | Un solo gruppo in tutto: le risposte pronte al primo giro utile |
| `true` | Consegna continua delle risposte dimostrate, autorizzata da Mirko il 24 dicembre 2026 |

Una consegna rimasta senza risposta non viene mai ripetuta. Lo stato è nella tabella `work_orders` e nel pannello "Lavori svolti dagli agenti". L'invio unico è registrato in `agent_runs` con id `silicon-single-delivery`.
