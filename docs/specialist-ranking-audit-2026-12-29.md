# Ranking professionisti e controllo dei contratti — 29 dicembre 2026

Il ranking è per ruolo testuale, non per marchio. Un modello può concorrere in più ruoli se dichiara la capacità richiesta: analysis, planning, review. Il piano di una tavola, di una voce o del montaggio è testo; la generazione del relativo asset resta nei connettori media separati e richiede evidenza per modello/capacità. Una risposta testuale non prova immagini, voce o video. Le route incompatibili sono escluse prima di reserveProvider; nessuna rotazione obbligatoria. La media degli ultimi 12 giudizi è corretta con peso triplo agli ultimi tre e penalità per esiti sotto 7; poi affidabilità odierna, disponibilità e preferenza iniziale decadente. Un difetto bloccante vale zero nell'idoneità del lavoro, non significa che il provider sia offline. I voti su un lavoro condiviso sono evidenza collettiva, non prova isolata del singolo autore. Un esito tecnico valido non equivale a promozione. Gli errori di formato abbassano temporaneamente il ranking del ruolo senza cambiare il limite o il cooldown. In assenza di alternative non si autorizza un provider incompatibile o a pagamento.

## Riconciliazione runtime
Letti contratti-motori, provider-limits-master, provider-quota-review, quota-policy-95-percent, activation-existing-cloud, adapter-completion-audit, studio-engine-utilization, studio-audio-provider-review, studio-multimedia-provider-review, studio-remaining-provider-review e ZERO-SPEND. Le tabelle storiche non sono tutte aggiornate: i valori seguenti derivano da manager/provider-contracts.mjs, manager/scout-providers.mjs e manager/provider-quota.mjs al commit di base 2c1fe2c. Non costituiscono saldi account.

| Provider | Tetto locale effettivo | Verifica e condizione |
|---|---|---|
| OpenRouter | 47/day, 19/min | osservazione quota fresca; precedenti 45/10 superati nel codice |
| Requesty | 190/day, 19/min | precedenti 180/10 superati nel codice; contratto 200/20 |
| Kitani | 190/day, 19/min | ufficiale 200/20, confermato https://admin.kitani.ai/docs/free-tier |
| InferAll | 23/day, 1/min | ufficiale 25 successi gratuiti/giorno, routing exact e modello Lightning fisso; https://inferall.ai/docs/rate-limits |
| Inferaft | 1000/day, 4/min, 4.5M token/day, 3.8M/5h | promo temporanea fino all'8 gennaio; verifica nuova offerta prima della scadenza; https://inferaft.com/pricing |
| Svara | 95000 caratteri/mese, 1/min | ufficiale 100000 caratteri/mese; controllo lotti free e assenza rinnovo prima di ogni chiamata https://docs.kenpathlabs.com/rate-limits |
| Free.ai | 20/day (18 riservate ai disegni), 27000 token/day | quota condivisa, non sommare testo a immagini; diagnostica immagine separata |
| FreeAI.com | 1000/day, 4/min | limite interno prudenziale, non diritto a 1000 chiamate; numeri ufficiali assenti |
| DL.new | 60/day, 2/min, 85000 token/day stimati; 608000 riservati/settimana | cache 10M pubblicizzata non equivale a 10M freschi |
| Tavily/Firecrawl | 20/day; 950/mese | solo operazioni base da un credito |
| Lyrenth | 61/day, 1900/mese | lettura singola, verifica quota account |
| Workers AI | bloccato su Paid con guardia economica | non riattivare con semplice modifica D1 |

Per i rimanenti provider, fare riferimento alle condizioni e alle fonti nel registro master: assenza di quota pubblicata o chiave memorizzata non prova operatività. Sogni/Vercel/Deepgram/AssemblyAI: preflight non è collaudo media. CLOD esaurito nelle osservazioni operatore, media non integrati. Talos vision, Free.ai immagini e Svara hanno evidenza distinta. I locali richiedono host e capacità misurata. Sogni, ModelScope, LightCanvas e altri candidati non vanno conteggiati pronti senza prove. Nessun limite operativo o secret modificato.

## Capacità: distinguere tempo macchina da minuti video
* Testo: richieste e token al minuto condivisi; durata coperta del film dipende da richieste per episodio, revisione e affidabilità. Nessun minutaggio garantito.
* Free.ai: 18 immagini/giorno sono un tetto; ipotizzando 2.5 secondi per tavola coprirebbero 45 secondi di storyboard statico, non video animato. Prima serve collaudo e quota residua.
* Svara: 95000 caratteri/mese a 750 caratteri/minuto (ipotesi) = circa 127 minuti di parlato/mese prima di consumo e scarti, non quota garantita live. Il master storico riporta precedente TTS verified; ricontrollare stato attuale.
* HF ZeroGPU: 285 GPU-secondi/giorno su 300 come target, non 285 secondi di video finito; quote account e turni aggiuntivi.
* Agnes: clip 4–12 secondi, capacità giornaliera non pubblicata; offerta temporanea, non proiettabile.
* Musica/effetti locali e montaggio: dipendono dal laboratorio acceso; nessuna quota API gratuita garantisce minuti renderizzati.

## Ancora da chiudere
Controllare tutte le prenotazioni account condivise: Inferaft ha lease di concorrenza in wrapProvider, ma Studio openDesk invoca reserveProvider/account direttamente; questo percorso richiede allineamento al lease comune. Non dichiarare 95% pienamente verificato per tutti i percorsi finché questo e le quote account non sono verificati. Non aumentare cap conservativi. Rileggere studio_media_checks e ai_provider_recovery_checks per i risultati reali dopo deploy. Il cambio ranking non attiva da solo alcun nuovo provider.
