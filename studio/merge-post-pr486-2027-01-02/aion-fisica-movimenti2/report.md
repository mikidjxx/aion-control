# FisicaMovimenti2 — fisica dei movimenti dentro AION

**Gate fisica PASS, gate pixel PASS, monitor film-3D FAIL. Zero spend, niente carta, nessun merge.**

## Software integrato (vero, non solo studiato)
- **Pymunk 7.1.0 (MIT)** installato in `vendor/` locale (6,4 MB, fuori repo):
  motore Chipmunk2D — corpi rigidi, massa/inerzia, collisioni, attrito,
  restituzione, PinJoint, DampedSpring. Dipendenze cffi MIT-0, pycparser BSD-3.
  Uso commerciale in Italia ok.
- Studiati come meccanismi futuri, non installati: Bullet/PyBullet (zlib,
  ragdoll 3D su GLB), Rapier (Apache-2.0, WASM runner PC), Jolt (MIT,
  character controller). Matter.js MIT già integrato nel blocco software online.

## Adattatore cartoon AION originale (`fisica_movimenti2.py`)
- Root personaggio con inerzia infinita (sempre dritto, standard character
  controller), massa Aion 80 kg vs rivale 260 kg: il peso si vede nel recoil.
- Beat regia = impulsi fisici: affondo/morso 0,58s, shockwave ruggito 0,96s,
  chest-beat 2,08s, victory bounce 2,46s; slow-motion 0,45x all'impatto.
- Molle home smorzate: stagger e settle recitati, niente pattinaggio.
- Catena criniera 6 segmenti PinJoint: secondary motion vero che segue
  l'affondo e si assesta da sola.
- Detriti arena con gravità/rimbalzo/rotolamento/attrito, pareti arena.
- Squash-stretch da velocità con volume quasi conservato, piede piantato.
- Timestep fisso 1/240 (10 substep per frame 24fps), deterministico.

## Validazione contro teoria (prima della proof)
- Rimbalzo e=0,6: rapporto altezze misurato 0,36 = teoria e², errore 0,0%.
  (Iterazione onesta: prima 0,129 perché Pymunk moltiplica le elasticità
  dei due corpi; suolo portato a 1,0.)
- Proiettile: gittata 14,52 m vs teoria 14,46 m, errore 0,4%.
- Pendolo catena: periodo 2,912s vs teoria 2,837s, errore 2,7%.
- Errori corretti iterando: detriti che uscivano dall'arena e sprofondavano
  (pareti + suolo largo), root che ruotava fino a 2,2 rad (inerzia infinita),
  personaggi che affondavano (gambe compensano 96% gravità + molle tarate).

## Proof misurata
- Video 3,0s, 540×960, **72 frame nativi 24fps**, ffprobe verificato, audio
  synth sincronizzato ai beat, loudnorm misurato **−16,05 LUFS** (target −14
  non raggiunto in single-pass su clip corta, dichiarato).
- Saturazione **0,674** (benchmark Mecha Cat 0,337), dettaglio **0,0267**
  (soglia monitor 0,025, benchmark pieno 0,0562 non raggiunto), contrasto
  **0,157** (benchmark 0,155), motion 9,57, **0 frozen**.
- Fisica: penetrazione suolo max **0,0236 m**, recoil rivale **0,283 m**
  dal ruggito nonostante 260 kg, eventi beat registrati in `gate.json`.
- Invarianti: Aion sinistra 2,6 m, 1 dente oro, cravatta oro; rivale destra
  4,2 m scala 1,615, solo occhio destro anatomico rosso, sinistro cicatrice;
  esattamente 1 megalodonte; niente testo in scena.
- Prima: interpolazione lineare, rocce che sprofondano sotto il suolo,
  criniera-blocco rigida. Dopo: peso, contatto, rimbalzi e secondary motion.

## Gap onesto
La fisica è vera e validata, ma il rendering proof è 2D piatto: niente
sculpt/skinning/strand, criniera-catena schematica, dettaglio metà benchmark.
**Monitor film-3D resta FAIL** finché forme/acting < 85. Prossimo passo:
guidare con questi corpi/impulsi il rig GLB v004 in Godot/Blender (root +
catena criniera + detriti) e ragdoll Bullet sul rivale al KO.
Nel merge raggruppato con approvazione Mirko: `fisica_movimenti2.py` +
`proof.py` + `gate.json` + `registro.json` + `requirements.txt` + report;
vendor e proof binarie fuori repo.
