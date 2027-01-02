# PaletteColori3 — palette colori complete dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Modulo originale
`palette_colori3.py` (stdlib + numpy/Pillow), nessun asset esterno.

## Cosa è stato aggiunto
- **243 palette**: 12 famiglie × 20 varianti + 3 canoniche identità.
  Famiglie: arena-vulcano, aion-identita, rivale-gorilla, orbit-pianeti,
  oceano-turchese, lava-fuoco, oro-lusso, notte-cinema, anime-cel,
  caramella-pop, horror-ombra, ui-cockpit.
- Ogni palette ha **8 ruoli** pronti per il motore: fondo, ombra, medio,
  materiale, accento, accento2, luce, emissivo.
- **6 armonie** ruotate sulle varianti: analoga, complementare, triade,
  split-complementare, tetrade, monocroma.
- Palette canoniche fisse: `aion-canonica`, `arena-canonica`, `rivale-canonica`
  (identità non deve derivare con le varianti generate).
- Export pronti da integrare: `palette.json` (motore), `palette.css`
  (variabili sito), `palette.gpl` (GIMP/Krita).

## Gate misurato
- Palette 243, colori totali 1.944, **unici 1.470**.
- Saturazione media palette **0,4332**.
- Contrasto fondo/luce WCAG: medio **8,1**, minimo **4,67** →
  **243/243 palette sopra AA (4,5)**. Gate palette **PASS**.
- Proof scena arena (prima grigia → dopo `arena-canonica`):
  saturazione **0,6335** (benchmark Mecha Cat 0,337 PASS),
  contrasto **0,1763** (0,155 PASS),
  dettaglio **0,0043** (soglia monitor 0,025 / benchmark 0,0562 **FAIL**).
  Gate pixel **MISTO** onesto.
- Video proof 2,0 s 540×960, 24 frame nativi 12 fps → 24 fps duplicazione
  dichiarata, ciclo 7 palette, **frozen 0**, motion media 6,312,
  audio loudnorm −14 LUFS, ffprobe verificato.
- Invarianti: Aion sinistra 1 dente oro, rivale destra scala 1,615 solo
  occhio destro anatomico rosso, niente testo in scena.

## Gap onesto
Monitor film-3D resta **FAIL**: le palette sono complete e misurate, ma la
proof è una scena stilizzata piatta — le palette non creano sculpt, acting o
dettaglio. Livello animazione resta 55,1/100 finché forme/acting < 85.
Prossimo: applicare i ruoli palette ai materiali PBR/GLB v004 in
Godot/Blender e al grade 64 strati, con selezione palette per shot dal
color script. Nel merge raggruppato con approvazione Mirko: modulo +
palette.json/css/gpl + gate + report, PNG/MP4 fuori repo.
