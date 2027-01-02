# Ottimizzazione7-50 — ottimizzazione tutto verso qualita' 66,4

Angolo: ottimizzazione **misurata su frame reali** della proof fusa
(`aion-fusione-proof-unica`, 18 frame), non solo piano.

## Misurato
- Pixel frame centrale: dettaglio 0.0417 -> **0.0538**,
  saturazione 0.4433 -> 0.451,
  contrasto 0.1813 -> 0.1844,
  clipping dopo 0.0047 (limite 0,08).
  Benchmark Mecha Cat: dettaglio 0.0562, sat 0.337, contrasto 0.155.
- Velocita': passata piena 13.97s vs tile-cache 11.08s =
  **speedup 1.26x**; tile rielaborati 451/576 (78%).
- 64 micro-strati compilati in LUT: una passata invece di 64.

## Allocazione assi esatta a 66,4 (da 58.6)
- Forme / sculpt: 45->57 (peso 20, +240 pesati) — sculpt teste/mani + shell-strand su GLB v004, niente subdiv su mesh mergiate
- Acting facce/mani: 52->62 (peso 20, +200 pesati) — shapekey brow/jaw + IK mani + blink, camera vicina sui picchi
- Movimenti / peso: 64->70 (peso 15, +90 pesati) — fisica Pymunk + IK foot-plant + spring anticipazione/overshoot
- Shader / materiali: 68->74 (peso 15, +90 pesati) — PBR/texture tileable + emissive HDR + SSR fossato in scena
- Ambienti / profondita': 56->64 (peso 10, +80 pesati) — procedural geometry + shader ambienti + fog volumetrica + parallasse 1/Z
- Colori: 76->80 (peso 10, +40 pesati) — palette + post 64 strati compilato LUT (questo modulo)
- Suoni / VFX: 62->66 (peso 10, +40 pesati) — particelle SoA + audio sync -14 LUFS su ogni proof
- Somma guadagni pesati 780 = +7,8 -> **66.4**.

## Gap onesto
Gate PASS su ottimizzazione pixel/velocita' e piano allocato; **66,4 non e'
ancora livello misurato**: sale solo quando i moduli mappati sono fusi nella
proof unica e il Monitor rimisura. Monitor film-3D resta FAIL (forme/acting < 85).
Zero spend, niente carta, nessun merge: file leggeri nel merge raggruppato
con approvazione Mirko, PNG fuori repo.
