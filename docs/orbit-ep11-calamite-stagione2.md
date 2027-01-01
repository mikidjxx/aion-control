# AION ORBIT Ep.11 — Pianeta Calamite (premiere Stagione 2)

Mirko: "integra tutto e migliora tutto ancora di piu". Questo episodio è la
prova visibile dell'integrazione completa.

## Cosa è integrato nel render

- **Cast 3D toon Blender** (`studio/cast3d_blender.py` +
  `studio/cast3d_toon_25d.py`): astronauta, criceto, alieno, Robotino,
  AION, carota modellati in Blender (primitive composte, materiali con
  subsurface approssimato, metallo, vetro trasparente vero, emissive),
  pose parametriche wave/run/wow/dance con braccia su pivot e mani con
  dita, espressioni occhi/bocca/sopracciglia. Render Cycles CPU (Eevee
  bloccato in VM: libEGL assente, verificato) su trasparente, poi finish
  toon 2.5D: outline inchiostro dall'alpha, rim azzurra, saturazione,
  subsurface glow. Sprite in `~/workspace/aion-cast3d-library` (fuori
  repo); fallback painted cast se mancano.
- **Spring simulation** (`studio/spring_sim_25d.py`): catene verlet con
  inerzia/vincoli per sciarpa del criceto e ciuffo dell'astronauta,
  follow-through vero; riusabile per capelli/cravatta/mantello/foglie.
- **Pattern/layout espanso**: catalogo 21.960 → 38.256 ricette (+74%),
  temi 12 → 16 (calamite, ombrelli, ghiaccioli, tamburi), motivi 36 → 48
  (magnet, umbrella, elevator, popsicle, drum, balloon, clock, shoe,
  remote, spoon, key, gear), cicli/espressioni/parti/layout/transizioni
  nuovi. Retrieve-first verificato: `search "calamite magnet ground"`.
- **Benchmark finish**: mani articolate esitazione ECU, materiali
  metallo/pietra/tessuto, portale vortice, rack focus, push-in tenuto,
  particelle di contatto, camera dutch/zoom punch, finish fotografico.
- **Ambiente scolpito a strati**: cielo con chiavi/cucchiai, montagne
  calamita, archi/pedistalli, piastre metalliche con rivetti, foreground
  sfocato, parallasse su scroll continuo.

## Gag (niente voci, criceto in evidenza e più grande)

Teleport sul Pianeta Calamite → cucchiai/chiavi/ingranaggi si appiccicano
all'astronauta, il criceto in bolla è immune e ride → Robotino incollato
alla calamita, carota arbitro → inseguimento con alieno tirato dalle
antenne → esitazione ECU mano tremante sul pulsante magnetico (rack focus
+ push-in) → preme: polarità invertita, tutto vola via, AION danza →
ritorno col cucchiaio clandestino sullo zaino e mini-calamita corona.

## Stagione 2 (bible `studio/orbit_bible.json`, `planets_season2`)

Calamite (done), Ombrelli, Ascensori, Ghiaccioli, Tamburi, Palloncini,
Orologi, Scarpe Giganti, Nuvole Solide, Telecomandi. Arco: il telecomando
riparato ha polarità instabile; ogni salto lascia un clandestino che
cambia la regola del pianeta successivo.

## Gap onesto vs benchmark film

Cast 3D vero ma da primitive composte: niente anatomia scolpita, capelli
simulati veri o tessuti PBR; pose a sprite (4 pose) non rig completo con
skinning; subsurface approssimato in shader 2.5D + Principled. Prossimi:
rig con ossa/skinning in Blender, più pose/interpolazione tra sprite 3D,
capelli a ciocche spring in 3D, ambiente Godot con cast 3D in scena.
