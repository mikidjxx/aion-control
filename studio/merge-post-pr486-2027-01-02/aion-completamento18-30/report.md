# Completamento18-30 — ottimizzazione verso qualità 64

## Cosa è stato fatto
Ottimizzatore deterministico di finishing dentro AION (`completamento18_30.py`,
originale numpy+Pillow, zero GPU, zero spend, nessun sotto-agente, nessun merge):
prova 16 combinazioni di parametri su frame campione, sceglie quella con score
pixel migliore vs benchmark Mecha Cat (penalità clipping >8% e saturazione
>0,60), poi applica **64 micro-strati** (regola Mirko: 8 famiglie × 8 passi —
esposizione, qualifier via-ciano, vibrance, dettaglio multi-scala 3 raggi,
S-curve, bloom emissivo, atmosfera viola ombre, vignetta) a tutti i 18 frame
nativi della proof SaltoQualita1.

## Gate misurato (mediana 18 frame, 270×480)
VM contesa (load >30 su 4 vCPU, due timeout a piena risoluzione corretti
riducendo a metà risoluzione e blur economico down/up-sample): metriche a
270×480, output upscale 540×960 24fps duplicazione dichiarati, audio originale.

| metrica | prima | dopo | benchmark Mecha Cat |
|---|---|---|---|
| saturazione | 0,3885 | **0,4538** | 0,337 |
| dettaglio | 0,0369 | **0,0593** | 0,0562 |
| contrasto | 0,1508 | **0,1964** | 0,155 |
| clipping | 0,07% | 5,04% (<8%) | — |

Score pixel 83,87 → 100 (cappato), motion 24,8, frozen 0, durata 1,5s.
Gate pixel PASS su tutti gli assi, incluso dettaglio sopra benchmark pieno.

## Gap onesto — qualità 64 NON ancora raggiunta
- Il dettaglio a metà risoluzione è **gonfiato** rispetto a 540×960 (prima
  0,0369 qui contro 0,0243 nel gate SaltoQualita1 a piena risoluzione): il
  PASS pixel va rimisurato a piena risoluzione a VM scarica prima di contarli.
- Il finishing alza i pixel, non le forme: livello animazione resta
  **55,1/100**, monitor semantico film-3D FAIL (mesh primitive, niente
  sculpt topologia pulita/skinning/strand veri). Presentare questo come
  "64 raggiunto" sarebbe falso.
- Parametri scelti ai minimi della griglia (det 0,8, vib 0,05, con 0,15):
  la base era già forte, più forza = clipping/croccantezza. L'ottimizzatore
  serve proprio a non esagerare.

## Piano completamento 55,1 → 64 (assi barra, guadagni richiesti)
Servono circa +8,9 punti pesati. Percorso minimo credibile, solo con fusione
in proof unica (moduli separati non alzano la barra):
- forme/sculpt 45 → 58 (+13): sculpt teste/mani su GLB v004, shell-strand
  criniera/pelo, interno bocca — mai subdivision su mesh mergiate (OOM).
- ambienti 48 → 60 (+12): shader/PBR/texture in scena Godot, profondità 1/Z,
  pubblico instanziato, fossato SSR.
- acting 52 → 62 (+10): shapekey + IK foot-plant/hand-target, camera vicina
  picchi margini ≥24px, audio sync −14 LUFS.
- shader 62 → 68 (+6), movimenti 58 → 64 (+6, fisica/cloth già consegnati),
  suoni/VFX 55 → 63 (+8, particelle/emissive/fog fusi), colori 74 → 76 (+2,
  questo finishing).
Ogni asse conta solo se la proof fusa passa gate Monitor pixel+semantico;
retry solo segmento bocciato, merge raggruppato con approvazione Mirko.

## File
- `completamento18_30.py` modulo ottimizzatore+64 strati, `proof.py` riproducibile
- `prima-dopo.png`, `contact.png`, `proof-1s.mp4`, `gate.json`
- Nel merge raggruppato: modulo+proof+gate+report, PNG/MP4/frame fuori repo.
