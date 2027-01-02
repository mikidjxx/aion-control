# MotoreMigliore7 — far funzionare al meglio il motore AION

Zero spend, nessuna GPU, nessuna carta, nessun merge (merge raggruppato con approvazione Mirko).

## Diagnosi
Il motore non manca di tool: manca di **fusione**. Ogni agente/tool fa pass
full-frame separati sullo stesso frame (white balance, curva 64 micro-strati,
saturazione, split-tone, dettaglio, bloom, vignetta), riallocando buffer
float e ricalcolando lo sfondo statico a ogni frame. Con VM 4 core e load
arrivato a ~32, il collo di bottiglia è questo lavoro ripetuto — più i render
pesanti lanciati in parallelo che contendono CPU/RAM fino a OOM.

## Soluzione: Motore Fuso + Router di Budget
1. **Fusione puntuale** — white balance + curva 64 micro-strati compilati una
   volta in LUT 256 per canale (stessa precisione 64 strati, costo ~zero);
   saturazione + split-tone fusi nella stessa passata aritmetica.
2. **Cache plate statica** — cielo/vulcano/tribune/fossato/piattaforma
   processati una volta e riusati; per frame si ricalcola solo la ROI
   dinamica (personaggi/VFX/pinna, 53,1% del frame in proof, con pad per
   il dettaglio ai bordi).
3. **Router adattivo** — in base a load/RAM: `sopravvivenza` (load > 2×core
   o RAM < 700MB: 1 render alla volta, sfondo cache congelata, ROI solo
   volti/mani/VFX), `bilanciato` (2 paralleli, ROI personaggi),
   `hero` (PC Mirko: full-frame, dettaglio target 0,056 benchmark).
   Si degrada prima lo sfondo, mai volti/mani. L'agente indipendente AION
   decide il modo, il Motore Fuso lo esegue: si aggancia a TileReuse,
   LightVault, Temporal Vault e cache pattern già provati.
4. **Gate fail-closed** — speedup, PSNR vs baseline, allocazioni, frozen:
   se non passa, bocciato con asse debole nominato.

## Misure (24 frame 270×480, mediana 3 run interleaved, CPU time)
- Baseline frammentata: 1,205s → Motore Fuso: 0,253s = **speedup 4,76×**
- Qualità vs baseline: **PSNR 52,28 dB, MAE 0,025/255** (diff ×12 quasi nera:
  stessa trasformazione visiva, cambia solo come si calcola)
- Allocazioni: 29,55 → 5,81 MB/frame = **−80,3%** (meno pressione RAM/GC)
- Saturazione 0,744, contrasto 0,141, motion 2,829, **0 frame congelati**
- Video proof 540×960, 12fps nativi, 2,0s, upscale dichiarato (ffprobe ok)
- Invarianti: Aion sx 1 dente oro, rivale dx scala 1,615 solo occhio destro
  rosso, 1 megalodonte, niente testo in scena

## Gap onesto
Proof architettura su scena stilizzata: dettaglio gradiente 0,0172 contro
benchmark Mecha Cat 0,0562 — monitor semantico film-3D resta FAIL, il
Motore Fuso non crea sculpt/acting. Speedup misurato contro la pipeline
CPU frammentata, non contro GPU vera; da rimisurare su plate Godot/Blender
v008 con ROI da maschere id-map (ROI reale volti/mani molto più piccola del
53% qui, quindi guadagno atteso maggiore). Prossimo passo: agganciare LUT
fusa + cache plate + router alla coda dell'agente indipendente e alla scena
vera, nel merge raggruppato con approvazione Mirko (modulo + gate + report;
PNG/MP4 fuori repo).
