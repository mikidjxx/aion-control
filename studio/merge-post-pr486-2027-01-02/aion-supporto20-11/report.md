# Supporto20-11 — finire prima e meglio (fusione proof unica)

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Problema che risolve
Gli agenti aggiunti hanno consegnato moduli separati (fisica, IK, PBR,
texture, shader, particelle, fog, SSR, post) ma la proof animazione e la
barra sono rimaste quelle di prima (55,1/100). Il collo di bottiglia non
e' produrre altri moduli: e' **fonderli in una sola animazione esempio**,
aggiornare la barra e mergiare. Questo supporto ordina quel lavoro.

## Come aiuta
- **Percorso critico calcolato** sul DAG di fusione: sculpt/acting ->
  fisica/IK -> PBR/texture/shader -> particelle/fog/SSR -> render proof
  unica -> post -> gate monitor -> barra aggiornata -> merge raggruppato.
  Solo queste task possono ritardare la consegna.
- **Preparazione anticipata**: cue audio -14 LUFS, LUT 64 strati, mappe
  PBR, shader ambienti, cloth, emissive, procedural geometry, fog, SSR,
  shapekey, camera check partono in parallelo leggero PRIMA del render
  pesante, che cosi' non aspetta mai input mancanti.
- **Onde anti-contesa**: max 1 job pesante per onda, RAM <= 5.200 MB con
  riserva chat (VM 4 vCPU / 7,8 GiB, load alto misurato).
- **Priorita' 64 strati** (regola Mirko): percorso critico prima, poi
  valore barra/minuto pesato sull'asse debole (forme 45, ambienti 48,
  acting 52 prima di colori 74).
- **Dedup fingerprint** e **regole dure fail-closed**: niente carta/spesa,
  YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan UE vietati,
  Kaggle mai pubblicabile.
- **Help-pack per ogni task**: helper nominato, consiglio concreto AION,
  invarianti arena (Aion sx 2,6m 1 dente oro; rivale dx 4,2m scala 1,615
  solo occhio destro anatomico rosso; 1 megalodonte; niente testo),
  soglie benchmark Mecha Cat, rescue proxy-gate al 5% con retry solo
  segmento bocciato max 3 poi escalation a Mirko.

## Proof misurata (modello dichiarato)
Backlog 35 task campi reali AION (27 valide + 3 duplicati + 5 trappole):

- Pianificate **27** in **11 onde**, duplicati rimossi **3**,
  vietate bloccate **5/5**, help-pack **27/27**
- Tempo modello seriale **447 min** -> piano a onde **260 min**
  (**speedup modello 1,72x**); percorso critico fusione **220 min**
  (minimo possibile: il piano e' a 40 min dal limite teorico)
- RAM max onda **4.900 / 5.200 MB**, pesanti max/onda **1**,
  piano deterministico (hash identico a doppia pianificazione)
- **Gate PASS 8/8**

I minuti sono stime di pianificazione calibrate sulla VM, non wall-clock
di render veri: lo speedup va rimisurato sulla coda reale.

## Gap onesto
Supporto/pianificazione: fa finire prima la fusione e protegge CPU/RAM/chat,
ma non crea sculpt/acting. Livello animazione resta **55,1/100**,
monitor film-3D **FAIL** finche' forme/acting < 85. La barra sale solo
quando la proof unica fusa passa il gate reale.

## Prossimo passo
Agganciare `pianifica()`/`help_pack()` alla coda dell'agente indipendente
AION Core e alla sezione `#gestione`; eseguire la catena di fusione come
prima coda reale. Nel merge raggruppato con approvazione Mirko:
`supporto20_11.py` + `proof.py` + `gate.json` + `report.md`;
PNG/piano fuori repo.
