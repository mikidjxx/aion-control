# MaterialiPBR1 — software/app materiali PBR dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Codice originale
numpy+Pillow; nessun codice/asset proprietario copiato.

## Cosa aggiunge (diverso da DisneyReplica4 Substance)
Replica4 generava mappe/layer. Qui c'è lo **strato software interoperabile**:
registro app con licenze + export verso i formati veri usati da motore e
preview, così lo stesso materiale AION vive in Godot, Blender, sito WebGPU
e GLB senza riscriverlo a mano.

- **Registro 10 software**: MaterialX (Modified Apache-2.0), OpenPBR
  (Apache-2.0), glTF 2.0 (Khronos), three.js MeshPhysicalMaterial (MIT),
  Babylon PBR (Apache-2.0), Godot StandardMaterial3D (MIT), Filament
  (Apache-2.0), Material Maker (MIT), ArmorPaint (GPL-3 sorgente, solo
  processo esterno), Blender Principled (GPL-3, solo processo esterno).
- **12 preset AION validati**: pelle squalo (clearcoat bagnato), criniera oro
  (sheen), smoking (sheen tessuto), cravatta oro, dente oro (metallico),
  pelo gorilla, petto tan, occhio rosso emissivo, basalto, lava emissiva,
  acqua turchese (IOR 1.33), anello oro arena.
- **BRDF vera**: GGX + Smith + Schlick, F0 metallico colorato, clearcoat,
  sheen ai bordi, riflessione ambiente (senza env i metalli sono neri:
  corretto iterando, dente oro da oliva scuro a oro), tonemap filmico.
- **Export 4 formati** in `export/`: glTF JSON con estensioni KHR
  clearcoat/sheen/emissive_strength/ior/specular, MaterialX/OpenPBR `.mtlx`,
  three.js MeshPhysicalMaterial, parametri Blender Principled.

## Gate misurato (gate.json, PASS 9/9 criteri interni)
- Dettaglio 0,0022 → **0,0086 (3,9×)**; saturazione **0,673** > benchmark
  Mecha Cat 0,337; contrasto **0,167** > 0,155; clipping 2,25% < 8%.
- Fisica roughness: picco speculare rough 0,08 ≫ rough 0,85 (lobo stretto).
- Video lookdev luce rotante 2,0s 270×480, 24 frame nativi 12fps →
  output 24fps duplicazione dichiarata, motion 0,94, **0 congelati**,
  ffprobe verificato. Niente audio (proof materiali).
- Errori corretti iterando: render intero timeout VM contesa → solo bbox
  sfere + cache noise; test picco con geometria sbagliata; strisce zebra
  ammorbidite; metalli neri senza env reflection.

## Gap onesto
Gate interno PASS ma **dettaglio 0,0086 = 15% del benchmark pieno 0,0562**:
lookdev su sfere con dettaglio procedurale a strisce, non materiali su
corpi GLB sculpt/strand; saturazione sopra benchmark da dosare in scena.
Monitor film-3D resta **FAIL** finché forme/acting < 85 (livello 55,1/100).
Prossimo: applicare preset+export ai GLB v004 via loader in Godot/Blender,
mappe 512px hero da Material Maker/ArmorPaint esterni, env map arena vera
invece del gradiente, anisotropia criniera/pelo.

Nel merge raggruppato con approvazione Mirko: `materiali_pbr.py` +
`proof.py` + `gate.json` + `report.md` + export testuali; PNG/MP4 fuori repo.
