# Batch 1 — Programmi gratis + QA Gemini (2027-01-01)

## 1. Programmi (`studio/free_programs_25d.py`, riusato ed esteso)
Veri/installati in VM e testati headless: darktable-cli (GPL-3, grade keyframe),
Tiled (GPL/BSD, `--export-map` TMX→JSON + render layout; questa build non ha
`--export-image`), Blender 4.2.9 (GPL-3), Godot 4.8 (MIT), Pencil2D (GPL-2).
Senza binario ma reali via formato: LDtk (MIT, livelli JSON letti/scritti),
Material Maker (MIT) con fallback interno dichiarato: mappe PBR procedurali.
Catalogati con licenza + guida manuale sul PC (`manual_guide()`), NON installati:
Krita, OpenToonz (BSD-3), Natron, Kdenlive/Shotcut-melt, Ardour, OBS, Inkscape
(apt bloccato da libpoppler hatch), Synfig, Meshroom (MPL-2), COLMAP (BSD-3),
Audacity, LMMS, RawTherapee, GIMP. ArmorPaint escluso: a pagamento.
Gli output restano di Mirko: GPL/MIT coprono il software, non i video.

## 2. QA Gemini (`studio/gemini_qa_25d.py`)
keyframe → Gemini multimodale (pool custom.gemini / -sorella / -fratello,
helper dei connettori, chiave solo via surrogate) → JSON {score, verdict,
defects, fix_hint} → gate accetta (≥70) / rigenera con fix_hint / rifiuta.
Quota guard su file: max 400 richieste/giorno per account, rotazione su
account con più quota, 429 = account pieno per oggi. Fallback dichiarato:
gate interno PIL (contrasto/esposizione/saturazione/bordi). Solo brief cartoon
e keyframe AION: mai dati sensibili. Free tier, niente billing.
Verifica reale 2027-01-01: 2 chiamate vere, rotazione gemini→sorella,
provino layout rifiutato 10/100 → 25/100 con difetti concreti.

## 3. Pipeline + sito (`studio/pipeline_qa_25d.py`, `public/index.html`)
descrivi (describe_25d) → keyframe layout → grade darktable → QA loop →
`publish_metadata.json` EN (titolo/caption/hashtag preset) + report JSON.
Card stato in Motore live (`programsQaPanel`). Nessuna pubblicazione automatica.
Limite onesto: il keyframe della pipeline è un provino layout; il QA va
applicato ai keyframe veri del motore (render Level 2+/3D), che il gate
accetterà solo se davvero buoni.
