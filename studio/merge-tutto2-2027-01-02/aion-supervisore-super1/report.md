# SupervisoreSuper1 — supervisore super specializzato qualità forense

Zero spend, niente carta, nessun sotto-agente, nessun merge (merge raggruppato solo con approvazione Mirko).

## Cosa fa (specializzazione)
Non crea un'altra proof scollegata: audita le consegne reali degli altri agenti
(`workspace/your_files/aion-*`), misura completezza 4/4 (gate/report/script/prima-dopo),
classifica ogni consegna sull'asse qualità (euristica dal nome campo, dichiarata),
confronta gli score Monitor con la soglia 85 e assegna la **spinta mirata** con
priorità 64 strati (regola Mirko) e soglia prossima numerica. Gate proxy prima del
render pieno; FAIL torna all'agente con asse debole nominato; max 3 tentativi poi
escalation Mirko. Regole dure in codice: niente carta/spesa, niente YouTube diretto,
EverX evitato, MiniMax/Hunyuan vietati UE, Kaggle mai pubblicabile.

## Audit reale misurato (2027-01-02)
- Cartelle agente auditate: **142**
- Consegne complete 4/4: **68** (48%) — quasi metà incomplete per il merge
- Senza gate.json: **58** · senza report: **56**
- Stem duplicati potenziali: **37**
- Livello medio assi Monitor: **56,3/100** (barra crescita pesata: 55,1) · obiettivo film-3D 100
- Piano deterministico (hash identico su doppia audit): **sì** · gate supervisore: **PASS**

## Assi e piano spinta obbligatorio
| Asse | Score | Consegne | Complete | Priorità64 | Soglia prossima |
|---|---|---|---|---|---|
| Forme / sculpt | 45 | 74 | 20 | 30 | 60 |
| Ambienti / profondità | 48 | 10 | 5 | 28 | 63 |
| Acting facce/mani | 52 | 7 | 1 | 25 | 67 |
| Suoni / VFX | 55 | 2 | 2 | 23 | 70 |
| Movimenti / peso | 58 | 33 | 29 | 20 | 73 |
| Shader / materiali | 62 | 12 | 7 | 17 | 77 |
| Colori | 74 | 4 | 4 | 8 | 85 |

Spinte: sculpt topologia pulita teste/mani + strand veri (vietata subdiv su mesh
mergiate = OOM); profondità vera 1/Z con pubblico/lava/fossato in scena, niente
fondali 2.5D; shapekey brow/jaw/eyelid + interno bocca/denti, margini ≥24px;
audio sync −14 LUFS su ogni proof, VFX in scena su sculpt, flash ≤3/s;
32 materiali in scena dettaglio ≥0,040 poi ≥0,0562 (benchmark Mecha Cat:
saturazione 0,337, dettaglio 0,0562, contrasto 0,155).

## Gap onesto
Supervisione/processo, non qualità visiva: **monitor film-3D resta FAIL** finché
forme/acting < 85; pixel PASS in post non basta. Classificazione asse euristica
dal nome cartella (default forme gonfia quel campo): da agganciare ai gate.json
reali con campo `asse` obbligatorio in ogni consegna. Prossimo: collegare
`supervisiona()` alla coda dell'agente indipendente AION Core + sezione
`#gestione`, bloccare al merge le consegne senza gate/report, nel merge
raggruppato con approvazione Mirko: modulo + gate + report, PNG/audit fuori repo.
