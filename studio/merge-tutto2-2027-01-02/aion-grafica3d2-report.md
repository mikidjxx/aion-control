# Grafica3D2 — grafica 3D intensificata (proof + gate)

Renderer 3D originale CPU (nessuna GPU, zero spend): ellissoidi scolpiti con
depth-buffer per-pixel e normali analitiche, materiali PBR-toon (wrap diffuse
SSS, speculare Blinn domato, fresnel rim oro/rosso, emissive), shell-strand
criniera Aion (84+34 ciocche cadenti) e pelo rivale, 210 tratti di pelo veri
su torso/gambe, arena prospettica (cielo tramonto, luna, vulcani con colate,
pubblico mostruoso, fossato turchese con esattamente 1 pinna megalodonte,
basalto con crepe lava e anello oro, torce), DOF fondo, bloom emissivi,
highlight rolloff anti-clipping, micro-texture, unsharp, vignetta.
Acting: ruggito Aion (mascella, anelli oro, braccio alzato, criniera flare)
-> rage rivale (chest-beat, occhio rosso pulsante + beam) -> settle.
Audio synth originale ruggito/chest-beat/folla, loudnorm -14 LUFS
(misurato -13,4 LUFS, TP -4,0 dBTP).

## Gate (stessa metrica su prima v009 e dopo, 450x800)
- Saturazione: 0,4221 -> 0,6554 (benchmark Mecha Cat 0,337) PASS
- Dettaglio gradiente: 0,0122 -> 0,0189 (+55%, benchmark 0,0562) FAIL
- Contrasto: 0,1493 -> 0,1778 (benchmark 0,155) PASS
- Clipping alte luci: 2,39% (soglia supervisore 8%) PASS
- Video: 24 frame nativi 450x800 12fps, output 540x960 24fps
  minterpolate dichiarato, 1,875s, motion media 9,31, 0 congelati
- Identita': Aion sx 1 dente oro + cravatta oro gazzelle, rivale dx scala
  1,615 solo occhio destro anatomico rosso, sinistro cicatrice, 1
  megalodonte, niente testo

## Errori corretti iterando
Speculare plasticoso e clipping 12,5% -> spec domato + rolloff (2,4%);
brow ridge copriva occhio rosso -> alzata, occhi davanti; depth rz troppo
profondo nascondeva camicia/cravatta/pettorali -> rz piatto + layering;
criniera a punte dritte -> strand cadenti con droop; mani dietro i corpi
-> layer frontale; render interrotto a 12/24 frame -> ripresa dai frame.

## Gap onesto
Monitor film-3D resta FAIL: forme ellissoidi originali leggibili e
identita' chiara, ma niente sculpt a topologia pulita, skinning vero o
acting facciale fine; dettaglio gradiente 0,0189 contro 0,0562 benchmark;
fondo arena semplificato (vulcano geometrico, pubblico a punti).
Prossimo: trapiantare materiali/strand/luci di questo renderer su mesh
sculpt GLB v004 in Godot/Blender o hero Wan/LTX. Nel merge raggruppato
con approvazione Mirko: script + gate + report, proof fuori repo.
