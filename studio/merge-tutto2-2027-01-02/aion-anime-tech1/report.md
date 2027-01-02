# AnimeTech1 — tecnologie anime dentro AION

Zero spend, nessuna GPU, nessun merge, nessun sotto-agente. Codice originale
`anime_tech.py` (numpy/PIL): nessun codice copiato da software anime
proprietari o open source, nessun personaggio/stile di serie imitato.

## Software anime studiati (solo ruolo/licenza, registro.json)
- OpenToonz BSD-3-Clause e Tahoma2D BSD-3-Clause: x-sheet, livelli cel,
  compositing studio. Meccanismi ricostruiti originali.
- Blender Grease Pencil GPL: 2D in spazio 3D; resta processo esterno
  separato gia' in uso, output dell'utente.
- Krita GPL-3, Synfig GPL-3, Pencil2D GPL-2: mai linkati nel motore,
  al massimo esterni separati.
- CLIP STUDIO / Toon Boom / TVPaint / CACANi proprietari: mai comprati
  ne' copiati; solo meccanismi generici di produzione ricostruiti.

## Tecnologie integrate (9)
1. Cel shading 3 toni a bande dure (`cel_shade`) — superfici definite.
2. Inchiostro line-art Sobel + line boil controllato (`ink_lines`).
3. Screentone manga nelle ombre (`screentone`).
4. Satsuei glow/halation compositing (`satsuei_glow`).
5. Speed lines radiali sullo sfondo (`speed_lines`).
6. Smear frame obake al picco (`smear_frame`).
7. Impact frame monocromatico 1-2 frame (`impact_frame`).
8. Timing ones/twos/threes + tame-tsume, x-sheet (`xsheet`,
   `drawing_index`): si renderizzano solo i disegni unici, risparmio CPU.
9. Camera multiplane parallasse 1/Z (`multiplane`) per strati
   pattern/layout esistenti.

## Proof misurata (frame arena v009, 540x960, 2s, 24fps, 48 frame)
- Saturazione 0,4308 -> 0,4649 (benchmark Mecha Cat 0,337)
- Dettaglio gradiente 0,0113 -> 0,0336 (soglia monitor 0,025;
  benchmark pieno 0,0562 non raggiunto)
- Contrasto 0,1672 -> 0,2100 (benchmark 0,155)
- Disegni unici 21/48 frame (threes->twos->ones impact->twos),
  motion medio tra disegni 22,67, frozen non intenzionali 0
- Impact frame rilevati esattamente 24-25; speed lines copertura 4,26%
  misurata a mezza risoluzione; audio synth whoosh/thump/sparkle
  peak 0,89 RMS 0,1124, cue impact a 1,0s
- Gate PASS 8/8 (gate.json). Identita' base v009 preservata:
  Aion sinistra, rivale destra, solo occhio destro rivale rosso,
  niente testo in scena (etichette solo fuori scena nel prima/dopo).

## Gap onesto (monitor semantico film-3D resta FAIL)
- Pipeline post CPU su mesh primitive v009: cel/screentone/ink non
  creano sculpt, rig o acting nuovi; bande cel dure sul pelo grigio
  e screentone da dosare per materiale.
- Dettaglio 0,0336 sopra soglia monitor ma sotto benchmark 0,0562.
- Ultimo hold settle esteso (frame 46-47 riusano il disegno 44) per
  timeout VM contesa load ~20 durante la proof; dichiarato.
- Prossimo: cel+ink come shader in scena Godot/Blender, x-sheet
  collegato ai beat acting morso/ruggito/occhio, speed/smear/impact
  agganciati a cue VFX/audio esistenti, maschere speed-line in cache.

## Merge raggruppato (con approvazione Mirko)
`anime_tech.py`, `proof.py`, `finish.py`, `registro.json`, `gate.json`,
`report.md`. PNG/MP4/WAV fuori repo.
