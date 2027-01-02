# Completamento23-30 — ottimizzazione qualita' almeno 64

- Livello ora (assi barra aggiornati): **58.6/100** (gate.json barra fermo a 55.1, script a 58.6).
- Livello proiettato col piano ottimo: **68.0/100** (obiettivo >= 64 raggiunto in proiezione).
- Costo stimato piano: 440 minuti VM, 3 interventi in 2 onde (max 1 job pesante/onda).
- Audit reale cartelle agente: 271 totali, 177 complete 4/4, 94 incomplete da completare/escludere prima del merge.

## Interventi scelti (ricerca esatta, costo minimo)
- Onda 1: Sculpt teste/mani + strand su GLB v004; Shapekey acting + camera vicina picchi
- Onda 2: Terrain3D + procedural geometry in scena arena

## Assi ora -> proiettati
- Forme / sculpt (peso 20): 45 -> 62
- Acting facce/mani (peso 20): 52 -> 71
- Movimenti / peso (peso 15): 64 -> 64
- Shader / materiali (peso 15): 68 -> 72
- Ambienti / profondita' (peso 10): 56 -> 72
- Colori (peso 10): 76 -> 76
- Suoni / VFX (peso 10): 62 -> 62

**Gap onesto:** 64+ e' proiezione del piano di fusione, non qualita' visiva misurata. Il livello vero sale solo quando la proof unica fusa (sculpt/acting/ambienti in scena, non moduli separati) viene ri-punteggiata dal Monitor; monitor film-3D resta FAIL finche' forme/acting < 85. Zero spend, niente carta, nessun merge: moduli leggeri nel merge raggruppato con approvazione Mirko, PNG/piano fuori repo.
