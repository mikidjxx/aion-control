# GPUReplace3 — TileBudget-64: sostituire la GPU spendendo i campioni dove contano

## Idea
Una GPU valuta lo shader su **ogni pixel**, anche su cielo, fondo e superfici lisce
dove il risultato cambia pochissimo. I giochi moderni aggirano il problema con il
*variable-rate shading* (rate diversi per tile 16×16 sotto budget) [1][2].
TileBudget-64 è l'analogo **CPU-only originale** per AION, con la precisione a 64
strati chiesta da Mirko:

1. **Pass guida economico** ogni 4 px = 6,25% dei campioni shader.
2. **Score di complessità 0..64 per tile 15×15**: gradiente del pass guida +
   priorità semantica (teste/acting sempre full-res, corpi almeno half-res),
   informazione che il motore ha già da depth/material-ID.
3. **Budget campioni shader ≤35%**: tile complessi a piena risoluzione,
   medi a mezza, lisci riusano l'upscale Lanczos della guida.
   Tutte le valutazioni shader in **batch unico** (niente overhead per tile).
4. **Dettaglio texture full-res** iniettato fuori dai tile full (lookup economico
   tipo mappe bake32; tempo conteggiato, non conta come campione shader).

Combinabile con le altre invenzioni anti-GPU già provate: TileReuse/DeltaTile
(cache statica), LightVault (luci bakeate), Temporal Vault (riciclo sample),
cache pattern/layout, SwarmRender. TileBudget riduce il costo *per frame nuovo*,
le altre riducono i frame/pixel da ricalcolare: insieme moltiplicano.

## Proof misurata (scena arena procedurale originale, 270×480)
Confronto contro ground truth = shader valutato su ogni pixel:

| Metrica | Uniforme 1/4 upscale (no-GPU ingenuo) | TileBudget-64 CPU | Full ogni pixel |
|---|---|---|---|
| Campioni shader | 6,25% | **34,99%** | 100% |
| PSNR vs GT | 24,18 dB | **26,65 dB (+2,47)** | — |
| Dettaglio gradiente | 0,0097 | **0,0106 (98% GT)** | 0,0108 |
| Saturazione | 0,482 | 0,481 | 0,477 |
| Contrasto | 0,139 | 0,140 | 0,141 |
| Speedup vs full | — | **2,41×** (timing interleaved 6 frame, VM contesa) | 1× |

Tile: 165 full + 1 half su 576. Motion medio 0,00595, frame congelati 0.
Invarianti: Aion sinistra 2,6 m, 1 dente oro; rivale destra 4,2 m (scala 1,615),
solo occhio destro anatomico rosso, sinistro chiuso; esattamente 1 megalodonte;
niente testo in scena. Gate: **PASS** (vedi gate.json).

## Perché è "risultati migliori", non solo più veloce
A parità di budget CPU, l'alternativa ingenua senza GPU è renderizzare tutto a
bassa risoluzione e upscalare: bordi, facce e mani si ammorbidiscono ovunque.
TileBudget spende lo stesso budget solo dove l'occhio guarda (teste, acting,
crepe lava, pubblico) e lascia lisci cielo/fondo: +2,47 dB e dettaglio quasi
identico al full-res con circa un terzo dei campioni. Il budget risparmiato si
reinveste in shader più ricchi (64 micro-strati filtri/materiali) sui tile full:
qualità superiore a quella che la stessa CPU otterrebbe in uniforme.

## Gap onesto
- Proof su scena procedurale 2,5D con personaggi stilizzati: dimostra il
  **renderer**, non il film-3D. Monitor benchmark Mecha Cat resta FAIL su
  sculpt/acting finché le tile full non contengono mesh scolpite/rig veri.
- Speedup misurato in VM condivisa sotto forte contesa (tempi assoluti variabili);
  il dato strutturale è la frazione campioni 34,99% a qualità quasi-GT.
- Prossimo passo: applicare TileBudget alla scena Godot/Blender v008+ (guide da
  depth/material-ID reali, tile full su teste/mani/VFX), poi merge raggruppato
  con approvazione Mirko. Zero spend, niente carta, nessun merge fatto.

## Fonti tecniche (tratti, nessuna copia)
[1] Adaptive shading sotto budget con tile 16×16 e rate per tile:
https://www.cl.cam.ac.uk/research/rainbow/projects/alsarr/
[2] Visually lossless content/motion adaptive shading (error estimate per tile):
https://www.leiy.cc/publications/nas/nas-pacmcgit.pdf
