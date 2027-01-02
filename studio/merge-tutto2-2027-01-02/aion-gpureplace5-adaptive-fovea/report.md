# GPUReplace5 — SAFR: Semantic Adaptive Foveated Rendering (CPU, zero GPU)

## Idea
Una GPU raster campiona quasi tutto allo stesso modo. In un cartoon la
qualita' percepita la decidono bordi, occhi, dente oro, mani, criniera e VFX;
cielo e superfici piatte sono gia' esatti con pochi sample. SAFR spende il
budget dove l'errore sarebbe visibile, in **64 strati** di precisione
(idea di Mirko: 64, non 7):

1. **2 sample stratificati ovunque** — catturano feature sub-pixel
   (stelle, pubblico, braci) che un singolo sample centrale perde.
2. **Stima errore locale** — differenza tra i 2 sample + gradiente vicini,
   dilatata 3x3, pesata semanticamente (facce/mani/morso valgono di piu').
3. **Allocazione a resto maggiore** — sample extra proporzionali a
   incertezza^1.25, cap 62 extra (64 totali), budget medio esatto.
4. **Offset Halton 2/3** — i primi k punti coprono gia' bene il pixel.

## Misure (scena SDF originale arena, 180x320, ground truth 64 spp)
| Metodo | Budget | PSNR | MAE bordi |
|---|---|---|---|
| Uniforme stile GPU ingenuo | 4 spp | 34.44 dB | 0.02495 |
| **SAFR** | **media 4.0 spp esatti** | **35.80 dB** | **0.02175** |
| Uniforme | 16 spp | 41.79 dB | 0.00954 |

- **+1.36 dB a pari budget** = efficienza sample effettiva circa **1.29x**
  (dalla pendenza PSNR/spp misurata), errore bordi **-12.8%**.
- 63.6% dei pixel resta a 2 sample; 20 strati usati su 64 disponibili
  in questo frame (il cap serve ai picchi: morso, occhio, criniera).
- Metriche frame SAFR: saturazione 0.571, dettaglio 0.066, contrasto 0.147
  (benchmark Mecha Cat 0.337 / 0.0562 / 0.155 — dettaglio sopra, contrasto sotto).
- Audio proof normalizzato **-14.0 LUFS** (pyloudnorm).
- Tempi VM contesa non confrontabili al centesimo: SAFR 3.97s vs uniforme
  16 spp 14.3s sullo stesso run.

## Iterazioni oneste (gate FAIL corretti)
1. Allocazione sqrt dispersa: PSNR pari all'uniforme, nessuno strato alto.
2. Concentrazione cubica: 91% pixel a 1 sample, PSNR **-4.42 dB** — le
   feature sub-pixel non campionate sono invisibili alla stima errore.
3. Offset stratificati in ordine sbagliato (colonna sinistra): -7.75 dB.
4. Formula finale (2 base + incertezza^1.25 + Halton): **gate PASS**.

## Perche' puo' battere la GPU (combinato, non da solo)
SAFR da solo vale ~1.29x di efficienza sample. Il salto "atomico" senza GPU
viene dalla **moltiplicazione** con le invenzioni gia' provate in AION:
TileReuse/DeltaTile (pixel riusati), LightVault (luci bakeate 20.7x),
Temporal Vault (sample riciclati 16x), Cache Pattern (hit 98.6%),
SwarmRender (nodi gratuiti). SAFR e' lo strato che decide **dove** spendere
i pochi sample rimasti: facce e bordi a qualita' 64 spp, fondo quasi gratis.
Risultato migliore della GPU ingenua a pari costo, perche' la GPU non sa
cosa sta guardando Mirko; il motore AION si'.

## Gap onesto
Proof schematica 2.5D SDF, personaggi stilizzati: monitor film-3D resta FAIL
su sculpt/acting. SAFR migliora l'efficienza di campionamento, non inventa
geometria. Prossimo passo: allocazione da ID-map/depth Godot-Blender (bordi
esatti da geometria, non stimati), riuso temporale della mappa strati,
applicazione su plate arena v008 + sculpt/strand.

## File
- `adaptive_fovea.py` modulo riusabile + proof
- `prima-dopo-adaptive-fovea.png` uniforme | SAFR | ground truth | mappa strati
- `proof-adaptive-fovea-1s.mp4` 540x960 24fps (18 nativi 12fps, duplicazione
  dichiarata, upscale dichiarato) con audio -14 LUFS
- `gate.json` misure complete

Zero spend, nessuna carta, nessun merge (in attesa approvazione Mirko).
Nel merge raggruppato: script + gate + report, proof fuori repo.
