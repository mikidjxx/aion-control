# AnimeTech4 — tecnologie anime integrate in AION

Zero spend, nessuna carta, nessun merge (in attesa approvazione Mirko).

## Registro tecnologie (licenze verificate 2027-01-02)
Dettaglio in `registro.json`. Sintesi:
- **Incorporabili nel codice con notice (MIT/BSD):** OpenToonz/Tahoma2D
  (BSD-3, X-sheet/ink-and-paint), three.js MeshToonMaterial (MIT),
  MToon/three-vrm/UniVRM (MIT, toon anime + spring bone + blendshape),
  anime.js (MIT, tween), DragonBones runtime (MIT, cutout puppet,
  alternativa libera a Spine), Lottie (MIT), Godot (MIT, già in AION).
- **Solo processo esterno, output libero (GPL):** Synfig, Pencil2D, Krita,
  Blender Grease Pencil/Line Art (già in AION). Codice GPL non incorporato.
- **Proprietari non usati** (Toon Boom, TVPaint, Clip Studio, Live2D,
  Spine): solo meccanismi generali replicati originalmente.

## Modulo originale `anime_tech4.py`
- `compile_xsheet`: timing chart anime, esposizione on 1s/2s/3s,
  hold intenzionali, drawing substitution con cache disegni unici.
- `cel_quantize`: cel shading 4 bande luminanza, tinta preservata,
  ombra viola / highlight caldo (idea MToon).
- `ink_lines`: ink da gradiente Sobel + line boil deterministico 1px.
- `screentone`: halftone nelle ombre. `speed_lines`: linee radiali.
- `smear`: smear frame lungo il moto. `impact_frame`: impact singolo
  flash-safe.

## Proof misurata (frame arena v009 veri, 3s 24fps, 72 frame)
- X-sheet 5 beat (anticipazione on3/screentone → azione on2/smear →
  impatto 1 disegno/impact → ruggito on2/speedlines → settle on3):
  **29 disegni unici su 72 frame, risparmio disegni 59,7%**,
  43 hold intenzionali, 0 nuovi disegni congelati.
- Pixel prima→dopo: saturazione 0,418→0,417 (benchmark Mecha Cat 0,337),
  dettaglio gradiente 0,0198→**0,0317** (soglia monitor 0,025,
  benchmark 0,0562), contrasto 0,164→0,167 (benchmark 0,155).
- Ink coverage media 6,7%, motion 3,73, impact flash 1 in 3s
  (sotto limite 3/s). Gate **PASS** 8/8. Video ffprobe 540×960,
  24fps, 72 frame, 3,0s.
- Errori corretti iterando: prima versione cel troppo duro (forza 0,85,
  ink 13,4%, occhio danneggiato) → forza 0,55, 4 bande, ink soglia
  0,24/alpha 0,55, ink 6,7%.

## Gap onesto
Stack anime in post su mesh primitive v009: look cel/ink leggibile e
timing limited-animation vero, ma monitor semantico film-3D resta FAIL
(sculpt/acting invariati, dettaglio sotto benchmark pieno, render CPU
lento in VM contesa ~115s per 29 disegni: da ottimizzare con cache
pattern/LUT). Prossimo: cel/ink in shader Godot/Blender (MToon-like)
su sculpt/strand, X-sheet collegato alla coda motore, DragonBones
cutout per personaggi 2D secondari. Nel merge raggruppato con
approvazione Mirko: `anime_tech4.py` + `proof.py` + `gate.json` +
`registro.json` + report; PNG/MP4 fuori repo.
