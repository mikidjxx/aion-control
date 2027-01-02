# LuciVolumetriche1 — integrazione in AION

Software/app gratuiti di riferimento (ruolo/licenza, nessun codice copiato):
Blender volumetrics (GPL, processo esterno separato), Godot fog/volumetric
(MIT), OpenVDB (MPL-2.0), three.js (MIT). Meccanismi generici reimplementati
originalmente in `luci_volumetriche.py` (numpy/PIL, zero dipendenze nuove,
zero spend, niente carta):

- Raymarching densita' 10 step con transmittanza Beer-Lambert
- Fase Henyey-Greenstein (forward scattering nei fasci)
- 4 coni volumetrici animati: luna blu, 2 torce arancio con flicker/sway,
  lava dal basso; height fog viola arena
- God rays radiali con occlusione proxy da luminanza
- Pulviscolo che sale dentro i fasci

Proof su plate v009: 24 frame nativi 360x640 @12fps, output 540x960
24fps upscale+duplicazione dichiarati, 2,0s ffprobe, audio synth.
Iterazioni oneste: v1 invisibile (motion 0,05), v2 fasci a streak stretti,
v3 coni larghi morbidi visibili.

Gate: saturazione 0,4221 -> 0,4548 (benchmark Mecha Cat 0,337 PASS),
contrasto std 0,1819 -> 0,1879 (benchmark 0,155 PASS), dettaglio gradiente
0,0153 -> 0,0141 (soglia monitor 0,025 / benchmark 0,0562 FAIL: la nebbia
ammorbidisce), motion 0,699, frozen 0, transmittanza media 0,8235.
Gate pixel complessivo FAIL/misto, monitor film-3D resta FAIL.

Gap: volumetria su plate 2.5D con profondita' proxy da luminanza, non
volume 3D vero in scena; cono lava a rombo da mascherare col fossato.
Prossimo: densita' da depth Godot/Blender + OpenVDB esterno per fumo vero,
fasci occlusi dai personaggi, dettaglio in scena non in post.
Merge raggruppato con approvazione Mirko: modulo+proof+gate+report,
PNG/MP4 fuori repo.
