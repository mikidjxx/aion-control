# OttimizzaAgenti10 — ottimizzazione degli altri agenti, aiutandoli

Modulo originale stdlib pura (`ottimizza_agenti.py`), nessun sotto-agente,
zero spend, nessun merge. Non genera contenuti: rende gli altri agenti
più efficaci e meno in contesa tra loro.

## Come aiuta gli altri agenti
1. **Help pack compatto** invece del contesto completo ripetuto: task, asse
   debole con helper mirato e consiglio concreto, invarianti arena, soglie
   gate benchmark Mecha Cat, budget CPU/RAM, cache input, output unico,
   regole dure. Brief ridotti dell'85,6% in proof.
2. **Helper sull'asse debole**: dettaglio→DettagliGrafica, forme→Sculpt,
   acting→Acting, shader→ShaderMateriali, ambienti, camera, suoni, vfx,
   tool, rendering→GPUReplace. Copertura deboli 48/48 in proof.
3. **Dedup semantico** per fingerprint (parole normalizzate ordinate):
   duplicati rimossi unendo i requisiti nel task tenuto.
4. **Regole dure fail-closed**: carta/spesa, YouTube diretto, EverX,
   MiniMax/Hunyuan, Kaggle pubblicabile bloccate prima di partire.
5. **Scheduling a budget**: max 1 job pesante, tetto CPU 3,2 core e RAM
   5.200 MB (riserva chat/sistema), dipendenze rispettate, priorità
   valore×deficit per minuto CPU.
6. **Cache input condivisi** (plate/hash): lavoro riusato invece di rifatto.
7. **Conflitti output** rilevati e rinominati unici: niente agenti che si
   sovrascrivono i file a vicenda.
8. **Retry mirato**: FAIL = asse debole nominato, rigenerare solo il
   segmento bocciato, max 3 tentativi poi escalation a Mirko.

## Proof misurata (simulazione dichiarata)
Backlog realistico 61 task dai campi attivi (grafica3d, effetti,
applicazioni3d, rendering, dettagli, gpu_replace, anime, disney_replica,
motore, tool, librerie, sito) + 8 duplicati + 5 vietate, modello
calibrato VM 4 vCPU / 7,8 GiB con rework da FAIL e swap oltre budget RAM:
- Pianificati/completati 48/48, duplicati rimossi 8, vietate bloccate 5.
- Makespan naive 1.127,55 min → ottimizzato 247,76 min (speedup modello
  4,55×, gonfiato dal thrash swap del baseline tutto-insieme: da
  rimisurare su backlog reale).
- Peak RAM 67.700 MB naive → 2.850 MB ottimizzato; pesanti concorrenti max 1.
- Brief −85,6% caratteri; conflitti output risolti 36; piano deterministico
  (hash identico in 2 run, runtime 0,40s).

## Gap onesto
È supporto/pipeline: ordina, aiuta e decongestiona gli agenti, non crea
sculpt/acting e non alza da solo la qualità visiva — monitor film-3D resta
FAIL finché le plate sono mesh primitive. Lo speedup è da modello, non da
agenti reali misurati. Prossimo passo: agganciare help pack + scheduler
all'agente indipendente AION Core e alla coda engine-live, misurare su
backlog vero (tempo consegna, FAIL per asse, duplicati evitati), poi merge
raggruppato con approvazione Mirko (modulo + proof + gate + report, PNG fuori repo).
