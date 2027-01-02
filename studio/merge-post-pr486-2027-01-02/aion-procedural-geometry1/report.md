# ProceduralGeometry1 — procedural geometry avanzata dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Codice originale
(numpy + Pillow), nessun codice/asset esterno copiato: i meccanismi generici
dei geometry nodes (Houdini/Blender, solo riferimento di ruolo) sono
ricostruiti originalmente.

## Cosa è stato integrato

- **Mesh parametriche**: ellissoidi deformati da rumore, coni, capsule,
  tori, box ruotati, tube lungo curve con taper (strand criniera, crepe).
- **Heightfield polare fBm**: piattaforma arena Ø26m (raggio 13), fossato
  turchese r13–17, tribune in salita, 3 vulcani con displacement e cratere
  lava. Rumore value-noise deterministico con hash, 4 ottave.
- **Crepe lava Voronoi**: distanza F2−F1 da 90 semi dipinta sui vertici
  della piattaforma, più 18 tube ricorsivi stile L-system come crepe e
  28 tributari lava ramificati sul bordo.
- **Scatter deterministico**: 72 rocce basalto deformate, 31 cristalli,
  473 ciottoli micro-scatter sulla piattaforma, 8 torce, 172 istanze
  pubblico mostruoso sulle tribune (box + testa, palette variata).
- **LOD misurati**: stessa roccia a 70 / 216 / 560 triangoli.
- **Personaggi procedurali**: Aion (2,6m, sinistra, testa squalo turchese,
  pinna, criniera a coni + 10 tube strand, smoking, cravatta oro con
  macchie gazzella, esattamente 1 dente oro, brow a V, mascella aperta nel
  ruggito) e rivale (4,2m, destra, scala 1,615, petto tan con pecs/addome,
  ciocche pelo a coni, chest-beat, solo occhio destro anatomico rosso
  pulsante, sinistro cicatrice chiusa). Esattamente 1 megalodonte (pinna +
  scia nel fossato). Niente testo in scena.
- **Rasterizer prospettico** painter con shading Lambert double-sided, rim
  viola, nebbia di profondità, plate statica cachata (arena+pubblico) e
  personaggi/braci animati per frame. Export OBJ della piattaforma generata.

## Misure (gate.json)

- Geometria: arena 15.253 vertici / 23.488 tris, personaggi 8.736 tris,
  pubblico 14.104 tris.
- Prima (flat, niente scatter/rumore): saturazione 0,5857, dettaglio
  0,0080, contrasto 0,1531.
- Dopo: saturazione **0,5732** (benchmark Mecha Cat 0,337 PASS), dettaglio
  **0,0248** (soglia monitor 0,025, benchmark 0,0562: FAIL di un soffio),
  contrasto **0,1658** (benchmark 0,155 PASS). Dettaglio ×3,1 vs prima.
- Video 2,5s: 30 frame nativi 12fps 360×640, output 540×960 24fps per
  duplicazione dichiarata, ffprobe 60 frame, motion medio 1,332,
  **0 congelati**, audio synth ruggito + chest-beat loudnorm −14 LUFS.

Iterazioni oneste: prima versione timeout VM contesa (arena ricostruita a
ogni frame + hash rumore non vettorizzato) corretta con cache plate e
noise scalare veloce; lava Voronoi iniziale troppo estesa (effetto
mimetico) ridotta; pinna megalodonte fuori quadro in due posizionamenti,
spostata nel fossato frontale visibile; outline mesh sui personaggi
provata e rimossa perché sporcava il look.

## Gap onesto

Monitor film-3D resta **FAIL**: la geometria è vera e generata, ma i
personaggi sono primitive parametriche composte, niente sculpt a topologia
pulita, skinning vero o strand veri; pubblico a istanze semplici, dettaglio
sotto soglia monitor. Prossimo passo: usare lo stesso generatore per
variazioni arena/ambienti in Godot/Blender (export OBJ/glTF), scatter con
LOD in scena e heightfield come base sculpt, personaggi su GLB sculpt.

Nel merge raggruppato con approvazione Mirko: `procedural_geometry.py` +
`proof.py` + `gate.json` + `report.md` + `arena-piattaforma.obj`;
PNG/MP4 fuori repo.
