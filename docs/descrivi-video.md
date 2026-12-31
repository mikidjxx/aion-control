# Descrivi il video che vuoi

Non serve compilare moduli: **descrivi il video in italiano, con parole tue,
e AION capisce tutto il resto.** È la via principale nella pagina
**1 · Crea video** del sito; i comandi manuali restano sotto, collassati,
solo se li vuoi.

## Come si usa sul sito

1. Scrivi nella scatola grande, per esempio:
   - «Cavernicolo contro gorilla nell'arena, vince il cavernicolo con una mossa speciale, 25 secondi»
   - «Gara nel vulcano, il criceto vince al fotofinish»
   - «Episodio caccia: due cavernicoli, bufalo, tigre che guarda, scimmie che rubano la preda»
   Oppure tocca un esempio già pronto.
2. Durata e formato sono facoltativi: se non li dici, li scelgo io e te lo dico.
3. Premi **«Capisci e prepara il video»**: vedi il piano capito (titolo, tipo,
   personaggi, ambientazione, scene con i tempi, esito, umore, stile, durata,
   formato, serie/episodio).
4. Se vuoi cambiare qualcosa, tocca i **chip** (durata, formato, luce,
   vincitore): il piano si aggiorna subito.
5. Premi **«Va bene così · metti in coda»**: il job va in coda da solo, il
   runner locale lo rende e lo carica in Libreria. In **Motore live** vedi
   piano capito, fase e frame mentre nasce.

Se la descrizione è molto vaga («fai un video bello») non ti blocco: preparo
comunque un piano sensato e ti faccio **al massimo una domanda semplice** con
risposte da toccare. Puoi ignorarla e confermare lo stesso.

## Cosa capisce

- **Tipo**: scontro in arena, gara, episodio cartoon (caccia, inseguimento,
  salvataggio, contest), film a squadre, presentazione.
- **Personaggi e ruoli**: umani (cavernicolo, guerriero, cavaliere, arciere,
  mago), mostri (gorilla, tigre, bufalo, orco, drago), piloti (criceto,
  papera, banana…), scimmie; anche in numero («due cavernicoli») e con ruoli
  («tigre che guarda», «scimmie che rubano la preda»).
- **Ambientazione**: arena, vulcano, savana, foresta, spiaggia, neve, deserto,
  caramelle, città neon, regno fantasy.
- **Vincitore ed esito**: «vince il criceto», «perde il cavaliere»,
  «fotofinish», «pareggio».
- **Mossa speciale**: mossa/colpo speciale, salto mortale, pugno di fuoco,
  clava rotante, turbo, scatto finale…
- **Durata**: «25 secondi», «venticinque secondi», «mezzo minuto», «corto»,
  «lungo» (massimo 60 s dal pannello).
- **Formato, luce, umore, stile/tecnica**: verticale/quadrato/orizzontale,
  giorno/tramonto/notte/festa, divertente/epico, plastilina a scatti, pixel…
- **Serie/episodio**: «episodio 3», «puntata due».
- **Refusi e sinonimi**: «caverniccolo», «gorila», «anatra» (= papera),
  «corsa» (= gara) vengono capiti lo stesso.

Ciò che non dici lo scelgo io con default sensati, **sempre dichiarati** nel
piano («Scelto da me: …»), mai nascosti.

## Da riga di comando (stesso cervello)

```bash
# Solo il piano capito, in italiano semplice:
python3 studio/describe_25d.py --brief "gara nel vulcano, il criceto vince al fotofinish"

# Piano + parametri in JSON:
python3 studio/describe_25d.py --brief "episodio caccia: due cavernicoli, bufalo, tigre che guarda, scimmie che rubano la preda" --json

# Piano senza render, poi render vero con lo stesso --brief:
python3 studio/autonomous_25d.py --brief "cavernicolo contro gorilla, vince il cavernicolo, 25 secondi" --plan-only
python3 studio/autonomous_25d.py --brief "cavernicolo contro gorilla, vince il cavernicolo, 25 secondi" --out arena.mp4
```

Il piano e la descrizione originale viaggiano nei **metadati del job**
(coda, monitor live, Libreria): si sa sempre cosa avevi chiesto e cosa il
motore ha capito.

## IA gratuita: solo se la chiedi tu

Il parser è a regole, locale e **zero spesa**: funziona sempre, senza chiavi.
Il pulsante «Arricchisci con IA gratuita» è una combo **manuale e facoltativa**:
parte solo se la premi e solo se la combo gratuita è verificata/attiva
(stesso cancello zero-spesa dello storyboard, con tetto giornaliero). Se è
spenta, piena o risponde male, uso il piano procedurale: niente blocchi,
niente spese, niente automazioni che consumano da sole.
