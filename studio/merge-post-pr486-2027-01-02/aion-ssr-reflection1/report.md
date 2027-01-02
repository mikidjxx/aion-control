# SSRReflection1 — Screen Space Reflection dentro AION

Modulo originale `ssr_reflection.py` (numpy/Pillow, zero GPU, zero spend,
nessun codice copiato): depth proxy dalla plate, normali da gradiente
depth + onde animate, ray marching in screen space contro la depth
(44 step, solo pixel riflettenti), Fresnel Schlick stilizzato cartoon,
roughness acqua 0,25 / basalto 0,7 con mip sfocata, fade bordi schermo,
fallback ambiente sui miss. Stessa matematica portabile in GLSL/WGSL
per Godot/WebGPU sul PC di Mirko.

## Gate misurato (plate v009, benchmark Mecha Cat sat 0,337 / dett 0,0562 / contr 0,155)
- Pixel riflettenti 23,7% del frame, hit rate SSR 99,8%, Fresnel medio 0,36
- Saturazione 0,1948 -> 0,2015, dettaglio 0,0153 -> 0,0158, contrasto 0,1496 -> 0,1454
- Gate pixel FAIL (plate di partenza sotto soglie monitor, SSR non crea dettaglio)
- Video 24 frame nativi 12fps, output 540x960 24fps upscale+duplicazione
  dichiarati, motion 0,054, frozen 0, ffprobe 2,0s

Iterazioni oneste: v1 Fresnel fisico quasi invisibile e hit immediati;
v2 hit 0% (raggio troppo corto); v3 timeout VM contesa risolto con
ray marching sparso; v4 riflessione a strisce corretta con onde ridotte
e roughness basalto alzata.

## Gap onesto
Monitor film-3D resta FAIL: SSR su plate mesh primitive con depth proxy,
non depth vera di scena 3D; strisce residue al bordo destro (artefatto
SSR classico: fuori schermo non si riflette). Prossimo: SSR in shader
Godot/WebGPU con depth+normali veri su GLB v004/sculpt, acqua fossato
con normale animata, temporal accumulation anti-strisce.
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate +
report, PNG/MP4 fuori repo.
