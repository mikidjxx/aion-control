# Scheda video virtuale AION

Mirko ha chiesto: «amplia le capacità, magari gli serve una sorta di scheda
video, non so come ma mettigliela». Questa è la risposta onesta e il layer
implementato in `studio/vgpu_25d.py`, integrato in `studio/film_25d.py`.

## Cosa NON è

- **Non è una GPU fisica.** Su questa macchina non c'è nessuna scheda video:
  niente NVIDIA (`nvidia-smi` assente), niente `/dev/dri`, niente VAAPI.
  Nessun software può crearne una: i core sono 4 e la RAM è ~8 GB, spesso
  quasi piena.
- **Non è OpenGL/Vulkan software.** Mesa è presente con i driver DRI
  `swrast` (llvmpipe) e `libGL`, ma mancano EGL/OSMesa e PyOpenGL: da Python
  non è utilizzabile senza installazioni pesanti, e per il disegno 2D
  PIL/numpy sarebbe comunque più lento. SwiftShader (Vulkan software) è
  assente. Il rilevamento lo riporta, non lo finge.
- **ffmpeg elenca encoder hardware che non esistono qui** (`h264_nvenc`,
  `h264_vaapi`, `h264_qsv`): elencato non vuol dire vivo. Il layer sceglie
  un encoder hardware solo se il device esiste davvero (e con `--probe` lo
  prova con un encode reale), altrimenti ripiega su `libx264` CPU.

## Cosa è: gli equivalenti reali che girano qui

1. **Tile paralleli sui core** — compositing e operazioni numpy divisi in
   strisce orizzontali eseguite in thread (numpy rilascia il GIL).
2. **Cache con budget in byte (LRU)** — layer primo piano sfocato, overlay
   vignetta+grana, gradienti, folla; statistiche hit/miss/eviction.
3. **Rendering incrementale** — `LayerStack` ricompone solo dal primo
   strato cambiato in su; `changed_tiles` individua i tile diversi tra
   frame per QA/preview.
4. **Scaling di risoluzione** — `--quality draft` disegna a metà risoluzione
   (bozze/storyboard), `standard` pieno, `premium` supersampling 1.5× solo
   su primi piani/insert/titoli, dove si vede.
5. **Percorsi SIMD numpy** — grading via LUT identica alla formula float
   originale (stessi byte), alpha-composite vettorializzato in uint16,
   particelle vettorializzate.
6. **Render-farm a segmenti** — episodio diviso in segmenti paralleli,
   manifesto `queue-*.json` con hash: ripresa dopo interruzione senza
   rifare i segmenti pronti, `--regen-segments 1,3` rigenera solo quelli,
   progresso nel contratto monitor live (`progress_25d`, POST
   `/api/engine-live` con token solo da variabile ambiente
   `AION_ENGINE_TOKEN`).
7. **Worker adattivi** — `--workers 0` sceglie da core e RAM disponibile,
   per non destabilizzare la macchina; thread x264 limitati per chunk per
   non sovraccaricare i core quando i worker sono paralleli.

### Tre colli di bottiglia trovati e corretti (profilo 720×1280)

- `_rr` (rettangoli arrotondati) si chiamava **ricorsivamente** ~1000 volte
  fino a `RecursionError`, poi disegnava un rettangolo piatto: ~0,15 s/frame
  (~23% del render) e angoli non arrotondati. Ora chiama
  `rounded_rectangle` vero: più veloce e più bello.
- Primo piano DOF: blur gaussiano a pieno frame ogni frame, ~0,20 s/frame
  (~30%). Ora disegno+blur a metà risoluzione con cache quantizzata sulla
  camera (il bordo è già morbido).
- `_finish`: tre passaggi float32 a pieno frame + due composite + resize
  grana. Ora LUT in C + un solo overlay vignetta/grana in cache, pixel
  identici a parità di input.

## Comandi

```bash
python3 studio/vgpu_25d.py --gpu-status          # capacità reali, italiano
python3 studio/vgpu_25d.py --gpu-status --json   # stessa cosa in JSON
python3 studio/film_25d.py --gpu-status          # idem dal motore film
python3 studio/film_25d.py --duration 36 --workers 0 --quality standard
python3 studio/film_25d.py --quality draft       # bozza veloce
python3 studio/film_25d.py --quality premium     # supersampling primi piani
python3 studio/film_25d.py --regen-segments 1,3  # rigenera solo quei segmenti
python3 studio/vgpu_25d.py --benchmark --frames 12 --json-out bench.json
python3 studio/vgpu_25d.py --export-package pacchetto-gpu/
python3 studio/vgpu_25d.py --software-bridges   # running vs contratto + gate RAM
python3 studio/vgpu_25d.py --render-budget --duration 36
python3 studio/vgpu_25d.py --storage DIR / --cleanup DIR [--apply]
python3 studio/film_25d.py --smooth             # minterpolate opt-in (pesante)
```

## GPU esterne: solo manuali, zero spesa (regola permanente)

- **Hugging Face ZeroGPU / Wan 2.2** — `--export-package DIR` prepara per
  ogni shot prompt, negative prompt, frame iniziale/finale/centrale e
  parametri Wan; Mirko (o la combo Muse) genera a mano le clip
  `shot-XX.mp4`, poi `film_25d.py --composite DIR` le ricompone con audio e
  didascalie del motore; gli shot mancanti usano il render procedurale.
  Nessuna chiamata automatica, nessuna chiave nuova. I prototipi
  `integrations/zerogpu` restano spenti finché non verificati.
- **Modal GPU** — bloccata: l'account non ha un metodo di pagamento e non
  va aggiunto (sopra il credito gratuito addebiterebbe). Modal resta CPU
  come già configurato (`docs/studio-modal.md`).
- **Cloudflare Workers AI** — nessun modello video configurato;
  `AION_AI_ENABLED=false`. Al massimo keyframe immagine se Mirko lo
  riattiva a mano: non è una GPU per il render video.

## Cosa sbloccherebbe una GPU vera

- Una macchina con GPU NVIDIA/Intel/AMD: il rilevamento la vedrebbe da
  solo e l'encode passerebbe a NVENC/VAAPI/QSV senza cambiare codice
  (il disegno 2D resterebbe CPU, ma l'encode smetterebbe di rubare core).
- Le combo manuali sopra (HF ZeroGPU Wan 2.2 / Muse) per gli shot che
  devono sembrare video IA vero: il motore prepara e ricompone.
- Più RAM/core su questa VM: worker paralleli veri senza prudenza.

## Benchmark (misurato 2026-12-31, integrato su main b6c48bf)

Campione identico prima/dopo: 720×1280, episodio 36 s seed 7, frame di
battaglia da t=10 s, 24 frame, solo disegno, 1 processo, riscaldamento
cache 1 frame. Misure **interlacciate** prima/dopo (5 coppie) mentre la
coda lavori renderizzava in parallelo sulla stessa VM (4 core, RAM
disponibile oscillante ~150–730 MB): i valori assoluti variano col carico,
il confronto appaiato è quello onesto.

- **Prima** (b6c48bf): fps per run 2,82 / 5,30 / 6,35 / 6,25 / 3,60 →
  mediana **5,30 fps**.
- **Dopo** (standard): 8,93 / 13,28 / 14,05 / 12,07 / 7,06 →
  mediana **12,07 fps**. Rapporti appaiati: 3,17 / 2,50 / 2,21 / 1,93 /
  1,96 → mediana **2,21×**.
- **Draft** (metà risoluzione, uscita 720×1280): 17,73 e 11,92 fps contro
  7,90 e 5,09 standard nelle stesse coppie (~2,3×), RSS 72 MB contro 109.
- **Premium** sullo stesso frame (primo piano, supersampling 1,5×):
  2,11 fps, RSS 179 MB: è il profilo qualità, non velocità.
- **2 worker** (24 frame divisi): prima 2,94 fps, dopo 8,32 fps (singola
  misura sotto carico, indicativa).
- **Encode** 24 frame 720×1280 libx264 threads=2: 0,82–0,91 s; con finish
  premium ffmpeg (unsharp 3×3 + vibrance + eq): 1,69–2,01 s.
- **Video campione** attraverso il percorso vGPU: 8 s, 720×1280, 24 fps,
  192 frame, standard, 2 worker, 4 segmenti, render 41,7 s sotto carico
  coda, encoder libx264 CPU, QA segmenti media ~95/100.
- Baseline storica pre-layer (misura precedente, carico diverso): 2,0 fps.

Dettaglio completo in `aion-vgpu-benchmark.json/.md` (your_files).

## Software libero: cosa gira davvero vs contratto

`python3 studio/vgpu_25d.py --software-bridges` riporta lo stato reale
con gate di RAM libera per le installazioni pesanti (mai destabilizzare
la VM mentre la coda lavora; RAM disponibile misurata ~150–730 MB):

- **Running**: ffmpeg 9.1 (encode segmenti, finish premium
  unsharp/vibrance/eq, `minterpolate` opt-in `--smooth` 24→48 fps:
  misurato 6,17 s per 1 s a 360×640 contro 0,32 s senza — pesante, solo
  su richiesta), Pillow 10.2 + numpy 1.26 (disegno, LUT, tile/cache).
- **Presente ma fuori dal percorso caldo**: scipy 1.11 (blur gaussiano
  ndimage misurato 50,7 ms contro 19,4 ms PIL a metà risoluzione).
- **Contratto, non installati** (adapter in `software_studio_25d.py`,
  gate RAM non raggiunto): OpenCV headless (~90 MB, gate 1200 MB liberi;
  `photoshop_25d` lo usa da solo se presente), ImageMagick (gate 800),
  Blender (~600 MB, gate 3000; Eevee vuole OpenGL/GPU, Cycles CPU lento).
- **Mesa llvmpipe**: driver DRI software presente, mancano EGL/OSMesa e
  PyOpenGL → non usabile da Python; SwiftShader assente. Non finti.

Tile numpy a pieno frame misurato più lento del composite PIL in C
(25,0 ms contro 13,6 ms a 720×1280): il tile resta per operazioni numpy
e segmenti paralleli, il composite caldo resta PIL. Detto chiaro nel
rack status.

## QA, budget, storage (dashboard dati)

- **QA per segmento** (`vgpu.segment_qa`): un frame centrale per segmento
  via ffmpeg, metriche numpy (luminanza, contrasto, saturazione, nero/
  bruciato, nitidezza) e score euristico 0–100; `qa-<key>.json` con
  storico e trend, media/trend nel monitor live (pannello Scheda video
  virtuale). Non è un giudizio estetico.
- **Budget render** (`vgpu.render_budget`, CLI `--render-budget`): stima
  secondi da fps misurati, avvisi RAM/worker/premium/smooth/disco;
  riportati nel log live e nel risultato di `render_film`.
- **Storage/cache** (`vgpu.storage_budget`, `cleanup_intermediates`,
  CLI `--storage/--cleanup [--apply]`): uso per gruppi, budget MB,
  pulizia sicura solo `prog-/prev-/tmp` (segmenti conservati per la
  ripresa), dry-run di default. `render_film` pulisce gli intermedi a
  fine render riuscito.

## Monitor live / rack

`progress_25d` porta il campo `vgpu` (rack_status: backend, gpu_reale,
encoder, worker, quality, cache, QA media/trend, verdetto italiano);
`src/control-panel.mjs` lo normalizza in `validateEngineLive`; la pagina
Motore live mostra il pannello «Scheda video virtuale» dichiarando
«Nessuna GPU fisica: software-GPU su CPU» quando è così.
`studio_rack_25d.VirtualGPU` delega a vgpu_25d e ne espone lo stato.
