# FisicaMovimenti3 — app/software fisica movimenti integrati in AION

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Software di riferimento (meccanismi, non codice copiato)
| Software | Licenza | Meccanismo integrato originalmente |
|---|---|---|
| Box2D | MIT | corpi rigidi, impulsi, restituzione/attrito → `CorpoCerchio` |
| Chipmunk2D / Pymunk | MIT | solver vincoli → `VincoloDistanza` |
| Rapier | Apache-2.0 | timestep fisso deterministico 120 Hz |
| Bullet | zlib | vincoli iterativi, secondarie soft |
| Matter.js | MIT | integrazione Verlet, catene → `Particella`/`CatenaSecondaria` |

Modulo `fisica_movimenti3.py`: sola stdlib, metri/secondi, deterministico.
Componenti: root balistico con anticipazione/squash a molla, corpi rigidi
circolari con rimbalzo/attrito/rotazione, catene Verlet secondarie
(criniera, cravatta), molle smorzate (recoil rivale, squash), impulsi
(ruggito → onda d'urto su rivale e detriti; chest-beat → secondo scossone).

## Proof misurata (3 s, 72 frame nativi 24 fps, 540×960, audio loudnorm −14 LUFS)
- Apice salto Aion **1,036 m** (parabola vera, non triangolo lineare), 1 atterraggio
- Penetrazione suolo: prima cinematico **0,57 m** sotto la piattaforma →
  dopo **0 residua** a fine substep (pre-correzione max 0,035 m)
- Errore residuo vincoli catene **1,07%** del segmento (30 iterazioni solver;
  con 10 era 4,4% e il gate bocciava: corretto iterando)
- 14 detriti, **36 rimbalzi**, restituzione misurata media **0,472**
- Recoil rivale max **0,093 m** da impulso ruggito, poi molla di ritorno
- Deterministico: hash stati identico a doppia simulazione
- Frozen **0**, motion medio 2,737; saturazione 0,624 e contrasto 0,156
  sopra benchmark Mecha Cat (0,337 / 0,155)
- Invarianti: Aion sinistra 2,6 m 1 dente oro cravatta oro, rivale destra
  4,2 m scala 1,615 solo occhio destro anatomico rosso (sinistro cicatrice),
  esattamente 1 megalodonte, niente testo in scena

**Gate PASS** (fisica + determinismo + frozen + pixel saturazione/contrasto).

## Gap onesto
Monitor film-3D resta **FAIL**: la proof è schematica piatta (dettaglio
0,0037 vs benchmark 0,0562), serve a provare la fisica, non il look.
Il valore è il motore: salto/atterraggio, secondarie, detriti, recoil e
squash ora sono simulati e misurabili invece che keyframati a occhio.
Prossimo: agganciare root/catene/molle ai GLB v004 in Godot/Blender
(bone secondarie criniera/cravatta, detriti istanziati), ragdoll 2 ossa
per KO, e usare gli impulsi per sincronizzare VFX/audio ai beat.

Nel merge raggruppato con approvazione Mirko: `fisica_movimenti3.py` +
`proof.py` + `gate.json` + `report.md`; PNG/MP4 fuori repo.
