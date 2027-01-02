# ClothSimulation2 — cloth simulation integrata in AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Codice originale
(`cloth_simulation2.py`, solo numpy): nessun codice copiato. Software cloth
gratuiti solo come riferimento di ruolo/meccanismi generici: Blender cloth
(GPL, processo esterno), Houdini Vellum / Marvelous Designer (proprietari,
mai usati/copiati), XPBD/PBD come metodo pubblicato generico.

## Cosa è integrato

- Solver `ClothGrid`: particelle Verlet, vincoli strutturali + shear +
  bending, proiezione Jacobi vettorizzata, 6 substep × 30 iterazioni.
- Vento per-faccia: pressione normale + drag tangenziale, turbolenza,
  gravità, damping.
- Pin animati agganciati al corpo e collisione sfere (proxy capsule).
- 6 tessuti veri in scena arena 1v1: cravatta oro di Aion, due code dello
  smoking, gonnellino pelo del rivale, due stendardi arena. Beat: crouch →
  ruggito con raffica di vento → recoil rivale → settle. Trama tessuto
  disegnata sulle griglie (weave), shading per cella.
- Stesso solver agganciabile ai bone secondari dei GLB v004 in
  Godot/Blender: pin = bone, sfere = capsule corpo.

## Misure (gate.json, picco raffica ~1,67 s)

- Stretch medio strutturale **0,84%**, max locale **8,79%** (coat dx, vicino
  al collider gamba; prima taratura era 161% sul gonnellino per collider
  sbagliato, corretta e ri-misurata).
- Spostamento punta: cravatta **122,5 px**, coat **86,5 px**, stendardi
  20–27 px, gonnellino 15,0 px — follow-through vero, non cloth rigido.
- Video 3,0 s, 540×960, 36 frame nativi 12 fps, output 24 fps per
  duplicazione dichiarata, motion diff media 2,88, **0 frozen**, audio
  synth whoosh/ruggito/thump misurati **−13,6 LUFS**.
- Pixel vs benchmark Mecha Cat (sat 0,337 / dettaglio 0,0562 / contrasto
  0,155): saturazione **0,571 PASS**, contrasto **0,179 PASS**, dettaglio
  **0,0241** sotto soglia monitor 0,025 e benchmark pieno: **FAIL dettaglio**.
- Invarianti: Aion sinistra 1 dente oro cravatta oro, rivale destra scala
  1,615 solo occhio destro anatomico rosso, 1 megalodonte, niente testo.

## Gap onesto

Gate misto: cloth funziona e si misura, ma la proof è stilizzata 2.5D con
personaggi primitivi — monitor film-3D resta **FAIL** (livello 55,1/100).
Niente self-collision, niente tearing, collisione solo sfere proxy.
Prossimo: solver su GLB v004 sculpt/strand in Godot/Blender (cravatta,
code smoking, criniera come cloth strips), self-collision broadphase,
dettaglio in scena non da texture procedurale.

Nel merge raggruppato con approvazione Mirko: `cloth_simulation2.py` +
`proof.py` + `gate.json` + `report.md`; PNG/MP4 fuori repo.
