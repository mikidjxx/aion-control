# Pannello di controllo AION

Obiettivo nuovo (2026-12-31): **fare video direttamente, importarli e pubblicarli**. AION Control non è più
solo la parte produttiva: è il pannello da cui Master decide dove nasce un video, lo importa e lo manda sui canali.

## Dove si fanno i video

| Sorgente | Stato | Come |
|---|---|---|
| Muse (con AION) | Pronta | Il video si chiede in chat ad AION, che lo genera e lo corregge. |
| Motore 2.5D autonomo | Pronto | `studio/autonomous_25d.py`, locale, senza chiavi né servizi esterni. |
| ChatGPT | Da sbloccare | Se Master sblocca la generazione video, il file si scarica e si importa. |
| Claude | Da sbloccare | Come ChatGPT: genera lì, scarica, importa qui. |
| File già pronto | Pronta | Telefono, PC o `public/videos/` nel repository. |

## Import center e canali

La pagina **Import center** (`/#import` sulla dashboard) è la porta principale: Master trascina il file
video nella dropzone (o lo sceglie dal telefono/PC), aggiunge titolo e sorgente, e il browser lo carica
direttamente sul sito a pezzi da 5 MiB con barra di progresso. Prima di caricare si sceglie
**per cosa lo carichiamo**: pubblicazione sui canali (con scelta YouTube/TikTok/Instagram, accodata
automaticamente a upload finito), revisione e approvazione (resta in attesa, nessuna coda),
episodio della serie, archivio dello studio, test motore 2.5D o altro (registrazione senza coda).
Lo scopo è salvato nei metadati, mostrato con un badge nell'elenco e filtrabile; la coda canali
rifiuta i video caricati per uno scopo diverso dalla pubblicazione. Se la connessione cade, **Riprendi upload**
rimanda solo i pezzi mancanti. I pezzi vivono nello stesso KV dei film dello studio
(`video/<versione>/<pezzo>`, budget condiviso, massimo 100 MiB per file), il video si guarda subito nel
pannello con un indirizzo firmato e il pulsante **Pubblica sui canali** accoda YouTube, TikTok e
Instagram Reels in `channel_queue`. In alternativa si può registrare un URL pubblico già esistente.

La pubblicazione vera usa il percorso Buffer già presente nello studio (`src/buffer.mjs`,
`src/studio-release.mjs`) e richiede due cose, dette chiaramente in coda senza fingere invii riusciti:

1. per i video registrati solo come nome file, l'URL pubblico perché Buffer possa prenderlo (`needs_public_url`); i video caricati sul sito hanno già il loro indirizzo firmato;
2. Buffer collegato con i canali (`connect_channel` finché manca `BUFFER_API_KEY` o il canale).

Nessuna password o chiave viene chiesta in pagina o salvata nel repository: le credenziali restano
nei secret del Worker, come prima. L'approvazione di Master resta obbligatoria prima dell'invio.

## IA spente e combo secondarie

Con `AION_DIRECT_VIDEO_ONLY=true` gli orologi del Worker non chiamano più motori di testo, ricerca,
diagnostica o percorsi secondari: resta attiva solo la consegna ai canali e le statistiche.
In configurazione sono spenti anche studio autonomo/adattivo, scheduler manager, AI Horde automatica,
PixelSter automatica, Groq e retest modelli. Il codice non è cancellato: ogni IA si riaccende a mano
dal suo flag (elenco completo nella pagina Pannello, `DISABLED_AI` in `src/control-panel.mjs`).

Hugging Face, AI Horde, Modal e simili sono **percorsi secondari manuali**: partono solo con le combo
di finalizzazione del pannello (`SECONDARY_COMBOS`), una alla volta e su richiesta di Master.
Nessuna automazione li invoca: sarebbe dispendiosa e inutile.

## Motore 2.5D autonomo

`studio/autonomous_25d.py` fa un video verticale da solo: scena cartonesca a strati con parallasse,
pupino AION (corpo da leone, testa da squalo, smoking, cravatta a gazzelle, dente d'oro) che saluta,
presenta, balla e indica, bolle di testo, particelle, nebbia e musica procedurale.
Serve solo Python con Pillow e numpy, più ffmpeg. Nessuna chiave, nessun servizio esterno, nessuna spesa.

```bash
python studio/autonomous_25d.py --info
python studio/autonomous_25d.py --title "AION presenta" --line "Ciao! Sono AION." --out aion.mp4
python studio/autonomous_25d.py --params job.json --out aion.mp4
```

La pagina **Motore 2.5D** mostra informazioni, parametri (titolo, battute, durata, umore, seme, camera,
nebbia, scintille), anteprima animata e coda dei job. Il Worker non esegue Python: accoda il job in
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
