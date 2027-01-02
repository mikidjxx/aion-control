# MotoreMigliore5 — Adaptive Engine Scheduler

## Diagnosi
Il motore non e' lento solo per la CPU: ogni pipeline gira a piena
risoluzione con strategie fisse, i 64 micro-strati vengono ricalcolati per
frame in float32, la concorrenza non e' governata (load VM arrivato >30,
OOM e timeout storici) e tecniche come dirty-tile vengono applicate anche
quando lo shot cambia quasi tutto il frame.

## Soluzione (un livello di controllo sopra le pipeline esistenti)
1. **Profila** macchina (load/core, RAM libera) e shot (dirty-ratio su proxy).
2. **Sceglie la strategia per shot** con regole deterministiche e loggate:
   compila i 64 strati in LUT, dettaglio half-res solo sotto carico,
   dirty-tile solo se dirty-ratio < 0,45, workers limitati dal carico
   (1 se load/core > 2, 2 se > 1, max 4 altrimenti).
3. **Budget prima di partire**: stima RAM, gate su proxy prima del full-res,
   checkpoint per shot — niente OOM a meta' render, ripresa dallo shot.

## Proof misurata (23 frame reali v009 pingpong dichiarato, 216x384 nativi)
Timing interlacciato frame-per-frame (stessa contesa VM per entrambi):
- Baseline 64 strati float32: **12,52 s**
- Scheduler (LUT compilata): **2,17 s** → **speedup 5,78x**
- Qualita' vs baseline: **PSNR 57,33 dB**, MAE 0,286/255 (pixel quasi identici)
- Saturazione 0,621 / dettaglio 0,0336 / contrasto 0,192 invariati, frozen 0
- Piano scelto in automatico: dirty-ratio misurato 0,957 → dirty-tile
  **disattivati** (avrebbero sprecato lavoro); load/core 0,16 → workers 4,
  dettaglio pieno. In una run precedente sotto carico (load/core 3,24) lo
  stesso codice ha scelto workers 1 e dettaglio half-res: si adatta davvero.
- Prima iterazione FAIL onesta: upsample dettaglio nearest → PSNR 29,6 dB,
  corretto con bilineare.

Gate: **PASS** (speedup>=3, PSNR>=32, dettaglio>=90% baseline, frozen=0,
entro budget RAM).

## Gap onesto
Provati: profiling, scelta strategia, compilazione LUT, esecuzione veloce a
qualita' identica. Non ancora agganciati al motore live: pool workers,
checkpoint/resume e gate-proxy sono regole del piano, da collegare a
engine-live/agente indipendente nel merge raggruppato. Lo scheduler libera
tempo e stabilita', non crea sculpt/acting: monitor film-3D resta FAIL su
geometria (dettaglio 0,0336 vs benchmark Mecha Cat 0,0562).

Nel merge raggruppato con approvazione Mirko: `motore_migliore5.py` +
`proof.py` + `gate.json` + questo report; PNG/MP4 fuori repo.
