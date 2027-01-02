# GPUAlt5 — AION LightVault: precompute luci/ombre che sostituisce GPU

Zero spend, nessun merge, CPU leggera. Sistema originale per il motore AION:
invece di ricalcolare luci e ombre a ogni frame (il lavoro tipico GPU),
si bakea una volta per shot e a runtime si compone quasi gratis.

## Come funziona

1. **Scomposizione in layer di luce** bakeati a 1/2 risoluzione e quantizzati
   uint8: KEY + ombre morbide statiche, LAVA (16 luci puntiformi perimetrali),
   AMBIENT + AO. Lo statico viene fuso in un'unica immagine già illuminata.
2. **Flicker lava / ruggito oro / occhio rosso = modulazione scalare** del solo
   layer delta-lava: `img = static_baked + lava_delta * (flicker - 1)`.
   Nessun ricalcolo delle 16 luci per frame.
3. **Personaggi dinamici**: sprite pre-shaded con lighting completo una volta
   per posa-chiave (cache per posa), runtime = shift + paste con alpha.
   In 3D: stessa idea con irradiance probe dalla lightmap + rim LUT.
4. **Ombre dinamiche**: patch blob-shadow gaussiane precalcolate applicate
   solo nel bbox locale ai piedi, spostate col bob. Niente shadow ray/map.
5. **Invalidazione (dirty-tile)**: si ri-bakea solo se cambia camera oltre
   soglia, geometria statica o colore key; cambi di intensità/colore lava e
   poteri sono scalari sui layer, mai re-bake.

## Proof misurata (stessa scena arena 540×960, 12 frame campione)

Riferimento = lighting completo per-pixel ogni frame (16 luci lava + ombre
morbide analitiche + ombra terra analitica + lighting personaggi completo).
LightVault = bake una volta + composite.

| Metrica | Riferimento | LightVault |
|---|---|---|
| Tempo/frame (mediana, VM sotto contesa parallela) | 2500,5 ms | 120,8 ms |
| **Speedup runtime** | — | **20,7×** |
| Bake una tantum | — | 2,72 s |
| Costo totale corto 240 frame vs riferimento | 100% | **5,3%** |
| Errore vs riferimento | — | MAE 4,13/255, PSNR 29,8 dB |
| Memoria layer | — | 3,11 MB uint8 |
| Luci puntiformi ricalcolate/frame | 16 | **0** |

Gate PASS: speedup ≥8×, MAE ≤8, PSNR ≥26 dB, bake ammortizzato <25%,
memoria <8 MB. Primo tentativo onesto FAIL (speedup 4,6×, MAE 19,6) corretto
iterando: statico fuso in immagine bakeata, sprite pre-shaded, blob a patch,
quantizzazione uint8.

## Integrazione nel motore

- Per ogni shot: bake layer dal render Godot/Blender esistente (beauty senza
  personaggi + layer lava/ambient da pass separati), cache su disco per hash
  scena+camera; i 240 frame del corto riusano lo stesso bake.
- Pose-chiave personaggi (idle/ruggito/morso/vittoria) pre-shaded una volta,
  interpolazione tra pose con RIFE già installato.
- Sul PC di Mirko (WebGPU) gli stessi layer diventano texture: il composite
  è 1 madd + paste, gira su qualunque GPU integrata.
- Camera in movimento: bake per keyframe camera + crossfade layer, oppure
  layer separati per profondità (parallasse già specificata in ciclo 2).

## Gap onesto

Proof schematica 2,5D: personaggi primitivi, niente acting/sculpt/shell fur,
pinna megalodonte coperta dalla piattaforma in questo frame. Il salto è
nell'architettura di calcolo (20,7× misurato, errore basso), non nella
qualità visiva: monitor benchmark film-3D resta FAIL finché sculpt/acting/
hero non arrivano. Tempi assoluti gonfiati dalla contesa CPU parallela in VM;
il rapporto speedup è la misura valida.
