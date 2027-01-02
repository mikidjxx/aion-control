# VolumetricFog2 — nebbia volumetrica dentro AION

Modulo originale CPU `volumetric_fog2.py` (numpy, zero GPU, zero spend,
niente carta, nessun merge): integrazione della densità lungo il raggio
in 16 step con profondità di scena, estinzione Beer-Lambert, fase
Henyey-Greenstein (g=0.55), height fog più densa in basso, densità fbm
animata che deriva nel tempo, 4 sorgenti colorate (luna blu, 2 torce
arancio, lava rossa dal basso) + ambiente viola. Riferimenti solo per
ruolo/licenza (Godot fog MIT, Blender volumetrics GPL esterno, OpenVDB
MPL-2.0, three.js MIT), nessun codice copiato.

## Gate misurato (proof 2s, 24 frame nativi 12fps, output 540×960 24fps duplicazione dichiarata)
- Saturazione 0,629 → **0,486** (benchmark Mecha Cat 0,337 PASS)
- Dettaglio 0,0156 → **0,0236** (soglia monitor 0,025 FAIL di poco, benchmark 0,0562 lontano)
- Contrasto 0,167 → **0,175** (benchmark 0,155 PASS)
- Transmittanza media 0,737, motion 0,542, **frozen 0**, ffprobe 2,0s
- Invarianti: Aion sx 2,6m 1 dente oro cravatta oro; rivale dx 4,2m
  scala 1,615 solo occhio destro anatomico rosso; 1 megalodonte; niente testo

Iterazioni: v1 dettaglio 0,0035 su forme piatte → texture in scena
(stelle/pubblico/basalto/braci) + micro-contrasto preservato sotto la
fog → 0,0236. La fog ammorbidisce: è il tradeoff fisico atteso.

## Gap onesto
Monitor film-3D **FAIL**: fog volumetrica vera ma su scena proof
stilizzata con depth a zone, niente sculpt/skinning/strand. Prossimo:
`volumetric_fog()` su plate sculpt/GLB v004 con depth reale
Godot/Blender, densità OpenVDB per fumo vero, fasci occlusi dai
personaggi. Nel merge raggruppato con approvazione Mirko:
modulo+proof+gate+report, PNG/MP4 fuori repo.
