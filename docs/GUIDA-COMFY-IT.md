# Comfy Cloud — 5 run gratis AION, guida per Mirko (zero sprechi)

Fatti verificati 2027-01-02: 5 run gratuiti una tantum, login Google, max 10 min/run,
RTX PRO 6000 96GB, poi piano a pagamento. **Non aggiungere carta. Non comprare crediti.**
Ogni run va sparato solo quando tutto è già impostato: un errore di setup può bruciare un run.

## Ordine di sparo consigliato (valore prima)
1. **Shot 4 morso gigante** — il momento più difficile per il motore locale.
2. **Shot 3 ruggito dorato** — hero principale.
3. **Shot 2 slam/dodge** — contatto e peso.
4. **Shot 1 face-off** — identità e scala.
5. **Shot 5 vittoria + breach megalodonte** — chiusura.

Se un run fallisce per errore tecnico della piattaforma (non per qualità), screenshot dell'errore
e fermati: non risparare a raffica, lo valutiamo insieme prima di usare il run successivo.

## Passo passo
1. Vai su comfy.org → Cloud → **Sign in with Google** col tuo account.
2. Controlla che i run gratuiti siano **5** e che non ti chieda carta. Se chiede carta: fermati e dimmelo.
3. Apri il **template ufficiale Wan 2.2 Image-to-Video** (metodo sicuro) oppure importa
   `workflows/comfy-shotN-*.json` di questo pacchetto. Se un nome modello/nodo non esiste nel
   loro ambiente, NON provare a caso: usa il template ufficiale e copia prompt/seed/parametri qui sotto.
4. Carica l'immagine input dello shot dalla cartella `inputs/` (già 720×1280, verificata).
5. Incolla prompt positivo e negativo **verbatim**, imposta seed e parametri della tabella.
6. Ricontrolla: risoluzione 576×1024, frame giusti, fps 16, un solo protagonista attivo per azione.
7. Premi Run **una volta**. Scarica subito l'MP4 appena pronto e mandamelo: faccio io QA
   contact sheet (identità, 1 dente oro, cravatta gazzelle, occhio rivale, 1 megalodonte,
   niente testo, frozen 0%) prima che tu spari il run successivo.

## Parametri comuni
- Modello: Wan 2.2 I2V 14B (Apache-2.0, commerciale ok da Italia)
- Risoluzione 576×1024 verticale (upscale locale a 720×1280 in finishing, dichiarato)
- 16 fps · steps 24 · CFG 4.0 · sampler uni_pc · scheduler simple · denoise 1.0
- Durata stimata per run: pochi minuti su 96GB, dentro il tetto 10 min.
  Se il template mostra stima >10 min: riduci frame a 41, mai aumentare steps.

| Shot | Input | Seed | Frame | Durata clip |
|---|---|---|---|---|
| 1 face-off | inputs/shot1-faceoff-start.png | 2027010201 | 49 | ~3,1s |
| 2 slam-dodge | inputs/shot2-slam-peak.png | 2027010202 | 49 | ~3,1s |
| 3 golden-roar | inputs/shot3-golden-roar-peak.png | 2027010203 | 41 | ~2,6s |
| 4 giant-bite | inputs/shot4-bite-end.png | 2027010204 | 49 | ~3,1s |
| 5 victory-breach | inputs/shot4-bite-end.png | 2027010205 | 49 | ~3,1s |

Nota shot 2/3/4: gli input sono frame di picco/fine azione, i prompt dicono "continue, do not
rewind/restart" apposta: è la correzione anti-drift del pacchetto hero quality10.

## Prompt (verbatim, anche dentro i JSON)
Prefisso identità comune a tutti + azione per shot: vedi `workflows/*.json` campo 5.
Vincoli in ogni prompt: Aion a SINISTRA 2,6m, 1 dente oro, cravatta gazzelle; rivale a DESTRA
4,2m, occhio sinistro mancante, solo destro rosso; esattamente 1 megalodonte; niente testo,
niente personaggi extra, un solo movimento camera, niente cut.

Negativo comune: extra protagonist, duplicate character, extra limbs, extra fingers, deformed
hands, morphing face or costume, missing gold tooth, second gold tooth, missing gazelle tie,
rival with two healthy eyes, two red eyes, second megalodon, extra shark fin, text, letters,
numbers, logo, watermark, subtitles, flat background, random camera shake, sudden appearance,
characters swapping sides, scale ratio wrong

## QA e fallback se bocciato
- QA mia su contact sheet ogni ~0,5s: identità stabile, scala 1,615×, occhio rivale, megalodonte
  unico, mani/viso, contatto/peso, profondità reale, frozen 0%.
- Se bocciato: il segmento resta coperto da Flow manuale o ZeroGPU LTX/Wan al reset
  (piano 231/300 già pronto). **Mai** risparare lo stesso shot coi run gratis rimasti senza
  cambiare una variabile sola (seed OPPURE prompt) e senza il mio ok dopo la QA.
- Finishing locale: upscale 720×1280, 60fps dichiarati, audio -14 LUFS, disclosure IA,
  upload manuale/Buffer solo con tuo ok.
