# Lo studio degli episodi animati

Il cruscotto usa i nomi degli otto mestieri: le cinque postazioni storiche tengono nel registro i nomi vecchi (`seats` in `public/index.html`) e ogni ciclo prende il nome del mestiere studiato.

Serie originale "Il Tram di Mezzanotte". Un episodio verticale di oltre un minuto ogni tre giorni, a costo zero.

## La catena

| Passo | Ruolo | Strumento | Passa solo se |
|---|---|---|---|
| idea | Ricercatore | motori di testo | rispetta le regole e un altro motore dà almeno 7 |
| script | Sceneggiatore | motori di testo | 26-34 righe (5-12 mute, con azione e durata), 100-140 parole, al massimo 10 a riga, testo detto in inglese, almeno 7 |
| board | Disegnatore | motori di testo | una scena per battuta, inquadrature varie, almeno 7 |
| sound | Voce e suono | motori di testo | pause, ritmi ed effetti validi, almeno 7 |
| edit | Montatore | motori di testo | movimenti vari, almeno 7 |
| meta | Pubblicatore | motori di testo | titolo, descrizione con dichiarazione IA, almeno 7 |
| draw | Disegnatore | FLUX.2 klein 4B su Workers AI | un modello che vede controlla ogni disegno: scritte e corpi sbagliati si rifanno |
| render | Voce e suono, Montatore | Laboratorio (`studio/`): Kokoro, numpy, ffmpeg | durata, formato, volume, nero e silenzi misurati |
| ready | Pubblicatore | Centro operativo, Buffer | Master guarda il video e lo approva |

Dopo le correzioni passa solo una versione con voto almeno 7 e nessun difetto bloccante. Se tre tentativi di disegno falliscono, l'episodio si ferma; non si genera un altro episodio prima della cadenza normale, salvo avvio esplicito. Un errore ambiguo del motore di immagini viene conteggiato prudentemente nella quota. Il controllo finale rifiuta anche misure mancanti o non valide.
Se l'episodio ha una trama, il codice controlla che i personaggi della trama ci siano e che le battute citate le dica la persona giusta (`strayed`). Poi un motore legge solo le righe, come uno spettatore, e racconta che cosa ha capito (`readAlone`): il Controllore confronta quel racconto con la storia richiesta, e un copione che non si capisce vale al massimo 5.

In produzione il copione si scrive in tre atti di circa 10 righe (`inActs`): i motori sbagliano le misure su trenta righe intere. Ogni atto legge i precedenti; se le misure non tornano, lo riscrive un altro motore. Dopo una bocciatura la versione seguente passa al motore successivo. Se le misure ci sono e manca solo qualità, `retouch` cambia da 3 a 12 righe e lascia intatte le altre; ogni quattro versioni se ne scrive una nuova da capo.
Chi scrive non controlla mai il proprio lavoro. Le regole dei ruoli sono in `src/studio-roles.mjs`, la catena in `src/studio.mjs`.

## L'allenamento

Anche gli altri agenti studiano a turno questi mestieri (`src/deep-study.mjs`): ogni ruolo legge le loro lezioni prima di lavorare.

Ogni ruolo fa due sessioni di pratica, con uno studio del mestiere in mezzo. Il Ricercatore può avviare il primo episodio quando è pronto; ogni passaggio è assegnato al proprietario soltanto quando il suo learning è concluso. Durante un blocco di dipendenza si privilegia l'allenamento del ruolo successivo. Non si sospendono i controlli indipendenti né le quote.
Alla fine un motore confronta il primo e l'ultimo lavoro senza sapere quale è quale: una correzione diventa regola solo se il lavoro è migliorato.
Controllore e Analista fanno esercizi con risposta nota, corretti dal codice. I voti decidono anche quale motore lavora per quale ruolo.

## Apprendimento nella produzione

Ogni fase testuale registra le versioni, i voti, chi ha scritto e chi ha controllato, e i difetti. Una bozza respinta resta come materiale di revisione del turno successivo. Una correzione entra nelle lezioni del ruolo solo se elimina un difetto verificato dal codice o migliora un voto dello stesso revisore indipendente, e la versione passa. I voti produttivi aggiornano la scelta dei motori senza aumentare i conteggi di pratica. Mancanza di quota, revisore o binding immagini non equivale a un lavoro bocciato. La home mostra anche storyboard, direzione audio e montaggio approvati prima del render; questi non sono file video o audio generati.

## Limiti gratuiti

- Una storia con `attendi_ritratti: true` nel piano non viene disegnata finché i ritratti dei suoi personaggi non sono in `studio_media` (episodio meno il numero della storia, nomi `ref-1`, `ref-2`): così nessun minuto gratuito va a volti che Master non ha ancora scelto.
- Con Workers AI spento e la chiave `HF_TOKEN`, i disegni li fa AION con FLUX.2 klein 4B (Apache 2.0) nello Space pubblico dei suoi autori su Hugging Face, con i ritratti dei personaggi come riferimento. Usa gli stessi 5 minuti gratuiti al giorno del movimento. Senza chiave si passa ad AI Horde, qui sotto.
- Con Workers AI spento e `AION_HORDE_ENABLED=true`, i disegni li fa AION con AI Horde (`src/horde-draw.mjs`): schede grafiche di volontari, modello Z-Image-Turbo (Apache 2.0), nessun conto e nessuna spesa. Sei richieste alla volta in coda, raccolte ai turni seguenti; guarda ogni disegno un motore gratuito che vede (Gemma 4 su Requesty, poi Nemotron VL su Kilo); sei tentativi per scena. Le richieste anonime sono pubbliche: niente di privato nei disegni. I termini di AI Horde vietano l'uso per criptovalute e NFT: serve solo allo studio. Se anche AI Horde manca, i disegni si fanno nel laboratorio con lo stesso modello aperto (`studio/draw.py`, pesi Apache 2.0, solo processore: circa 2 minuti a scena, 15 GB di memoria). `draw.py` disegna; chi controlla guarda ogni scena e scrive `checks.json`; `workshop.py deliver checks.json` consegna. L'episodio avanza solo se ogni scena c'è, ha almeno 7, nessuna scritta e nessun corpo sbagliato.
- Workers AI dà 10.000 neuroni al giorno: 7.000 ai testi, 2.500 ai disegni (9.500 complessivi; limite applicativo, non garanzia di fatturazione) (circa 110 per disegno). Finita la quota, i disegni riprendono dopo mezzanotte UTC. Sul piano Paid resta attivo il blocco Workers AI finché la telemetria account non è verificata.
- Il laboratorio non gira su GitHub Actions: le sue condizioni ammettono solo lavori legati al software del repository. Lo avvia Claude nel proprio ambiente, a orari fissi.
- Non ci sono chiavi salvate: per ogni lavoro si crea un lasciapassare casuale, nel database resta solo la sua impronta e scade entro sei ore.
- I video finiti stanno nei file del progetto; il cruscotto tiene un'anteprima dei dieci più recenti.
- La pausa del cruscotto ferma anche lo studio. Lo spegne anche `AION_STUDIO=false`, ma il piano gratuito ammette 64 variabili e sono tutte usate: prima va tolta una vecchia variabile dal pannello di Cloudflare.


## Avventura a episodi

Dal 26 dicembre 2026, per scelta di Master, lo studio racconta avventure in stagioni: un eroe che parte debole, pericoli crescenti, una crescita che si vede e ha un prezzo, un finale sospeso (tranne l'ultimo). Quando nessuna idea di Master aspetta, lo studio progetta da solo una stagione di 8 episodi (`OWN_SEASON`), una alla volta e diversa dalle precedenti. Mondo, nomi e trama sono originali.

## Scene che si muovono

Il Disegnatore scrive anche il `moto` di ogni scena. Nel laboratorio `studio/motion.py` anima i disegni con FastWan 2.2 TI2V 5B (Apache 2.0) sul solo processore. Il disegno è il punto di partenza: da lì in poi ogni fotogramma è disegnato dal modello, quindi i personaggi corrono, si girano e combattono davvero (scelta di Master del 27 dicembre 2026: «devono essere video animati, non video di immagini»). I primi fotogrammi, in cui il modello passa dal disegno al proprio modo di dipingere, si tagliano; una sola correzione riporta i colori verso quelli del disegno; `realesr-animevideov3` (Real-ESRGAN, BSD-3) porta il film a 1080x1920. Occhi, vestiti e mani possono cambiare durante un gesto: ogni clip va guardata prima del montaggio. `render.py` usa `sNN.mp4` al posto del disegno quando c'è, altrimenti muove la camera sul disegno fermo.
Dal 27 dicembre 2026 il movimento lo fa AION da solo, nella fase `move` tra i disegni e il montaggio (`src/hf-motion.mjs`): Wan 2.2 14B (Apache 2.0) in uno Space pubblico di Hugging Face, con la chiave `HF_TOKEN` (Secret del Worker) di un account gratuito, senza carta: 5 minuti di scheda grafica al giorno. Finiti i minuti, l'episodio aspetta che tornino. Le clip (480x832, 16 fotogrammi al secondo) stanno 60 giorni nel deposito dei video; il laboratorio le ritira con `clip`. Una scena rifiutata 6 volte resta un disegno, e il controllo dell'episodio dice quante sono. Nessuna IA guarda ancora le clip. Senza chiave si passa direttamente al montaggio, e resta `studio/motion.py`.
Dal 27 dicembre 2026, dopo il giudizio di Master sull'episodio 2 («ritmo sicuramente troppo lento»), le inquadrature sono brevi e le clip vanno alla loro velocità: 24 fotogrammi al secondo, tagli netti, nessun rallentamento per coprire una frase lunga. Una riga senza testo è una scena di sola azione e dura quanto dice `durata`. `workshop.py times`, dopo `deliver`, legge il copione con le voci e scrive la durata di ogni scena: `motion.py` dipinge solo i fotogrammi che servono, a 576x1024.
Le voci parlano inglese (scelta di Master del 27 dicembre 2026), una per personaggio: `VOICES` in `studio/sound.py`. `lingua` nel lavoro dice quale lingua usare; se una battuta ha `sottotitolo`, sullo schermo si legge quello al posto di `testo`. Un file `drawings/<episodio>/voices/NN.wav` (NN è il numero della riga, da 01) prende il posto di Kokoro per quella battuta: così si usano voci più realistiche fatte prima, per esempio con Qwen3-TTS (Apache 2.0).
Gli effetti registrati con MOSS-SoundEffect (Apache 2.0) si leggono dalla cartella in `EFFECTS`; senza cartella si calcolano.

## Idea di Master

Nella home si scrive un'idea (10–1500 caratteri) e si sceglie short singolo o stagione da 3 a 12 episodi: `studio_stories`, stessa autenticazione della dashboard, al massimo dieci in attesa. Al turno successivo lo Sceneggiatore ne fa un progetto controllato da un altro motore: mondo, da 1 a 3 protagonisti con aspetto e voce fissi, tavolozza, filo e trama di ogni episodio. Le storie di Master passano davanti agli episodi dello studio; ogni episodio riceve la propria trama e il riassunto dei precedenti, così la stagione ricorda ciò che è successo. I ritratti dei protagonisti si disegnano una volta e restano sotto il numero della storia, negativo.

Con "Aggiungi dettagli" Master può indicare genere, tono, ritmo, mondo, fino a tre personaggi, che cosa succede in ogni episodio, finale e cose da evitare. È tutto facoltativo: con la sola idea lo studio lavora come prima. I dettagli stanno in `studio_wishes`; `src/studio-wishes.mjs` li pulisce e dà a ogni ruolo la parte che lo riguarda. Prevalgono sulle regole generali di genere, tono e ritmo, non su lunghezze e divieti. Il codice controlla nomi e voci dei personaggi e le pause della voce; il resto lo giudica il Controllore.

Il primo episodio di una storia parte appena il Ricercatore è pronto; gli altri seguono la cadenza di tre giorni. Un episodio fallito restituisce il proprio numero e si rifà dopo sei ore, al massimo tre volte di seguito. Nessuna modalità cambia quote, controlli o Budget Guardian, e niente viene pubblicato senza l'approvazione di Master. La coda `studio_brief` della versione precedente non è più usata.

## Prossime verifiche del pilota

- Completare le due sessioni di ogni ruolo e gli studi intermedi; non confondere test simulati con allenamenti dei motori reali.
- Produrre un solo episodio completo con disegni accettati, audio verificato e file finale effettivamente disponibile; nessuna pubblicazione prima del consenso.
- Validare un esecutore di montaggio autonomo rispettando il piano gratuito e i termini del servizio; per ora resta il laboratorio esterno con pass a scadenza.
- Testare i nuovi motori audio soltanto dopo controllo della licenza di pesi, voci, dipendenze e uso commerciale; mantenere il fallback esistente.

## Tracce dalla console musicale

Master può offrire una traccia da "Console musicale", pagina "Le mie tracce" (`/api/tracks`, `src/tracks.mjs`). Il laboratorio prende la più vecchia in attesa, una per episodio, al posto della musica calcolata e sempre abbassata sotto le voci. La traccia è segnata come usata solo se il video supera il controllo finale; se il file non si legge, l'episodio usa la musica di sempre.

La musica fatta apposta per l'episodio (ACE Music, da citare nella descrizione con il link ad acemusic.ai) va in `drawings/<episodio>/music.wav`; quella scelta da Master nella console ha la precedenza. Gli effetti di MOSS-SoundEffect vanno in una cartella indicata da `EFFECTS`, un file `<nome>.wav` per ogni suono.

## Approvazione e uscita

Scelta di Master del 27 dicembre 2026: i video si approvano nel Centro operativo, pannello "Video da approvare" (`src/studio-release.mjs`). Nessun ruolo, motore o laboratorio può approvare: serve la chiave della dashboard, e la decisione vale solo per il file che è stato guardato. Se il file cambia, si decide di nuovo.

- **Il video intero.** Dopo il controllo finale `workshop.py edit` lo carica da solo; `workshop.py film N FILE "crediti"` lo fa a mano e sostituisce un video non ancora approvato. Sta in Workers KV (`VIDEO`) a pezzi da 5 MiB, fino a 100 MiB per video e 900 MB in tutto, sotto il gigabyte gratuito. Sette giorni dopo la pubblicazione o il rifiuto i pezzi si cancellano: gli originali restano nei file del progetto. Il lettore usa un indirizzo firmato che scade.
- **L'invio.** Ogni cinque minuti `releaseTick` fa un passo: controlla che YouTube e TikTok siano collegati su Buffer (`src/buffer.mjs`, segreto `BUFFER_API_KEY`), carica il video una volta e crea un post per canale, con l'etichetta IA di entrambi. Ogni canale ha il suo ritmo (`GAPS`, scelta di Master del 27 dicembre 2026): almeno 6 ore tra due video su TikTok, 25 su YouTube, perché il piano gratuito di Buffer manda a YouTube uno Short al giorno. Un video già uscito su TikTok aspetta il suo turno su YouTube senza fermare gli altri, e su ogni canale l'ordine resta quello degli episodi. La pausa generale e la pausa dello studio fermano anche le uscite.
- **Le presentazioni.** Un video che presenta i canali è una riga di `studio_episodes` già `ready`, con numero negativo (così non consuma quello di un episodio), `presentazione: true` e i testi in `uscita`; il file si carica con `workshop.py film`. Va approvato come gli altri, passa per primo e segue lo stesso ritmo.
- **Mai due volte.** Ogni richiesta è scritta prima di farla. Se la risposta si perde, l'esito resta "incerto" e solo Master può riprovare, dopo aver guardato su Buffer.
- **Il rifiuto insegna.** Ciò che Master scrive quando rifiuta un video arriva a Ricercatore, Sceneggiatore, Disegnatore e Montatore dagli episodi seguenti.

## Statistiche dei canali

Pagina "Statistiche canali" della dashboard (`/api/studio/channels`, `src/channel-stats.mjs`), chiesta da Master il 27 dicembre 2026: un riquadro per YouTube e uno per TikTok, mai sommati.

- **La fonte è Buffer.** Ogni sei ore, quando nessun video è in uscita, `statsTick` legge i video pubblicati di un canale e i loro numeri. La chiave `BUFFER_API_KEY` deve avere il permesso `insightsRead`; se manca, la pagina lo dice.
- **Solo numeri letti.** Un dato che il canale non fornisce resta un trattino, e un video senza il primo aggiornamento giornaliero risulta "in arrivo". Buffer non fornisce iscritti e follower.
- **La storia resta qui.** Buffer smette di aggiornare un video dopo alcune settimane: `channel_posts` tiene l'ultimo valore e `channel_days` il totale delle visualizzazioni di ogni giorno, da cui si ricavano quelle nuove.

## Motori multimediali con quote condivise

Free.ai SDXL (sfondi senza personaggi) e Talos Llama-3.2-11B-Vision (secondo controllo qualità) entrano solo dopo un test specifico e dopo la diagnostica testuale. ModelScope Wan 2.2 è un esperimento da testo a video, non un motore di animazione da immagine. Una sola prova per modello, poll limitati e contabilizzati, senza archiviare il video di prova. Nessun fallback a pagamento; 402 blocca il provider. Lo stato è in Studio e in `media_capabilities`.

Il budget KV dello Studio riserva 600 MB ai film e 200 MB alle clip (12 MiB massimo per clip). Le clip già presenti senza registro sono stimate al massimo KV, e gli asset non riconosciuti sono conteggiati conservativamente. Una lista incompleta o non disponibile blocca nuovi upload; nessun file viene cancellato dal controllo budget. I limiti locali non rappresentano la fattura di tutto l'account Cloudflare.

