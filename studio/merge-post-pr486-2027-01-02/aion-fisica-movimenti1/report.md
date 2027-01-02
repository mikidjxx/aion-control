# FisicaMovimenti1 — fisica dei movimenti dentro AION

Software/app di fisica integrati come meccanismi originali (nessun codice
copiato, licenze in `registro.json`): Pymunk/Chipmunk2D e Box2D (MIT,
corpi rigidi/contatti), Matter.js (MIT, gia' in AION), Bullet (zlib),
Jolt (MIT), Rapier e MuJoCo (Apache-2.0), metodo XPBD per catene/cloth.

Modulo `fisica_movimenti.py` (stdlib+numpy, zero GPU/spend): corpi circolari
con gravita', restituzione, attrito, rotolamento e collisioni cerchio-cerchio
a substep; catene Verlet/XPBD per criniera e cravatta (follow-through);
molla smorzata per recoil del rivale; salto parabolico con squash-and-stretch
a volume conservato; foot-plant senza penetrazione; jerk come metrica fluidita'.

## Proof misurata (4s, 540x960, 96 frame nativi 24fps, audio sync)
- Prima naive: penetrazione suolo 26 px, follow-through cravatta 0 px, detriti fluttuanti, criniera/cravatta rigide, recoil 0.
- Dopo fisica: penetrazione post-step 0.0 px, follow-through cravatta 156.5 px, 30 detriti con 32 rimbalzi, energia dissipata 79.7%, residuo vincoli catene 0.237 px, recoil rivale max 9.3 px.
- Motion diff media 2.669, frozen 0, scala rivale/Aion 1.615, audio RMS -19.55 dBFS.
- Pixel: saturazione 0.5312 (benchmark Mecha Cat 0.337), dettaglio 0.0082 (0.0562), contrasto 0.1403 (0.155).
- Gate fisica: PASS; gate pixel: FAIL.

## Gap onesto
Monitor film-3D resta FAIL: la fisica e' vera e misurata, ma la proof e'
2.5D stilizzata (personaggi disegnati, niente sculpt/skinning/strand veri).
Prossimo: applicare lo stesso solver ai GLB v004 in Godot/Blender (ragdoll
recoil, cloth criniera/cravatta, detriti arena) e valutare Rapier WASM nel
runner PC di Mirko. Nel merge raggruppato con approvazione Mirko: modulo +
proof + gate + report + registro, video/PNG fuori repo.
