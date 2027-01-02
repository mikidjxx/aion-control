# DisneyReplica3 — AION Sculpt (meccanismi ZBrush replicati gratis)

Replica originale dentro AION dei meccanismi utili di sculpt digitale usati in pipeline
Disney/Pixar (ZBrush): nessun codice, asset o marchio proprietario copiato, zero spend,
nessuna carta.

## Implementato in `aion_sculpt.py`
- Brush engine su mesh vera (8.360 vertici / 16.500 triangoli per testa):
  inflate, clay, pinch, move, smooth, trim, con falloff smoothstep.
- Maschere di protezione: errore sui vertici mascherati misurato **0.0**.
- Alpha procedurali: scales (pelle Aion), fur (pelo rivale).
- Simmetria X automatica sugli stroke laterali (guance, arcate, zigomi).
- Dettaglio adattivo tipo dyntopo: micro-displacement dove la curvatura è alta.
- Ricette sculpt Aion (muso squalo, guance, arcate, mascella, cranio) e rivale
  (brow ridge, muso prognato, zigomi, cresta, mento), export OBJ riusabile nel motore.

## Gate misurato
- Stroke: Aion 9, rivale 7. Vertici mossi: 4.714 / 6.115.
- Displacement max: Aion 0,3815, rivale 0,4642.
- Prima → dopo: saturazione 0,5876 → 0,6202; dettaglio gradiente 0,0028 → 0,0061;
  contrasto 0,1285 → 0,1504.
- Video turntable 540×960, 48 frame, 24fps, 2,0s, motion 1,899, frozen 0.
- Identità: Aion 1 dente oro + criniera oro; rivale solo occhio destro rosso,
  sinistro cicatrice chiusa.

## Gap onesto
Gate tool PASS, monitor film-3D **FAIL**: dettaglio 0,0061 contro benchmark Mecha Cat
0,0562, mesh base sferica stilizzata, niente topologia pulita/retopo, subdivision
multires vera, polypaint o shell fur. Prossimo passo: applicare brush/mask/alpha
alle mesh GLB v004 dei personaggi (mai subdivision su mesh mergiate: OOM noto),
poi retopo e bake normali. Nel merge raggruppato con approvazione Mirko:
script + gate + report; PNG/MP4/OBJ fuori repo.
