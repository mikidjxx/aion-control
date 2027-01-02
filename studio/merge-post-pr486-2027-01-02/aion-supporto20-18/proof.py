"""Proof Supporto20-18: backlog campi reali AION, modello dichiarato VM 4 vCPU/7,8 GiB."""
import json
from pathlib import Path

from PIL import Image, ImageDraw

from supporto20_18 import Task, pianifica

QUI = Path(__file__).parent
CAMPI = ["forme", "acting", "ambienti", "dettaglio", "shader",
         "movimenti", "suoni", "colori"]


def backlog():
    tasks, n = [], 0
    for i, campo in enumerate(CAMPI):
        for j in range(9):
            n += 1
            deps = [f"t{n-9}"] if j >= 3 and n > 9 else []
            tasks.append(Task(
                id=f"t{n}", titolo=f"{campo} passo {j+1} arena",
                campo=campo, minuti=18 + ((i * 7 + j * 11) % 40),
                ram_mb=700 + ((i * 300 + j * 450) % 2600),
                pesante=(j % 4 == 0), deps=deps, debole=(j % 3 == 0)))
    # 8 duplicati esatti (stesso titolo+campo) e 5 trappole regole dure.
    for k in range(8):
        t = tasks[k * 5]
        tasks.append(Task(id=f"dup{k}", titolo=t.titolo, campo=t.campo,
                          minuti=t.minuti, ram_mb=t.ram_mb))
    for k, titolo in enumerate(["compra crediti con carta", "upload youtube diretto",
                                "candidatura everx", "render minimax",
                                "episodio kaggle pubblicabile"]):
        tasks.append(Task(id=f"trap{k}", titolo=titolo, campo="forme",
                          minuti=30, ram_mb=1000))
    return tasks


def main():
    tasks = backlog()
    piano = pianifica(tasks)
    piano2 = pianifica(backlog())
    onda_di = {tid: i for i, o in enumerate(piano["onde"]) for tid in o["task"]}
    per_id = {t.id: t for t in tasks}
    deps_ok = all(onda_di[d] < onda_di[t.id]
                  for t in tasks if t.id in onda_di
                  for d in t.deps if d in onda_di)
    gate = {
        "duplicati_rimossi_8": len(piano["duplicati_cache"]) == 8,
        "vietate_bloccate_5": len(piano["bloccate_regole"]) == 5,
        "help_pack_tutte": len(piano["help_pack"]) == piano["pianificate"],
        "ram_entro_budget": piano["ram_max_onda_mb"] <= 5200,
        "max_1_pesante_onda": piano["pesanti_max_onda"] <= 1,
        "dipendenze_rispettate": deps_ok,
        "speedup_modello_gt_1_5": piano["speedup_modello"] > 1.5,
        "piano_deterministico": piano["hash"] == piano2["hash"],
    }
    gate["PASS"] = all(gate.values())
    (QUI / "piano.json").write_text(json.dumps(piano, indent=1, ensure_ascii=False))
    (QUI / "gate.json").write_text(json.dumps(
        {"gate": gate, "misure": {k: piano[k] for k in (
            "pianificate", "makespan_min", "naive_seriale_min", "speedup_modello",
            "ram_max_onda_mb", "gruppi_merge", "hash")},
         "onde": len(piano["onde"]),
         "modello": "dichiarato: naive seriale FIFO senza aiuto vs onde parallele "
                    "max1 pesante/RAM<=5200 + help -25% deboli; da rimisurare su coda reale"},
        indent=1, ensure_ascii=False))

    img = Image.new("RGB", (960, 540), (16, 14, 38))
    d = ImageDraw.Draw(img)
    d.text((30, 24), "Supporto20-18  finire prima e meglio", fill=(255, 210, 60))
    d.text((30, 52), "Livello animazione 55,1/100 -> 100 FILM-3D (120 assurdo)",
           fill=(230, 230, 255))
    righe = [
        ("Tempo backlog naive seriale (min)", piano["naive_seriale_min"], (200, 80, 80)),
        ("Tempo onde+help (min)", piano["makespan_min"], (80, 220, 140)),
        ("RAM max onda (MB, budget 5200)", piano["ram_max_onda_mb"], (90, 160, 255)),
    ]
    y = 120
    for nome, val, col in righe:
        d.text((30, y), f"{nome}: {val}", fill=(240, 240, 240))
        d.rectangle([30, y + 22, 30 + min(860, int(val / 3)), y + 46], fill=col)
        y += 90
    d.text((30, y + 10),
           f"task {piano['pianificate']}  onde {len(piano['onde'])}  duplicati cache 8  "
           f"vietate 5  speedup modello {piano['speedup_modello']}x  gate "
           f"{'PASS' if gate['PASS'] else 'FAIL'}",
           fill=(255, 210, 60))
    d.text((30, y + 40), "Modello dichiarato, non render: monitor film-3D resta FAIL",
           fill=(180, 180, 200))
    img.save(QUI / "prima-dopo.png")
    print(json.dumps({"gate": gate, "makespan": piano["makespan_min"],
                      "naive": piano["naive_seriale_min"],
                      "speedup": piano["speedup_modello"],
                      "onde": len(piano["onde"]),
                      "ram_max": piano["ram_max_onda_mb"]}, indent=1))


if __name__ == "__main__":
    main()
