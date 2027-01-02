# Sostenibilità motore: trial automatici A/B

Agente metodo: il motore si auto-sostiene provando in continuazione le
soluzioni integrate con input automatici "try" sicuri e misurando
qualità/costo quota, invece di restare fermo sulla prima scelta.

## Batch 3
1. **Trial router UCB** (`studio/sustainable_trial_router_25d.py`):
   per capacità (immagini/video/cervello/audio/cpu) candidati con
   qualità attesa, costo quota, guard commerciale. Produzione =
   champion; max ~15% job in finestre trial (02/06/10/14/20/23 Roma,
   mai fascia Flow 15-18) esplora alternative con UCB.
2. **Promozione/rollback automatici**: chi supera il champion di
   margine dopo ≥3 prove viene promosso; crollo qualità >15 punti =
   rollback. Ledger eventi completo. Fallback locale sempre presente:
   mai capacità scoperta, costo euro sempre 0 (costo = quota).
3. **Scheduler H24 sostenibile**: trial solo fuori picchi, pacing
   quote H24, reset giornaliero ledger usato, manuali (Flow) mai
   auto-selezionati, Kaggle/Quandela/Oracle/Anyscale/Modal vietati,
   diritti non confermati (CLoD) esclusi dall'uso commerciale.

## Prova simulata 30 giorni
2340 job, 65 try automatici: qualità media adattiva **75,64** contro
**73,56** scelta fissa (stesse quote/fallimenti), promozione
automatica cervello Gemini→Groq quando il primo degrada.
Dashboard: `aion-sostenibilita-dashboard.json`, prima/dopo PNG.

Gap onesto: simulazione con derive ipotetiche; in produzione le
qualità misurate devono arrivare da QA benchmark/Gemini reali per job.
Il metodo non crea quota GPU: ottimizza come spenderla.
