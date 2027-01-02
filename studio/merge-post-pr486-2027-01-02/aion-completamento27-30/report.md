# Completamento27-30 — completamento e ottimizzazione verso qualità ≥64

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Cosa fa

Modulo originale sola stdlib (`completamento27_30.py`) che aiuta le attività
esistenti invece di duplicarle: sceglie il percorso di completamento/fusione
più economico per portare il livello animazione misurato **55,1/100**
(barra crescita, assi Monitor reali) ad almeno **64**, con margine di
sicurezza: il piano mira a 65,5 perché i guadagni asse sono stime e
pianificare a 64,0 esatto sarebbe fragile.

- Priorità 64 strati (regola Mirko, pesi somma 64): forme 14, acting 12,
  ambienti 12, movimenti 8, shader 7, suoni/VFX 7, colori 4.
- Bonus ×1,6 alle task quasi finite: completare costa meno che aprire nuovo.
- Dedup fingerprint: duplicato = cache, mai rifatto.
- Regole dure fail-closed: carta/spesa, YouTube diretto in pausa, EverX
  evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
- Onde anti-contesa: max 1 job pesante, RAM ≤5.200 MB (VM 4 vCPU/7,8 GiB).

## Proof misurata

Audit completamento reale su `your_files/aion-*` (snapshot istantaneo, gli
agenti live stanno ancora scrivendo): **265 cartelle, 167 complete
(gate+report+script+prima/dopo), 27 quasi finite, 71 incomplete**.
Completare prima le 27 quasi finite è la chiusura più economica.

Piano scelto (9 task, 865 minuti contro 1.385 naive, 6 onde,
RAM max onda 5.100 MB, pesanti max/onda 1, deterministico):

1. blink/look-at occhio rosso
2. audio sync −14 LUFS ogni proof
3. shader ambienti in scena Godot
4. interno bocca/denti acting
5. mani grandi acting sincronizzate
6. shapekey faccia camera vicina
7. fog/SSR con depth reale
8. sculpt teste/mani su GLB v004
9. shell strand criniera/pelo in scena

Livello proiettato **65,54/100** (obiettivo ≥64 con margine).
Assi proiettati: forme 45→65, acting 52→69, ambienti 48→61,
suoni/VFX 55→59; movimenti 58, shader 62, colori 74 invariati in questo
piano (non servono per il 64, restano per il 70/100).
Trappole bloccate 3/3, duplicato in cache 1/1. Gate PASS 9/9.

## Gap onesto

È ottimizzazione/completamento di processo con guadagni **stimati**, non
qualità visiva misurata: il livello resta **55,1/100** e il monitor
film-3D resta **FAIL** finché forme/acting <85 e finché una proof unica
fusa (sculpt+strand+acting+ambienti in scena) non passa il gate Monitor
reale. La barra sale solo con quella misura, non con questo piano.

Prossimo: agganciare `pianifica()` alla coda dell'agente indipendente
AION Core e alla sezione `#gestione`, eseguire le 9 task in onda e
rimisurare barra/gate sulla proof fusa. Nel merge raggruppato con
approvazione Mirko: modulo+proof+gate+report, PNG/piano fuori repo.
