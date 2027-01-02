# SuperPro11 — super agente pro aiuta gli altri agenti verso l'obiettivo

Gate **PASS**, zero spend, niente carta, nessun merge, nessun sotto-agente.

## Cosa fa
Non un'altra proof scollegata: aiuta gli agenti esistenti a raggiungere
l'obiettivo (livello animazione **55,1/100 → 100 film-3D**, 120 assurdo
automatizzato) dove sono deboli.

- **Priorità 64 strati** (regola Mirko): forme 12, acting 12, ambienti 10,
  dettaglio 10, shader 6, movimenti 6, suoni 4, colori 4. Priorità =
  peso × gap asse verso 85 × impatto / costo: i colli di bottiglia
  (forme 45, ambienti 48, acting 52) partono prima.
- **Helper mirato per asse** con consiglio concreto AION (sculpt/strand mai
  subdivision mergiate, camera vicina margini ≥24px, 1/Z vera, filtri64 LUT,
  materiali in scena, foot IK, −14 LUFS, LUT via ciano/occhio rosso).
- **Dedup fingerprint**: duplicato = cache, mai rifatto.
- **Regole dure fail-closed**: niente carta/spesa, YouTube diretto in pausa,
  EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
- **Onde anti-contesa**: max 1 pesante/onda, max 4 task, RAM ≤5.200 MB
  con riserva chat. Brief compatto con invarianti arena una volta sola.
- **Merge raggruppati** ~5 task = 1 approvazione Mirko.

## Proof (modello dichiarato VM 4 vCPU/7,8 GiB)
Backlog 85 task campi reali AION (72 valide + 8 duplicati + 5 trappole):

- Pianificate 72, duplicati cache 8, bloccate regole 5/5, helper 72/72
- Onde 36, RAM picco onda 5.175 MB entro budget 5.200, pesanti max/onda 1
- Tempo modello 2.925 → 967 min (**speedup modello 3,02×**; naive con
  thrash swap ×2,6, ottimizzato 3,2 core utili + helper −20% costo)
- RAM naive 12 concorrenti 19.846 MB → 5.175 MB (OOM evitato)
- Brief agenti −90,0%, approvazioni Mirko 85 → 15 gruppi merge
- Piano deterministico (hash identico a rerun)

## Gap onesto
Supporto/pipeline: ordina, aiuta e decongestiona gli altri agenti, non crea
sculpt/acting. Livello resta 55,1/100, monitor film-3D **FAIL** finché
forme/acting <85. Speedup da modello calibrato, da rimisurare su coda reale.

## Prossimo passo
Agganciare `pianifica()`/`brief()` alla coda dell'agente indipendente AION
Core e sezione `#gestione`; nel merge raggruppato con approvazione Mirko:
modulo + proof + gate + report, PNG/piano fuori repo.
