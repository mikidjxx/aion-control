# AION ORBIT Ep.7 — Pianeta Denti + salto qualità finitura dipinta

Hook: "The whole planet bites back... on the beat."
20s, 720×1280 nativo, 60fps, niente voci, criceto in evidenza.

## Beat
Teleport su molare → mascella gigante morde sul beat (5 morsi) → corsa tra
i molari con salti sincronizzati → zipline filo interdentale sul
cratere-carie → surf onda dentifricio menta → spazzolone gigante e schiuma
→ twist: denti puliti che brillano, danza con scintille → mini-dente
clandestino sullo zaino, teleport cliffhanger. Max 2 protagonisti, una
camera move per beat, niente testo in scena.

## Salto qualità (`studio/quality_finish_25d.py`)
- **Nativo 720×1280**: Ep.6 renderizzava 540×960 e upscalava; Ep.7 no.
- **Sprite supersampled SS=3** ridotti LANCZOS + unsharp: contorni lisci.
- **Finitura dipinta Livello 2+**: ombre morbide sfumate ritagliate, luce di
  contorno (rim) azzurra, specular puntuali, guance con glow subsurface,
  texture pennello mascherata, casco con doppio riflesso vetro.
- **Materiali definiti**: smalto dentale con gradiente cilindrico, bande
  cel morbide, gloss saliva, crepe sottili, contorno inchiostro variabile;
  gengiva con subsurface rosa, AO e gloss umido; radici sepolte nella
  gengiva.
- **Profondità reale 6 piani**: cielo/pianeta-dente, montagne-dente lontane
  sfocate (DOF), mascella, suolo molari, personaggi, FG siluette sfocate
  che incorniciano — parallasse differenziata su scroll continuo.
- **Luce fotografica**: glow, ombre di contatto morbide, bloom sulle alte
  luci, aberrazione cromatica leggera, vignetta, grana pellicola, curva
  colore; zoom punch sui morsi, dutch leggero, shake sugli impatti.
- Libreria memoria cresciuta a 492 record (ambiente denti, sprite dipinti,
  mini-dente, spazzolone, gag morso, finitura fotografica) con recipe
  riutilizzabili dal motore.

## Gate
Dinamismo frame-diff misurato in render, obiettivo ≥839/s (record Ep.6),
frozen ~0%. Se sotto gate: più scroll/shake/particelle, non si pubblica.

## Gap onesto
Personaggi ancora procedurali dipinti, non 3D Disney né generazione IA:
il salto è finitura/resa/profondità, non anatomia nuova. Prossimo salto:
pose dipinte di finitura per il cast, ambienti scolpiti Godot, RIFE/
upscale su GPU quando disponibile.
