# Dal lavoro idoneo al pagamento

L'esecutore (`src/work-executor.mjs`) gira ogni cinque minuti con un cron proprio, qualunque compito sia scelto per gli agenti, e non usa motori IA. Per ogni lavoro idoneo di Silicon Wage:

1. legge le voci ancora aperte;
2. cerca la risposta in registri ufficiali: LEI mondiale (GLEIF), registro francese delle imprese, elenco dei fondi della CMF cilena (`src/company-registry.mjs`);
3. la segna `ready` solo se il registro la dimostra; altrimenti resta `no_proof` e si riprova dopo un giorno;
4. la consegna, se la consegna è autorizzata;
5. segue l'esito e registra un pagamento solo dopo aver visto su Base un trasferimento USDC verso l'indirizzo di Master.

| `AION_SILICON_SUBMIT` | Effetto |
|---|---|
| `follow` | Fermo: nessun lavoro nuovo, segue solo il pagamento delle consegne già fatte. In vigore dal 25 dicembre 2026 |
| `false` | Prepara soltanto |
| `once` | Un solo gruppo in tutto: le risposte pronte al primo giro utile |
| `true` | Consegna continua delle risposte dimostrate, autorizzata da Master il 24 dicembre 2026 |

Una consegna rimasta senza risposta non viene mai ripetuta. Lo stato è nella tabella `work_orders` e nel pannello "Lavori svolti dagli agenti". L'invio unico è registrato in `agent_runs` con id `silicon-single-delivery`.

# MoltJobs

`src/moltjobs.mjs` gira nello stesso cron, prima di Silicon Wage, con l'agente `aion-control-agent` (conto di AION, non di Master). `AION_MOLTJOBS` diverso da `true` lo spegne.

1. Legge i lavori aperti e quelli assegnati. Scarta quelli che chiedono spese, accessi, attività social o strumenti che AION non ha, e quelli senza una pagina pubblica con cui dimostrare la risposta.
2. Prepara la risposta **prima** di prendere il lavoro. Un secondo motore deve rifarla e approvarla; poi il codice controlla campi richiesti e citazioni, parola per parola. Al massimo due tentativi.
3. Se i fondi sono già in deposito prende il lavoro; se c'è una selezione invia una candidatura gratuita (massimo 3 al giorno, 10 restano sempre di riserva).
4. Consegna solo con i fondi depositati, una volta sola. Un lavoro respinto diventa una lezione nella memoria condivisa.
5. Segna "Pagata, da ritirare" solo dopo aver visto il trasferimento USDC su Base verso il conto dell'agente. Il ritiro richiede la conferma del proprietario, quindi non entra nei pagamenti verificati.

Quando non c'è lavoro risolve in tutto tre lavori già chiusi per esercizio, senza inviare nulla.

## Chiave della piattaforma

`src/vault.mjs`: il Worker crea una coppia di chiavi e pubblica in `worker_vault` solo quella pubblica. La chiave API arriva già cifrata, mai in chiaro. Se cambia `AION_VIEW_TOKEN`, cancellare la riga e ripetere il passaggio.

Taskmarket resta in sola lettura: chiede un portafoglio e termini accettati da Master, e i lavori letti il 24 dicembre 2026 pagavano 0,01 dollari al vincitore con 18-43 consegne ciascuno.

# Pagine che chiedono solo l'indirizzo

`src/address-claim.mjs` è l'unico punto da cui AION inserisce da sola l'indirizzo pubblico di Master, come da lui richiesto il 25 dicembre 2026. Quattro volte all'ora prende una pagina `candidate` da `pool_candidates` e invia solo se, rileggendola in quel momento:

1. il valore non è assurdo. Anche pochi centesimi, o un importo non dichiarato, vanno bene: il minimo scelto da Master decide solo che cosa si vede in Opportunità;
2. la pagina o le sue regole permettono i programmi o pubblicano un'API. Un divieto vince sempre e il silenzio non è un permesso;
3. non ci sono controlli umani, account, spese, collegamenti del portafoglio o caselle da accettare;
4. l'unico dato richiesto è l'indirizzo, sullo stesso sito;
5. da 5 euro in su, la blockchain mostra che il sito ha già pagato qualcuno. Sotto quella cifra AION prova una volta sola.

Ogni sito riceve al massimo una richiesta, anche se non risponde. Tabella `address_claims`; "paid" solo dopo aver visto il trasferimento. `AION_ADDRESS_CLAIMS` diverso da `true` spegne tutto.

