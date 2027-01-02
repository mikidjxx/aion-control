# Agente 2 — Audit camera frame recenti + checklist gate automatica

## Audit (gate eseguito: 1/6 pass, exit 2)
Report: `aion-agente2-camera-audit-report.json`, manifest: `aion-agente2-camera-audit-manifest.json`,
script: `aion-agente2-camera-gate.py` (py_compile ok).

| Asset | Esito | Errori |
|---|---|---|
| Agente1 frame dopo/prima texture 540×960 | FAIL | Camera esterna bassa: tribuna sud occlude piattaforma, Aion/rivale **0px** vs attesi 160/258 (-100%), fg >55% frame, megalodonte assente |
| Agente3 vfx09 reali contact 1080×960 | FAIL | Asse ok, max 1 megalodonte/pannello, nessun testo; ma pannelli top-down con **astronauta al posto di Aion**, arena duplicata split-screen, scala top-down ~1.0 (target 1.615), pannello gate vuoto |
| Agente4 q02 acting contact 1080×1280 | PASS* | ECU singolo Aion pulito, nessun testo; *fuori spec arena: non è proof scala/profondità |
| Agente2 ciclo2 contact 1080×960 | FAIL | Asse ok, 1 megalodonte; ma shot6 rivale occlude Aion quasi totalmente, pinna/breach coprono piattaforma, pubblico fg occlude base (fg stimato 35% > soglia 20%) |
| Leap2 contact 720×1280 | FAIL | Pannello alto **Aion duplicato** sx+dx, rivale due teste/occhi rossi, asse scavalcato; collage ≠ frame singolo |

Nessun testo in scena trovato in nessuno dei 6 asset. Megalodonti multipli per pannello: nessuno;
il rischio vero è duplicazione soggetti/arena nei collage e occlusione, non il conteggio pinne.

## Correzioni fatte in spec/script
- `aion-agente2-camera-render-spec.json` → **v2** (rigenerata da `aion-agente2-camera-verifica-px.py`, gate spec 8/8).
- Gate camera esterna ora controlla **start ed end** di ogni shot, non solo start.
- Aggiunti `avvisi_audit` in spec: crop rivale shot3/5 (1120/1280px), camera shot4 sopra fossato
  con gate occlusione per-frame, contact/collage mai prova px, camera r>17 senza cutaway = bocciato.
- Nuovo `aion-agente2-camera-gate.py`: gate automatico su manifest (file, soggetti visibili,
  asse da centri box, scala 1.615±15% pari-Z, megalodonte ≤1, duplicati, testo, fg ≤20%),
  exit 0/2, report JSON. Contact = warning, mai pass px.

## Checklist gate camera per il motore (da integrare nel merge)
1. Render esporta per ogni shot: frame singolo 720×1280 nativo + boxes soggetti da object-index/maschere
   Blender/Godot (`{"aion":[x0,y0,x1,y1],"rivale":[...],"megalodonte":[...]}`), mai solo contact sheet.
2. `python3 aion-agente2-camera-verifica-px.py --frame F.png --boxes boxes.json --shot N` → px entro ±15%.
3. Manifest asset → `python3 aion-agente2-camera-gate.py --manifest M.json` → exit 0 obbligatorio prima del merge.
4. Camera r>17 solo shot1/8 con cutaway tribuna sud dichiarato; shot2–7 camera interna r≤16.
5. Aion sempre sinistra, rivale destra; scala pari-Z 1.615; megalodonte esattamente 1; nessun duplicato;
   nessun testo in scena; occlusione fg ≤20% per frame (pinna/pubblico inclusi).
6. Risoluzione nativa dichiarata sempre (540×960 scala px ×0,75, non è 720×1280).

## Da mettere nel merge raggruppato
Spec v2 + verifica-px.py + gate.py + manifest/report audit + questa checklist + topdown,
nella libreria arena di aion-control. Agente 1: rigenerare frame shot2 con boxes; Agente 3:
sostituire pannelli top-down astronauta con Aion in scala; ciclo2 shot6: spostare camera arco
per non perdere Aion dietro il rivale.

## Gap onesto
Audit visivo su contact/frame esistenti + gate su manifest annotato: finché il render non esporta
boxes object-index per frame singolo, scala/occlusione restano stime annotate, non misure automatiche
da maschere. Nessun frame recente dimostra ancora la spec 8 shot a 720×1280 con soggetti misurati.
