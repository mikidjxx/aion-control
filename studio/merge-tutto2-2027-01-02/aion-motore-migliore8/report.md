# MotoreMigliore8 — AION Engine Governor

## Problema attaccato

Il motore ha già molti moduli utili, ma il rischio operativo è eseguirli nel
modo peggiore: stage condivisi ricalcolati per ogni shot, shot deboli scoperti
solo dopo VFX/grade/QA, modifiche piccole che invalidano tutto, e troppi
lavori pesanti insieme su una VM CPU limitata. Questo satura CPU/RAM e lascia
meno budget alla qualità visibile.

## Soluzione

**AION Engine Governor**, modulo originale zero-dipendenze:

1. **Single-flight DAG** — arena/materiali/luci identici per contenuto vengono
   eseguiti una sola volta anche se richiesti da molti shot.
2. **Fingerprint ricorsivi** — ogni stage è identificato da input + fingerprint
   delle dipendenze; cambiando una posa si ricalcola solo il suo downstream.
3. **Gate qualità anticipato** — proxy economico prima di VFX/grade/audio/QA;
   sotto soglia dettaglio 0,025 lo shot si ferma subito e torna all'asse debole.
4. **Admission control** — capacità token basata su load/CPU; gli stage pesanti
   consumano 2 token. Nel proof, con load alto, picco 2/2 token.
5. **Critical-path scheduling** — a ogni livello partono prima gli stage che
   sbloccano il percorso più lungo; piano deterministico con hash verificabile.

## Proof misurata

Scenario: 18 shot arena, stage condivisi arena/materiali/luci, per shot
layout/posa/proxy/VFX/grade/audio/QA. Quattro shot deboli al proxy. Secondo
run con 3 pose modificate.

- Lavoro totale 2 run: **3204 → 853 unità stage (−73,38%)**
- Primo run: 1602 → 730 unità; 51 occorrenze duplicate evitate
- Secondo run: 1602 → 123 unità; eseguiti solo 18 stage downstream modificati
- Cache hit secondo run: **95/113 = 84,07%**
- Shot deboli fermati prima dei costi alti: **4/4**; stage costosi deboli
  eseguiti: **0**
- Output QA degli shot accettati: **identici** al riferimento senza Governor
- Piano: **deterministico** (stesso input, stesso hash)
- Admission: picco **2/2 token** sotto carico alto
- Gate: **PASS 7/7 controlli**

## Come si aggancia al motore vero

Gli adapter Godot/Blender/runner devono dichiarare gli stage al Governor
(id, costo stimato, dipendenze, input canonico, pesante sì/no, qualità proxy)
e fornire l'esecutore reale. Il Governor decide cosa eseguire, cosa riusare,
cosa fermare e quanta concorrenza ammettere. Sezione sito consigliata:
`#governor` con wave, cache hit, shot fermati e asse debole.

## Gap onesto

Proof di architettura su stage deterministici leggeri, non render film-3D.
Il Governor non crea sculpt/acting e non sostituisce hero GPU/PC: impedisce
lavoro duplicato, ferma presto gli shot deboli e protegge CPU/RAM, liberando
budget per qualità vera. Monitor semantico film-3D resta FAIL finché mesh e
acting non salgono. Nel merge raggruppato con approvazione Mirko: modulo +
proof + gate + report; PNG/JSON fuori repo.
