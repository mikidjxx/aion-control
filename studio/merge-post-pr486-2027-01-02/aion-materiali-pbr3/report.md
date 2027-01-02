# Materiali PBR 3 — software/app materiali dentro AION

## Cosa è stato aggiunto
Modulo originale `materiali_pbr3.py`: app interna materiali con 9 preset
AION/arena, BRDF a strati (diffuse Burley, GGX anisotropo, clearcoat, sheen
Charlie, subsurface wrap), mappe procedurali tileable, renderer lookdev CPU,
validazione fisica ed exporter.

Ordine griglia prima/dopo: pelle squalo Aion, criniera oro, dente oro;
smoking battaglia, pelo gorilla rivale, petto rivale; basalto/lava, acqua
turchese, occhio rosso rivale.

## Software/app gratuiti integrati come adapter
- AION Materiali PBR 3: modulo interno, NumPy BSD-3 + Pillow HPND.
- Material Maker: MIT editor, import mappe; licenza singoli materiali community da verificare.
- Godot StandardMaterial3D/ORM: MIT, export `godot_materiali.gd`.
- Blender Principled BSDF: GPL processo esterno separato, export `blender_materiali.py`.
- MaterialX/OpenPBR: Apache-2.0/variante con notice, export `materiali.mtlx` + parametri JSON.
- glTF 2.0 + KHR clearcoat/sheen/anisotropy/ior/specular/emissive-strength/transmission: export `materiali.gltf.json`.
- three.js MIT / Babylon.js Apache-2.0: parametri glTF per preview/runner PC.

Nessun codice/asset proprietario copiato, niente carta, zero spend, nessun merge.

## Misure
- Dettaglio gradiente 0.0022 → 0.0101 (**4.65×**)
- Saturazione 0.702 (benchmark Mecha Cat 0.337)
- Contrasto 0.156 (benchmark 0.155)
- Clipping alte luci 0.06%
- Mappe: 72 PNG (9 materiali × albedo/roughness/metallic/normal/AO/emissive/height/ORM), seam max 1.412
- Energia emisferica max 1.003 (gate ≤1.05)
- Fresnel dielettrico normale 0.040, grazing 0.864
- Video proof 1.50s, 18 frame nativi 12fps, frozen 0, audio loudnorm target -14 LUFS

## Gate
Integrazione/fisica/export: **PASS** (15/15 criteri).
Benchmark pixel: saturazione PASS,
contrasto PASS,
dettaglio soglia monitor FAIL,
dettaglio benchmark pieno FAIL.

## Gap onesto
Lookdev su sfere: prova materiali veri e misurati, non sculpt/acting film-3D.
Monitor semantico resta FAIL finché questi materiali non sono applicati a
GLB sculpt/strand in Godot/Blender e dettaglio in scena non sale.
Trasmissione acqua è parametro export + riflesso lookdev; rifrazione/volume
veri vanno nel renderer Godot/Blender/hero. Nel merge raggruppato con
approvazione Mirko: modulo + proof + gate + report + export testuali;
mappe PNG rigenerabili o fuori repo.
