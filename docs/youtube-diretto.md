# YouTube diretto, senza Buffer

Dal pannello AION i video con scopo **Pubblicazione sui canali** e canale **YouTube**
possono caricare **direttamente su YouTube** dal sito, con l'API ufficiale
(YouTube Data API v3, upload resumable a pezzi da 5 MiB). Buffer resta come alternativa:
se YouTube diretto è collegato ha la precedenza per YouTube; TikTok e Instagram
continuano a passare da Buffer.

Il caricamento manda un pezzo per giro d'orologio del Worker: nel pannello la coda mostra
**Caricamento diretto su YouTube** e, alla fine, **Pubblicato** con il link vero al video.
Se la connessione cade o il Worker si riavvia, la sessione di upload è salvata in coda e
si riprende dai byte che YouTube conferma di avere: mai un duplicato alla cieca.
Titolo, descrizione e hashtag arrivano dalla caption YouTube già pronta nell'Import center,
con dichiarazione IA nelle parole e flag `containsSyntheticMedia` dell'API.

## Collegamento una tantum (Master, ~10 minuti)

Servono tre segreti nel Worker Cloudflare. **Non incollarli mai in chat, nel codice o nel pannello.**

1. Vai su [console.cloud.google.com](https://console.cloud.google.com) con l'account Google
   del canale YouTube e crea un progetto (es. `aion-control`).
2. In **API e servizi → Libreria** abilita **YouTube Data API v3**.
3. In **API e servizi → Schermata consenso OAuth** configura l'app (tipo esterno) e mettila
   **In produzione**. Importante: in modalità test il refresh token scade dopo 7 giorni.
4. In **Credenziali** crea un **ID client OAuth** di tipo **Applicazione web** e aggiungi come
   URI di reindirizzamento autorizzato `https://developers.google.com/oauthplayground`.
5. Apri [developers.google.com/oauthplayground](https://developers.google.com/oauthplayground),
   ingranaggio in alto a destra: spunta **Use your own OAuth credentials** e incolla
   Client ID e Client Secret del passo 4.
6. Nel riquadro degli scope incolla
   `https://www.googleapis.com/auth/youtube.upload`, premi **Authorize APIs** e accedi
   con il canale YouTube giusto.
7. Premi **Exchange authorization code for tokens** e copia il **Refresh token**.
8. Su Cloudflare: **Workers & Pages → aion-control → Settings → Variables and Secrets**,
   aggiungi i tre segreti:
   - `YT_CLIENT_ID`
   - `YT_CLIENT_SECRET`
   - `YT_REFRESH_TOKEN`
9. Torna nel pannello: la scheda **YouTube** dice «collegato in modo diretto, senza Buffer»
   e la coda parte da sola.

Opzionali: `YT_PRIVACY` (`public` predefinito, oppure `unlisted` / `private`) e
`YT_CATEGORY_ID` (predefinito `1`, Film & Animation).

## Limiti onesti da sapere

- **Quota gratuita**: circa 10.000 unità al giorno; un upload ne costa circa 1.600,
  quindi in pratica fino a ~6 video al giorno. A quota finita il video resta in coda
  con l'errore spiegato e riparte il giorno dopo.
- **Video privati finché Google non verifica il progetto**: dal 2020 i video caricati
  via API da progetti non sottoposti ad audit Google possono restare **privati** anche se
  chiediamo «pubblico». È una regola di Google, non un guasto: il link nel pannello è vero,
  e da YouTube Studio puoi rendere pubblico il video a mano o chiedere l'audit del progetto.
- **Collegamento scaduto**: se revochi l'accesso o il refresh token non vale più, la coda
  dice «collegamento scaduto»: rifai i passi 5–8 e aggiorna `YT_REFRESH_TOKEN`.
- **Shorts**: titolo con `#shorts` automatico per video fino a 3 minuti; il formato
  verticale 9:16 resta responsabilità del file importato.

## Stati in coda

| Stato | Significato |
|---|---|
| `queued` | In coda: parte al prossimo giro, o aspetta la quota di domani (errore spiegato) |
| `uploading_youtube` | Caricamento diretto in corso, pezzo per pezzo, riprendibile |
| `sent` | Pubblicato: `post_url` è il link YouTube vero |
| `connect_channel` | Segreti `YT_` mancanti o collegamento scaduto: guida nel pannello |
| `needs_public_url` | Manca il file: caricalo dall'Import center o registra un URL pubblico |
| `unsure` | Esito ignoto: verifica sul canale prima di riprovare, niente duplicati |
| `error` | YouTube ha rifiutato: l'errore è scritto in coda |
