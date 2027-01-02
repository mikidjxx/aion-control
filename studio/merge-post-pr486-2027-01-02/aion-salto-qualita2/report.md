# SaltoQualita2 — sculpt + acting

Mirko ha detto "ancora male": attaccati i difetti visibili della proof precedente.

## Correzioni sculpt
- Volumi capsula lungo le ossa: braccia/gambe continue, niente palloni scollegati o braccia a bruco.
- Mani integrate: palmo, thenar, 4 dita, pollice, artigli Aion; pugni rivale con nocche/pollice.
- Rivale: rimossa la palla-pancia separata e i pettorali protrudenti; torso integrato bacino-addome-trapezi, braccia lunghe ai lati.
- Criniera Aion a ciocche voluminose (non spaghetti), facce con brow/guance/muso/mascella; rimosso alone/anelli a puntini giudicati male in iterazione.
- Identita': Aion sx 2,6 m, 1 dente oro, cravatta oro; rivale dx 4,2 m scala 1,615, solo occhio destro anatomico rosso, sinistro cicatrice; 1 megalodonte; niente testo.

## Acting
Anticipazione crouch -> ruggito (mascella, braccio alzato) -> recoil rivale -> chest-beat rage con occhio rosso pulsante -> settle. Unico push-in. Audio synth ruggito/thump a -14,0 LUFS misurati pyloudnorm.

## Gate onesto
- Saturazione 0,664 PASS, contrasto 0,156 PASS (benchmark Mecha Cat 0,337/0,155).
- Dettaglio gradiente 0,0111 FAIL: sotto soglia monitor 0,025 e benchmark 0,0562, anche peggio della prima (0,0153) perche' forme piu' pulite/lisce. Non dichiarato salto film-3D.
- Video 540x960, 16 frame nativi 8 fps (CPU contesa dichiarata), output 24 fps minterpolate, 1,79 s ffprobe, motion 8,033, 0 congelati.
- Monitor semantico film-3D: FAIL. Renderer ellissoidi CPU originale, niente sculpt a topologia pulita, skinning vero o strand veri. Prossimo salto vero: trapiantare anatomia/acting su GLB v004 sculpt/strand Godot-Blender o hero GPU/PC, dettaglio in scena non in post.
- Zero spend, nessuna GPU, nessun merge.
