# MotoreMigliore6 — Governatore Shot: la soluzione per far funzionare meglio il motore

## Diagnosi (perché il motore rende male pur avendo tanti tool)
1. **Ricalcolo full-frame**: plate statiche (cielo/vulcano/tribune/fossato) ri-shadate a ogni frame.
2. **64 micro-strati per-pixel a ogni frame**: precisione giusta (regola Mirko), esecuzione sbagliata — vanno compilati.
3. **OOM ricorrenti**: subdivision su mesh GLB mergiate misurata >2,9GB e killata più volte.
4. **Contesa VM**: decine di render paralleli su 4 vCPU (load misurato 34) → timeout, frame parziali, proof lente.
5. **Nessun routing**: stessa pipeline costosa per shot hero (pochi frame, qualità max) e shot di volume.

## Soluzione: Governatore Shot deterministico (`motore_migliore6.py`)
Per ogni shot decide **corsia** (CACHE plate+dirty-tile+LUT / VOLUME Godot / HERO Cycles-Flow-Wan / POST),
**concorrenza** dal carico reale, **budget RAM** stimato prima di partire, e **blocca fail-closed**
subdivision su GLB mergiate, doppia scala arena e shot oltre budget RAM.
I 64 strati vengono **compilati in LUT luminanza 4096 livelli**: stessa curva, costo per frame ~0.
La plate statica si calcola **una volta** e si cacha per hash; a ogni frame si ricalcolano solo le
**dirty-tile semantiche** attorno ai soggetti in movimento.

## Proof misurata (16 frame 270×480, VM contesa load ~34)
- Baseline ingenua (shading full-frame + 64 strati per-pixel ogni frame): **46,98s**
- Governatore: **1,60s** → **speedup 29,3×** (valore gonfiato dalla contesa VM: da rimisurare a VM scarica; direzione e ordine di grandezza restano)
- Qualità vs baseline: **PSNR 76,17 dB, MAE 0,034/255** — pixel praticamente identici (pannello diff nero nel prima/dopo)
- Dirty-tile medie **45,7%**, pixel risparmiati **54,3%**; motion 0,848, **frozen 0**
- Saturazione 0,495, contrasto 0,139, dettaglio gradiente 0,0042 (scena sintetica liscia)
- Routing verificato: volume→CACHE, hero close-up→HERO, solo-post→POST,
  subdivision mergiata→**BLOCKED**, RAM eccessiva (18.380MB stimati)→**BLOCKED**
- **Gate PASS** (speedup ≥3×, PSNR ≥35dB, frozen 0, routing/guard corretti)

## Gap onesto
Proof di **architettura**, non di qualità visiva: personaggi schematici, dettaglio sotto benchmark
Mecha Cat, monitor semantico film-3D resta **FAIL**. Il governatore non crea sculpt/acting:
libera CPU/RAM e impedisce OOM/contesa così il budget va a sculpt, shell fur, acting e hero veri.

## Integrazione (merge raggruppato con approvazione Mirko)
Modulo + proof + gate + report in repo; agganciare `route()` alla coda engine-live e all'agente
indipendente AION (tick → corsia/concorrenza), plate cache su arena v008, LUT compilata al posto
dei 64 passaggi nelle pipeline filtri/dettagli. Zero spend, niente carta.
