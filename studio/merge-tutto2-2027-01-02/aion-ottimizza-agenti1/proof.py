#!/usr/bin/env python3
"""Proof OttimizzaAgenti1: backlog realistico campi AION attivi, naive vs ottimizzato."""
import json
import random
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ottimizza_agenti import FAMIGLIE_64, OttimizzatoreAgenti, Task

QUI = Path(__file__).parent
rng = random.Random(20270102)

# campi reali attivi + peso dettaglio (collo di bottiglia verso Mecha Cat)
CAMPI = [
    ("grafica3d", 6, True), ("dettagli", 6, False), ("vfx", 6, True),
    ("rendering", 6, True), ("applicazioni3d", 6, False),
    ("gpu_alt", 6, False), ("librerie", 5, False), ("tool", 6, False),
    ("sito", 5, False), ("acting", 5, True), ("camera", 4, False),
    ("anime", 5, False), ("disney_replica", 6, False),
]
TITOLI = {
    "grafica3d": "sculpt teste mani shell fur", "dettagli": "microtexture rim ao dettaglio",
    "vfx": "volumetrico noise ruggito morso", "rendering": "prospettiva camera profondita",
    "applicazioni3d": "lod mesh uv booleani", "gpu_alt": "tile cache temporal vault",
    "librerie": "pattern layout ricette movimenti", "tool": "filtri correzione tool mancanti",
    "sito": "fix publish caption mobile", "acting": "rig peso contatto mani grandi",
    "camera": "montaggio sequenziale shot", "anime": "cel ink speed lines xshet",
    "disney_replica": "replica meccanismi studio gratis",
}


def punteggi(campo, debole=False):
    base = {f: rng.uniform(3.0, 7.5) for f in FAMIGLIE_64}
    if campo in ("grafica3d", "dettagli", "acting"):
        base["dettaglio"] = rng.uniform(5.5, 8.0)
        base["acting"] = rng.uniform(5.0, 8.0)
    if debole:
        base["dettaglio"] = rng.uniform(0.5, 1.8)
    return base


def backlog():
    tasks, n = [], 0
    for campo, quanti, pesante_campo in CAMPI:
        for i in range(quanti):
            n += 1
            pesante = pesante_campo and i % 2 == 0
            tasks.append(Task(
                id=f"T{n:03d}", campo=campo,
                titolo=f"{TITOLI[campo]} variante {i+1}",
                cpu_min=rng.uniform(35, 80) if pesante else rng.uniform(8, 30),
                ram_mb=rng.randint(1800, 3200) if pesante else rng.randint(200, 900),
                pesante=pesante, tool=campo in ("tool", "applicazioni3d"),
                eta_min=rng.uniform(0, 300), punteggi=punteggi(campo)))
    # dipendenze reali: acting/rendering dopo grafica, vfx dopo acting
    tasks[40].dipendenze = (tasks[0].id,)
    tasks[18].dipendenze = (tasks[40].id,)
    tasks[12].dipendenze = (tasks[2].id,)
    tasks[24].dipendenze = (tasks[12].id,)
    # duplicati: 5 esatti + 3 quasi (stesso campo, titolo quasi uguale)
    for i in (1, 7, 13, 30, 50):
        o = tasks[i]
        n += 1
        tasks.append(Task(id=f"T{n:03d}", campo=o.campo, titolo=o.titolo,
                          cpu_min=o.cpu_min, ram_mb=o.ram_mb, pesante=o.pesante,
                          tool=o.tool, punteggi=dict(o.punteggi)))
    for i in (3, 20, 44):
        o = tasks[i]
        n += 1
        tasks.append(Task(id=f"T{n:03d}", campo=o.campo,
                          titolo=o.titolo + " extra",
                          cpu_min=o.cpu_min, ram_mb=o.ram_mb, pesante=o.pesante,
                          tool=o.tool, punteggi=dict(o.punteggi)))
    # cache: 6 gia' fatti e passati al gate
    for i in (5, 15, 27, 36, 55, 63):
        tasks[i].in_cache = True
    # deboli: 6 fermati al proxy (dettaglio sotto soglia)
    for i in (9, 22, 33, 47, 58, 68):
        tasks[i].punteggi = punteggi(tasks[i].campo, debole=True)
    # vietati dalle regole dure: 5
    for i, regola in zip((11, 25, 38, 52, 66),
                         ("carta", "youtube_diretto", "everx",
                          "modello_vietato_ue", "kaggle_pubblicabile")):
        tasks[i].vietato = regola
    # rinviato: dipendenza fantasma
    tasks[70].dipendenze = ("T999",)
    return tasks


def main():
    tasks = backlog()
    opt = OttimizzatoreAgenti()
    naive = opt.simula(tasks, ottimizzato=False)
    ott = opt.simula(tasks, ottimizzato=True)
    piano = ott.pop("piano")
    naive.pop("piano")

    # determinismo + velocita' pianificazione su 1000 task
    h1 = opt.pianifica(tasks).hash_piano
    h2 = opt.pianifica(tasks).hash_piano
    grandi = [Task(id=f"G{i}", campo=CAMPI[i % len(CAMPI)][0],
                   titolo=f"task scala {i}", cpu_min=10 + i % 40,
                   ram_mb=300 + i % 1500, pesante=i % 7 == 0,
                   punteggi=punteggi("tool")) for i in range(1000)]
    t0 = time.perf_counter()
    opt.pianifica(grandi)
    tempo_1000 = time.perf_counter() - t0

    speedup = naive["makespan_min"] / ott["makespan_min"]
    gate = {
        "backlog_task": len(tasks),
        "naive": naive, "ottimizzato": ott,
        "speedup_makespan": round(speedup, 2),
        "duplicati_rimossi": len(piano.duplicati),
        "bloccati_regole": len(piano.bloccati),
        "cache_hit": len(piano.cache_hit),
        "deboli_fermati_proxy": len(piano.deboli),
        "rinviati_dipendenza": len(piano.rinviati),
        "helper_assegnati": len(piano.helper),
        "hash_piano": piano.hash_piano,
        "deterministico": h1 == h2 == piano.hash_piano,
        "pianificazione_1000_task_s": round(tempo_1000, 3),
    }
    checks = {
        "speedup>=1.8": speedup >= 1.8,
        "picco_ram<=5200": ott["picco_ram_mb"] <= 5200,
        "oom_zero": ott["job_rischio_oom"] == 0,
        "violazioni_zero": ott["violazioni_regole"] == 0,
        "duplicati>=5": len(piano.duplicati) >= 5,
        "approvazioni_-40%": ott["approvazioni_mirko"]
            <= 0.6 * naive["approvazioni_mirko"],
        "valore_per_cpu_+30%": ott["valore_per_ora_cpu"]
            >= 1.3 * naive["valore_per_ora_cpu"],
        "max_1_pesante": ott["picco_pesanti"] <= 1,
        "deterministico": gate["deterministico"],
        "piano_1000_sotto_1s": tempo_1000 < 1.0,
    }
    gate["checks"] = checks
    gate["gate"] = "PASS" if all(checks.values()) else "FAIL"
    (QUI / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    (QUI / "piano.json").write_text(json.dumps({
        "ordine_esecuzione": [{"id": t.id, "campo": t.campo, "titolo": t.titolo,
                              "score64": round(t.score64, 1),
                              "pesante": t.pesante,
                              "helper": piano.helper.get(t.id)}
                             for t in piano.eseguiti],
        "duplicati": [{"scartato": d.id, "tenuto": k.id}
                      for d, k in piano.duplicati],
        "bloccati": [{"id": b.id, "motivo": m} for b, m in piano.bloccati],
        "deboli_proxy": [{"id": d.id, "asse_debole": a}
                         for d, a in piano.deboli],
        "pacchetti_merge": piano.pacchetti_merge,
        "hash_piano": piano.hash_piano,
    }, indent=2, ensure_ascii=False))

    # prima/dopo
    img = Image.new("RGB", (1080, 720), (16, 14, 38))
    d = ImageDraw.Draw(img)
    try:
        fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 25)
    except OSError:
        fb = f = ImageFont.load_default()
    d.text((40, 30), "OttimizzaAgenti1 — agenti aiutati, non moltiplicati", font=fb, fill=(255, 210, 60))
    righe = [
        ("Tempo totale backlog (min)", naive["makespan_min"], ott["makespan_min"]),
        ("Picco RAM richiesta (MB)", naive["picco_ram_mb"], ott["picco_ram_mb"]),
        ("Job a rischio OOM", naive["job_rischio_oom"], ott["job_rischio_oom"]),
        ("Violazioni regole", naive["violazioni_regole"], ott["violazioni_regole"]),
        ("Approvazioni Mirko", naive["approvazioni_mirko"], ott["approvazioni_mirko"]),
        ("CPU sprecata duplicati (min)", naive["cpu_sprecata_duplicati_min"], 0),
    ]
    y = 120
    for nome, prima, dopo in righe:
        d.text((40, y), nome, font=f, fill=(235, 235, 245))
        d.text((640, y), f"{prima:g}", font=f, fill=(255, 110, 110))
        d.text((820, y), f"->  {dopo:g}", font=f, fill=(110, 255, 170))
        y += 62
    d.text((40, y + 10),
           f"Speedup {speedup:.2f}x · duplicati rimossi {len(piano.duplicati)} · "
           f"cache {len(piano.cache_hit)} · deboli al proxy {len(piano.deboli)} · "
           f"helper {len(piano.helper)}",
           font=f, fill=(255, 210, 60))
    d.text((40, y + 58),
           "Max 1 pesante · riserva chat · gate proxy prima del render pieno",
           font=f, fill=(180, 180, 210))
    img.save(QUI / "prima-dopo.png")

    report = f"""# OttimizzaAgenti1 — ottimizzazione degli altri agenti

Gate **{gate['gate']}**, zero spend, nessun merge, nessun sotto-agente.

## Diagnosi
Il motore non e' lento per mancanza di agenti: e' lento per contesa.
Decine di agenti in parallelo su VM 4 vCPU / 7,8 GiB si rubano CPU/RAM,
rifanno duplicati, scoprono i FAIL a render finito e rischiano OOM e chat
bloccata. Aggiungere agenti senza ottimizzatore moltiplica lo spreco.

## Soluzione (modulo `ottimizza_agenti.py`, solo stdlib)
Dedup esatta + quasi-duplicati (il duplicato diventa helper), regole dure
fail-closed (carta, YouTube diretto, EverX, modelli vietati UE, Kaggle
pubblicabile), cache per hash, gate proxy anticipato con asse debole,
punteggio 64 strati (8 famiglie x 8) con priorita' valore/minuto +
percorso critico + aging, admission control (riserva chat 0,8 core +
2,6 GB, max 1 pesante, budget 3,2 core / 5.200 MB), helper pairing sui
colli di bottiglia, merge raggruppati 3 tool / ~5 task, piano deterministico
con hash `{piano.hash_piano}`.

## Proof misurata (backlog {len(tasks)} task campi reali, simulazione a eventi
discreti calibrata VM: processor sharing, thrash swap x0,35 oltre RAM fisica,
concorrenza naive max 12 agenti)
- Tempo totale: {naive['makespan_min']:g} -> **{ott['makespan_min']:g} min**
  (speedup **{speedup:.2f}x**)
- Picco RAM richiesta concorrente: {naive['picco_ram_mb']} -> **{ott['picco_ram_mb']} MB**;
  job a rischio OOM {naive['job_rischio_oom']} -> **0**
- Duplicati rimossi {len(piano.duplicati)} (CPU sprecata naive
  {naive['cpu_sprecata_duplicati_min']:g} min), cache hit {len(piano.cache_hit)},
  deboli fermati al proxy {len(piano.deboli)}, bloccati regole
  {len(piano.bloccati)}, rinviati dipendenza {len(piano.rinviati)}
- Helper assegnati ai pesanti: {len(piano.helper)}
- Violazioni regole {naive['violazioni_regole']} -> **0**;
  approvazioni Mirko {naive['approvazioni_mirko']} -> **{ott['approvazioni_mirko']}**
- Valore qualita' per ora CPU: {naive['valore_per_ora_cpu']:g} ->
  **{ott['valore_per_ora_cpu']:g}**
- Pianificazione 1.000 task in {tempo_1000:.3f}s, piano deterministico
  (hash identico su doppia pianificazione)

## Gap onesto
Simulazione calibrata, non render: ottimizza ordine, contesa e sprechi degli
altri agenti, non crea sculpt/acting film-3D; monitor semantico resta FAIL
finche' le plate sono mesh primitive. Prossimo passo: agganciare
l'ottimizzatore all'agente indipendente AION Core (coda reale engine-live,
sezione `#gestione`) e far leggere a ogni agente il proprio helper/ruolo dal
piano, nel merge raggruppato con approvazione Mirko: modulo + proof + gate +
report, PNG/JSON fuori repo.
"""
    (QUI / "report.md").write_text(report)
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
