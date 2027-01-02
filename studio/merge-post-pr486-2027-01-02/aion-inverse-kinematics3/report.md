# InverseKinematics3 — inverse kinematics dentro AION

Modulo originale sola stdlib (`inverse_kinematics.py`), nessun codice/asset
proprietario, zero spend, niente carta, nessun merge, nessun sotto-agente.

## Cosa integra

- **IK analitica a due ossa 3D con pole vector**: braccia/gambe con
  gomito/ginocchio orientati dal pole; bersaglio fuori portata = catena
  stesa verso il bersaglio con errore dichiarato, mai rottura.
- **FABRIK** per catene lunghe (colonna, coda, criniera, dita) con limiti
  angolari per giunto e lunghezze ossa preservate.
- **CCD** come rifinitura locale con limiti angolari.
- **Foot-plant**: piede ancorato a terra, penetrazione e scivolamento
  misurati durante l'appoggio.
- **Look-at** testa con limiti yaw/pitch (niente collo da gufo).
- **Grip**: mano che raggiunge e segue un punto di presa (spalla rivale).

## Proof misurata

Beat arena 3,0 s, 72 frame nativi 24 fps 540×960, audio synth loudnorm
−14 LUFS: Aion affonda (lunge) e l'artiglio IK raggiunge il grip sulla
spalla del rivale, colonna FABRIK inclinata, piedi foot-plant dopo lo step;
rivale recoil + chest-beat con mano IK sul petto. Prima FK: mano fuori
bersaglio e piedi sotto terra.

- Errore end-effector max: ~0 m (1,7e-16)
- Errore colonna FABRIK max: 9,9e-6 m
- Deviazione lunghezza ossa max: ~0 m
- Penetrazione suolo max: ~0 m; scivolamento piede appoggiato: ~0 m
- Bend gomito: 41–146°; frozen 0; motion diff media 0,735
- Saturazione 0,627 (benchmark Mecha Cat 0,337 PASS), contrasto 0,145
  (0,155, vicino), dettaglio 0,0067 (0,0562 FAIL)
- Invarianti: Aion sinistra 2,6 m, 1 dente oro, cravatta oro, testa
  grigio-blu via ciano; rivale destra 4,2 m, scala 1,615, solo occhio
  destro anatomico rosso, altro cicatrice; esattamente 1 megalodonte;
  niente testo in scena (etichette solo nel pannello prima/dopo).

Iterazioni oneste corrette misurando: grip inizialmente fuori portata
(errore 0,99 m) e colonna troppo corta/limite piega 38° troppo rigido
(errore 0,156 m) → lunge vero, segmenti torso anatomici, limite 60°,
errore finale <1e-5 m. Inquadratura corretta dopo QA visiva (rivale
croppato, grip in aria).

## Gate

- **Gate IK: PASS** (end-effector, ossa, penetrazione, slip, frozen).
- **Gate pixel: FAIL** su dettaglio; **monitor film-3D: FAIL** — proof
  schematica piatta, prova il solver non il look. Livello animazione
  resta 55,1/100 finché forme/acting <85.

## Prossimo passo

Agganciare solver ai GLB v004 in Godot/Blender: pole ginocchia/gomiti
dallo shot, foot-plant su piattaforma Ø42 m, grip su spalla rivale,
FABRIK colonna/coda/criniera, look-at nei beat acting. Nel merge
raggruppato con approvazione Mirko: `inverse_kinematics.py` + `proof.py`
+ `gate.json` + `report.md`; PNG/MP4 fuori repo.
