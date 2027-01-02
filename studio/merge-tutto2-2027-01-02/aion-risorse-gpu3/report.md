# RisorseGPU3 — risorse gratuite online per il problema GPU

Data verifica: 2027-01-02. Regole Mirko: **niente carta**, niente EverX, niente trucchi multi-account, niente automazione contro i termini. Se al signup compare una carta, stop immediato.

## Verdetto

Non esiste una GPU gratuita online, senza carta e legalmente pubblicabile che da sola risolva il volume film-3D di AION. La soluzione reale è uno stack a corsie:

1. **Hero pubblicabile condizionato**: Hugging Face ZeroGPU + Google Flow manuale.
2. **Volume keyframe/texture**: Cloudflare Workers AI + motore locale AION.
3. **Burst opportunistico**: Google Colab, Paperspace Gradient, candidatura molab.
4. **Solo R&D/test**: Kaggle e Nebius Builder, mai episodi pubblicabili.

Il router in `proof.py` applica queste regole in modo fail-closed e il gate è PASS 8/8.

## Corsia garantita senza carta

### Hugging Face ZeroGPU — hero principale

- Account free: **300 s/giorno**, reset rolling 24 h dal primo uso.
- Hardware: slice da **48 GB** di RTX PRO 6000 Blackwell; xlarge 96 GB consuma quota doppia.
- Piano AION già definito: **231/300 s** per hero LTX/Wan, **69 s** di riserva QA; rigenerare solo il segmento bocciato, niente auto-retry.
- Condizione: la licenza del modello resta separata. Wan Apache-2.0 è la via pulita; LTX va usato solo dentro la sua licenza corrente.

### Google Flow manuale — hero quotidiano dentro AION

- **50 crediti/giorno**; Veo Lite 8 s 720p costa 10 crediti: **5 clip/giorno, 40 s/giorno**.
- Già integrato in AION `#flow`: keyframe, prompt, import e QA. Niente API o scraping.
- Possibile blocco nelle ore di punta. I diritti commerciali non vanno dati per scontati: riverificare i termini correnti prima di monetizzare direttamente una clip.

### Cloudflare Workers AI — volume immagini, non video

- **10.000 Neurons/giorno** free, reset 00:00 UTC.
- Al costo AION già misurato di 67,2 Neurons per keyframe Flux 720×1280: circa **148 keyframe/giorno**.
- Utile per keyframe, texture, QA e metadata dentro il Worker. Non è una GPU programmabile e non esegue Wan/Cycles.

## Burst opportunistico, mai promesso nel piano

### Google Colab free

- GPU variabile, spesso T4 16 GB quando disponibile; limiti e quota non pubblicati, notebook free massimo 12 h.
- Solo uso interattivo: niente SSH, worker distribuiti, bypass dell'interfaccia o multi-account per aggirare i limiti.
- Buono per un test Wan leggero o Blender manuale se la GPU è disponibile; non è una farm automatizzabile.

### Paperspace Gradient Free

- Notebook con **Quadro M4000 8 GB**, 8 vCPU, 30 GB RAM, 5 GB storage, progetti free pubblici, coda per disponibilità; docs notebook indicano auto-shutdown free massimo 6 h.
- La M4000 è vecchia: utile per modelli piccoli, QA e bake leggeri, non per Wan 14B.
- Le pagine ufficiali lette non chiariscono in modo definitivo la carta al signup: classificazione **carta sconosciuta**, quindi non garantita e stop se la chiede.

### marimo molab

- Notebook cloud gratuito, sessioni fino a 12 h; GPU **RTX PRO 6000 Blackwell 96 GB** solo per utenti selezionati, accademici verificati o candidatura caso per caso.
- Non è un backend compute generico e ha restrizioni d'uso. Vale una candidatura onesta per notebook riproducibili AION, ma zero capacità conteggiata finché non è approvata.

### Lightning AI

- 5 crediti alla registrazione senza carta; gli altri 25 richiedono carta e sono esclusi dalla regola Mirko.
- Per Mirko il saldo è già stato verificato **0**, quindi questa risorsa non va ricontata come disponibile.

## Solo test/R&D, bloccati per pubblicazione

### Kaggle

- Circa **30 h GPU/settimana** su 2×T4, ma i termini limitano l'uso a **interno, personale, non commerciale**.
- Ottimo per benchmark e debug; mai per episodi pubblicabili, mai pool familiare come capacità di produzione.

### Nebius Builder

- La pagina programma pubblicizza $25 AI Cloud senza carta, ma i termini specifici itemizzano $25 Token Factory + $25 Tavily, scadenza 90 giorni, e limitano i crediti a learning/testing/prototyping: niente produzione o attività che genera ricavi.
- La console di Mirko mostrava setup billing: trattarlo solo come test interno e fermarsi se chiede carta.

### Ultralytics Platform

- $5 signup, $25 solo con email aziendale verificata; GPU per training YOLO, non compute generico per Wan/render.
- Piano Free AGPL-3.0 e saldo che può andare negativo: al massimo QA/annotazione con cap rigido, stop se chiede carta.

## Esclusi

- **Modal, AMD Developer Cloud, Comfy Cloud, Lambda**: carta richiesta o free tier non reale per Mirko.
- **EverXCloud**: evitato per decisione esplicita di Mirko, non riaprire.
- **ModelScope/Alibaba e servizi con real-name/termini Cina**: non via pubblicabile per Mirko.
- **MiniMax/Hunyuan**: vietati da Italia/UE per licenza, indipendentemente dalla GPU.

## Piano operativo consigliato

1. Ogni giorno: spendere ZeroGPU solo sugli hero approvati dal monitor, con ledger 231 s + 69 s QA.
2. In parallelo manuale: fino a 5 clip Flow da `#flow`, QA prima di importare la successiva.
3. Volume: Workers AI per keyframe/texture, Godot/Blender locale e sostituzioni GPU interne per il resto.
4. Colab/Paperspace/molab solo come bonus quando disponibili o approvati; mai nel calcolo delle scadenze.
5. Kaggle/Nebius solo per imparare e debuggare più in fretta, con output marcato non pubblicabile.

## Gate

- Garantite senza carta e pubblicabili condizionate: `hf-zerogpu`, `google-flow`, `cloudflare-workers-ai`.
- Opportunistiche senza carta: `google-colab`, `molab`, `lightning-ai` (saldo Mirko 0).
- Bloccate per pubblicazione: `nebius-builder`, `ultralytics-platform`, `kaggle`.
- Carta sconosciuta da verificare prima dell'uso: `paperspace-gradient`, `nebius-builder`, `ultralytics-platform`.
- Controlli router: **8/8 PASS**, zero spend, nessuna carta, nessun account creato, nessuna quota bruciata.

## Fonti principali

- Hugging Face ZeroGPU quota: https://efreedirectory.com/hugging-face-zerogpu-free-quota/
- Google Flow crediti: https://www.genmedialab.com/tools/google-flow/
- Cloudflare Workers AI pricing ufficiale: https://developers.cloudflare.com/workers-ai/platform/pricing/?utm_source=aicreditradar&utm_medium=referral&utm_campaign=provider_discovery&utm_content=offer%3Acloudflare-workers-ai-free-allocation%3Aofficial-offer
- Google Colab FAQ ufficiale: https://research.google.com/colaboratory/intl/en-GB/faq.html?utm_source=chatgpt.com
- Paperspace pricing ufficiale: https://www.paperspace.com/pricing
- molab GPU access ufficiale: http://marimo.io/pages/molab/gpu-access
- Lightning AI free credits: https://freetierscout.com/deals/lightning-ai-free/
- Nebius Builder terms ufficiali: https://nebius.com/builders-terms-and-conditions
- Ultralytics billing ufficiale: https://docs.ultralytics.com/platform/account/billing
- Kaggle Terms ufficiali: https://www.kaggle.com/terms
