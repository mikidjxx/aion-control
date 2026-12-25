# Lo studio degli episodi animati

Il cruscotto usa i nomi degli otto mestieri: le cinque postazioni storiche tengono nel registro i nomi vecchi (`seats` in `public/index.html`) e ogni ciclo prende il nome del mestiere studiato.

Serie originale "Il Tram di Mezzanotte". Un episodio verticale di oltre un minuto ogni tre giorni, a costo zero.

## La catena

| Passo | Ruolo | Strumento | Passa solo se |
|---|---|---|---|
| idea | Ricercatore | motori di testo | rispetta le regole e un altro motore dà almeno 7 |
| script | Sceneggiatore | motori di testo | 13-16 battute, 165-205 parole, almeno 7 |
| board | Disegnatore | motori di testo | una scena per battuta, inquadrature varie, almeno 7 |
| sound | Voce e suono | motori di testo | pause, ritmi ed effetti validi, almeno 7 |
| edit | Montatore | motori di testo | movimenti vari, almeno 7 |
| meta | Pubblicatore | motori di testo | titolo, descrizione con dichiarazione IA, almeno 7 |
| draw | Disegnatore | FLUX.2 klein 4B su Workers AI | un modello che vede controlla ogni disegno: scritte e corpi sbagliati si rifanno |
| render | Voce e suono, Montatore | Laboratorio (`studio/`): Kokoro, numpy, ffmpeg | durata, formato, volume, nero e silenzi misurati |
| ready | Pubblicatore | | in attesa dei canali di Mirko |

Dopo tre giri di correzioni passa la versione migliore che rispetta tutte le regole, con il suo voto nel registro.
Chi scrive non controlla mai il proprio lavoro. Le regole dei ruoli sono in `src/studio-roles.mjs`, la catena in `src/studio.mjs`.

## L'allenamento

Anche gli altri agenti studiano a turno questi mestieri (`src/deep-study.mjs`): ogni ruolo legge le loro lezioni prima di lavorare.

Prima del primo episodio ogni ruolo fa due sessioni di pratica di almeno un minuto, con uno studio del mestiere in mezzo.
Alla fine un motore confronta il primo e l'ultimo lavoro senza sapere quale è quale: una correzione diventa regola solo se il lavoro è migliorato.
Controllore e Analista fanno esercizi con risposta nota, corretti dal codice. I voti decidono anche quale motore lavora per quale ruolo.

## Limiti gratuiti

- Workers AI dà 10.000 neuroni al giorno: 7.000 ai testi, 2.700 ai disegni (circa 110 per disegno). Finita la quota, i disegni riprendono dopo mezzanotte UTC.
- Il laboratorio non gira su GitHub Actions: le sue condizioni ammettono solo lavori legati al software del repository. Lo avvia Claude nel proprio ambiente, a orari fissi.
- Non ci sono chiavi salvate: per ogni lavoro si crea un lasciapassare casuale, nel database resta solo la sua impronta e scade entro sei ore.
- I video finiti stanno nei file del progetto; il cruscotto tiene un'anteprima dei dieci più recenti.
- La pausa del cruscotto ferma anche lo studio. Lo spegne anche `AION_STUDIO=false`, ma il piano gratuito ammette 64 variabili e sono tutte usate: prima va tolta una vecchia variabile dal pannello di Cloudflare.
