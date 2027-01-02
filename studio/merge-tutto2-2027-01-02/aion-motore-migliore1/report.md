# MotoreMigliore1 — Shot Compiler: il kernel unico del motore AION

## Diagnosi
Il motore non manca di moduli: manca di un **esecutore unico**. Oggi ogni proof
ricalcola tutto da zero, il FAIL si scopre a render finito, un'interruzione
perde il lavoro e cambiare un parametro rifà l'intero shot. Con CPU senza GPU
questo spreco e' il collo di bottiglia vero.

## Soluzione: AION Engine Kernel (originale, zero dipendenze oltre numpy)
Ogni shot viene compilato in un DAG di nodi (plate → grade → detail → VFX →
finish → gate, audio in parallelo). Quattro meccanismi:

1. **Cache per hash di contenuto** — nodo = sha256(nome+parametri+hash input).
   Niente cambia = 0 ricalcoli. Cambia un parametro = si ricalcola solo il
   sotto-grafo a valle (dirty propagation automatica).
2. **Gate proxy fail-fast** — pipeline a 1/4 risoluzione + gate monitor prima
   del render pieno: se boccia, stop immediato con asse debole nominato,
   niente render costoso sprecato.
3. **Budget** — ogni nodo dichiara il costo; il kernel somma solo i nodi
   sporchi e blocca se supera il budget CPU/RAM della VM.
4. **Checkpoint/resume** — manifest atomico + cache statica su disco: se la
   chat/VM si interrompe, si riparte dai nodi gia' pronti, costo 0.

Si aggancia a cio' che esiste gia': i moduli attuali (loader32, filtri64,
TileReuse, LightVault, Temporal Vault, VFX, audio -14 LUFS) diventano nodi;
l'agente indipendente AION Core legge `dirty_cost()` per decidere cosa parte.

## Proof misurata (24 frame 270x480, plate arena vera, VM contesa)
- Baseline ricalcola-tutto: 19,99s, **96 nodi eseguiti**
- Kernel: 6,11s, **16 nodi eseguiti** (3 statici una volta + finish unici;
  i frame con stessi parametri dinamici riusano anche il finish)
- **Speedup 3,27x, diff pixel baseline vs kernel = 0.0** (stessi pixel)
- Motion medio 5,31, **0 frame congelati**
- Gate frame finale PASS soglie monitor: saturazione 0,539, dettaglio 0,0369,
  contrasto 0,198 (benchmark Mecha Cat 0,337 / 0,0562 / 0,155)
- Gate proxy: variante debole desaturata **bocciata al proxy** (saturazione
  0,146, asse debole nominato) senza render pieno
- Dirty propagation: cambio grade → rieseguiti solo [grade, detail, finish];
  cambio finish → solo [finish]
- Resume: 3 nodi statici ripristinati da checkpoint, rieseguito solo [finish]
- Video proof 540x960 24fps 1,0s verificato ffprobe (upscale da 270x480
  dichiarato)

## Gap onesto
- E' architettura/esecuzione, non qualita' visiva nuova: la plate resta mesh
  primitive, dettaglio finale 0,0369 sotto benchmark pieno 0,0562,
  monitor semantico film-3D resta FAIL.
- Dettaglio al proxy 1/4 e' gonfiato dalla scala: al proxy fidarsi di
  saturazione/contrasto, dettaglio da calibrare con fattore di scala.
- Speedup misurato in VM contesa da molti agenti: rimisurare a VM scarica.
- Manca ancora LRU a budget byte per la cache in RAM (prossimo passo) e
  l'aggancio ai nodi veri Godot/Blender/loader32/filtri64.

## Prossimo passo
Nel merge raggruppato con approvazione Mirko: `motore_kernel.py` + `proof.py`
+ `gate.json` + report. Poi: nodi reali del motore nel DAG, LRU cache,
sezione `#motore` nel sito con costo sporco/gate/checkpoint per shot.
Zero spend, niente carta, nessun merge fatto qui.
