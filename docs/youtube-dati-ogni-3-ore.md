# YouTube dati ogni 3 ore — senza chiavi, senza Buffer

Canale pubblico: AionStudio `@AION-STUDIO-i7z`
(`UCYM5YfCa_PmpUA_Z2V-nxow`, verificato dalla pagina pubblica 2027-01-02).
Upload resta **manuale di Mirko**: qui si leggono solo dati pubblici.

## Come funziona
1. Il cron esistente del Worker (`3-59/5 * * * *`, ogni 5 minuti) chiama
   `youtubeTick(env)` — nessun sesto cron (il piano free ne ammette 5).
2. `youtubeTick` legge **solo se sono passate 3 ore** dall'ultima lettura
   (slot allineati ogni 3 ore UTC); altrimenti ritorna subito, zero rete.
3. Fonti pubbliche senza API key/OAuth:
   - pagina canale: nome, iscritti testuali se esposti (approssimati, dichiarati);
   - feed RSS ufficiale `youtube.com/feeds/videos.xml?channel_id=…`:
     ultimi 15 video con titolo, data, **views e likes per video**.
   - Se la pagina handle dà 429, si usa il channelId noto e il feed continua.
4. Salvataggio D1: `youtube_public_channel`, `youtube_public_videos`,
   `youtube_public_days` (serie giornaliera per il grafico Canali).
5. Errore: dati vecchi restano, errore dichiarato, riprova dopo 30 minuti.
6. Sito: `youtubeSnapshot(env)` aggiunto alla risposta `/api/studio/channels`;
   la card YouTube mostra views/video reali, ultima lettura e prossima lettura.
   Metriche non esposte (es. iscritti) restano `—`, mai inventate.
   Views giornaliere = somma views degli ultimi video nel feed, **non**
   totale canale: etichetta onesta in UI.

## Verifica reale 2027-01-02
- Feed HTTP 200: **11 video**, views per video presenti, somma **784**.
- Pagina handle: channelId e nome letti; iscritti non esposti in quella
  variante di pagina → restano `—` finché YouTube non li espone.
- Test modulo: 7/7 OK (`tests/youtube-public.test.mjs`).

## Integrazione nel repo (3 tocchi)
1. Copia `src/youtube-public.mjs` + `tests/youtube-public.test.mjs`.
2. `src/worker.mjs`: import `youtubeTick` e, nel ramo `EXECUTOR_CRON`
   (anche `AION_DIRECT_VIDEO_ONLY`), prima di release/import:
   `try{await youtubeTick(env,{now:controller.scheduledTime})}catch(e){console.warn("youtube_public_failed",String(e?.message).slice(0,120))}`
   Non deve dipendere da `sent.did==="nothing"`: le 3 ore vanno rispettate
   anche con coda piena (il tick si auto-limita).
3. `src/channel-stats.mjs`: in `statsSnapshot` aggiungi
   `youtube: await youtubeSnapshot(env, now)` alla risposta; il sito
   preferisce questi dati pubblici per YouTube, Buffer resta solo storico.
   `READ_EVERY` Buffer può restare 6h: YouTube pubblico è ogni 3h.

## Limiti onesti
- Feed = ultimi 15 video; niente analytics private (CTR, watch time,
  iscritti esatti): servirebbe OAuth, escluso per scelta Mirko.
- YouTube può limitare (429) IP datacenter: retry 30 min + dati vecchi.
- Nessuna spesa, nessuna chiave, nessun segreto.
