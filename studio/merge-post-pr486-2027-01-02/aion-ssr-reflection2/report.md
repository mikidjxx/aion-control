# SSRReflection2 — screen-space reflection dentro AION

Modulo originale `ssr_reflection2.py` (numpy/Pillow, zero GPU, nessun codice
esterno): per ogni pixel riflettente (fossato turchese + basalto lucido)
riflette il raggio vista sulla normale perturbata da increspature animate,
marcia in screen-space (max 56 passi da 2,4px) confrontando profondita
raggio e depth buffer, raffina l'hit con 4 iterazioni binarie, campiona il
colore colpito con blur da rugosita (5 tap) e peso Fresnel Schlick con
boost cartoon dichiarato, fade bordi schermo e passi, glint speculari
acqua. Auto-riflessione delle superfici riflettenti esclusa via hitmask.
Riferimenti solo ruolo/licenza: three.js SSRPass MIT, Godot SSR MIT,
Filament Apache-2.0; Unreal solo concetto generico.

## Gate misurato (media 24 frame nativi 270x480 @12fps)

- Saturazione 0.6194 -> **0.6071** (benchmark Mecha Cat 0,337)
- Dettaglio 0.0269 -> **0.0342** (soglia monitor 0,025, benchmark pieno 0,0562 non raggiunto)
- Contrasto 0.1834 -> **0.1847** (benchmark 0,155)
- Gate pixel: **PASS**; motion 5.711, congelati 0
- SSR: 38238 pixel riflettenti/frame, hit rate medio
  **0.5**, passi medi hit 32.97/56,
  Fresnel medio 0.0414, peso medio 0.4864
- Video 2.0s 540x960, output 24fps duplicazione dichiarata,
  audio synth loudnorm -14 LUFS
- Invarianti: Aion sinistra 2,6m 1 dente oro cravatta oro, rivale destra
  4,2m scala 1,615 solo occhio destro anatomico rosso, 1 megalodonte,
  niente testo in scena

Iterazioni oneste: v1 hit immediati sulla stessa superficie (passi medi
1,1) corretta con hitmask anti auto-riflessione; normale troppo inclinata
raggio quasi orizzontale hit rate 0,15 corretta a normale pavimento;
riflessione invisibile su basalto scuro corretta schiarendo superficie e
peso cartoon.

## Gap onesto

Monitor film-3D resta **FAIL**: SSR vero e misurato ma su personaggi proof
primitivi disegnati, niente sculpt/skinning/strand; limite SSR dichiarato:
riflette solo cio che e a schermo, hit rate 0.5 perche
molti raggi escono dal quadro o colpiscono cielo. Prossimo: stesso
`ssr()` su plate Godot/Blender con depth/normali veri da GLB v004,
roughness per materiale PBR, temporale con history buffer. Nel merge
raggruppato con approvazione Mirko: modulo + proof + gate + report,
PNG/MP4 fuori repo. Zero spend, niente carta.
