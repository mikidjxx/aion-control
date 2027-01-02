# Manuale 15 minuti → AION: sostituti gratuiti e roadmap

Fonte Mirko 2027-01-02: `AION_Manuale_Tecnico_Produzione_Cartone_15_Minuti.pdf`
v1.0 (18 pagine, sha256 a540e400…797). Spec: 900s, 24fps, 21.600 frame,
8 sequenze, ~150 shot, master 1080p, audio WAV 48kHz stem separati,
gate G0–G6, milestone M0→M4. Non è attestazione di qualità raggiunta.

Codice: `studio/manuale15_25d.py` (mappa completa requisito→sostituto/stato/gap,
validator timeline, stima render, guard cavernicoli) + `studio/cavernicoli_bible.json`.

## Verità sui numeri
- Render: 0,1s/frame=36min · 0,5=3h · 1=6h · 2=12h · 5=30h · 30=180h.
- Hero shot LTX 1/giorno quota ZeroGPU: 150 shot hero = ~150 giorni.
  Quindi 15 minuti benchmark NON si fa solo con quota gratuita giornaliera:
  serve mix Godot/2.5D interno per volume + hero LTX/Wan/Flow per shot chiave
  + eventuale GPU PC Mirko. Kaggle escluso commerciale, Lightning wallet 0.
- Master ~922MB locale, proxy sito ~84MB (limite import 100MiB).

## Batch 3 integrato
1. Mappa sostituti: 32 requisiti manuali → sostituti gratuiti attivi/parziali/
   da-costruire/manuali con gap onesto (Eevee→Godot software-GL, Krita→Design
   Studio, D1/compile_shot da costruire, ecc.).
2. Cavernicoli in libreria: duo giovane occhiali+lancia / adulto baffi+mazza,
   savana dorata, bible JSON, reference hashata in asset-library.
   Continuazione serie bloccata da guard finché AION non progredisce.
   Stessa identità duo nei benchmark astronauti pianeta-occhio e ragazzo-ombra.
3. Prova M1 animatic 20s 4 shot (timeline compilata, camera per shot) +
   prima/dopo: sprite procedurale vecchio vs reference benchmark.
   Animatic ≠ qualità finale: dimostra shot compiler/gate, non film-3D.

## Roadmap M0→M4
M0 benchmark runner PC · M1 20s 1 personaggio/ambiente · M2 60s lip-sync/checkpoint ·
M3 3min recupero interruzione · M4 15min visione integrale Mirko.
Prossimi pezzi: compile_shot.py Blender, schema D1 episodio, asset versionati
v001/hash, facial shape keys, kit ambiente modulare, gate G0–G6 in codice.
Upload sempre manuale, voci default inglese, zero spese, niente Quandela/Oracle.
