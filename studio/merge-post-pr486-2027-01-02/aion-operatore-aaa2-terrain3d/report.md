# OperatoreAAA2 — Terrain3D in AION

Meccanismi di Terrain3D (Godot 4, MIT) ricostruiti originalmente in `terrain3d_aion.py`
(solo numpy, nessun codice copiato): heightmap fBm 140m con 3 vulcani craterizzati,
arena Ø42m scolpita nella heightmap (piattaforma r13 piatta, fossato r13–17 a −2,6m,
gradinate r17–21), **regioni 32m** (25 regioni esportate in `terrain3d-godot.json`),
**clipmap LOD ad anelli** passo 1/2/4/8: 5.300 tris contro 28.800 pieni (**−81,6%**),
**splatmap 4 layer** da pendenza/altezza/crepe (basalto, cenere viola, lava emissiva
pulsante, oro orlo), **scatter istanziato** deterministico 420 istanze su maschera
pendenza fuori arena, fingerprint heightmap deterministica verificata.

Proof 2s push-in unico, 12 frame nativi 6fps (VM contesa load ~30) → 540×960 24fps
upscale+duplicazione dichiarati, audio rombo loudnorm −14 LUFS, ffprobe 2,0s,
motion 12,9 frozen 0. Fossato turchese con shimmer, esattamente 1 pinna megalodonte,
Aion sinistra 2,6m 1 dente oro cravatta oro, rivale destra 4,2m scala 1,615 solo
occhio destro anatomico rosso, niente testo in scena.

Gate Monitor ufficiale (`gate-benchmark.py` su frame proof): **PASS** —
saturazione HSV 0,741 (soglia 0,30, benchmark Mecha Cat 0,337), dettaglio 0,0488
(soglia 0,025, benchmark 0,0562: 87%), contrasto 0,1649 (0,14 / 0,155),
luminanza 0,2026. Prima terreno piatto: dettaglio 0,0057 contrasto 0,0902 FAIL.
Iterazioni oneste: camera con profondità invertita corretta, lava eccessiva dosata
nella splat, luminanza sotto soglia corretta con esposizione.

**Gap onesto, monitor film-3D resta FAIL:** è il sistema terreno vero e misurato,
ma il render proof è painter CPU flat-shaded, personaggi sagome-icona piccole senza
sculpt/skinning/strand/acting, scatter a confetti, piattaforma viola piatta.
Livello animazione resta 55,1/100. Prossimo: regioni/splat/clipmap in Godot vero
con Terrain3D o shader equivalente su arena GLB v004, PBR texture sui layer,
personaggi sculpt davanti, scatter GPU instancing sul PC di Mirko.
Nel merge raggruppato con approvazione Mirko: modulo+proof+gate+report+export JSON,
PNG/MP4 fuori repo. Zero spend, niente carta, nessun merge eseguito.
