# InverseKinematics2 — IK integrata in AION

Modulo originale `inverse_kinematics.py`: IK analitica a due ossa con pole
vector, FABRIK multi-segmento (cravatta/criniera/dita), limiti articolari,
clamp target irraggiungibile, foot plant anti-slide. Nessun codice copiato,
zero spend, niente carta, nessun merge.

## Misure (48 frame nativi 24fps, 540x960)
- Piedi slide: FK 30.2px -> IK 0.00px
- Penetrazione suolo: FK 43.2px -> IK 0.0px
- Errore mano-target medio: FK 199.5px -> IK 0.018px (max 0.918px)
- FABRIK cravatta errore max 0.045px, iterazioni max 3
- Violazioni limiti articolari: 0.0 gradi; frozen 0; audio loudnorm -14 LUFS
- Pixel: saturazione 0.517 / dettaglio 0.0050 / contrasto 0.161
  (benchmark Mecha Cat 0.337 / 0.0562 / 0.155)

## Gap onesto
Monitor film-3D FAIL: IK vera e misurata su proof stilizzata 2.5D.
Prossimo: stessi solver sul rig GLB v004 in Godot/Blender (pole 3D,
foot IK + hand target su sculpt/strand, acting camera vicina).
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate + report,
PNG/MP4 fuori repo.
