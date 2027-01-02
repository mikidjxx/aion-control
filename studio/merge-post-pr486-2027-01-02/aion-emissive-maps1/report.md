# EmissiveMaps1 — mappe emissive dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Codice originale
numpy/PIL; riferimenti solo per ruolo/licenza (glTF
KHR_materials_emissive_strength, Blender Emission GPL esterno, Godot emission
MIT, Unreal emissive proprietario mai usato).

## Meccanismo
4 mappe emissive separate (maschera float + colore HDR + intensità animata),
compositate in HDR con bloom selettivo (fiorisce solo l'emissive) e tonemap
filmico soft-clip:
- **lava** (1.0, 0.16, 0.015) ×1.7, pulso lento — crepe piattaforma, rivoli e
  crateri vulcani, braci puntiformi che salgono;
- **oro** (1.0, 0.72, 0.18) ×1.5, glint — 1 dente oro, cravatta oro, anello arena;
- **occhio** (1.0, 0.08, 0.05) ×3.2, pulso rage — solo occhio destro anatomico
  del rivale, sinistro cicatrice chiusa;
- **torce** (1.0, 0.55, 0.15) ×2.0, flicker — 4 torce tribune.

## Gate misurato (frame picco, benchmark Mecha Cat sat 0.337 / det 0.0562 / con 0.155)
- Prima (emissive OFF): saturazione/dettaglio/contrasto in `gate.json`.
- Dopo (emissive ON): saturazione **0.6026**, dettaglio **0.0252** (sopra soglia
  monitor 0.025, 45% del benchmark pieno), contrasto **0.1679**.
- **Gate pixel PASS** sulle soglie monitor.
- Video 2s: 24 frame nativi 12fps, output 24fps duplicazione dichiarata,
  frozen 0, audio synth rumble+thump loudnorm −14 LUFS.
- Invarianti: Aion sinistra 2.6m 1 dente oro cravatta oro, rivale destra 4.2m
  scala 1.615 solo occhio destro anatomico rosso, 1 megalodonte, niente testo.

Iterazioni oneste: v1 dettaglio 0.0187 FAIL → micro-dettaglio in scena
vettorizzato (speckle/braci, dopo timeout VM contesa con loop PIL);
v2 lava bruciata gialla a stringhe + criniera sulla faccia, bocciata a vista →
colore lava più profondo, intensità/bloom ridotti, strie criniera ai lati.

## Gap onesto
Monitor film-3D resta **FAIL**: proof stilizzata 2.5D, personaggi primitivi,
niente sculpt/skinning/strand; le mappe provano il sistema emissive, non il
look finale. Prossimo: stesse 4 mappe come texture emissive su GLB v004
sculpt in Godot/Blender (emissive_strength glTF), bloom da depth/AOV,
intensità guidate dai beat acting (occhio al rage, dente al glint morso).

Nel merge raggruppato con approvazione Mirko: `emissive_maps.py` + `proof.py`
+ `gate.json` + `report.md`; PNG/MP4 fuori repo.
