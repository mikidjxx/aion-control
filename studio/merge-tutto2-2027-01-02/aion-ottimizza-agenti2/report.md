# OttimizzaAgenti2 — aiuto agli altri agenti

Modulo originale zero dipendenze che aiuta gli agenti esistenti invece di
duplicarli: brief compatti con invarianti/regole una sola volta, aiuto mirato
per campo (cache plate, LUT 64 strati, proxy-gate, LOD per-parte, ROI VFX,
pyloudnorm -14 LUFS, cel/ink in shader), dedup per hash, blocco regole dure
(niente carta, niente YouTube diretto, EverX evitato, MiniMax/Hunyuan vietati),
token risorse (max 1 job pesante, leggeri limitati, budget RAM 5200 MB con
degrado proxy dichiarato invece di OOM), dipendenze rispettate, merge
raggruppati ogni ~5 task con approvazione Mirko.

## Proof (modello dichiarato, backlog 59 task campi reali)
- Pianificati 49, duplicati rimossi 6, vietati bloccati 4, degradati proxy 1.
- Makespan modello prudente: 316,0 -> 119,0 min (speedup 2,66x).
- Picco RAM richiesta: 49.400 MB naive -> 4.100 MB ottimizzato.
- Brief: 212.907 -> 42.003 caratteri (-80,3%), stesse invarianti/regole.
- Gate PASS.

## Gap onesto
Simulazione pipeline calibrata su VM 4 vCPU/7,8 GiB, non render e non
qualita visiva: monitor film-3D resta FAIL su sculpt/acting. Valore: gli
agenti partono con brief corti e aiuto giusto, niente duplicati/vietati,
niente contesa OOM, approvazioni raggruppate. Prossimo passo: agganciare
`pianifica()` e `brief_compatto()` all'agente indipendente AION Core e alla
coda engine-live; nel merge raggruppato con approvazione Mirko modulo +
proof + gate + report, PNG/JSON fuori repo.
