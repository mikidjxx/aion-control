# Architettura

Un solo Worker Cloudflare (`src/worker.mjs`) serve il cruscotto (`public/`), le API (`functions/api/`) e cinque orologi. Tutto lo stato è nel database D1 `aion-db`.

## Orologi

| Quando | Cosa fa | Codice |
|---|---|---|
| Ogni 5 minuti | Un agente cerca e studia. Il registro AIONC è in pausa | `src/scheduler.mjs`, `src/internal-tasks.mjs`, `src/aionc-mint.mjs` |
| Ogni 5 minuti, dal minuto 2 | Radar, idoneità delle offerte, quote e diagnosi dei motori | `src/rewards-radar.mjs`, `src/opportunity-eligibility.mjs` |
| Ogni minuto | Pool gratuite ai minuti 2 e 4 di ogni cinque, compiti interni al minuto 1. Alcuni minuti sono riservati ai siti che pagano agenti e ai loro lavori aperti, alle lezioni (9), alla cura di sé (26), alle nuove tecnologie (31 e 47) e alla revisione (39) | `src/pool-finder.mjs`, `src/work-places.mjs`, `src/work-scout.mjs`, `src/shared-skills.mjs`, `src/system-review.mjs`, `src/self-care.mjs`, `src/tech-scout.mjs` |
| Ogni 5 minuti, dal minuto 3 | Esecuzione dei lavori, consegna e controllo dei pagamenti | `src/work-executor.mjs` |
| Ogni 5 minuti, dal minuto 4 | Manager dei motori IA | `manager/scheduled-runtime.mjs` |

Cinque è il massimo del piano gratuito.

## Percorso di un lavoro

Ricerca, offerta registrata (`opportunities`), controllo di idoneità (`opportunity_reviews`), risposta dimostrata (`work_orders`), consegna se autorizzata, pagamento visto sulla rete (`payments`). Dettagli in [opportunity-eligibility.md](opportunity-eligibility.md) e [work-executor.md](work-executor.md).

## Motori IA

Il manager sceglie per qualità misurata, affidabilità, velocità e quota residua. I limiti stanno in `manager/provider-contracts.mjs`, leggibili in [contratti-motori.md](contratti-motori.md): il manager li riscrive nel database a ogni ciclo. L'accensione di un motore è invece nella tabella `ai_infrastructure`. I motori condividono gli appunti in `ai_shared_memory`.

## Sessioni di almeno un minuto

Dopo la ricerca, ogni agente studia a turno uno degli otto mestieri dello studio anime (`src/deep-study.mjs`; il Technology Scout studia gli strumenti gratuiti) finché la sessione non dura almeno 60 secondi: domanda, ricerca web, lettura delle pagine, controllo di ogni fatto da parte di un motore diverso, correzione di ciò che è stato respinto, lezione e domanda successiva. Nella memoria comune entrano solo i fatti con una citazione esatta confermati da un secondo motore, con tipo `mestiere` e il nome del ruolo all'inizio. Il filo di ogni mestiere è in `agent_study`, alla riga `<ruolo>:studio`.

Se nessun altro motore è sveglio, i fatti scritti da SEA-LION li controlla un altro dei suoi modelli, scelto dall'elenco permesso alla nostra chiave (prima di un'altra famiglia, poi un'altra versione); usa le stesse 10 chiamate al minuto e non scrive mai. Senza gli embedding di Workers AI la memoria comune salva comunque i fatti e li ritrova dalle parole in comune.

Un ruolo studia a partire dai difetti che il Controllore ha trovato nelle sue ultime prove, così le domande non si allontanano dal lavoro; i fatti trovati in questo modo sono salvati come `tecnica`. Circa metà delle prove pratiche ne riceve tre: il confronto dei primi voti, con e senza, dice se aiutano. Gli episodi non li usano finché il confronto non lo dimostra.

Non aspetta mai per riempire il tempo: lascia solo lo spazio tra due chiamate allo stesso motore che il piano gratuito richiede (SEA-LION ammette 10 chiamate in sessanta secondi qualsiasi, lo studio ne usa al massimo 6, una ogni 10 secondi). Finisce prima se i motori sono a riposo, se la ricerca web non risponde o se si avvicinano i limiti gratuiti: 50 interrogazioni D1 e 50 richieste esterne per avvio. I motori senza tetto giornaliero scrivono, quelli con le chiamate contate controllano. Le sessioni non partono insieme: una al minuto 0 di ogni cinque, i giri sulle pool ai minuti 2 e 4.

## AION fa da solo

Ogni ora, al minuto 26, `src/self-care.mjs`:

- nota orologi fermi, troppi avvii falliti, motori che non rispondono e limiti vicini; se rispondono meno di due motori, richiama subito quelli a riposo per errori ripetuti, mai quelli fermi per quota;
- prova una regolazione alla volta (`src/self-tuning.mjs`): valore nuovo e valore attuale si alternano ogni ora per almeno un giorno. Resta solo se migliora la misura di almeno il 10%, oltre il caso, senza perdere risposte. Se peggiora nettamente si ferma prima. Può cambiare solo i valori scritti in quel file. La prossima prova la sceglie la revisione quotidiana tra quelle ancora aperte (tabella `self_wish`), altrimenti si va in ordine di elenco;
- riassume ogni giorno finito in `run_daily`;
- dopo 31 giorni, tra le 3 e le 6 UTC, cancella dai giorni già riassunti solo gli avvii doppi o senza risultati (`tidyHistory`, conteggio in `history_cleanup`). Restano gli avvii con un risultato, gli errori, i lavori, i pagamenti e ciò che gli agenti hanno imparato.

L'esito è in "Crescita IA", pannello "AION fa da solo".

## Comandi di Master

Il pannello "Compito degli agenti" salva la scelta in `agent_focus`, letta a ogni avvio. "Pausa" ferma ricerche, motori e consegne; restano il cruscotto, il controllo delle vendite già fatte e la registrazione dei pagamenti già provati. La variabile `AION_PAUSED=true` del Worker ha lo stesso effetto. Le scelte su pool e offerte diventano lezioni per gli agenti.

## Limiti gratuiti

50 interrogazioni D1 per avvio, 5 milioni di righe lette e 100.000 scritte al giorno. All'80% le ricerche si fermano fino a mezzanotte UTC. Una volta al giorno il Worker aggiorna le statistiche delle tabelle piccole dei motori: con statistiche vecchie D1 le legge per intero a ogni scelta.

`agent_runs` non ha ancora una scadenza e cresce di circa 5 MB al giorno. Il limite gratuito è 500 MB per database.

## Technology Scout

`src/tech-scout.mjs` è l'agente che cerca nuove tecnologie gratuite, con qualunque compito scelto e sempre a costo zero.

- **Modelli (minuto 47):** legge il catalogo pubblico di OpenRouter, tiene solo i modelli con suffisso `:free` e prezzo zero, e dà a uno di loro un esercizio con risposta calcolata dal programma. Gli esercizi sono uguali per tutti. Dopo quattro esercizi un modello può entrare tra i tre che AION usa (`tech_choice`). Un modello tolto dal catalogo gratuito esce subito. Le ultime 15 chiamate gratuite del giorno restano al lavoro vero.
- **Servizi (minuto 31):** alterna una ricerca sul web e la lettura di un elenco curato su GitHub (`LISTS`: sette elenchi, dieci siti nuovi alla volta), poi legge le condizioni di tre siti. Salta chi offre chiavi altrui, conti condivisi o copie non ufficiali di modelli a pagamento. Servono una parte gratis senza scadenza, nessuna carta e una frase della pagina che lo dimostra, copiata da un motore IA e ricontrollata dal programma. Le ricerche alternano due campi: gli strumenti dello studio anime (immagini, voce, musica, montaggio, pubblicazione) e ciò che migliora AION (motori, coordinamento, memoria). Scarta ciò che è gratis solo per uso privato, di ricerca o di prova, ciò che la pagina esclude dall'Europa e i servizi senza conto con un limite per indirizzo IP, perché gli indirizzi di Cloudflare sono condivisi. Non crea conti e non collega nulla: i servizi trovati vanno alla revisione quotidiana e al cruscotto.
- **Priorità fissa, animare i disegni (nel giro dei servizi):** ogni tre ore circa una ricerca di `VIDEO` (IA che trasformano un'immagine in video e GPU gratuite), con una coda propria e due letture su tre. Legge anche la pagina dei prezzi. Oltre a essere gratis senza scadenza e senza carta, il servizio deve rinnovare la quota, permettere di guadagnare, non mettere filigrane e funzionare senza una persona (`CONDITIONS`). Ogni risposta vale solo con la frase copiata dalla pagina: se manca, resta "da approfondire". Un candidato completo appare in cima a ogni pagina del cruscotto. I servizi già letti a mano e scartati stanno in `RULED_OUT` con il motivo e non tornano.
- **Catalogo di Workers AI (una volta al giorno, nel giro dei modelli):** legge i modelli del servizio già collegato, segna quelli rifiutati dal piano gratuito e quelli con una data di spegnimento, e mostra le novità degli ultimi quattro mesi. Serve perché la ricerca salta i servizi già in uso.
- **Modelli aperti (ogni quattro ore, un compito alla volta):** legge l'elenco pubblico di Hugging Face per musica ed effetti, voce, disegni, animazione, ritocco e pulizia dell'audio. Tiene solo gli originali ad accesso libero, con almeno 20 apprezzamenti e una licenza che permette di guadagnare, oppure una licenza propria, che resta segnata come da leggere. La licenza è quella dichiarata: prima di usare un modello va letta la sua pagina. Serve perché le IA migliori per musica ed effetti non hanno un servizio gratuito: si scaricano.

Tabelle `tech_models`, `tech_choice`, `tech_finds` e `tech_searches`, migrazione 0025; `tech_catalog`, migrazione 0030; `tech_open`, migrazione 0031; `tech_video`, migrazione 0038.

I video sono animati, quindi Sceneggiatore, Disegnatore e Montatore si allenano su scene d'azione. Il disegno mostra l'istante prima del gesto e `moto` lo compie: un solo soggetto, un inizio e una fine. Un controllo del codice (`acts`) respinge le tavole in cui più di metà delle scene con personaggi muove solo capelli, respiro, dita o luce.

