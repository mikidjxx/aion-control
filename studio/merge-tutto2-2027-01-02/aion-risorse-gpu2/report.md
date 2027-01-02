# RisorseGPU2 — risorse gratuite online per risolvere la GPU

Data verifica: 2027-01-02. Regole: niente carta, EverX evitato, MiniMax/Hunyuan vietati UE, Kaggle solo interno, watermark/licenza personale mai pubblicabile. Nessun account creato, nessuna quota bruciata, zero spend.

## Verdetto onesto
Non esiste una GPU gratuita continua commerciale. Lo stack utile è: **hero a quota giornaliera** (HF ZeroGPU sicuro + Google Flow condizionale) + **bonus/opportunistici** (Firefly, Colab, Paperspace, Lightning) + volume motore CPU/WebGPU PC Mirko.

## Stack raccomandato
1. **HF ZeroGPU — contato sicuro.** Account free 5 min GPU/giorno, reset 24h dal primo uso, quota del chiamante. Piano AION: LTX ruggito 156s + Wan morso 75s = 231/300s, riserva QA 69s, niente auto-retry, rigenera solo segmento bocciato. Wan Apache-2.0 commerciale; LTX commerciale sotto 10M ricavi con restrizioni. Gate conta conservativamente 10s hero/giorno.
2. **Google Flow — condizionale, già integrato in AION #flow.** 50 crediti/giorno senza abbonamento, Veo 3.1 Lite 8s 720p = 10 crediti, quindi 5 clip/giorno = 40s. Sempre 8s. Possibile blocco ore punta circa 14:00-17:00 UTC. Le pagine lette non dichiarano chiaramente uso commerciale free: non contarlo garantito finché Mirko non conferma termini nel suo account.
3. **Adobe Firefly Free — bonus commerciale.** Generazioni giornaliere limitate immagini/video, numero non pubblicato e variabile. Output modelli Firefly commerciali e senza watermark visibile; modelli partner da valutare separatamente. Contato 0 nel gate perché quota ignota.
4. **Google Colab T4 — opportunistica manuale.** Gratis senza carta, ma GPU/limiti non garantiti e non pubblicati, sessione max 12h. Wan 1.3B richiede circa 8,19GB VRAM e può stare su T4 16GB; TI2V-5B 720p richiede circa 24GB con offload. Mai usarlo come servizio web/background.
5. **Paperspace Gradient Free — legacy condizionale.** M4000 8GB, sessioni circa 6h, coda, storage 5GB, no carta secondo fonti dicembre 2026. Prodotto legacy DigitalOcean e possibile visibilità pubblica progetti free: solo previs/upscale/test, niente dati sensibili, verificare signup reale prima di contarlo.
6. **Lightning AI — una tantum condizionale.** 5 crediti registrazione senza carta, altri 25 solo con carta e quindi esclusi; telefono richiesto. Saldo AION noto in memoria 0 crediti: verificare console, non contare finché saldo >0 visibile.

## Esclusi dal pubblicabile
- **Kaggle 2xT4:** circa 30h/settimana ma solo interno/personale/non commerciale.
- **LTX Studio Free:** 800 crediti una tantum, watermark, licenza personale.
- **Wan web Free:** check-in giornaliero, watermark, commerciale free non chiaro.
- **Modal:** carta obbligatoria, bloccato.
- **MiniMax/Hunyuan:** licenze escludono UE/Italia, bloccati.
- EverX evitato per decisione Mirko; AMD/Comfy carta; Inferless sito non funzionante.

## Gate
`router_risorse_gpu2.py` classifica fail-closed: carta/UE bloccati, watermark o commerciale non chiaro non pubblicabile, quota ignota bonus non contato. Risultato: PASS, 10s hero/giorno contati sicuri + 40s Flow condizionali = 50s/giorno se diritti Flow confermati.

## Prossimo passo
Al reset ZeroGPU sparare piano 231/300s. In parallelo Mirko usa Flow dentro AION ordine morso, ruggito, slam, face-off, vittoria, QA dopo ogni clip. Firefly provare 1 clip modello Firefly per misurare quota reale. Colab/Paperspace solo burst manuali quando GPU disponibile.

## Fonti
- HF ZeroGPU quote/API: https://huggingface.co/docs/hub/spaces-api-endpoints
- Wan ZeroGPU limiti pratici: https://huggingface.co/spaces/anuragsathe100/wan-video-clips
- Google Flow crediti ufficiali: https://support.google.com/flow/answer/16526234?co=GENIE.Platform%3DAndroid
- Google Colab FAQ: https://research.google.com/colaboratory/intl/en-GB/faq.html?utm_source=chatgpt.com
- Adobe Firefly animazione/commerciale: https://www.adobe.com/products/firefly/features/ai-animation-generator.html
- LTX Studio pricing/licenza personale: https://ltx.io/studio/pricing
- Confronto free GPU dicembre 2026: https://freellmarena.com/blog/free-cloud-gpus-for-ai
- Paperspace legacy/free: https://www.freeresources.io/resources/paperspace-by-digitalocean
- Lightning crediti: https://miniaitools.com/news/lightning-ai-free-credits-first-gpu-2026/
