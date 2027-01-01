# Motore benchmark: immagini professionali prima, procedurale bocciato

Verdetto di Mirko (2027-01-01): la proof personaggio procedurale "fa
schifo". Il livello richiesto è quello dei video benchmark film-3D:
materiali veri, luce cinematografica, facce e mani che recitano, peso e
contatto. Questo documento fissa la pipeline per arrivarci con zero spese
e i tre strumenti nuovi che la rendono obbligatoria, non opzionale.

## La regola nuova

Nessun keyframe procedurale/piatto entra più in un episodio come immagine
finale. Il procedurale resta utile per layout, timing, animatic e bozze di
regia; la finitura visibile deve venire da immagini professionali generate
o renderizzate, verificate dal gate. Se il gate boccia, si rigenera o si
migliora: non si pubblica sperando che "in movimento si noti meno".

## Pipeline professional-images-first

1. **Character sheet professionali** del cast (tre viste, espressioni,
   pose) generate sui nodi gratuiti o fornite da Mirko, identità AION
   propria, niente personaggi/IP di terzi.
2. **Gate benchmark** su ogni sheet e keyframe: sotto 60/100 non passa.
3. **Consistency pack**: pannelli ritagliati, caption con trigger token,
   mappe di controllo, dataset LoRA-ready per FLUX (immagini) e Wan2.2
   (video) su Kaggle. Il LoRA del cast è ciò che rende il personaggio
   uguale episodio dopo episodio senza ridisegnarlo.
4. **Keyframe** generati con LoRA + controllo (canny/depth/posa), gate di
   nuovo, contact sheet e QA visiva facce/mani.
5. **Video I2V** dai keyframe promossi (Wan2.2 ZeroGPU per i key-shot,
   Kaggle per i batch), poi finish nostro: interpolazione 60fps, upscale,
   audio, montaggio, dinamismo.
6. **QA finale**: gate sui frame estratti, contact sheet ogni 2s,
   rigenerazione per segmento se un beat cade sotto soglia.

## 1. Gate benchmark — `studio/benchmark_gate_25d.py`

Misura sul primo piano (lo sfondo piatto di una sheet non deve falsare il
giudizio) le proprietà che separano davvero un rendering film-3D da un
disegno a campiture: continuità di shading (gradienti morbidi), assenza di
campiture piatte identiche pixel a pixel, bordi morbidi senza contorno a
inchiostro uniforme, ricchezza tonale (colori unici per area), varietà di
saturazione, densità di micro-dettaglio. Punteggio 0–100, motivi in
italiano, soglie: **≥60 PROMOSSO**, 45–60 DA MIGLIORARE, <45 BOCCIATO.
Funziona con PIL+numpy; OpenCV, se installato, aggiunge il controllo volti
Haar (le mani restano verifica visiva: nessun rilevatore leggero onesto).

Punteggi misurati il 2027-01-01 sulle immagini reali:

| Immagine | Punteggio | Verdetto | Perché |
|---|---|---|---|
| `aion-art-proof-contact.png` (procedurale) | **24.9/100** | BOCCIATO | campiture piatte 68% del primo piano, shading continuo 34%, bordi duri 7.5%, contorno a inchiostro uniforme |
| `aion-corsa-vulcano-cast-sheet.webp` (professionale) | **82.5/100** | PROMOSSO | shading continuo 73%, campiture piatte 26%, bordi duri 2.7%, 2758 colori/10k pixel |

Il gate non giudica storia o composizione: un'immagine piatta ben composta
viene bocciata lo stesso, perché il benchmark chiesto è la finitura. E non
è un oracolo: un keyframe promosso va comunque guardato (facce, mani,
anatomia) sulla contact sheet.

Uso: `python3 studio/benchmark_gate_25d.py immagine.png` (exit 1 se non
promosso, così entra negli script di pipeline).

## 2. Consistency pack — `studio/consistency_pack_25d.py`

Da character sheet o keyframe costruisce il dataset LoRA-ready:

- ritaglio pannelli automatico (sulla cast sheet dinosauri reale rileva i
  9 pannelli) o griglia esplicita `--griglia R C`, pad quadrato 1024;
- caption `.txt` per immagine con trigger token stabile
  (`aion_astronaut`, `aion_hamster`, `aion_triceratops`, …) + descrizione
  + stile film-3D; i trigger non si cambiano dopo il primo training;
- mappe di controllo: canny (Sobel, o `cv2.Canny` se OpenCV c'è), depth
  proxy dichiarata (luminanza sfocata: **non** è depth vera, va rigenerata
  con Depth-Anything-V2 su Kaggle) e template posa COCO-17 da compilare;
- `manifest.json` con provenienza e punteggio gate di ogni sorgente: se la
  sorgente è sotto benchmark il pack avvisa, perché un LoRA allenato su
  immagini piatte produce immagini piatte;
- `config-training-kaggle.json`: template FLUX LoRA e Wan2.2 LoRA per
  Kaggle 2×T4 (rank 16, gradient checkpointing, zero spese). **Nessun
  training viene lanciato da questo modulo**: prepara e basta. Attenzione
  licenza: FLUX.1-dev è non-commerciale, FLUX.1-schnell è Apache-2.0;
  Wan2.2 è Apache-2.0. Verificare prima di pubblicare.

Uso: `python3 studio/consistency_pack_25d.py astronauta out/ sheet.png`

## 3. Router AI gratuiti — `studio/free_ai_router_25d.py`

Estende il ledger quote (`free_gpu_ledger_25d.py`, fonte di verità su
provider/stati) e il nodo Wan ZeroGPU senza duplicarli. Catene di fallback
per capacità, con guard quota giornaliero locale e registro d'uso:

| Capacità | Catena (primo = preferito) |
|---|---|
| immagine-benchmark | HF ZeroGPU FLUX/Z-Image → Kaggle FLUX+LoRA cast → Pollinations (solo bozze) |
| video-i2v | Wan2.2 ZeroGPU (1 key-shot/run) → Kaggle Mirko → Kaggle sorella → Kaggle fratello |
| cervello | Groq free → OpenRouter modelli `:free` → regole interne CPU |
| audio-tts | Kokoro/Piper CPU → Groq free |
| upscale-interp | Kaggle RIFE/Real-ESRGAN → HF ZeroGPU → ffmpeg CPU |

Regole dure, già nel ledger e qui applicate dal router: zero spese, niente
carta, niente multi-account (i Kaggle di sorella/fratello sono account di
persone diverse, ledger separati), niente scraping di servizi vietati. Un
nodo con stato "da-attivare" nel ledger non viene mai scelto finché Mirko
non lo attiva: oggi per esempio Groq risulta "da-attivare" nel ledger del
repo, quindi il cervello cade sulle regole interne — se la chiave Groq è
attiva, va aggiornato lo stato nel ledger, non aggirato il router. La quota
ZeroGPU (5 min/giorno free) è condivisa tra FLUX e Wan: i tetti locali del
router la ripartiscono (2 min immagini, 2.5 min video, 0.5 min ritocchi)
per non bruciarla tutta in un run. Il router decide e registra, non chiama
rete: l'esecuzione resta ai moduli nodo.

Totali onesti dal ledger: garantito ~12.9 h GPU/giorno aggregate (Kaggle
familiare + HF), lontano dalle 20 h/giorno desiderate; il resto è PC di
Mirko nel render farm o attesa dei reset. Vedi `docs/gpu-gratis-ledger.md`.

## Il gap, detto chiaro

Questi tre strumenti non producono da soli un frame film-3D: impediscono
che il piatto passi, preparano la coerenza del cast e spendono bene le
quote gratuite. Il salto visivo arriva quando: le sheet professionali del
cast AION esistono per tutti i personaggi (oggi c'è quella dinosauri),
il LoRA è allenato su Kaggle e i keyframe promossi dal gate vengono
animati dai nodi Wan. Finché un episodio non mostra frame sopra 60/100
in movimento, il benchmark non è raggiunto e va detto così.
