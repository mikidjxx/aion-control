# Gruppo A Movimenti — MediaPipe + foot IK + easing

Installazione gruppo A (3 tool) per motore AION, zero spend, merge approvato da Mirko il 2027-01-02 (merge ogni 3 tool aggiunti).

## Tool installati/integrati
1. **MediaPipe Pose adapter** (Apache-2.0) — `movimenti.MediaPipePose`: landmark BlazePose 33 mappati su giunti rig (spalle/gomiti/polsi/anche/ginocchia/caviglie/talloni/punte), smoothing OneEuro per landmark, rilevamento contatto piede da velocita'+altezza caviglia. Adapter fail-closed: se build senza `solutions.pose`, dichiara backend `tasks-required` (serve PoseLandmarker + modello .task) invece di fingere.
2. **Foot IK due ossa + foot plant** — IK analitica anca-ginocchio-caviglia con clamp reach, ciclo gait contatto 0-55% piede piantato a suolo, swing Hermite con velocita' toe-off/heel-strike uguale a velocita' contatto (niente strappi/slide), arco piede sin^1.5.
3. **Easing library + spring** — linear, in/out cubic, out-back, out-elastic, anticipation (wind-up), squash-stretch volume conservato, molla follow-through criniera/coda.

## Proof
- Video 540x960 24fps 5s 120 frame, Aion sx / rivale dx scala 1,615, 1 dente oro, solo occhio dx rivale rosso, pubblico arena.
- Prima/dopo: penetrazione suolo 2,8px -> 0,0px; errore contatto medio 1,59px -> 0,06px; bend ginocchio 0deg rigido -> 5,1-67,7deg; jerk totale XY 622,8 -> 586,1; frozen 0.
- Gate PASS (vedi gate JSON). Stato MediaPipe nel gate: installed/available/version/backend dichiarati onestamente dalla run.

## File
- Modulo: `workspace/aion-tool-gruppo-a-movimenti/movimenti.py` (+ venv locale con mediapipe/opencv)
- Proof script: `workspace/your_files/aion-tool-gruppo-a-movimenti-proof.py`
- Video/contact/gate in `workspace/your_files/aion-tool-gruppo-a-movimenti-*`

## Gap onesto
Proof 2D stilizzato PIL, non render film-3D: serve a provare matematica movimenti. MediaPipe su personaggi cartoon va validato su driving video vero (silhouette umana); se detection fallisce, fallback rig Godot/Blender gia' esistente. Trapianto prossimo: gait_foot/easing su rig v004, landmark MediaPipe -> curve pose esistenti.

## Merge
Gruppo da 3 tool completo: merge raggruppato approvato da Mirko il 2027-01-02.

## Installazione verificata
- venv `workspace/aion-tool-gruppo-a-movimenti/venv`: mediapipe 1.5.0, opencv-headless 5.1.0.95, numpy 2.6.0.
- Modello lite scaricato in `models/pose_landmarker_lite.task`, sha256 verificato.
- Backend `tasks.PoseLandmarker` available=True; detection su frame cartoon stilizzato = None dichiarato (driving umano/silhouette o fallback rig).
- libEGL/libGLESv2 estratti in `libs/` workspace: serve LD_LIBRARY_PATH sopra (apt di sistema bloccato da replay).
