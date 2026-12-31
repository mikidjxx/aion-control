# Pannello di controllo AION

Obiettivo nuovo (2026-12-31): **fare video direttamente, importarli e pubblicarli**. AION Control non è più
solo la parte produttiva: è il pannello da cui Master decide dove nasce un video, lo importa e lo manda sui canali.

## Il sito in quattro passi (chiarezza)

La home (**Inizia qui**, `/#panel`) mostra il percorso sempre nello stesso ordine, con il prossimo
passo consigliato evidenziato e una **checklist onesta** (motore pronto; YouTube diretto con i segreti
`YT_` mancanti finché Master non li mette in Cloudflare; Buffer; canali; libreria): nessuno stato
«collegato» o «pubblicato» viene mostrato se non è vero, e «inviato a Buffer» non conta come pubblicato.

1. **Crea video** (`/#engine`) — motore 2.5D con impostazioni base in vista e avanzate richiuse,
   oppure video chiesto ad AION in chat / fatto fuori dal sito.
2. **Importa** (`/#import`) — upload a pezzi riprendibile, scopo («per cosa lo carichiamo?»),
   canali e hashtag/caption preimpostati.
3. **Pubblica** (`/#publish`) — stato vero dei canali, coda con il prossimo passo per ogni stato,
   video pronti da accodare e guida YouTube diretto.
4. **Libreria e statistiche** (`/#library`, numeri in `/#channels`) — video sul sito, coda,
   pubblicazioni confermate e statistiche Buffer.

Su telefono c'è una barra in basso con i cinque tocchi del percorso; gli altri strumenti
(produzione, diagnosi) restano nel menu sotto «Altri strumenti», senza funzioni rimosse.
La guida/checklist arriva dal server (`SITE_FLOW`/`siteGuide` in `src/control-panel.mjs`,
campo `guide` dello snapshot), così home e pagine dicono sempre la stessa cosa.

## Dove si fanno i video

| Sorgente | Stato | Come |
|---|---|---|
| Muse (con AION) | Pronta | Il video si chiede in chat ad AION, che lo genera e lo corregge. |
| Motore 2.5D autonomo | Pronto | `studio/autonomous_25d.py`, locale, senza chiavi né servizi esterni. |
| ChatGPT | Da sbloccare | Se Master sblocca la generazione video, il file si scarica e si importa. |
| Claude | Da sbloccare | Come ChatGPT: genera lì, scarica, importa qui. |
| File già pronto | Pronta | Telefono, PC o `public/videos/` nel repository. |

## Importa e canali

La pagina **2 · Importa** (`/#import` sulla dashboard) è la porta principale: Master trascina il file
video nella dropzone (o lo sceglie dal telefono/PC), aggiunge titolo e sorgente, e il browser lo carica
direttamente sul sito a pezzi da 5 MiB con barra di progresso. Prima di caricare si sceglie
**per cosa lo carichiamo**: pubblicazione sui canali (con scelta YouTube/TikTok/Instagram, accodata
automaticamente a upload finito), revisione e approvazione (resta in attesa, nessuna coda),
episodio della serie, archivio dello studio, test motore 2.5D o altro (registrazione senza coda).
Lo scopo è salvato nei metadati, mostrato con un badge nell'elenco e filtrabile; la coda canali
rifiuta i video caricati per uno scopo diverso dalla pubblicazione. Se la connessione cade, **Riprendi caricamento**
rimanda solo i pezzi mancanti. I pezzi vivono nello stesso KV dei film dello studio
(`video/<versione>/<pezzo>`, budget condiviso, massimo 100 MiB per file), il video si guarda subito nel
pannello con un indirizzo firmato e il pulsante **Pubblica sui canali** accoda YouTube, TikTok e
Instagram Reels in `channel_queue`. In alternativa si può registrare un URL pubblico già esistente.
Nel caricamento ci sono già **hashtag e caption preimpostati consigliati** (`src/social-presets.mjs`):
set per arena mostri vs umani, gara cartoon, cavernicoli WHO EATS TONIGHT?, brand AION STUDIO e virale
generale, in inglese (preselezionato) o italiano, con conteggio e formato per TikTok, Instagram Reels e
YouTube Shorts (#shorts). Master li modifica prima di salvare, copia le caption generate (titolo, hook,
domanda per i commenti, disclosure IA) e il pacchetto scelto resta nei metadati del video: la coda canali
manda al percorso collegato (YouTube diretto o Buffer) la caption della piattaforma. Sono preset consigliati, nessuna promessa di viralità.

La pubblicazione vera ha due percorsi, detti chiaramente in coda senza fingere invii riusciti:

- **YouTube diretto, senza Buffer** (`src/youtube-direct.mjs`, guida in `docs/youtube-diretto.md`):
  se i segreti `YT_CLIENT_ID` / `YT_CLIENT_SECRET` / `YT_REFRESH_TOKEN` sono nel Worker, la coda
  carica il video dal sito su YouTube con l'API ufficiale, a pezzi riprendibili, con caption e
  disclosure IA. Quota gratuita ~6 upload/giorno; finché Google non audita il progetto API i video
  possono restare privati (regola Google, link vero in coda).
- **Buffer** (`src/buffer.mjs`, `src/studio-release.mjs`): resta per TikTok/Instagram e come
  alternativa per YouTube finché il diretto non è collegato.

Richiede due cose: il file caricato sul sito o il suo URL pubblico (`needs_public_url` se manca
entrambi) e un percorso collegato (`connect_channel` finché mancano i segreti `YT_` e `BUFFER_API_KEY`).

Nessuna password o chiave viene chiesta in pagina o salvata nel repository: le credenziali restano
nei secret del Worker, come prima. L'approvazione di Master resta obbligatoria prima dell'invio.

## IA spente e combo secondarie

Con `AION_DIRECT_VIDEO_ONLY=true` gli orologi del Worker non chiamano più motori di testo, ricerca,
diagnostica o percorsi secondari: resta attiva solo la consegna ai canali e le statistiche.
In configurazione sono spenti anche studio autonomo/adattivo, scheduler manager, AI Horde automatica,
PixelSter automatica, Groq e retest modelli. Il codice non è cancellato: ogni IA si riaccende a mano
dal suo flag (elenco completo nella pagina Pannello, `DISABLED_AI` in `src/control-panel.mjs`).

Hugging Face, AI Horde, Modal, OpenArt e simili sono **percorsi secondari manuali**: partono solo con le combo
di finalizzazione del pannello (`SECONDARY_COMBOS`), una alla volta e su richiesta di Master.
Nessuna automazione li invoca: sarebbe dispendiosa e inutile. Per OpenArt
(studio a pagamento, nessuna API pubblica, token Muse non utilizzabili per
pagarlo) vedi `docs/openart-manuale.md`: pacchetto shot esportato dal
Director System, generazione a mano, re-import `shot-XX.mp4` con composite/QA.

## Motore 2.5D autonomo

`studio/autonomous_25d.py` fa un video verticale da solo: scena cartonesca a strati con parallasse,
pupino AION (corpo da leone, testa da squalo, smoking, cravatta a gazzelle, dente d'oro) che saluta,
presenta, balla e indica, bolle di testo, particelle, nebbia e musica procedurale.
Serve solo Python con Pillow e numpy, più ffmpeg. Nessuna chiave, nessun servizio esterno, nessuna spesa.

```bash
python studio/autonomous_25d.py --info
python studio/autonomous_25d.py --title "AION presenta" --line "Ciao! Sono AION." --out aion.mp4
python studio/autonomous_25d.py --params job.json --out aion.mp4
python studio/autonomous_25d.py --mode gara --theme vulcano --winner criceto --duration 25 --out gara.mp4
python studio/autonomous_25d.py --mode gara --theme neon --hud completo --replay --grading neon --weather scintille --thumbnail --metadata --contact-sheet --out gara-neon.mp4
python studio/autonomous_25d.py --tournament 5 --seed 7
python studio/autonomous_25d.py --batch 3 --seed 7
```

Con `--mode gara` (o `"mode": "gara"` nel JSON del job) il motore fa un episodio di corsa verticale
come quello della gara: presentazione degli 8 piloti (banana, criceto in vasca turbo, fragola,
gorilla sul formaggio, pinguino nel frigo monster, cipolla nel tostapane, papera sull'anguria,
AION in auto squalo nero e oro), griglia con semaforo, sorpassi veri con classifica che cambia,
ostacoli rotolanti per tema (massi sul vulcano, arance nel fantasy, coni nel neon, caramelle,
palle di neve, cactus nel deserto), turbo, fotofinish col vincitore
scelto (`--winner`), podio con AION che consegna il trofeo, coriandoli e audio procedurale
(musica arcade, motori, bip del semaforo, pubblico). Piloti, tema, durata e seme sono parametri;
a parità di seme la gara è identica. È cartone procedurale 2.5D, non animazione IA.

Strumenti aggiuntivi (`studio/engine_tools_25d.py`, stessi parametri in CLI e JSON): temi
neon/caramelle/neve/deserto, replay slow-motion del fotofinish (`--replay`), HUD broadcast
completo con torre classifica/distacchi/minimappa/tachimetro/telecronaca (`--hud completo`),
luce giorno/tramonto/notte, color grading (vivace/cinema/vintage/neon), meteo
(cenere/pioggia/neve/scintille/coriandoli), vibrazione camera, zoom dinamico e speed lines,
nomi e colori piloti personalizzati (`--racer-names criceto=Turbo --racer-colors criceto=#ff8800`),
preset social verticale/quadrato/orizzontale, qualità bozza/standard/alta, sottotitoli bruciati,
thumbnail PNG, contact sheet e metadata JSON pronti per import/pubblicazione
(`--thumbnail --metadata --contact-sheet`, file affiancati all'mp4), torneo a punti
(`--tournament N`) e batch di episodi con temi/vincitori a rotazione (`--batch N`),
audio completo/musica/motori/muto con tempo lento/normale/veloce e SFX disattivabili.

La pagina **Motore 2.5D** mostra informazioni, parametri (titolo, battute, durata, umore, seme, camera,
nebbia, scintille, modalità, tema, vincitore, piloti, HUD, replay, luce, grading, meteo,
formato social, qualità, audio e sidecar export), anteprima animata e coda dei job. Il Worker non esegue Python: accoda il job in
`engine25d_jobs` e il runner locale lo rende e importa il file finito.

## Grafica

Palette cartonesca nuova (rosa, viola, giallo sole, azzurro), forme tonde con contorno spesso e il
pupino AION animato in sidebar, login, pannello, import center e motore 2.5D.

## Pulizia delle cose vecchie (2026-12-31)

Cancellati perché fuori dal nuovo obiettivo e non più raggiungibili da Worker o dashboard
(la storia resta in git): contratto e pagine AIONC, miner e worker AIONC, pagina Jarvis e
`aion-ui.js`, immagini root `desk.png`/`refuse.png`, scheduler d'esempio, operatore locale (cartella `local/` tenuta con un README per il workflow di controllo, che l'app GitHub non può modificare senza permesso workflows),
script di audit/salute e i loro workflow, endpoint `guardian/manager/observer` mai importati,
moduli `src/` irraggiungibili (adaptive-policy, agent-capabilities, ai, aionc-transfer,
coordinator, evidence, free-inference, free-router, horde, identity-review, optional-providers,
revenue-pipeline, silicon-wage) con i loro test, e la documentazione vecchia di audit/provider/
ricerca lavori/Turso/roadmap. Redirect AIONC e origine Sepolia nella CSP rimossi.

Tenuti di proposito: migrazioni D1 e tabelle legacy (inerti, servono a ricostruire il DB e ai
percorsi Buffer/studio), chiusura delle combo manuali (Hugging Face, Horde, Modal), pipeline
studio e workshop locale (consegna episodi e motore 2.5D), manager/ (chiusura di import delle
combo e del pannello), pagine dashboard esistenti oltre a panel/import/engine.


### Movimento cartonato geometrico e qualità

Il motore incorpora i 12 principi dell'animazione in forma procedurale
(`studio/animation_quality_25d.py`): squash & stretch in accelerazione e impatto,
anticipazione prima del turbo, staging con silhouette leggibili e leader in evidenza,
pose chiave, follow-through elastico (bolle, toast, code, alettoni), easing
slow-in/slow-out, traiettorie ad arco, azione secondaria (ruote con blur a velocità,
sospensioni, scarichi), timing con tagli sul battito e impact frame al traguardo,
esagerazione, disegno solido (forme geometriche, contorni spessi coerenti, cel shading,
ombre morbide, rim light) e appeal (palette per tema, composizione a terzi).
Smear frame e speed lines rendono la velocità; il replay è uno speed ramp slow-motion.

Preset `--render-quality bozza|standard|premium`: supersampling antialiasing
(1x/1.5x/2x, disegna più grande e ridimensiona, movimento sub-pixel senza jitter),
intensità smear/particelle, CRF e bitrate audio, tag colore bt709 e profilo High.
È qualità procedurale curata, non animazione IA: resta cartone 2.5D di lato.


### Modalità arena e grafica

`--mode arena` è la modalità flagship: scontri umani vs mostri in una grande arena
firma sempre uguale (AION ARENA: colosseo con arcate e folla individuale animata,
colonne, stendardi viola con emblema, torce con alone, sabbia con anello ed emblema
centrale, raggi di luce). Cambiano sfidanti (`--human cavernicolo|guerriero|cavaliere|arciere|mago`,
`--monster gorilla|tigre|bufalo|orco|drago`), vincitore (`--winner umano|mostro`), seme e luce.
Barre salute, anticipazione/affondo ad arco/impatto con scintille e numeri di danno,
mossa speciale, KO, posa del vincitore, folla in festa, telecronaca e audio procedurale
(tamburi, colpi, ruggiti sintetizzati, folla). Grafica arricchita in tutti i modi:
personaggi geometrici dettagliati con espressioni, cel shading, rim light, ombre morbide,
gradienti con dithering, prospettiva atmosferica, glow e preset premium con supersampling.


## Motore cartoni e strumenti autonomi (iterazione 2, locale)

Il motore è diventato praticamente un motore per fare cartoni, sempre zero chiavi/offline:

- **Regia cinematografica arena**: shot system (wide, face-off close-up, speciale in primo piano,
  impatto slow-motion, KO, vincitore low-angle), profondità di campo, foreground pubblico sfocato,
  letterbox, personaggi articolati (gomiti/ginocchia), espressioni con blink e sguardo, mantelli e
  scie d'arma, shockwave/detriti/sudore/stelle KO, ombre di contatto.
- **Modalità cartone** (`--mode cartone --story-template arena|gara|caccia|inseguimento|salvataggio|contest`):
  struttura episodio con title card, scene con transizioni (wipe/iris/zoom/match cut), gag, climax con
  freeze frame, outro con teaser del prossimo episodio, numero episodio e serie. Mondi a strati
  (arena, savana, vulcano, caramelle, città neon, foresta, spiaggia), acting con bolle di testo/pensiero,
  linguaggio cartoon (BOOM/POW, cuori, ?!, stelle), blip vocali procedurali.
- **Strumenti autonomi** (`studio/autonomous_tools_25d.py`): asset factory da seme (sprite, rig a strati,
  props, texture, palette in pacchetti JSON+PNG riusabili), scene director da brief di una riga
  (`--brief "arena cavaliere contro drago, vince umano, tramonto, 22 secondi"`), render pipeline con
  frame paralleli su più core, ripresa dopo interruzione, QA frame vuoti/rotti, thumbnail/metadata/
  contact-sheet automatici, coda job JSON (`--queue`), storyboard e scene-list JSON editabile.
- **Sprite dipinti + acting** (`sprite_style`: geometrico/dipinto/dipinto_premium, scelta in #engine,
  default dipinto per i nuovi job): model sheet per personaggio, pittura a strati sui rig, peso/inerzia,
  blink/gaze/lip-sync, moto secondario, series bible + QA segmenti, fuel inputs manuali/API gratuite
  con fallback procedurale, OpenCV headless per rotoscope/QA. Dettagli: `docs/sprite-dipinti.md`.
- **Blender**: non installato; Eevee headless richiede contesto OpenGL/GPU e Cycles CPU è pesante in RAM.
  Con poca RAM libera il percorso scelto è pupazzi 2.5D + asset factory. Check: `--blender-status`.

Esempi:

```bash
python studio/autonomous_25d.py --brief "episodio caccia cavernicolo contro gorilla, 25 secondi" --workers 2 --out caccia.mp4
python studio/autonomous_25d.py --mode cartone --story-template salvataggio --episode 2 --duration 22 --out salvataggio.mp4
python studio/autonomous_25d.py --asset-pack ./aion-asset-pack --seed 7 --sprite-style dipinto_premium
python studio/autonomous_25d.py --mode arena --human cavaliere --monster drago --sprite-style dipinto_premium --duration 16 --out arena-dipinta.mp4
```
