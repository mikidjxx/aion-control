# TexturePBR3 — texture PBR tileable dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Codice originale
AION (numpy BSD-3, Pillow HPND), nessun asset esterno.

## Cosa è stato integrato
7 materiali arena/personaggi, ognuno con 7 mappe 256×256 tileable in `maps/`:
albedo, normal (OpenGL Y+, da height con Sobel wrap), roughness, AO, height,
emissive, ORM packed (R=AO, G=roughness, B=metallic — convenzione Godot/glTF).

Materiali: basalto-arena, crosta-lava (emissive sulle crepe), pelle-squalo-aion
(scaglie periodiche), criniera-oro (ciocche), pelo-gorilla (ciocche fini),
smoking-nero (trama tessuto), acqua-turchese (onde).

Tecnica: rumore value-noise periodico (reticolo con wrap) + pattern a frequenza
intera => tileable per costruzione, poi **misurato** dal gate, non dichiarato.
Registro in `registro-texture.json` con percorsi mappe, metallic, tiling repeat.

## Gate misurato
- Seam ratio max **0,661** (salto al bordo / gradiente interno p99; <1 = il bordo
  è più continuo dell'interno) — gate tileable PASS. Prima iterazione FAIL
  (2,25 sulle scaglie: cupola non periodica in Y), corretta e ri-misurata.
- Lookdev sfere prima flat → dopo texturizzato: saturazione 0,472→**0,500**
  (benchmark Mecha Cat 0,337), dettaglio 0,0068→**0,0268** (soglia monitor
  0,025 PASS, benchmark pieno 0,0562 non raggiunto), contrasto 0,193→**0,171**
  (benchmark 0,155). Gate pixel PASS.
- Normali unitarie (errore max ~1e-7), roughness in range fisico per materiale
  (acqua 0,03–0,31, basalto 0,63–0,99), emissive solo crosta-lava.
- Proof video 2,0s, 24 frame nativi 12fps luce rotante, output 24fps
  duplicazione dichiarata, ffprobe verificato (48 frame).

## Gap onesto
Monitor film-3D resta FAIL: lookdev su sfere con shading approssimato, mappe
256px procedurali (dettaglio metà benchmark), niente applicazione su GLB
v004/sculpt/strand veri, niente mip/anisotropia misurati in Godot/WebGPU.
Prossimo: agganciare registro+ORM ai materiali Godot/Blender sui corpi veri,
mappe 512px hero, triplanar arena per evitare stiramenti UV.
Nel merge raggruppato con approvazione Mirko: modulo + registro + gate +
report; mappe PNG/proof fuori repo (rigenerabili deterministicamente).
