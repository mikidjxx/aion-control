# LuciVolumetriche2 — luci volumetriche dentro AION

Modulo originale `luci_volumetriche2.py` (numpy, CPU, zero GPU, zero spend):
ray marching 26 step nel volume nebbia/fumo, estinzione Beer-Lambert,
fase Henyey-Greenstein g=0.55, occlusione dalla mappa di profondità
(i personaggi tagliano i raggi), densità procedurale animata.
Sorgenti: shaft lunare diagonale, glow lava dal fossato, alone dorato
sul picco del ruggito, rim rosso-viola dietro il rivale.
Riferimenti solo per ruolo/licenza, non copiati: Blender volumetrics GPL
(processo esterno), Godot volumetric fog MIT, three.js MIT.

## Proof misurata
36 frame nativi 270×480 @12fps, output 540×960 24fps duplicazione dichiarata,
durata ffprobe 3,0s, audio synth. Prima iterazione con alone dorato bruciato
bianco corretta (intensità ridotte, crepe lava diradate) e ri-misurata.

| metrica | prima | dopo | benchmark Mecha Cat |
|---|---|---|---|
| saturazione | 0,3763 | 0,3186 | 0,337 FAIL |
| dettaglio | 0,0069 | 0,0076 | 0,0562 FAIL |
| contrasto | 0,1203 | 0,1718 | 0,155 PASS |
| motion | 0,142 | 0,487 | frozen 0 PASS |

Invarianti: Aion sx 2,6m 1 dente oro cravatta oro, rivale dx 4,2m scala 1,615
solo occhio destro anatomico rosso, esattamente 1 megalodonte, niente testo.

## Gap onesto
Gate pixel misto, monitor film-3D FAIL: il volume è vero (shaft, nebbia,
glow lava leggibili e animati) ma la scena base è stilizzata a ellissoidi,
niente sculpt/skinning/strand; saturazione scende perché la nebbia schiarisce.
Prossimo: applicare `volumetric()` su plate sculpt/GLB v004 con depth reale
Godot/Blender e grade 64 strati per recuperare saturazione.
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate + report,
proof binarie fuori repo.
