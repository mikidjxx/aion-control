# Campo GPU Extra2 — Temporal Sample Vault (sostituto GPU inventato in AION)

## Invenzione
Invece di pagare 16 sample/pixel a ogni frame (lavoro da GPU), AION renderizza
**1 spp/frame** e **ricicla i sample dei frame precedenti**, riproiettati con i
motion vector analitici che il motore già conosce (camera/rig Godot-Blender).
Tre pezzi originali:
1. **Mappa età-storia per pixel**: alpha = 1/(età+1). Pixel appena esposto dal
   pan alpha=1, poi 1/2, 1/3… (senza questa mappa la banda di disocclusione
   restava rumorosa: RMSE colonna 0,166 contro 0,036 interno, misurato).
2. **Storia corta sul soggetto** (maschera soft, alpha ≥ 0,18, età cap 5):
   niente ghosting su Aion/rivale in movimento.
3. **Warmup dichiarato** 12 frame: flicker misurato a regime.

## Misure (24 frame 270×480, pan reale 2px/frame, frame AION reale)
| Metodo | PSNR | RMSE | Flicker | Tempo |
|---|---|---|---|---|
| 1 spp | 15,63 dB | 0,1654 | 0,1998 | 1,12 s |
| naive 16 spp ("GPU") | 27,07 dB | 0,0443 | 0,0814 | 33,48 s |
| **Vault 1 spp + riciclo** | **26,80 dB** | **0,0457** | **0,0838** | **2,40 s** |

- Qualità a **−0,27 dB** dal naive 16 spp pagando **1/16 dei sample** (riduzione
  sample esatta 16×; speedup wall misurato 13,96× in questo run, varianza alta
  per VM condivisa: osservati 3,95–20,84× tra run, il dato affidabile è 16× sample).
- Flicker in eccesso ridotto **−76,9%** vs 1 spp.
- Saturazione 0,488 (benchmark Mecha Cat 0,337), contrasto 0,177 (0,155),
  dettaglio 0,0442 contro 0,056 benchmark: **sotto benchmark, dichiarato**.
- Gate **PASS** 5/5 (vedi gate.json). Iterazioni: primo gate FAIL
  (PSNR −1,9 dB, flicker −64%) corretto con mappa età-storia + maschera soft.

## Gap onesto
Rumore 1-spp simulato su frame reale (proxy del costo sample, che in Cycles
domina); accumulo/warp/mappa età sono reali e misurati. Il modulo toglie
rumore e flicker a costo CPU quasi nullo, **non crea sculpt/acting**: monitor
film-3D resta FAIL finché geometria non sale. Prossimo passo: agganciare a
motion pass Godot/Blender (AOV vettori) su arena v008, reset storia ai tagli,
merge raggruppato con approvazione Mirko. Zero spend, niente carta.
