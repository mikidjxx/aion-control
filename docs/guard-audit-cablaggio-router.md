# Cablaggio guard/ledger audit nei router e nel sito

Dopo PR #464 (nucleo `studio/audit_fix_guard_25d.py`), il guard viene
chiamato davvero prima di ogni chiamata esterna:

- `gpu_orchestrator_25d`: `route()` filtra con `filtra_candidati`
  (Kaggle solo test-interno, Modal/Oracle/Anyscale/Quandela mai,
  sconosciuti bloccati); `run_next()` chiama `autorizza_chiamata`
  prima dell'executor, con riserva pool ZeroGPU condiviso 300s
  (Wan 75s, LTX 156s, altri ZeroGPU 45s). Quota piena = executor mai
  chiamato, fallback interno CPU.
- `image_node_router_25d`: `pianifica()` scarta i nodi bloccati dal
  guard; con `execute=True` riserva la quota ZeroGPU nel ledger unico
  prima di dichiarare il piano eseguibile.
- `free_cpu_router_25d`: `route(task, uso)` filtra la catena col guard
  (Kaggle-CPU solo test-interno, Oracle-arm mai).
- `brain_router_25d`: `route(..., audit_ledger, uso)` riserva 1 nel
  pool unico Groq (90/giorno) / OpenRouter (47/giorno) prima della
  chiamata, dopo il controllo chiave pronta.
- `free_ai_router_25d`: `instrada()` applica `autorizza_chiamata`
  fail-closed a ogni nodo (sconosciuti bloccati anche se la
  classificazione locale diceva ok; diritti da confermare solo con
  `diritti_confermati=True`).
- Sito: `src/audit-guard.mjs` specchia il guard Python;
  `src/zerogpu-controller.mjs` lo chiama prima di `readQuota`/submit,
  con tetto pool ZeroGPU 300s. La riserva persistente resta D1
  (`zerogpu-admission.mjs`).

Alias canonici (`canonico`): id router come `hf-zerogpu-wan`,
`kaggle-cpu`, `modal-starter`, `oracle-arm`, `gemini-free`,
`interno-vm` mappati sul nome guard, così il fail-closed blocca i
vietati veri senza bloccare i nodi buoni.


## Fetch esterni del Worker (studio/modal/agnes/hf-motion)

`fetchGuardato`/`autorizzaUrl`/`nodoDaUrl` in `src/audit-guard.mjs`
mappano l'host esterno sul nodo guard e bloccano prima della rete:
host sconosciuto = fail-closed, Modal vietato, Agnes/PixelSter/Sogni/
AI Horde/Free.ai/ModelScope/Talos/SEA-LION diritti non confermati,
HF ZeroGPU/Groq/OpenRouter/Gemini/Cloudflare consentiti.

- `studio.mjs`: `studioTick` e `openDesk` avvolgono il fetcher, così
  ogni provider media/cervello chiamato dallo studio passa dal guard.
- `modal-studio.mjs`: `modalTick` chiede il guard prima di riservare
  qualsiasi job e ritorna `audit_guard` senza fetch.
- `agnes.mjs`: `askClip`/`readClip` bloccati dal guard; `clipTick`
  avvolge il fetcher e rende Agnes/PixelSter non eleggibili finché i
  diritti commerciali non sono confermati.
- `hf-motion.mjs`: `readQuota` e ogni `turn` (upload/call/queue/file)
  autorizzati con quantita nel pool ZeroGPU condiviso 300s
  (Wan 90s, LTX 130s, LTX-fast 120s, draw 60s).

Gap onesto: i provider con diritti non confermati restano fuori dal
commerciale finché una verifica li promuove nel guard; la riserva
persistente quota resta D1 (`zerogpu-admission.mjs`).
