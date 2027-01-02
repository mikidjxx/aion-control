# GPUReplace4 — FoveaVault64 (sostituire GPU, risultati migliori)
Idea: la GPU ricalcola ogni pixel ogni frame. AION no.
1. Plate bake costoso una volta (64 micro-strati).
2. Delta-shading temporale economico su tutto il frame (prev_out + delta_input x1.35).
3. Solo tile semantici cambiati forte (diff>0.03, 29.6%) ri-elaborati a 64 strati, cluster ROI con halo.
4. Fallback dirty>70% (camera violenta) -> full-frame, niente ghosting.
Misure (6 frame veri v009 180x320, VM contesa load~6-8): wall speedup 1.67x, lavoro-pixel expensive 1.26x (plate incluso; steady-state ~1.33x), PSNR vs full 30.47dB contro naive 1/4 17.77dB, dettaglio 0.0346 > full 0.0324 e > input 0.0272, saturazione 0.572 vs full 0.582, frozen 0.
Gate complessivo FAIL onesto: speedup lavoro <1.5x su clip acting-heavy corta (plate non ammortizzato). Qualita PASS.
Stack moltiplicativo con TileReuse/LightVault/TemporalVault/Swarm/cache pattern: ogni sistema taglia un asse diverso (pixel, luci, sample, nodi, tile). Shot lunghi/statici ammortizzano plate.
Gap: proof post su frame esistenti, non sculpt/acting nuovi; dettaglio 0.0346 < benchmark Mecha Cat 0.0562; monitor film-3D resta FAIL.
