# GPUAlt4 — AION SwarmRender: render distribuito gratuito dentro AION

## Invenzione
Invece di cercare una GPU gratuita continua (non esiste, verificato), AION
diventa il **direttore di una flotta di nodi gratuiti eterogenei**: il motore
spezza il job in shard deterministici, li assegna ai nodi disponibili, e
ricompone con verifica pixel-identica. La GPU viene sostituita da
**parallelismo + cache + retry mirato**, non da un singolo servizio.

```
manifest scena deterministico (hash)
  -> shard planner: range di frame (video) / tile (still hero)
     shard = 3x worker => work-stealing: chi finisce prima prende il prossimo,
     un nodo lento non blocca il job
  -> coda con lease/heartbeat per shard
  -> nodi gratuiti (registro nel modulo, quota ledger fail-closed)
  -> cache content-addressed sha256(scena+frame): shard gia' fatto = mai
     ri-renderizzato, anche tra episodi con layout riusati (pattern Mirko)
  -> guasto nodo => retry SOLO di quello shard su altro nodo
  -> merge ordinato + SHA totale confrontato col seriale
```

## Nodi gratuiti (zero spend, niente carta)
| Nodo | Ruolo | Stato |
|---|---|---|
| VM CPU AION | volume/previs/shard frame | **misurato in questa proof** |
| GitHub Actions matrix | 8 shard CPU render del proprio repo pubblico | modello scaling AION gia' verificato: 240 frame 72min -> 9min wall |
| Codespaces Free | burst CPU interattivo, 120 core-ora/mese | quota nota, blocco senza carta |
| Runner WebGPU PC Mirko | shard hero su GPU vera di Mirko | prototipo AION esistente, GPU da misurare |
| Workers AI | SOLO keyframe/texture (148/giorno), non video | modello scaling AION |

Regole dure: nodo a quota 0 = spento (fail-closed); mai carta; Actions solo
per CI/render del repo aion-control, non farm generica; Flow/HF restano hero
manuali fuori dallo swarm.

## Proof misurata (questa VM, sotto contesa altri agenti)
Scena arena vulcano procedurale 216x384, 24 frame 24fps, shading fbm+lava+
anelli ruggito+braci, identita' rispettata (Aion sx criniera oro 1 dente oro,
rivale dx solo occhio destro rosso, 1 pinna megalodonte).

- Seriale 1 nodo: **14,42s**
- Swarm 4 worker, 12 shard, 1 guasto iniettato recuperato con retry: **7,78s**
- **Speedup x1,85** (VM condivisa e carica: a VM libera il tetto e' ~x4;
  dichiarato, non gonfiato)
- Rerun da cache content-addressed: **0,12s, hit 24/24**
- SHA frame swarm = SHA seriale: **pixel identico**
- Motion medio 1,338, **frozen 0**, gate **PASS**

Prima prova scartata onestamente: versione full-frame pesante uccisa da
timeout 300s sotto contesa; riscritta con disc a bounding-box locale
(dieta CPU/RAM coerente con la regola RAM AION).

## Integrazione dentro AION (staging, nessun merge senza approvazione Mirko)
- Modulo: `studio/tools/gpualt4-swarm-render/swarm_render.py`
  (planner, cache, retry, merge, registro nodi gia' riusabili)
- Agganci esistenti: scaling CF/GitHub (shard Actions), runner PC WebGPU
  (shard hero), sezione #flow (hero manuali), pattern/layout (cache riuso)
- Prossimi passi: trasporto shard verso Actions matrix con artefatti frame,
  lease su D1/KV del runner, tile-shard per still Cycles hero, dashboard
  nodi/quota in #engine-live

## Gap onesto
Proof schematica 2D procedurale: prova il **motore distribuito**, non la
qualita' film-3D (monitor resta FAIL). Trasporti Actions/Codespaces/PC non
ancora eseguiti end-to-end in questa task; capacita' non locali sono modelli
dallo scaling AION gia' verificato, etichettati come tali nel gate.
