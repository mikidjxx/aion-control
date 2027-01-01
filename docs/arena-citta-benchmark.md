# AION Arena Città — benchmark "tipo questo video" integrato

Reference di Mirko (2027-01-01): città futuristica candy, mostro che carica e
ruggisce, robot che atterra, combattimento con pugno energia, mostro stordito
con stelle, petto robot che si apre sul pilota carino in cockpit, wink con
occhiali. **Tratti tecnici analizzati, personaggi/IP non copiati**: cast e
città AION originali.

## Tratti benchmark → integrazione motore

| Tratto reference | Integrazione AION |
|---|---|
| Città ricca, profondità, vegetazione, anelli volanti | `studio/godot_arena_city/` Godot 4.8: 32 torri cupola, 26 alberi caramella, 9 anelli emissivi, piazza lucida, nebbia, ombre, camera dolly+tracking, 90 frame 720×1280 |
| Riflessi piazza | riflesso personaggio sfocato sotto i piedi + strisce/ring emissivi Godot |
| Personaggi scolpiti, materiali pelliccia/metallo/occhi glow | `studio/arena_city_25d.py`: mostro turchese originale (ciuffi, macchie, pancia crema, corna, occhi glow), robot bianco/arancio (pannelli, visiera cyan, core), criceto pilota (casco, cuffie, guance) — supersampled Livello 2+ |
| Peso/contatto: polvere, crepe | `dust_puff`, motif `crack`, ombre contatto, squash, shake |
| Coreografia anticipazione-impatto-reazione | beat carica → ruggito → atterraggio → schivata → carica energia → pugno → dizzy stelle → reveal |
| Acting facciale | pose mostro charge/roar/swing/hit/dizzy/sit/wave, robot land/stance/dodge/punch/hero/wave, morph pose |
| Camera tracking/push/ECU | tracking carica, push-in tenuto ruggito e reveal, rack focus petto, zoom punch ai beat |
| Cockpit schermi/pulsanti/leve | `cockpit_scene`: finestrone città, sedile, 3 schermi pattern animati, 10 pulsanti glow, 2 leve, pilota wink/occhiali |
| Reveal gag a tempo | petto si apre (11–13s) → cockpit pieno (13–16.5s) → finale amicizia |
| Colore/luce bloom/DOF | grade Godot, photographic finish, foreground pattern sfocato, particelle |

## Pattern/layout espanso

Tema `citta` + 12 motivi (tower, dome, candy-tree, plaza-ring, cockpit,
screen, lever, robot-fist, horn, dizzy-stars, energy-orb, crack) + layout
arena-fight/cockpit-reveal/city-charge/hero-landing + transizioni
energy-punch/chest-open/dizzy-stars/hero-landing.
Catalogo ricette **38.256 → 49.722** (+30%), retrieve-first verificato.
Libreria memoria **532 → 540 record**.

## Campione

`studio/arena_sample.py` → `aion-arena-citta-caramella.mp4` 20s 720×1280
nativo 60fps, niente voci/testo, criceto pilota protagonista del reveal e
del finale. Audio musica+SFX (passi, ruggito, atterraggio, pugno, beep
cockpit), loudnorm −14 LUFS.

## Gap onesto vs benchmark

Reference è 3D da film/generazione IA: anatomia scolpita, pelliccia e
metallo PBR, riflessi veri, mani articolate in 3D. AION qui è ibrido
ambiente 3D Godot + cast dipinto 2.5D Livello 2+: volume e materiali
approssimati, morph pose non rig con skinning, riflessi simulati.
Prossimi tratti: cast arena in Blender con rig/ossa, materiali PBR Godot
per robot/mostro, riflessi planari veri, capelli/pelliccia a shell.
