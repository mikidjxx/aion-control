# Agente 1 ciclo 3 — pulizia mesh + frame shot2 spec v3 (2027-01-02)

## Correzioni
1. **Arena pulita**: rimossi componenti fluttuanti — schermo oro (gold, z7.0–8.87), cono stone far-side (z8.54–10.13) e suo cristallo (z9.94–11.06). Arena già merged per materiale: 7 oggetti. Export `aion-agente1-c3-arena-v004.glb`.
2. **Helper nascosto trovato**: ogni v003 personaggio contiene una `Icosphere` senza materiale (sfera bianca ai piedi nel primo tentativo, bocciato e corretto escludendola). Da rimuovere anche alla sorgente rig v003.
3. **Criniera più forte**: vertici mane scalati ×1.22 dal centro testa + texture oro saturazione ×1.30/valore ×1.12. **Teal corretto**: shark_skin desaturato ×0.55, valore ×0.92 (grigio-blu squalo, meno turchese saturo).
4. **Merge primitive per materiale + pose applicate** (statici render-optimized, rig resta nei v003): Aion 105→10 oggetti (idle f15), rivale 94→9 (idle f18), megalodonte 54→6 (fin_cut f20). Export v004-static GLB.
5. **Frame Blender shot2 spec v3**: 20mm, camera (0,−12.8,3.4), target (0.1,0.2,1.7), 720×1280 Cycles CPU 6 sample + denoise. Personaggi spostati verso centro (Aion x−2.2, rivale x2.15) perché a scala vera (senza sfera helper) il braccio rivale usciva dal quadro.
6. **Gate px PASS** (proiezione vertici reali): Aion box [85,568,251,785] h217px = atteso spec v3 esatto; rivale [369,434,690,785] h351px (+3,5% vs 339); scala 1,618 vs target 1,615; margini sx 85px/dx 30px (≥24). Megalodonte box [7,501,303,621], pinna visibile dietro Aion, corpo occluso dagli anelli tribuna.

## Proof
- `aion-agente1-c3-frame-shot2-v3.png`, `aion-agente1-c3-contact-prima-dopo.png` (c2 vs c3, nessun testo), `aion-agente1-c3-boxes-gate.json`, script `aion-agente1-c3-render-blender.py` (SKIP_RENDER=1 per solo gate).

## Va nel merge raggruppato (non mergiato da me)
Arena v004 pulita + 3 static v004 merged/posati + script + gate/report; aggiornare riferimenti arena v003→v004; rimuovere Icosphere helper dai rig sorgente.

## Gap onesto film-3D
Pulizia e gate veri, qualità ancora lontana dal benchmark: mesh primitive-composed, niente shell fur/normal map/acting facciale, texture procedurali sottili, primo piano vuoto scuro occupa metà frame, pinna megalodonte solo parzialmente leggibile, statici v004 senza rig (animazione resta sui v003). Prossimo salto: texture v005 con normal/roughness, rig skinning vero, pubblico mostruoso, hero Wan/LTX sui primi piani.
