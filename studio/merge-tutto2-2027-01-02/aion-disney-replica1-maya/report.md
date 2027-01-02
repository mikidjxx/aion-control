# DisneyReplica1 — Maya replicato gratis dentro AION

Maya (Autodesk) è proprietario a pagamento: **non** è stato usato né copiato.
Sono stati replicati originalmente, in codice pulito del motore AION, i
meccanismi di workflow utili al cartoon:

1. **Grafo nodi DG** con attributi/connessioni e rilevamento cicli +
   registro Outliner/Hypershade (materiali `gold_tooth_mat`, `red_eye_mat`, `lava_mat`).
2. **Curve di animazione graph-editor**: keyframe con tangenti Hermite
   (anticipazione → affondo → overshoot → settle), keyframe esatto verificato.
3. **Gerarchia joint + linear blend skinning** (skin cluster): pesi
   normalizzati, errore somma pesi = 0,0; torso/testa con blend per altezza.
4. **Blendshape** `roar_jaw` (spostamento misurato 26px a peso 1).
5. **Lattice FFD 3×3** Bernstein per squash cinematografico zona Aion.
6. **Aim/point constraint**: testa Aion punta al rivale, ombre contatto al suolo.

## Proof
- Prima: personaggi rigidi T-pose, fondale piatto desaturato.
- Dopo: affondo/ruggito Aion (curve+skinning+blendshape+lattice), recoil e
  chest-beat rivale, arena vulcano con pubblico, fossato turchese, esattamente
  1 pinna megalodonte, 1 dente oro, solo occhio destro anatomico rivale rosso,
  sinistro cicatrice, scala rivale/Aion 1,615, niente testo in scena.
- Video 540×960, 72 frame, 24fps, 3,0s (ffprobe verificato), motion medio
  1,742, **0 congelati**. Finishing dichiarata: contrasto filmico + grana
  statica anti-banding.

## Gate
- Saturazione 0,144 → 0,737; contrasto 0,087 → 0,158 (benchmark Mecha Cat
  0,337 / 0,155): gate pixel PASS.
- Dettaglio gradiente 0,006 → 0,069 **ma gonfiato dalla grana**: senza grana
  misurato 0,0138, sotto benchmark 0,0562. Non dichiararlo pari al benchmark.

## Gap onesto
Monitor film-3D resta **FAIL**: personaggi stilizzati 2.5D a poligoni,
criniera a punte disegnata, niente sculpt/shell fur/skinning 3D veri.
Il salto è il **sistema di animazione** (nodi/curve/skinning/blendshape/
lattice/constraint riusabili dal motore), non la qualità mesh.
Prossimo passo: agganciare curve/constraint/blendshape ai GLB v004 riggati
in Godot/Blender e al driving Wan (1 protagonista per clip).
Nel merge raggruppato con approvazione Mirko: `maya_replica.py` + `proof.py`
+ `gate.json` + report; PNG/MP4 fuori repo. Zero spend, niente carta.
