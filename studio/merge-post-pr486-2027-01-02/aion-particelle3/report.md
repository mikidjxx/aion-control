# Particelle3 — tecnologie particelle dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Codice originale
CPU (`particelle3.py`, solo numpy/PIL/ffmpeg gia' nel motore), nessun asset o
codice proprietario copiato.

## Tecnologie integrate
1. **SoA compute-style**: pool a capacita' fissa con riciclo, array separati
   pos/vel/life/size/temp/depth — stessa disposizione dati di un compute
   shader GPU, vettorizzata numpy, pronta a migrare su WebGPU/PC Mirko.
2. **Curl-noise analitico divergence-free** (2 ottave) per braci e mote:
   divergenza numerica misurata ~1,8e-15, i turbini non addensano in punti.
3. **SPH-lite con spatial hash** per le gocce del fossato: repulsione di
   pressione tra vicini, 16.866 coppie vicine risolte nella proof.
4. **Collisioni**: pavimento con restituzione 0,42, collider circolari sui
   due personaggi, 12.562 impatti conteggiati.
5. **Streak orientati alla velocita'** per cono ruggito dorato e burst
   scintille sul petto del rivale (motion stretch, 5 campioni).
6. **Soft-particle depth fade + parallasse 3 strati** far/mid/near,
   sorting back-to-front, compositing additivo filmico.
7. **Rampa temperatura corpo-nero** bianco→oro→arancio→rosso→cenere,
   size/alpha over life, emettitori cone/burst/ring/continuo.
8. **Budget 64 strati** (braci 18, ruggito 16, gocce 12, polvere 10,
   mote 8), timestep fisso 2 substep, seed deterministico.

## Proof misurata
Plate acting SaltoQualita1 in pingpong dichiarato, particelle native
36 frame 540x960 24 fps = 1,5 s, ffprobe verificato, audio synth.
Emesse 3.827 particelle, picco vive 2.690, motion 18,9, **0 congelati**,
flash 0/s. Sim ~106 ms/frame su VM contesa (splat bincount incluso nel
render, da rimisurare a VM scarica / su PC WebGPU).

Gate pixel picco: saturazione 0,391→**0,386** (benchmark Mecha Cat 0,337),
dettaglio 0,021→**0,0251** (soglia monitor 0,025 PASS, benchmark pieno
0,0562 non raggiunto: 44,7%), contrasto 0,153→**0,161** (benchmark 0,155).
Prima iterazione FAIL onesta (dettaglio 0,0245, particelle troppo deboli)
corretta aumentando intensita'/dimensione splat e ri-verificata.

Invarianti: Aion sinistra 2,6 m 1 dente oro cravatta oro, rivale destra
4,2 m scala 1,615 solo occhio destro anatomico rosso, 1 megalodonte,
niente testo nella scena.

## Gap onesto
Monitor film-3D resta **FAIL**: particelle fini in post su plate, non in
scena 3D su sculpt/strand; sprite piccoli, dettaglio meno di meta'
benchmark. Prossimo: stesso SoA su WebGPU PC Mirko con sprite flipbook
grandi, depth vera da Godot/Blender per soft-particle reali, SPH pieno
per lava/fossato. Nel merge raggruppato con approvazione Mirko:
`particelle3.py` + `gate.json` + `report.md`, proof/frame fuori repo.
