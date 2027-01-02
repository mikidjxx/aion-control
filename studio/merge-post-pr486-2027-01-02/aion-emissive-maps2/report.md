# EmissiveMaps2 — emissive maps dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Codice originale
numpy/Pillow, nessun codice/asset proprietario: ricostruiti i meccanismi generici
emissive RGB + strength separata (logica glTF KHR emissive strength, Unreal/Unity
emissive intensity, Blender Principled Emission), bloom selettivo HDR a soglia e
tonemap filmico ACES approx.

## Sistema
- 6 mappe tileable 256px, ognuna con 3 canali export PNG (18 file in `maps/`):
  lava (pozze emissive su basalto), oro (venature deboli dente/cravatta/anello),
  occhio_rosso (iride radiale strength fino a ~3,5), acqua (scintille turchesi),
  criniera (punte emissive radice→punta), fiamma (nucleo torcia strength fino a ~4,5).
- Animazione emissive: scroll UV lava/acqua, pulso occhio rosso sul chest-beat,
  flicker torce deterministico, anelli ruggito oro, braci, pulso globale al picco.
- `applica_emissive(base, emissive, strength)`: HDR lineare + bloom solo sopra
  soglia 1.0 (l'albedo non fiorisce, solo l'emissive vero) + ACES.

## Proof e gate (misurato, ffprobe verificato)
- Video 3,0s 540×960, 24 frame nativi 8fps (plate scena + strati emissive
  animati, VM contesa load >20), output 24fps duplicazione dichiarata, audio
  synth loudnorm −14 LUFS, motion 1,506, frozen 0.
- Prima (albedo senza emissive): saturazione 0,608 / dettaglio 0,0084 / contrasto 0,158.
- Dopo: saturazione 0,603 / dettaglio 0,0163 (1,9×) / contrasto 0,204.
- Benchmark Mecha Cat: 0,337 / 0,0562 / 0,155. Saturazione e contrasto PASS,
  dettaglio sotto soglia monitor 0,025: **gate pixel FAIL su dettaglio**.
- Copertura emissive al picco 35,1% dei pixel, clipping 0,38% (niente bruciature).
- Invarianti: Aion sinistra 2,6m, 1 dente oro, cravatta oro; rivale destra 4,2m
  scala 1,615, solo occhio destro anatomico rosso (sinistro cicatrice chiusa);
  esattamente 1 megalodonte; niente testo in scena.
- Iterazioni corrette: lava a fulmine (ridged) → pozze; anelli ruggito bruciati
  ridotti; pinna quadrata → triangolo; bloom raggio ridotto per preservare dettaglio.

## Gap onesto
Monitor film-3D FAIL: proof stilizzata ellissoidi, niente sculpt/skinning/strand
veri, dettaglio 29% del benchmark pieno. Le mappe sono pronte per i GLB v004:
prossimo passo applicarle come emissiveTexture+strength in Godot/Blender/WebGPU
su lava arena, occhio rivale, dente/cravatta oro e torce, con pulso guidato dai beat.
Nel merge raggruppato con approvazione Mirko: `emissive_maps2.py` + `proof.py` +
`gate.json` + `report.md` + mappe PNG testuali; video/PNG proof fuori repo.
