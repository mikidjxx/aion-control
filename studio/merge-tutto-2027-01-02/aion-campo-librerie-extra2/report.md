# Campo Librerie Extra2 — librerie esponenziali extra2

Assi nuovi non coperti da Exp1 (pattern/layout), Exp2 (movimenti/acting),
Exp3 (colori/materiali/suoni): transizioni × camera × VFX potere × ambiente
× evento pubblico × meteo/particelle × ritmo beat × foreground.

- Assi: 24 × 18 × 20 × 16 × 12 × 10 × 8 × 9 = **1.194.393.600 ricette**
  generabili da seed deterministico.
- Campione materializzato: **2.048 ricette, 2.048 uniche**, invarianti arena
  verificate **2048/2048** (Aion sx 2,6m, 1 dente oro; rivale dx 4,2m,
  scala 1,615, solo occhio destro rosso, sinistro cicatrice; esattamente
  1 megalodonte; niente testo; 1 movimento camera/shot; flash ≤3/s).
- Proof prima/dopo: 1 ricetta fissa spenta ×12 vs 12 ricette Extra2 vive.
  Saturazione 0,1665 → **0,5161** (benchmark Mecha Cat 0,337),
  dettaglio gradiente 0,0026 → **0,0090** (benchmark 0,056, ancora FAIL),
  contrasto std 0,0635 → **0,174** (benchmark 0,155).
- Gate: **PASS** sui check libreria; zero spend, nessun merge.

## Gap onesto
Ricette parametriche + proof schematica 2D: lo spazio combinatorio non è
qualità automatica e i personaggi proof sono sagome, non film-3D. Ogni
ricetta applicata in scena Godot/Blender deve passare il gate monitor
Mecha Cat (dettaglio ≥0,056, acting facce/mani, audio sync −14 LUFS,
margini ≥24px) prima di essere presentata come miglioramento.

## Merge raggruppato (con approvazione Mirko)
Generatore + catalogo assi + gate + report; campione 2.048 JSON
rigenerabile da seed, proof PNG fuori repo.
