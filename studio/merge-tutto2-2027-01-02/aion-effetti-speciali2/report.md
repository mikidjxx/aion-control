# EffettiSpeciali2 — intensificazione VFX

Proof 4s (48 frame nativi 12fps, output 24fps duplicazione dichiarata) su rig/mani grandi: aura spirale Aion, 5 anelli ruggito oro, shockwave pavimento, 150 scintille impatto, 260 braci a 3 strati parallasse, crepe lava pulsanti, polvere suolo, god rays vittoria, micro-shake impatto, vignetta.

Prima: {'saturazione': 0.3693, 'dettaglio_gradiente': 0.016, 'contrasto': 0.1989, 'clipping_alte': 0.0091, 'motion_medio': 4.332, 'frozen': 15, 'flash_eventi': 0}

Dopo: {'saturazione': 0.3931, 'dettaglio_gradiente': 0.0194, 'contrasto': 0.2131, 'clipping_alte': 0.0133, 'motion_medio': 7.184, 'frozen': 0, 'flash_eventi': 0}

Benchmark Mecha Cat: saturazione 0,337, dettaglio 0,0562, contrasto 0,155. Saturazione/contrasto/motion sopra soglia, frozen 0, flash 0; dettaglio 0,0194 sotto soglia monitor 0,025: gate pixel FAIL su dettaglio. Monitor film-3D FAIL onesto per mesh primitive sotto i VFX. Audio originale conservato. Zero spend, nessun merge.
