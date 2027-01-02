# Completamento16-30 — completamento + ottimizzazione verso qualità ≥64

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Stato reale (non modello)
- Livello animazione reale: **58,6/100** (fusione proof unica, `aion-fusione-proof-unica/barra-gate.json`).
- Assi: forme/sculpt 45 (peso 20), acting 52 (20), movimenti 64 (15), shader 68 (15),
  ambienti 56 (10), colori 76 (10), suoni/VFX 62 (10).
- Monitor film-3D: **FAIL** finché forme/acting < 85. Pixel PASS non basta.

## Percorso completamento slot 16–30 (modello dichiarato)
Regola madre: niente nuovi moduli separati (lezione "sono gli stessi di prima").
Ogni slot completa/fonde moduli esistenti; slot 30 = fusione proof unica finale +
Monitor ri-punteggio + barra aggiornata. Target asse modello: forme 45→60,
acting 52→64, movimenti 64→68, shader 68→70, ambienti 56→64, colori 76→76,
suoni/VFX 62→66 ⇒ livello pesato **66,1/100 ≥ 64** nel modello, con margine 2,1
per assorbire un asse che sale meno del previsto.
**La barra sale solo con score Monitor reali sulla proof fusa: 66,1 non è ancora qualità misurata.**

## Proof misurata
- Audit reale cartelle agente `aion-*`: snapshot live in `gate.json`
  (complete 4/4 gate+report+script+prima/dopo vs incomplete; conteggi cambiano
  mentre altri agenti scrivono, riverificare prima del merge).
- 15 slot in 7 onde anti-contesa: max 1 job pesante/onda, RAM ≤5.200 MB,
  dipendenze rispettate, fusione finale ultima.
- Dedup fingerprint: 15/15 azioni uniche. Regole dure fail-closed: nessuna azione
  vietata (carta/spesa, YouTube diretto, EverX, MiniMax/Hunyuan, Kaggle pubblicabile).
- Gate piano: **PASS** 8/8 check in `gate.json`. Invarianti arena in ogni slot:
  Aion sx 2,6 m, 1 dente oro, cravatta oro; rivale dx 4,2 m, scala 1,615, solo
  occhio destro anatomico rosso; esattamente 1 megalodonte; niente testo in scena.

## Gap onesto
Questo è il piano di completamento ottimizzato e verificato, non il salto visivo:
forme 45 e acting 52 restano i colli veri (sculpt/strand/skinning su GLB v004,
shapekey camera vicina). Se gli slot 16–19 non consegnano in scena, il target 64
non si raggiunge e va detto, non cosmetizzato col post.
Prossimo: eseguire le onde in ordine, proof unica slot 30, Monitor ri-punteggia,
poi pacchetto merge raggruppato (~5 task) con approvazione Mirko
(modulo+proof+gate+report, PNG/piano fuori repo).
