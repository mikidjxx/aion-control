# LuciVolumetriche3 — integrazione in AION

Software/app di riferimento (meccanismi replicati originalmente, nessun
codice/asset proprietario copiato, zero spend, niente carta):

| App | Meccanismo integrato | Nota licenza |
|---|---|---|
| Blender Eevee/Cycles Principled Volume | densità, estinzione esponenziale, anisotropia | GPL: solo processo esterno, qui replica originale |
| Godot FogVolume / volumetric fog | nebbia in quota con densità FBM animata | MIT: integrabile |
| Unreal Volumetric Fog | griglia froxel a risoluzione ridotta + ricomposizione | proprietario: solo meccanismo generico |
| Houdini Pyro / Arnold volume | fase Henyey-Greenstein, coni di luce, god-ray streaks | proprietari: solo meccanismo generico |

Modulo: `luci_volumetriche.py` (solo numpy/Pillow, già nel motore).
64 micro-strati di integrazione lungo il raggio (regola Mirko), griglia
froxel 180×320 ricomposta a 540×960, campi statici in cache (quota, FBM,
strie, luce per sorgente), 4 sorgenti arena: luna viola dall'alto, lava
sinistra/destra con flicker lento, alone oro sul beat del ruggito.
Occlusione approssimata dalle silhouette, rolloff alte luci anti-sbiancamento,
140 braci nel volume. Audio synth originale, loudness misurato ≈−14,3 LUFS.

## Proof
Plate arena v009 (216×384, upscale lanczos dichiarato), 24 frame nativi
12fps pingpong, output 540×960 24fps duplicazione dichiarata, 2,0s ffprobe.

Gate misurato (media frame): saturazione 0,419→0,408 (benchmark Mecha Cat
0,337 PASS), contrasto 0,165→0,185 (0,155 PASS), dettaglio 0,0104→0,0105
(soglia monitor 0,025, benchmark 0,0562 **FAIL**), motion 7,32, frozen 0,
flash 0. Prima iterazione bocciata e corretta: volume troppo forte
sbiancava i personaggi (saturazione 0,366, dettaglio in calo).

## Gap onesto
Monitor film-3D resta FAIL: il volume è post su plate mesh primitive
upscalate, il dettaglio non nasce dalle luci volumetriche. Prossimo:
volume in scena Godot (FogVolume vero con depth) su sculpt/strand, coni
agganciati alle torce/lava della scena, densità da depth buffer reale.
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate +
report + registro, proof binarie fuori repo.
