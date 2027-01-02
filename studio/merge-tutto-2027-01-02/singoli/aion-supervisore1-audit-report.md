# Supervisore1 — grafica e librerie vs Mecha Cat

Verdetto globale: **FAIL film-3D**. Zero spend, nessun merge. Audit snapshot 2027-01-02 05:54 CET su proof/gate disponibili; agenti senza proof completa al cutoff sono FAIL consegna, non promossi.

Benchmark tratti: forme rotonde scolpite, materiali PBR morbidi/riflessi, facce grandi recitanti, soggetti 25–60%, profondità vera, sat 0,337, dettaglio 0,056, contrasto 0,155, audio sync circa −14 LUFS. Mai copiare personaggi/storia.

## Score e spinta obbligatoria
- GraficaSup1 sculpt 35 FAIL: completare dopo/video/gate; sculpt teste/mani su mesh pulita, shell strand naturale, dettaglio ≥0,040.
- GraficaSup2 shader 68 FAIL: luci/colori migliorati ma dettaglio 0,0243 = 43% benchmark e mesh primitive; niente altro grade finché geometria/materiali in scena non salgono, sat target 0,30–0,38 senza oversaturare.
- GraficaSup3 acting 52 FAIL: jerk −37,7% buono, ma margini −51/−116px e PASS_scena=false; rifare camera/margini ≥24px, soggetti grandi, frozen 0.
- GraficaSup4 ambienti 48 FAIL: proof 2.5D piatta, sat 0,208, dettaglio 0,0086, personaggi assenti; portare strati in arena GLB/Godot con occlusione/DOF veri.
- GraficaSup5 colori 74 FAIL semantico: pixel PASS (sat 0,434, dettaglio 0,0255) ma non salto; applicare LUT alla scena sculpt/acting e ridurre clipping.
- GraficaSup6 suoni/camera/VFX 20 FAIL: consegnare proof con audio sync −14 LUFS, cue morso/ruggito/occhio, camera margini.
- LibrerieExp1 42 FAIL: 2.038.431.744.000 ricette non sono qualità; materializzare 100 ricette in layout Godot/Blender, contact diversity + gate monitor, scartare tile schematiche.
- LibrerieExp2 30 FAIL: consegnare movimenti applicati a rig, jerk/contatto/margini misurati, frozen 0.
- LibrerieExp3 55 FAIL: 22.128 record parametrici; applicare palette/materiali/suoni in scena, proof A/B stessa camera e loudness misurata.

## Protocollo supervisore
1. Ogni consegna: prima/dopo stessa camera, nativo dichiarato, gate pixel + semantico.
2. Semantico FAIL = torna all'agente con asse debole; non presentarla a Mirko come salto.
3. Iterare asse più debole: dettaglio ≥0,040 intermedio, ≥0,056 benchmark; margini ≥24px; scala 1,615; Aion sx/rivale dx; 1 megalodonte; 1 dente oro; solo occhio destro rivale rosso; niente testo.
4. Librerie contano solo materializzate in scena 3D; conteggi combinatori da soli respinti.
5. Audio sync −14 LUFS su ogni proof; merge solo raggruppato con approvazione Mirko.
