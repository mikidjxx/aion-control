# InverseKinematics1 — IK integrata in AION

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Cosa è stato integrato
Modulo originale `inverse_kinematics.py` (stdlib+numpy, nessun codice copiato;
riferimenti solo per ruolo/licenza: Godot SkeletonIK3D MIT, ozz-animation MIT,
Blender IK GPL solo processo esterno, FABRIK Aristidou & Lasenby):

- **Two-bone IK analitica** braccia/gambe con pole direction (ginocchio avanti,
  gomito indietro), limiti articolari e reach clamp sul target irraggiungibile.
- **FABRIK** per catene lunghe: spine bacino→petto→testa di entrambi i personaggi,
  base fissa e lunghezze rigide.
- **CCD** disponibile come rifinitura per catene (coda/criniera secondaria).
- **Foot-plant**: piedi ancorati al suolo mentre il bacino croucha/lungia,
  ginocchia che flettono da sole, penetrazione suolo zero.
- **Hand target**: mano di Aion sul target del lunge/ruggito, mano del rivale
  in difesa sullo stesso punto e poi chest-beat sul petto, tutto da target.

## Proof misurata (36 frame nativi 12fps, output 24fps duplicazione dichiarata)
- Errore mano Aion max **0,0 px** (FK naive: 154,5 px dal target)
- Errore mano rivale max **0,0 px**
- Penetrazione piede IK max **0,0 px** (FK naive: 65,0 px sotto la piattaforma)
- Errore spine FABRIK max **0,0 px** (prima iterazione 7,62 px: catena troppo
  corta per il lunge, corretta allungando i segmenti)
- Frozen **0**, motion medio 2,03, audio synth ruggito/thump loudnorm −14 LUFS
- Saturazione 0,582 sopra benchmark Mecha Cat 0,337; contrasto 0,140 sotto
  0,155; dettaglio 0,0068 contro 0,0562 **FAIL**
- Invarianti: Aion sinistra 2,6m, 1 dente oro, cravatta oro; rivale destra
  4,2m scala 1,615, solo occhio anatomico destro rosso, sinistro cicatrice;
  esattamente 1 megalodonte; niente testo in scena

## Gap onesto
Gate IK PASS, gate pixel FAIL, monitor film-3D FAIL: la proof è schematica
2.5D e prova il solver, non il look. Niente sculpt/skinning/strand veri.
Prossimo passo: agganciare gli stessi solver ai GLB v004 in Godot/Blender
(SkeletonIK3D / IK constraint con pole target), foot-plant sui beat acting,
hand target su morso/ruggito/chest-beat, FABRIK su spine/coda/criniera.

Nel merge raggruppato con approvazione Mirko: `inverse_kinematics.py` +
`proof.py` + `gate.json` + `report.md`; PNG/MP4 fuori repo.
