# OperatoreAAA6 — Texture AAA in AION

Pipeline texture originale (numpy/Pillow, zero GPU, zero spend, nessun merge):
texel-density planner, detail blending, triplanar arena, mip LOD,
virtual-texture streaming LRU, budget BC1/BC7, color-space sRGB/lineare, ORM.

## Misure
- Prima piatto: {'saturazione': 0.3798, 'dettaglio': 0.0032, 'contrasto': 0.1586}
- Dopo AAA: {'saturazione': 0.3858, 'dettaglio': 0.0233, 'contrasto': 0.169} (benchmark Mecha Cat {'saturazione': 0.337, 'dettaglio': 0.0562, 'contrasto': 0.155}, soglie monitor {'saturazione': 0.3, 'dettaglio': 0.025, 'contrasto': 0.14})
- Gate pixel monitor: **FAIL**,
  dettaglio 42% del benchmark pieno
- Memoria texture set arena+personaggi: RGBA8 106.26 MB ->
  BC 26.56 MB (4.0x)
- Mip: aliasing MSE 1.52e-02 -> 2.13e-05 (712.5x meglio)
- Streaming virtuale: hit-rate 96.1%, 3.7 MB
  caricati contro 16.8 MB intera texture
- Roundtrip sRGB err max 3.33e-16

## Gap onesto
Monitor film-3D resta FAIL: lookdev su sfere, niente sculpt/skinning/strand;
dettaglio sotto benchmark pieno. Prossimo: piano texel + detail/triplanar sui
GLB v004 in Godot/Blender, streaming/mip misurati nel runner WebGPU PC Mirko.
Nel merge raggruppato con approvazione Mirko: modulo+gate+report, PNG fuori repo.
