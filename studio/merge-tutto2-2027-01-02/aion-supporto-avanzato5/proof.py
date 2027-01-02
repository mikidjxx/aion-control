"""Proof SupportoAvanzato5: backlog realistico campi AION, modello dichiarato.

Naive: FIFO 12 agenti in parallelo su 4 vCPU, duplicati/vietate/deboli
eseguiti pieni, thrash quando RAM richiesta > 7.8 GiB.
Supportato: pianifica() — dedup, regole dure, proxy-gate, helper, onde
max 1 pesante / RAM 5200MB. Tempi = modello calibrato VM, non wall-clock.
"""
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from supporto_avanzato5 import RAM_BUDGET_MB, Task, checkpoint, pianifica, riprendi

QUI = Path(__file__).parent
CAMPI = [
    ("grafica3d", "forme", True), ("acting", "acting", True),
    ("dettagli", "dettaglio", False), ("shader", "shader", True),
    ("ambienti", "ambienti", False), ("camera", "camera", False),
    ("vfx", "vfx", False), ("suoni", "suoni", False),
    ("colori", "colori", False), ("movimenti", "movimenti", False),
    ("sito-crea-video", "sito", False), ("tool", "tool", False),
    ("gpu-alt", "gpu", True), ("librerie", "librerie", False),
]


def backlog() -> list[Task]:
    rng = random.Random(20270102)
    tasks = []
    for i in range(58):
        campo, asse, pesante = CAMPI[i % len(CAMPI)]
        tasks.append(Task(
            nome=f"{campo}-{i // len(CAMPI) + 1} miglioramento {asse}",
            campo=campo, asse_debole=asse,
            score=round(rng.uniform(18, 92), 1),
            cpu_min=round(rng.uniform(25, 140), 1),
            ram_mb=rng.choice([350, 500, 700, 900, 1200, 1800, 2400]),
            pesante=pesante and i % 2 == 0,
            tentativi=rng.choice([0, 0, 1, 2, 3]),
        ))
    tasks += [Task(**{**vars(t)}) for t in tasks[:8]]  # 8 duplicati esatti
    for nome in ["pagamento carta GPU cloud", "youtube diretto upload",
                 "everx candidatura", "minimax hero clip", "hunyuan hero clip"]:
        tasks.append(Task(nome=nome, campo="gpu", asse_debole="gpu",
                          score=50, cpu_min=60, ram_mb=900, pesante=True))
    return tasks


def makespan_naive(tasks: list[Task]) -> tuple[float, int]:
    """Batch FIFO da 12: ognuno riceve 4/12 core; thrash x1.8 se RAM>7.8GiB."""
    totale, ram_picco = 0.0, 0
    for i in range(0, len(tasks), 12):
        batch = tasks[i:i + 12]
        ram = sum(t.ram_mb for t in batch)
        ram_picco = max(ram_picco, ram)
        tempo = max(t.cpu_min for t in batch) / (4 / 12)
        totale += tempo * (1.8 if ram > 7800 else 1.0)
    return round(totale, 1), ram_picco


def makespan_supportato(piano: dict) -> tuple[float, int]:
    """Onda: pesante 2.4 core, leggeri si dividono il resto fino a 4 core."""
    per_nome = {v["nome"]: v for v in piano["voci"]}
    totale, ram_picco = 0.0, 0
    for onda in piano["onde"]:
        voci = [per_nome[n] for n in onda]
        ram_picco = max(ram_picco, sum(v["ram_mb"] for v in voci))
        pesanti = [v for v in voci if v["pesante"]]
        leggeri = [v for v in voci if not v["pesante"]]
        tempi = [v["cpu_eff_min"] / 2.4 for v in pesanti]
        if leggeri:
            core = (4 - 2.4) / len(leggeri) if pesanti else 4 / len(leggeri)
            tempi += [v["cpu_eff_min"] / core for v in leggeri]
        totale += max(tempi)
    return round(totale, 1), ram_picco


def png(m: dict) -> None:
    img = Image.new("RGB", (1200, 675), (16, 14, 38))
    d = ImageDraw.Draw(img)
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
    fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
    d.text((40, 30), "AION SupportoAvanzato5 — aiuto a tutte le task", font=fb, fill=(255, 210, 60))
    righe = [
        ("Tempo backlog (modello)", m["makespan_naive_min"], m["makespan_supportato_min"], "min"),
        ("RAM picco richiesta", m["ram_picco_naive_mb"], m["ram_picco_supportato_mb"], "MB"),
        ("Approvazioni Mirko", m["task_totali"], m["approvazioni_mirko"], ""),
        ("Brief contesto (k caratteri)", m["brief_naive_k"], m["brief_supportato_k"], "k"),
    ]
    y = 120
    for titolo, prima, dopo, unita in righe:
        d.text((40, y), titolo, font=f, fill=(240, 240, 255))
        larg = 640
        d.rectangle([40, y + 38, 40 + larg, y + 62], fill=(120, 60, 90))
        d.rectangle([40, y + 70, 40 + larg * max(dopo, 0.01) / max(prima, 0.01), y + 94],
                    fill=(60, 200, 170))
        d.text((700, y + 36), f"prima {prima}{unita}", font=fs, fill=(255, 160, 180))
        d.text((700, y + 68), f"dopo  {dopo}{unita}", font=fs, fill=(140, 255, 220))
        y += 122
    d.text((40, y + 6),
           f"speedup modello {m['speedup']}x · duplicati {m['duplicati_rimossi']} · "
           f"vietate bloccate {m['vietate_bloccate']} · helper {m['soccorse_helper']} · "
           f"proxy fermate {m['fermate_proxy']}",
           font=fs, fill=(255, 210, 60))
    d.text((40, y + 40), "Modello calibrato VM 4vCPU/7.8GiB dichiarato — non crea sculpt/acting, libera budget.",
           font=fs, fill=(180, 180, 210))
    img.save(QUI / "prima-dopo.png")


def main() -> None:
    tasks = backlog()
    piano = pianifica(tasks)
    piano2 = pianifica(backlog())
    naive_min, naive_ram = makespan_naive(tasks)
    supp_min, supp_ram = makespan_supportato(piano)
    stato = checkpoint(piano, onda_completata=3)
    restanti = riprendi(piano, stato)
    brief_naive = len(tasks) * 4200
    brief_supp = sum(len(v["brief"]) for v in piano["voci"])
    m = {
        "task_totali": len(tasks),
        "pianificate": len(piano["voci"]),
        "duplicati_rimossi": len(piano["duplicati"]),
        "vietate_bloccate": len(piano["bloccate"]),
        "soccorse_helper": sum(1 for v in piano["voci"] if v["stato"] == "soccorso_helper"),
        "fermate_proxy": sum(1 for v in piano["voci"] if v["stato"].startswith("fermata")),
        "onde": len(piano["onde"]),
        "approvazioni_mirko": piano["approvazioni_mirko"],
        "makespan_naive_min": naive_min,
        "makespan_supportato_min": supp_min,
        "speedup": round(naive_min / supp_min, 2),
        "ram_picco_naive_mb": naive_ram,
        "ram_picco_supportato_mb": supp_ram,
        "brief_naive_k": round(brief_naive / 1000),
        "brief_supportato_k": round(brief_supp / 1000),
        "brief_riduzione_pct": round(100 * (1 - brief_supp / brief_naive), 1),
        "deterministico": piano["hash"] == piano2["hash"],
        "checkpoint_restanti": len(restanti),
        "hash_piano": piano["hash"],
    }
    checks = {
        "duplicati_rimossi_8": m["duplicati_rimossi"] == 8,
        "vietate_bloccate_5": m["vietate_bloccate"] == 5,
        "ram_entro_budget": supp_ram <= RAM_BUDGET_MB,
        "speedup_modello_gt_1_5": m["speedup"] > 1.5,
        "helper_assegnati": m["soccorse_helper"] > 0,
        "brief_ridotto_gt_50pct": m["brief_riduzione_pct"] > 50,
        "deterministico": m["deterministico"],
        "checkpoint_resume_ok": len(restanti) == sum(len(o) for o in piano["onde"]) - sum(
            len(o) for o in piano["onde"][:3]),
        "approvazioni_raggruppate": m["approvazioni_mirko"] < m["task_totali"] / 3,
    }
    gate = {"agente": "SupportoAvanzato5", "pass": all(checks.values()),
            "checks": checks, "metriche": m,
            "modello": "simulazione calibrata VM dichiarata, non wall-clock agenti veri",
            "gap": "supporto/pipeline: non crea sculpt/acting, monitor film-3D resta FAIL"}
    (QUI / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    (QUI / "piano.json").write_text(json.dumps(
        {k: piano[k] for k in ("onde", "duplicati", "bloccate", "gruppi_merge", "hash")},
        indent=2, ensure_ascii=False))
    png(m)
    report = f"""# SupportoAvanzato5 — supporto avanzato tutte le task

Gate **{'PASS' if gate['pass'] else 'FAIL'}** {sum(checks.values())}/{len(checks)}, zero spend, nessun merge, nessun sotto-agente.

## Cosa fa (aiuta gli altri agenti, non li duplica)
- **Triage unico**: dedup per fingerprint, regole dure fail-closed (niente carta, YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile).
- **Helper sull'asse debole** con consiglio concreto per campo (dettaglio/acting/forme/shader/ambienti/camera/vfx/suoni/colori/movimenti/sito/tool/gpu/librerie), costo task soccorsa -25%, mai redo intero.
- **Proxy-gate presto**: deboli con 3 tentativi fermati al 5% del costo con escalation a Mirko, invece di scoprire il FAIL a render finito.
- **Priorita' 64 strati** (dettaglio 14, acting 12, forme 10, shader 8, movimenti 8, ambienti 5, suoni 4, colori 3) valore/minuto.
- **Onde anti-contesa**: max 1 pesante, max 4 task, RAM <= {RAM_BUDGET_MB}MB, riserva chat.
- **Checkpoint/resume** con hash: se la chat si blocca si riparte dall'onda completata senza rifare lavoro.
- **Brief compatti** con invarianti arena una volta sola; merge raggruppati ~5 task = 1 approvazione.

## Proof (modello dichiarato, backlog {m['task_totali']} task campi reali)
- Tempo backlog {naive_min} -> {supp_min} min (speedup modello **{m['speedup']}x**)
- RAM picco {naive_ram} -> {supp_ram} MB (entro budget, niente OOM)
- Duplicati rimossi {m['duplicati_rimossi']}, vietate bloccate {m['vietate_bloccate']}, soccorse da helper {m['soccorse_helper']}, fermate al proxy {m['fermate_proxy']}
- Brief contesto -{m['brief_riduzione_pct']}%, approvazioni Mirko {m['task_totali']} -> {m['approvazioni_mirko']}
- Piano deterministico (hash {m['hash_piano']}), checkpoint/resume verificato ({m['checkpoint_restanti']} task restanti dopo 3 onde)

## Gap onesto
Simulazione calibrata VM 4vCPU/7.8GiB, non misura su agenti veri; supporto/pipeline, non crea sculpt/acting — monitor film-3D resta FAIL finche' le plate sono mesh primitive. Prossimo: agganciare `pianifica()` alla coda dell'agente indipendente AION Core e sezione #gestione, misurare su backlog reale, merge raggruppato con approvazione Mirko (modulo+proof+gate+report, PNG/JSON fuori repo).
"""
    (QUI / "report.md").write_text(report)
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
