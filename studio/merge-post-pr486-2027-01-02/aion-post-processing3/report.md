# PostProcessing3 — logiche/app/software di post-processing in AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Codice originale
(solo numpy+Pillow), meccanismi generici replicati, nessun codice/asset
proprietario copiato. Registro software/licenze in `registro.json`:
Blender Compositor/Natron/darktable/G'MIC (GPL, solo processo esterno
separato), OpenColorIO (BSD-3), OpenImageIO (Apache-2.0/BSD-3), FFmpeg
(LGPL, processo esterno), three.js postprocessing e AMD FidelityFX CAS
(MIT, incorporabili con notice).

## Pipeline integrata (`post_processing3.py`)

Grafo di pass ordinati stile compositor, ognuno abilitabile con tempi
misurati per pass:

1. **Grade puntuale compilato in LUT 33³** — sRGB→luce lineare float32,
   esposizione/bilanciamento, lift/gamma/gain split-tone viola/oro,
   vibrance con qualifier ciano (freno sul ciano di Aion), tonemap ACES
   filmico, S-curve, controllo saturazione. Errore medio LUT vs diretto
   **0,00022** (precisione compilata, regola 64 strati Mirko).
2. **Dettaglio multi-scala anti-alone** — 3 scale su luminanza, maschera
   che riduce il boost dove il gradiente è già forte, tetto ratio.
3. **CAS sharpen** — sharpening adattivo al contrasto locale.
4. **Bloom multi-scala** — soglia con ginocchio morbido, piramide 4 blur.
5. **Halation** — alone caldo attorno alle alte luci.
6. **Aberrazione cromatica radiale** — shift R/B crescente ai bordi.
7. **Vignetta**; **DOF radiale** disponibile ma spento di default (senza
   depth vera sfocerebbe i personaggi ai bordi).
8. **Grana temporale** — seed diverso per frame, peso sui mezzitoni.

Blur float32 originale (3 box blur separabili integrali, niente
quantizzazione uint8 intermedia).

## Proof misurata

Base: 12 frame grezzi Grafica3D1 (SDF arena 1v1, 240×426), upscale
lanczos 540×960 dichiarato, output pingpong 24fps dichiarato, audio
esistente loudnorm misurato **−14,28 LUFS**, ffprobe 540×960/48 frame/2,0s.

| metrica | prima | dopo | benchmark Mecha Cat |
|---|---|---|---|
| saturazione | 0,2824 | **0,4810** | 0,337 |
| dettaglio gradiente | 0,0068 | **0,0263** | 0,0562 |
| contrasto | 0,1015 | **0,1781** | 0,155 |
| clipping | 0,0002 | 0,0060 | ≤0,08 |

Gate pixel Monitor **PASS**: saturazione ≥0,30, dettaglio ≥ soglia
monitor 0,025, contrasto ≥0,14, clipping ≤0,08, frozen 0.
Dettaglio **FAIL** verso 0,040 e benchmark pieno 0,0562 (47%).

Iterazione onesta: prima versione sovraesposta (encode sRGB dopo ACES
display-referred) con clipping 46% e saturazione 0,168 — bocciata,
corretta e riverificata. Tarature più forti del dettaglio (0,0284)
scartate per aloni croccanti visibili.

## Gap onesto

- Post su plate SDF stilizzata: **monitor semantico film-3D resta FAIL**,
  niente sculpt/skinning/strand nuovi. Livello animazione invariato.
- Saturazione 0,481 sopra benchmark: grade spinto, da dosare per shot.
- Aloni sottili restano sui contorni duri (criniera, spalle rivale).
- Motion dopo 19,9 vs prima 10,1: grana temporale+dettaglio gonfiano il
  frame-diff, rischio flicker da verificare su clip lunga.
- Tempi pass gonfiati da VM contesa (load >14): da rimisurare a VM scarica
  o sul PC di Mirko; bloom e LUT sono i pass più cari.
- Prossimo: applicare la pipeline come finishing standard su plate
  sculpt/strand Godot-Blender e su keyframe hero, con dosaggio per shot
  dal gate Monitor (asse debole nominato).

Nel merge raggruppato con approvazione Mirko: `post_processing3.py` +
`proof.py` + `gate.json` + `registro.json` + `report.md`, proof binarie
fuori repo.
