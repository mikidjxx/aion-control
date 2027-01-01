# Ep.8 Pianeta Eco Visiva — cast dipinto + ambiente Godot

Hook: "Everything you do echoes back... five times."
20s, 720x1280 nativo, 60fps, niente voci, criceto in evidenza.

## Integrazioni di questa tappa

- **Cast dipinto completo** `studio/painted_cast_25d.py`: astronauta,
  criceto, alieno, Robotino, AION (criniera, testa squalo, dente oro,
  smoking, cravatta gazzella), carota arbitro — 6 personaggi x 4
  espressioni (felice/wow/determinato/risata), supersampling SS=3,
  ombre morbide, specular, guance glow, texture pennello, rim azzurra.
  Foglio cast: `aion-cast-dipinto-livello2-sheet.png`.
- **Ambiente scolpito Godot** `studio/godot_echo_env/`: canyon di
  cristallo, 7 archi eco torus emissivi pulsanti, 26 monoliti prismatici,
  34 cristalli, pianeta con anello, nebbia atmosferica, ombre
  direzionali, key/fill/rim. 90 frame 720x1280 in ~55s (software GL),
  dolly+orbit nel percorso di render Ep.8 (ping-pong + parallasse 2D).
- **Eco visiva**: 5 copie ritardate tinte arcobaleno con pose reali
  t-delay per entrambi i protagonisti; coro di copie ballanti con
  alieno/Robotino/carota; AION cameo che applaude con eco; mini-eco
  clandestino sullo zaino.
- **Camera grammar benchmark**: wide, medium coro, ECU faccia criceto,
  ECU pulsante rosso teleport (gag escalation), zoom punch sui clap.
  Vedi `docs/benchmark-qualita-film.md`.
- **Interp/upscale** `studio/interp_upscale_25d.py`: RIFE/Real-ESRGAN
  veri bloccati (torch assente, nessuna GPU, RAM libera bassa);
  equivalenti misurati su clip Ep.7: minterpolate 30->60fps
  (177 frame, 104.7s per 3s — lento, selettivo), upscale anime
  540x960->720x1280 PSNR 37.3dB vs nativo in 7.9s. Politica: nativo
  60fps/720x1280 quando possibile (Ep.8 e' nativo).
- **Libreria memoria**: 492 -> 506 record (canyon Godot, 4 personaggi
  dipinti, gag eco/coro/inseguimento/pulsante, fx interp/onda,
  benchmark, camera grammar).

## Metriche

- Dinamismo: vedi report consegna (gate > 853/s Ep.7, frozen 0%).
- Audio: musica+SFX con eco a cascata pulito, loudnorm -14 LUFS, no voci.

## Gap onesto

Personaggi ancora sprite dipinti 2.5D, non 3D film; mani senza dita
articolate; ambiente Godot software-GL con sky piatto compensato in 2D.
Prossimi tratti benchmark: mani/dita recitanti, materiali pietra/sabbia/
tessuto, rack focus, portale vortice, cast 3D Godot/Blender toon.
