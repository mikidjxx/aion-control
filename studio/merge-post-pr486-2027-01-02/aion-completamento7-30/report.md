# Completamento7-30 — completamento/ottimizzazione verso livello ≥64

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Risultato
Piano minimo verificabile (modello dichiarato, pesi somma 64 regola Mirko):
livello ora **55,09 ≈ 55,1/100** (barra crescita) → proiezione **64,53**
con sole 4 task scelte per guadagno pesato/minuto sugli assi deboli:
1. shapekey acting camera vicina (acting 52→67)
2. arena GLB profondità 1/Z + pubblico istanziato (ambienti 48→64)
3. sculpt teste/mani su GLB v004 (forme 45→59)
4. PBR/texture su corpi GLB (shader 62→74)

Onde anti-contesa: max 1 job pesante, RAM ≤5.200 MB, 3 onde, 300 min modello,
1 gruppo merge raggruppato. Dedup attivo, 2 vietate bloccate fail-closed
(carta, YouTube diretto).

## Gap onesto
**Il livello reale NON è 64**: 64,53 è la proiezione se le 4 task vengono
eseguite e fuse in una proof unica con gate Monitor. Monitor film-3D resta
**FAIL** (forme/acting <85). Questo modulo ordina il completamento, non crea
sculpt/acting. La barra sale solo a proof fusa misurata.

## Prossimo
Eseguire le 4 task in onda su GLB v004, fusione proof unica, gate Monitor
pixel+semantico, aggiornamento barra; merge raggruppato con approvazione
Mirko (modulo+proof+gate+report, PNG/piano fuori repo).
