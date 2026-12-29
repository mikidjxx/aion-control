# Motori sul computer di Master

Il pannello "Motori su questo computer" (pagina Monitor IA) usa quattro motori: quello integrato in Chrome
(Gemini Nano), Ollama, LM Studio e llama.cpp. Lavorano solo sul computer da cui la dashboard è aperta e solo
mentre la pagina è aperta.

## Collegamento

La pagina chiede un compito a `POST /api/local-jobs` con il token della dashboard, lo passa al motore e rimanda la
risposta. È sempre il computer a chiamare AION: il Worker non lo raggiunge mai, non servono tunnel né porte aperte
su internet. `ollama` e gli altri nomi in `manager/local-provider.mjs` restano un canale diverso, per motori
raggiunti dal Worker, e non sono attivi.

## Regole

- Ogni modello legge ogni giorno quattro pagine con risposta nota. Riceve pagine vere solo se ne indovina tre.
- Le pagine vere sono quelle delle pool che nessun motore ha ancora letto. AION le rilegge e tiene il testo.
- La risposta deve citare il testo parola per parola. Il controllo avviene sul server, con il testo letto da AION.
- Come per gli altri motori, un parere può abbassare un esito o chiedere a una persona di guardare, mai promuovere.
- Non viene inviato alcun indirizzo. I modelli di Ollama che girano sui suoi server (`cloud`) sono esclusi.
- I motori di un computer condividono memoria e processore: ne lavora uno per volta. Il secondo è una riserva o un
  secondo modello, non raddoppia la velocità.
- Dopo cinque errori di fila un motore si ferma. I risultati stanno in D1, tabella `local_jobs`, per sette giorni.

## Requisiti ufficiali, letti il 2026-12-24

- Chrome su computer, versione 148 o successiva per le pagine web: Windows 10/11, macOS 13+, Linux o Chromebook Plus;
  22 GB liberi; scheda video con più di 4 GB oppure 16 GB di RAM e 4 core. Lingue: inglese, spagnolo, giapponese,
  tedesco e francese, per questo le istruzioni sono in inglese.
  Fonti: https://developer.chrome.com/docs/ai/get-started e https://developer.chrome.com/docs/ai/prompt-api
- Ollama ascolta solo sul computer e accetta una pagina esterna se `OLLAMA_ORIGINS` contiene il suo indirizzo.
  Fonte: https://docs.ollama.com/faq
- LM Studio ha l'opzione "Enable CORS", che vale per tutti i siti: il server va spento quando non serve.
  Fonte: https://lmstudio.ai/docs/developer/core/server/settings
- Chrome chiede il permesso di raggiungere i programmi del computer (rete locale).

## Modelli provati

Prova del 2026-12-24 con Ollama 0.40 su CPU, dieci pagine con risposta nota (quattro sono quelle usate da AION):
Qwen3.5 4B 10 su 10, Qwen3 4B 6, Gemma 3 4B 6, Qwen3 1.7B 2. Dieci pagine sono poche: è un'indicazione.
Chrome e LM Studio non sono stati provati con un modello vero, perché non funzionano nell'ambiente di sviluppo.

