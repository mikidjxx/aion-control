# Completamento20-30 — completamento + ottimizzazione verso qualita' >= 64

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Stato reale (audit su disco, cartella propria esclusa)
- Cartelle agente: **277** — complete 4/4 **186**,
  quasi-complete (manca 1 pezzo) **17**, incomplete **74**.
- Piano completamento: **279 task** (pezzi mancanti) in **108 onde**
  anti-contesa (max 4 task, max 1 pesante, RAM max onda 3500 MB),
  ~3550 minuti stimati. Prima le quasi-complete: chiudere
  costa meno che aprire lavoro nuovo. Dettaglio in `piano.json`.

## Livello qualita': da 58.6 a obiettivo 64.0 (>= 64)
Guadagni obiettivo per asse, colli di bottiglia prima. **Sono obiettivi da
realizzare fondendo i moduli gia' consegnati e da ri-misurare col Monitor:
il livello oggi resta 58.6/100, monitor film-3D FAIL.**

| Asse | Ora | Guadagno | Aiuto concreto | Verifica |
|---|---|---|---|---|
| Forme / sculpt | 45 | +10 | sculpt teste/mani + strand criniera su GLB v004, mai subdivision su mesh mergiate (OOM) | Monitor forme ri-misurate su proof fusa |
| Acting facce/mani | 52 | +8 | shapekey brow/mascella + interno bocca, mani grandi, margini >=24px, camera vicina ai picchi | Monitor acting su beat ruggito/morso |
| Ambienti / profondita' | 56 | +8 | shader ambienti + Terrain3D/procedural in scena Godot, parallasse 1/Z vera, pubblico istanziato | Monitor ambienti su frame arena |
| Shader / materiali | 68 | +4 | texture PBR + emissive maps sui corpi GLB, non solo lookdev su sfere | dettaglio in scena >=0,040 verso 0,0562 |
| Movimenti / peso | 64 | +2 | fisica Pymunk + IK foot-plant agganciati al rig, penetrazione 0, slide 0 | gate fisica su proof fusa |
| Suoni / VFX | 62 | +1 | particelle/fog/SSR fusi nella proof, audio sync -14 LUFS | gate audio/VFX su proof fusa |

## Ottimizzazione 64 micro-strati su frame vero
Frame `aion-salto-qualita1/frames_post/f009.png`, 8 famiglie x 8 passi (regola Mirko),
passo massimo medio 1.22 LSB:
- saturazione 0.3912 -> **0.4540** (benchmark Mecha Cat 0,337)
- dettaglio 0.0221 -> **0.0313** (soglia monitor 0,025, benchmark pieno 0,0562)
- contrasto 0.1779 -> **0.2053** (benchmark 0,155)
- clipping dopo 0.0000 (< 8%)

## Gate
{
  "audit_cartelle_reali": true,
  "piano_copre_tutti_i_pezzi_mancanti": true,
  "onde_anti_contesa": true,
  "livello_attuale_58_6": true,
  "piano_raggiunge_almeno_64": true,
  "dettaglio_migliora_e_sopra_soglia_monitor": true,
  "saturazione_sopra_soglia_monitor": true,
  "contrasto_sopra_soglia_monitor": true,
  "clipping_sotto_8pct": true,
  "micro_strati_64_passo_morbido": true,
  "regole_dure_bloccano_trappole": true,
  "piano_deterministico": true
}

**Gate complessivo: PASS** (piano + ottimizzazione misurata).

## Gap onesto
Questo modulo chiude consegne e ottimizza; non crea sculpt/acting e non
alza da solo la barra. Il 64 si dichiara solo quando la proof unica fusa
(forme/acting/ambienti migliorati) viene ri-misurata dal Monitor con gli
assi agli obiettivi sopra. Prossimo: eseguire le onde di completamento,
fondere i moduli nella proof unica, ri-misurare, aggiornare la barra.
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate +
report, PNG/piano fuori repo.
