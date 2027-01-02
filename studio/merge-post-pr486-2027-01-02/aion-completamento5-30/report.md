# Completamento5-30 — ottimizzazione completamento qualita' >=64

- Livello base misurato (fusione unica/barra): **58.6/100**
- Target Mirko: **>=64**; livello proiettato percorso ottimo: **64.1/100**
- Ricerca esaustiva su 14 interventi, costo minimo modello 515 min, makespan onde 415 min, RAM max onda 5200 MB, max 1 pesante/onda.
- Audit reale cartelle agente: 275 totali, 178 complete 4/4, 97 incomplete (snapshot, altri agenti attivi).

## Interventi scelti (in ordine di onda)
- Onda 1: **Sculpt teste/mani su GLB v004** (forme +6, 95 min, 4200 MB) — prova: forme>=51 in proof fusa
- Onda 1: **Audio sync beat -14 LUFS** (suoni_vfx +2, 25 min, 900 MB) — prova: suoni_vfx>=64 -14 LUFS
- Onda 2: **Strand criniera/pelo in scena** (forme +4, 80 min, 3900 MB) — prova: forme>=55, niente blocchi
- Onda 2: **Palette+grade 64 micro-strati** (colori +2, 20 min, 800 MB) — prova: colori>=78 clipping<8%
- Onda 3: **Ambienti Godot depth 1/Z vera** (ambienti +5, 75 min, 3600 MB) — prova: ambienti>=61 parallasse monotona
- Onda 4: **Shapekey bocca/brow/occhio rosso** (acting +5, 70 min, 3100 MB) — prova: acting>=57 camera vicina
- Onda 5: **IK+fisica sul rig (foot plant/recoil)** (movimenti +4, 60 min, 2800 MB) — prova: movimenti>=68 slide/penetrazione 0
- Onda 5: **Mani acting + grip IK morso** (acting +3, 55 min, 2400 MB) — prova: acting>=60 margini>=24px
- Onda 6: **Angolazioni/inquadrature picchi** (acting +2, 35 min, 1500 MB) — prova: acting+2 soggetti 25-60% quadro

## Gate
- PASS percorso: True (checks in gate.json, fingerprint 20880a024b4df8f8).
- Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Gap onesto
- 64.1 e' **proiezione ottimizzata**, non qualita' gia' raggiunta: conta solo
  quando la proof unica fusa viene rimisurata dal Monitor con gli assi sopra.
- Monitor film-3D resta FAIL finche' forme/acting <85; costi/guadagni sono
  modello dichiarato da tarare sulle prime due onde.
- Nel merge raggruppato con approvazione Mirko: modulo+proof+gate+report+piano,
  PNG fuori repo.
