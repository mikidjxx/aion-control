# SuperPro10 — super agente pro che aiuta gli altri agenti

Obiettivo: livello animazione **55,1/100 → 100 FILM-3D** (120 assurdo automatizzato).
Blocchi veri: forme 45, ambienti 48, acting 52. Monitor film-3D **FAIL** finché forme/acting <85.

## Come aiuta (non duplica)
- Triage + dedup fingerprint: il duplicato diventa helper, mai lavoro rifatto.
- Regole dure fail-closed: niente carta/spesa, YouTube diretto in pausa, EverX evitato,
  MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
- Help-pack per asse debole con helper nominato e consiglio concreto (sculpt/strand,
  acting camera vicina, dettaglio in scena, audio −14 LUFS, GPUReplace+ZeroGPU/Flow…),
  invarianti arena e benchmark Mecha Cat (sat 0,337, dettaglio 0,0562, contrasto 0,155) una volta sola.
- Priorità 64 strati Mirko, onde anti-contesa max 1 pesante, RAM ≤5.200 MB riserva chat.
- Retry solo segmento bocciato max 3 poi escalation Mirko; merge raggruppati ~5 task = 1 approvazione.

## Proof (modello dichiarato, VM 4 vCPU/7,8 GiB)
79 task campi reali → 70 pianificate, 4 duplicati→helper, 5 vietate bloccate,
help-pack 70/70, 25 onde, RAM max onda 4.800 MB, max pesanti/onda 1,
brief −85,4%, approvazioni 79→14 gruppi, piano deterministico.
Tempo modello 10.414→1.620 min (speedup 6,43×, gonfiato dal thrash naive tutto-insieme,
da rimisurare su coda reale). Gate PASS.

## Gap onesto
Supporto/pipeline: ordina, soccorre e decongestiona gli agenti, non crea sculpt/acting.
Prossimo: agganciare `pianifica()`/`help_pack()` ad AION Core indipendente e `#gestione`.
Merge raggruppato con approvazione Mirko: modulo+proof+gate+report, PNG/piano fuori repo.
Zero spend, niente carta, nessun merge, nessun sotto-agente.
