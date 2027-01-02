# MaterialiPBR2 — software/app materiali PBR dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Codice originale
AION (NumPy/Pillow): nessun codice o asset proprietario copiato.

## Cosa è stato aggiunto

Pipeline materiali PBR utilizzabile dal motore, non solo catalogo:

- **8 materiali AION versionabili** (`materiali.json`): pelle squalo Aion
  (clearcoat bagnato), criniera oro (sheen + anisotropia dichiarata),
  smoking battaglia (sheen tessuto), dente oro (metallico), pelo gorilla
  rivale (sheen/anisotropia), pelle gorilla, basalto-lava arena (emissive
  nelle crepe), acqua turchese fossato (clearcoat + transmission/IOR).
- **40 mappe tileable 256px** in `maps/<materiale>/`: albedo, normal,
  **ORM packed** (R=AO, G=roughness, B=metallic), emissive, height.
  Noise FFT periodico: seam misurato, non dichiarato.
- **Export glTF** (`gltf-materials.json`): metallic-roughness, normal,
  occlusion, emissive, estensioni clearcoat/sheen/transmission/IOR.
- **Export MaterialX/OpenPBR** (`materiali-openpbr.mtlx`): nodi
  `open_pbr_surface` con coat/fuzz/emission/transmission per interchange
  con DCC e renderer; XML parsato fail-closed nel gate.
- **Lookdev GGX** con Fresnel, clearcoat secondo lobo, sheen rim, normal
  perturbation, AO ed emissive: proof prima flat / dopo PBR.
- **Validatore**: seam, normali unitarie, range roughness, clipping,
  parse export, zero-spend.

## App/software gratuiti integrati come processi esterni

Registro completo in `registro-app-pbr.json`:

- **Material Maker** (MIT): authoring procedurale PBR a nodi ed export
  mappe/Godot. Asset community da verificare singolarmente.
  Fonte: https://github.com/godotengine/godot-website/blob/HEAD/collections/_article/godot-showcase-material-maker.md
- **ArmorPaint** (sorgente zlib; binari precompilati a pagamento):
  painting PBR su mesh, layer/maschere, bake. In AION solo build da
  sorgente, mai acquisto. Fonte: https://openapps.pro/apps/armorpaint
- **MaterialX + OpenPBR** (Apache-2.0): interchange materiali/lookdev.
  Fonte: https://github.com/orgs/AcademySoftwareFoundation/repositories
- **Blender/Krita** (GPL): bake/UV/paint solo come processi esterni
  separati, file in/out, mai linkati nel motore.

## Gate misurato (`gate.json`)

Benchmark Mecha Cat: saturazione 0,337 / dettaglio 0,0562 / contrasto 0,155.

- Prima flat: saturazione 0,667, dettaglio 0,00141, contrasto 0,147.
- Dopo PBR: saturazione **0,718**, dettaglio **0,0296** (sopra soglia
  monitor 0,025, sotto benchmark pieno 0,0562), contrasto **0,165**.
- Dettaglio **21,0×** rispetto al flat; clipping alte luci 1,54% (<8%).
- 40/40 mappe; seam max **1,405** (<2, tileable); normali unitarie;
  roughness in range; export JSON/XML parsati.
- **Gate pixel PASS 10/10.**

Iterazioni oneste: prime proof FAIL su contrasto/dettaglio del chart
(0,107/0,0058), corrette con luce/rim più forti, micro-dettaglio in
scena, materiali scuri leggibili e grade; timeout VM contesa corretto
passando il noise da sinusoidi a FFT periodica.

## Gap onesto

Monitor film-3D resta **FAIL**: proof lookdev su sfere, non sui corpi
GLB sculpt. Criniera/pelo sono micro-dettaglio procedurale, non strand
veri; anisotropia e transmission sono esportate come fattori ma nel
lookdev CPU sono approssimate (sheen/clearcoat), non simulate complete.
Dettaglio 0,0296 è metà benchmark pieno. Prossimo passo: applicare le
40 mappe via loader materiali a GLB v004 in Godot/Blender, bake
curvature/AO da mesh vera, 512px sugli hero, poi gate su frame arena
con acting — non sul chart.

Nel merge raggruppato con approvazione Mirko: `materiali_pbr2.py` +
`materiali.json` + `gltf-materials.json` + `materiali-openpbr.mtlx` +
`registro-app-pbr.json` + `gate.json` + `report.md`; mappe PNG e proof
fuori repo (rigenerabili dallo script).
