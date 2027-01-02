# Ottimizzazione3-50 — piano ottimo verso qualità 66,4

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Risultato
- Livello reale attuale (barra crescita, score Monitor pesati): **58,6/100**.
- Obiettivo Mirko: **66,4**. Piano ottimizzato: **66,5/100**, gate PASS.
- Allocatore greedy guadagno pesato/costo con rendimenti decrescenti, pavimenti
  sugli assi deboli e guadagno minimo su ogni asse (ottimizzazione di tutto):
  Forme 45→56, Acting 52→62, Movimenti 64→70, Shader 68→72,
  Ambienti 56→64, Colori 76→86, Suoni/VFX 62→66.
- 53 passi, costo modello 229,7 ore-agente (modello, da rimisurare su coda reale),
  onde anti-contesa max 1 job pesante. Sensibilità: a metà guadagni livello 62,45.
- Proof pixel stack 64 micro-strati (8 gruppi × 8) su plate arena reale:
  saturazione 0,6026→0,7654, dettaglio 0,0235→0,0389, contrasto 0,1452→0,182.
  Benchmark Mecha Cat: sat 0,337, dettaglio 0,0562, contrasto 0,155.

## Gap onesto
66,4/66,5 è il livello del **piano**, non ancora misurato: il livello reale resta
58,6 finché il Monitor rimisura una proof fusa. Dettaglio pixel 0,0389 sopra la
soglia monitor 0,025 ma sotto il benchmark pieno 0,0562. Monitor film-3D resta
**FAIL** finché forme/acting < 85: 66,4 è traguardo intermedio verso 70
(cartoon 3D credibile), non film-3D. Prossimo passo: eseguire le onde del piano
su sculpt/acting/ambienti e rimisurare con gate Monitor sulla proof unica fusa.

Nel merge raggruppato con approvazione Mirko: modulo+proof+gate+report, PNG fuori repo.
