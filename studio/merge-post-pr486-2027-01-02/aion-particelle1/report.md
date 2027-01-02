# Particelle1 — tecnologie particelle dentro AION

Motore particellare originale CPU (`particelle.py`, solo numpy/Pillow, zero GPU, zero spend, nessun merge):

- **Pool SoA vettorizzato** (Structure-of-Arrays, cap 7.000): niente oggetti per particella.
- **4 tipi**: braci lava, scintille oro, fumo viola soft-alpha, polvere impatto.
- **Fisica**: gravità per tipo, drag esponenziale, vento, **curl-noise analitico** (vortici senza texture), collisione pavimento arena con rimbalzo smorzato + attrito.
- **Profondità vera**: z 0,7–2,0, parallasse 1/z su velocità e dimensione/alpha.
- **Rendering**: splatting additivo a metà risoluzione con `bincount` (niente `add.at` lento), trail per stretch di velocità (5 campioni scintille), glow blur separabile, compositing screen anti-clipping, fumo alpha-over.
- **Emettitori sincronizzati ai beat**: braci continue dal fossato lava, fumo laterale, burst scintille+polvere al picco ruggito Aion (frame 9) e al chest-beat rivale (frame 15).

## Proof misurata
24 frame 540×960 24fps (18 base SaltoQualita1 + pingpong dichiarato), audio originale conservato, ffprobe verificato.
Particelle max 2.580, media 1.322. Saturazione 0,3904→0,3909 (benchmark Mecha Cat 0,337 PASS),
dettaglio 0,0244→**0,0261** (sopra soglia monitor 0,025; benchmark pieno 0,0562, siamo al 46%),
contrasto 0,1543→0,1608 (benchmark 0,155 PASS), motion 18,8, **frozen 0**, gate pixel PASS.
Costo 1.491 ms/frame misurati con VM contesa (load ~28/4 core): da rimisurare a VM scarica.

## Gap onesto
Monitor film-3D resta **FAIL**: particelle 2.5D sopra base SDF, niente sculpt/strand/skinning veri,
niente occlusione da parte dei personaggi (le particelle passano davanti), niente interazione
con superfici GLB. Prossimo: depth-buffer Godot/Blender per occlusione vera, emettitori agganciati
a ossa/mani/morso, GPU compute sul PC di Mirko (WebGPU) per 50k+ particelle.
Nel merge raggruppato con approvazione Mirko: `particelle.py` + `proof.py` + `gate.json` + `report.md`, proof binarie fuori repo.
