# Potenza del motore — il "rack virtuale" di AION-STUDIO

> Richiesta di Mirko: *«Aumenta anche la potenza dei motori, integra altri
> tipo schede video e tutto quello che serve a rafforzare il nostro motore».*
> Questo documento spiega cosa è stato integrato, cosa è reale e cosa no.

## La verità sull'hardware (prima di tutto)

Nella VM dove gira Muse **non esiste una scheda video fisica**: niente
`/dev/dri`, niente NVIDIA/Intel/Apple GPU, ~4 core CPU e ~8 GB di RAM
(spesso quasi pieni quando più render girano insieme). Nessun software può
inventare una GPU che non c'è, e chi promette il contrario vende fumo.

Quello che si può fare — ed è ciò che fanno i veri render farm — è
**moltiplicare la potenza reale** in tre modi:

1. **Parallelizzare** il lavoro su tutti i core, senza mai andare in swap.
2. **Non rifare mai** un calcolo già fatto (cache + rendering incrementale).
3. **Spendere i pixel solo dove l'occhio li vede** (LOD, supersampling
   selettivo, profili adattivi).

In più, il motore è pronto a **riconoscere e usare una GPU vera** appena
ne incontra una (il PC di Mirko, un cloud con GPU): la detection è già nel
codice e accende l'hardware da sola, senza modifiche.

Il modulo è `studio/power_rack_25d.py` (solo libreria standard, numpy
opzionale), con test in `studio/test_power_rack_25d.py` e benchmark
ripetibile in `studio/benchmark_power.py`.

## I dieci strati del rack

### 1. Worker pool tarato su CPU + RAM
`recommend_workers()` calcola `min(core, RAM libera ÷ RAM per worker, cap
del profilo)`, lasciando sempre una riserva per sistema e ffmpeg. È la
difesa anti-swap: con RAM stretta, 4 processi da 500 MB non sono "più
potenza", sono swap e un render più lento del seriale. Distingue i pool
di **thread** (numpy/ffmpeg, RAM condivisa nel processo, ~¼ del costo)
dai pool di **processi** (Python puro CPU-bound, isolamento pieno).
Sulla VM scarica consiglia 4 thread / 3 processi per il profilo standard;
sotto contesa (altri render in corso, poche centinaia di MB liberi)
scende da solo fino a 1: è una protezione, non un limite del motore.

### 2. Tile paralleli
`tile_plan(1080, 1920)` taglia il frame in piastrelle ~256 px (5×8=40):
abbastanza piccole da bilanciare 4 worker anche se una zona è più pesante
(esplosione) e un'altra è vuota (cielo), abbastanza grandi da non pagare
overhead. È lo stesso principio dei tile di Blender Cycles.

### 3. Cache frame/asset (hash, LRU RAM + disco)
`FrameCache` chiave = hash SHA-256 del contenuto esatto (scena + parametri).
Due livelli: LRU in RAM con tetto in MB, e disco persistente con eviction
LRU per data d'uso. Sfondi dell'arena, character sheet, frame identici tra
un episodio e l'altro: **renderizzati una volta, riusati per sempre**.
Dopo una piccola modifica a una scena, il re-render tocca solo ciò che è
cambiato davvero. Nel benchmark, il re-run da cache è ~3 ordini di
grandezza più veloce del render (vedi numeri sotto).

### 4. Rendering incrementale / dirty-region
`plan_incremental()` confronta gli hash per-tile tra frame precedente e
nuovo: si ridisegnano solo le piastrelle cambiate, le altre si riusano.
Nell'AION ARENA lo sfondo è sempre identico per scelta di formato: la
maggior parte dei tile è "pulita" a ogni frame, e il costo per frame
crolla. Se la griglia cambia, tutto viene ridisegnato: mai riuso a rischio
di artefatti.

### 5. Supersampling selettivo
Il 2× su tutto il frame costa 4× i pixel. `supersampling_factor()` lo
applica solo dove si vede: eroi fermi/lenti, bordi, testo. Sfondo e
particelle sempre 1× (lo sfondo arriva dalla cache), movimento veloce
1× (il motion blur copre l'aliasing gratis). Risultato premium a una
frazione del costo premium.

### 6. Percorso numpy/SIMD
La CPU della VM ha AVX2 e AVX-512 (`simd_info()` lo verifica). Le
operazioni numpy su array grandi usano SIMD e rilasciano il GIL: i thread
scalano davvero. Regole pratiche codificate nel modulo: compositing,
blur e color grade vettoriali (mai loop Python per-pixel, ~100× più
lenti); thread per numpy/ffmpeg/IO, processi solo per Python puro con
risultati piccoli da restituire (nel benchmark i processi con frame da
~1 MB da serializzare erano più lenti dei thread: misurato, non opinione).

### 7. Detection software-GL
`detect_software_gl()` trova ciò che disegna senza GPU fisica:
- **Mesa llvmpipe** (`swrast_dri.so`): OpenGL software su CPU, è ciò che
  fa girare Godot 4.8 via Xvfb.
- **SwiftShader** (`/opt/meta-chromium/libvk_swiftshader.so`): Vulkan/GL
  software, è ciò che fa girare three.js WebGL in Chromium headless.
- **libEGL**: per Blender Eevee headless (qui quella bundled con Chromium;
  Cycles resta CPU).
- Binari `godot`/`blender` da PATH o da `GODOT_BIN`/`BLENDER_BIN` (sulla
  VM stanno fuori PATH: il wrapper li dichiara, niente path hardcodati).

### 8. Detection hardware-encode con fallback CPU
`detect_hardware_encode()` distingue tre cose che spesso vengono confuse:
encoder **compilato** in ffmpeg, **device presente**, **probe reale**
riuscita (1 frame 64×64, solo su richiesta). Sulla VM ffmpeg elenca
`h264_nvenc`, `h264_qsv`, `h264_vaapi` (e varianti hevc/av1) ma **nessuno
è utilizzabile**: senza device GPU falliscono a runtime. `best_encoder()`
quindi sceglie `libx264` con preset/CRF del profilo e `+faststart`.
Sul PC di Mirko con GPU NVIDIA/Intel/AMD o su un Mac, la stessa detection
trova il device e sceglie nvenc/qsv/vaapi/videotoolbox da sola.

### 9. Profili LOD / qualità adattiva
| Profilo | Risoluzione | fps | SSAA | Effetti | Encoder | Uso |
|---|---|---|---|---|---|---|
| `bozza` | 540×960 | 24 | 1× | low | veryfast CRF26 | regia, iterazioni rapide |
| `standard` | 1080×1920 | 30 | 1× | medium | fast CRF20 | pubblicazione normale |
| `premium` | 1080×1920 | 30 | 2× selettivo | high | medium CRF17 | massima qualità |
| `fluido60` | 1080×1920 | 60 | 1× | medium | veryfast CRF20 | fluidità 60 fps |

`adapt_profile()` è il cambio automatico: se il render misurato scende
sotto il 70% del ritmo target si scende di un gradino (`fluido60` →
`standard`), se avanza potenza oltre 1.6× si sale. Mai sotto `bozza`.

### 10. Profiling + coda render-farm con resume
`Profiler` cronometra gli stadi e indica il collo di bottiglia con la
quota percentuale (legge di Amdahl: ottimizza solo il primo stadio).
`RenderFarmQueue` spezza un episodio in segmenti (default 60 frame) con
stato **JSONL append-only**: `claim` / `complete` / `fail` con retry, e
`resume()` che dopo un crash riporta in coda i segmenti rimasti "claimed"
da un worker morto mentre i completati restano completati. Un crash a
metà scrittura perde al massimo l'ultimo evento. È la stessa forma che
serve per distribuire i segmenti su più macchine: la coda non sa né le
importa se il worker è un thread, il PC di Mirko o un cloud.

## Benchmark misurato su questa VM

Scena sintetica deterministica 768×432, 40 frame (warp sin/cos a 5
iterazioni + 3 passaggi di blur per frame: lavoro per-pixel compute-bound,
rappresentativo di compositing/effetti). Stessa scena, tre modi: seriale,
worker pool thread, re-run da cache. Round alternati seriale/pool per
appaiare le misure (la VM è condivisa con altri render: i tempi assoluti
oscillano, il rapporto appaiato è la stima onesta). Pixel del pool
verificati identici al seriale. Riproducibile con
`python3 studio/benchmark_power.py` (<1 minuto).

Misura del 2026-12-31 su questa VM (4 vCPU, 7997 MB RAM totali, 1583 MB
liberi all'avvio del benchmark, **altri render in corso in parallelo**
sulla stessa macchina — load average arrivato oltre 10 durante le prove):

| Modo | Tempo migliore | Round (s) | Render fps |
|---|---|---|---|
| Seriale | 2.797 s | 5.227 / 8.596 / 2.987 / 2.797 / 4.014 | 14.30 |
| Worker pool (4 thread) | 2.671 s | 3.173 / 3.826 / 2.813 / 2.671 / 3.820 | 14.98 |
| Re-run da cache | 0.0004 s | — | ~92134 equiv. |

- Speedup pool: **1.05×** minimo-contro-minimo, **1.06×** mediana dei
  rapporti appaiati per round (round singoli fino a **1.65×** e **2.25×**
  quando il seriale pagava la contesa e il pool no). Sotto questa contesa
  il tetto reale è la CPU condivisa, non il codice: a VM scarica lo stesso
  pool ha più core effettivi da usare. Il benchmark è ripetibile per
  rimisurare a macchina libera o sul PC.
- Speedup cache: **~6442×** sul seriale (40/40 hit, 37.97 MB in RAM):
  il re-render di contenuto invariato è praticamente gratuito.
- RAM di picco del processo benchmark: **276.8 MB**.
- Taratura al momento della misura: 4 worker thread / 3 worker processo
  consigliati; in momenti di contesa RAM (288 MB liberi osservati) la
  policy scendeva da sola a 1 worker per non andare in swap.

Lettura onesta dei numeri: il pool thread su 4 core condivisi e contesi
dà un guadagno reale ma non 4× (banda di memoria e vicini di VM contano);
la cache è il moltiplicatore vero per il lavoro iterativo, ed è il motivo
per cui cache + incrementale valgono più di qualsiasi "scheda video
virtuale" su questa macchina. Il precedente stack vGPU (tile paralleli +
cache + incrementale) aveva già misurato 2.21× sul suo carico: questo
rack lo generalizza, lo tara sulla RAM e lo rende riutilizzabile da
tutti i motori (Python, Godot, three.js, Blender, ffmpeg).

## Detection rilevata su questa VM

- CPU: 4 vCPU (affinità 4, quota cgroup non esposta), SIMD **AVX, AVX2,
  AVX-512F, FMA, SSE4.2**; numpy 1.26.4, Python 3.12.3.
- RAM: 7997 MB totali; liberi osservati tra ~100 MB e ~1.6 GB a seconda
  dei render paralleli: è il vincolo vero, ed è per questo che la taratura
  dei worker è RAM-aware.
- GPU fisica: **assente** (niente `/dev/dri`, niente `nvidia-smi`).
- Software-GL: Mesa llvmpipe presente
  (`/usr/lib/x86_64-linux-gnu/dri/swrast_dri.so`), SwiftShader presente
  (`/opt/meta-chromium/libvk_swiftshader.so`), libEGL presente
  (`/opt/meta-chromium/libEGL.so`), `libGL.so.1`, `xvfb-run` presente.
  `godot`/`blender` non sono in PATH in questa shell (vanno dichiarati con
  `GODOT_BIN`/`BLENDER_BIN` dal wrapper).
- Encode: ffmpeg presente; encoder hardware **compilati ma non
  utilizzabili** (`av1_nvenc`, `h264_nvenc`, `hevc_nvenc`, `h264_qsv`,
  `hevc_qsv`, `h264_vaapi`, `hevc_vaapi` — device assente per tutti);
  utilizzabili: nessuno hardware, fallback CPU `libx264`/`libx265`.
  `best_encoder(standard)` → `libx264 -preset fast -crf 20`.

## Come la potenza abilita 60 fps, risoluzione ed effetti

- **60 fps (`fluido60`)**: il doppio dei frame non si paga con il doppio
  del lavoro. Sfondo e tile puliti arrivano da cache/incrementale, niente
  SSAA (a 60 fps l'aliasing si vede meno), tile più piccoli (192 px) per
  bilanciare i worker su frame più frequenti, encoder `veryfast`. Il costo
  marginale è concentrato sui personaggi in movimento: esattamente dove
  serve.
- **Risoluzione**: `premium` resta a 1080×1920 (il formato Shorts/Reels/
  TikTok) e spende i pixel extra solo in SSAA selettivo su eroi/testo,
  invece di renderizzare tutto a risoluzione doppia e buttare via ¾ dei
  pixel nel downscale.
- **Effetti**: il profilo dichiara il livello (`low/medium/high`) e
  `adapt_profile()` lo scala in base alla velocità misurata: particelle,
  glow e blur pieni quando la macchina li regge, ridotti automaticamente
  quando è contesa, senza mai bloccare la produzione.

## Carburante cloud gratuito: confini onesti

Zero spesa resta la regola; queste sono vie **manuali e opzionali**, mai
automazioni che consumano quote in background (coerente con la scelta di
tenere Hugging Face e simili come percorsi secondari attivati a mano).
Le quote gratuite cambiano spesso: vanno verificate al momento dell'uso,
qui non si promettono numeri.

- **Cloudflare Workers AI**: inferenza di modelli pronti (immagini, testo,
  audio) con quota gratuita giornaliera. Non è una GPU generica: non ci
  gira Godot/Blender né il nostro motore. Utile al massimo per asset
  singoli generati a mano, non come render farm.
- **Modal / servizi GPU serverless**: GPU vere a consumo, con eventuali
  crediti gratuiti mensili. Richiedono account (e spesso carta anche per
  il piano gratuito), deploy del worker e gestione delle quote: è una
  scelta manuale di Mirko, mai un'automazione silenziosa. La coda a
  segmenti è già nella forma giusta per alimentarli.
- **Hugging Face (Spaces/ZeroGPU)**: GPU condivisa con coda e quote,
  pensata per app demo interattive, non per render farm batch affidabili.
  Percorso manuale secondario, come già stabilito.
- **GitHub Actions**: runner CPU gratuiti entro minuti mensili, ma usarli
  come render farm generica viola lo spirito (e potenzialmente i termini)
  del servizio: non è una via da costruire.
- **Colab e simili**: interattivi, sessioni effimere, non automatizzabili
  in modo affidabile/lecito come farm. Al massimo esperimenti manuali.

Credenziali di qualsiasi servizio: mai in chat, solo nei secret dedicati
(Cloudflare Worker secrets / Secure Vault), come già per YouTube.

## La GPU vera: il PC di Mirko come nodo del farm

La via più potente a zero spesa è la scheda video che Mirko ha già nel
suo PC Windows. Disegno (da attivare manualmente, non ancora costruito):

1. Un piccolo worker sul PC (avvio automatico con Windows via Utilità di
   pianificazione) che reclama segmenti dalla stessa coda JSONL
   (file condiviso/sincronizzato o endpoint del pannello aion-control).
2. Sul PC, Godot/Blender girano sulla GPU vera e `best_encoder()` accende
   nvenc/qsv/vaapi da solo: encode quasi gratis, render 3D ordini di
   grandezza più veloce del llvmpipe.
3. I segmenti completati tornano con checksum; se il PC si spegne a metà,
   `resume()` rimette in coda solo i segmenti orfani e la VM continua
   da sola, più lenta ma senza perdere lavoro.

La VM resta la regia autonoma; il PC diventa l'acceleratore quando è acceso.

## Integrazione in aion-control

Pacchetto pronto per un **singolo merge**: `studio/power_rack_25d.py`,
`studio/test_power_rack_25d.py` (18 test, nessun render pesante),
`studio/benchmark_power.py`, questo documento. Nessuna dipendenza nuova,
nessuna rete, YouTube non toccato. Uso minimo dal motore:

```python
from power_rack_25d import (FrameCache, RenderFarmQueue, get_profile,
                            hash_key, parallel_map, tile_plan)

profile = get_profile("fluido60")
cache = FrameCache(max_ram_mb=profile.cache_ram_mb, disk_dir="cache/frames")
tiles = tile_plan(profile.width, profile.height, tile_size=profile.tile_size)
queue = RenderFarmQueue("render/queue.jsonl")
queue.add_range(total_frames=1800, segment_frames=60)  # 30s a 60fps
queue.resume()  # dopo un crash: i done restano done
```
