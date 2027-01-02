# MotoreMigliore10 — AION Engine Governor

## Diagnosi (misurata, non opinione)
All'avvio della proof la VM (4 vCPU, 7,8 GiB RAM, nessuna GPU) segnava
**load average 31,74** e **RAM usata 7,2/7,8 GiB**. Il motore non è lento solo
perché manca la GPU: è soffocato da troppi lavori pesanti in parallelo che si
rubano CPU/RAM, ricomputano le stesse plate arena e applicano 64 strati
per-pixel a ogni frame. I tempi della stessa proof sono variati da 1,84× a
35× di speedup tra run identici: è la contesa, ed è il problema numero uno.

## Soluzione: un governatore unico davanti a tutto il motore
1. **Admission control / corsie**: render pesante = 1 alla volta, CPU leggera = 2,
   I/O = 4; budget RAM per task; backpressure: se load > 2×core o RAM libera
   < 1 GiB, i task pesanti aspettano in coda invece di partire e affogare tutto.
2. **Cache per hash ricetta**: plate arena, pose, materiali bake32, LUT calcolati
   una volta e riusati tra shot/episodi (pattern/layout = chiavi cache).
3. **Dirty-tile semantici**: per frame si ricalcolano solo i tile toccati da
   personaggi/VFX/braci; il resto è copia del frame precedente.
4. **64 micro-strati compilati in LUT** luminanza 4096: stessa precisione di
   Mirko, costo quasi nullo a runtime.
5. **Gate economico presto**: proxy bassa risoluzione + gate pixel/semantico
   prima del render pieno; escalation solo se passa, rigenerazione solo del
   segmento bocciato. Niente render pieno sprecato su proof deboli.
6. **Dedup + regole dure in codice**: hash contenuto anti-duplicato; niente
   carta/spesa, niente YouTube diretto, EverX evitato; merge raggruppati
   ogni 3 tool / ~5 task con approvazione Mirko.

## Proof misurata (12 frame 180×320, stesso shading arena)
- Lavoro di shading evitato: **39,5×** (unità pixel-op deterministiche:
  plate+64 strati ogni frame vs plate una volta + LUT solo dirty-tile).
- Qualità vs naive: **PSNR 66,8 dB, MAE 0,072/255** (pixel quasi identici).
- Saturazione 0,469 (benchmark Mecha Cat 0,337), dettaglio gradiente 0,075
  (benchmark 0,0562, proxy stilizzata dichiarata), contrasto 0,239 (0,155).
- Motion media 5,75, **0 frame congelati**, dirty-tile medio 62,8%.
- Scheduler (modello deterministico 40 task/4 core): makespan 2048,9 → 600 min
  (**3,41×**) con corsie + dedup, contro tutti-in-parallelo con contesa/swap.
- Gate: **PASS** (lavoro evitato ≥5×, PSNR ≥35, saturazione ≥0,30, frozen 0,
  scheduler ≥1,5×). Tempi wall riportati solo come indicativi: VM contesa.

## Gap onesto
Proof architettura su scena stilizzata 2.5D: il governatore moltiplica volume,
stabilità e velocità del motore e libera budget per sculpt/acting, ma non crea
sculpt/acting film-3D. Monitor semantico resta FAIL finché le plate non sono
sculpt/strand veri. Prossimo passo: agganciare governatore a coda reale
engine-live + agente indipendente AION Core (tick/admission), plate v008,
pose cache rig, LightVault/TileReuse/Temporal Vault sotto la stessa corsia;
merge raggruppato con approvazione Mirko (script+gate+report, PNG fuori repo).
Zero spend, nessuna carta, nessun merge eseguito da questo agente.
