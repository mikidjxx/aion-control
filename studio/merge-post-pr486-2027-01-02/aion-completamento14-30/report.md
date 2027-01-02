# Completamento14/30 — ottimizzazione qualità ≥64

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Cosa fa
Ottimizzatore originale che alloca i **64 micro-strati** (regola Mirko) agli assi
deboli con guadagno marginale decrescente (greedy pesato), usando i moduli già
consegnati ma non ancora fusi: fisica, IK, cloth, PBR, texture, shader,
particelle, fog, SSR, post-processing, emissive.

Allocazione 64: forme 13, acting 11, ambienti 11, movimenti 10, shader 9,
suoni/VFX 8, colori 2. I colli di bottiglia (forme 45, acting 52, ambienti 56)
ricevono più strati; i colori (76) quasi niente, come deve essere.

## Misure
- Livello pesato ora: **57,86** (barra ufficiale 58,6/100)
- Livello **proiettato a fusione completata: 66,71/100** → obiettivo ≥64 raggiunto in proiezione
- Assi proiettati: forme 56,1 · acting 61,8 · movimenti 72,6 · shader 74,7 ·
  ambienti 67,5 · colori 77,3 · suoni/VFX 70,0
- Proof pixel reale su frame SaltoQualita1, potenziamento in 64 micro-passi:
  saturazione 0,3936→**0,4983** (benchmark Mecha Cat 0,337), dettaglio
  0,0263→**0,0448** (soglia monitor 0,025, benchmark pieno 0,0562),
  contrasto 0,1557→**0,1934** (0,155), clipping 6,65% (<8%)
- Gate: **PASS** (proiezione ≥64, dettaglio migliorato, clipping sotto soglia)

## Gap onesto
La proiezione 66,71 **non è qualità animazione misurata**: diventa reale solo
quando i moduli sono fusi in una proof unica che passa il gate Monitor.
Monitor film-3D resta **FAIL** finché forme/acting < 85. Il potenziamento pixel
è post su plate esistente, non crea sculpt/acting/strand.

## Prossimo
Usare l'allocazione come ordine di fusione: prima forme/acting/ambienti nella
proof unica, poi movimenti/shader/suoni, colori per ultimi. Nel merge
raggruppato con approvazione Mirko: modulo+proof+gate+report, PNG fuori repo.
