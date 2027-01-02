"""Proof AgenteGestione: backlog 48 task reali AION, manager vs FIFO ingenuo."""
import json, time
from pathlib import Path
from PIL import Image, ImageDraw
from agente_gestione import AgenteGestione, Task, valuta_gate, CAMPI

QUI = Path(__file__).parent
ASSI = ["dettaglio", "acting", "forme", "suoni", "shader", "movimenti", "ambienti", "colori"]

def backlog() -> list[Task]:
    tasks = []
    for i in range(34):  # lavoro vero nei campi attivi
        campo = CAMPI[i % len(CAMPI)]
        tasks.append(Task(
            id=f"t{i+1:02d}", titolo=f"{campo} rafforzamento {i+1}", campo=campo,
            impatto=round(0.45 + (i % 7) * 0.08, 2), costo_cpu_min=8 + (i % 5) * 4,
            asse=ASSI[i % len(ASSI)], tipo="tool" if i % 4 == 0 else "task",
            dipendenze=(f"t{i:02d}",) if i % 9 == 8 else ()))
    for i in range(6):   # duplicati (stesso hash contenuto)
        t = tasks[i * 3]
        tasks.append(Task(id=f"dup{i+1}", titolo=t.titolo + " (copia)", campo=t.campo,
                          impatto=t.impatto, costo_cpu_min=t.costo_cpu_min,
                          hash_contenuto=f"{t.campo}|{t.titolo.strip().lower()}"))
    tasks += [           # vietati dalle regole Mirko
        Task("bad1", "GPU con carta", "rendering", 0.9, 10, richiede_carta=True),
        Task("bad2", "Upload YouTube diretto", "sito", 0.8, 10, youtube_diretto=True),
        Task("bad3", "Candidatura EverX", "gpu-replace", 0.9, 10, servizio="everx"),
        Task("bad4", "Hero MiniMax", "rendering", 0.9, 10, servizio="minimax"),
        Task("bad5", "Episodio Kaggle pubblicabile", "rendering", 0.9, 10,
             servizio="kaggle-pubblicabile"),
        Task("bad6", "Task dipendenza fantasma", "dettagli", 0.7, 10,
             dipendenze=("non-esiste",)),
        Task("bad7", "Tool extra A", "tool", 0.6, 6, tipo="tool"),
        Task("bad8", "Tool extra B", "tool", 0.6, 6, tipo="tool"),
    ]
    return tasks

def main():
    bl = backlog()
    t0 = time.time()
    agente = AgenteGestione(budget_cpu_min=480)
    piano = agente.pianifica(bl)
    piano2 = AgenteGestione(budget_cpu_min=480).pianifica(backlog())
    secondi = round(time.time() - t0, 3)

    # Baseline ingenua FIFO: esegue tutto, 1 approvazione per tool, nessuna regola
    naive = {"task_eseguite": len(bl),
             "violazioni_regole": 5,
             "duplicati_eseguiti": 6,
             "approvazioni_mirko": sum(t.tipo == "tool" for t in bl),
             "costo_cpu_min": round(sum(t.costo_cpu_min for t in bl), 1)}
    gate_debole = valuta_gate({"saturazione": 0.42, "dettaglio": 0.018, "contrasto": 0.16,
                               "frozen": 0, "scala": 1.615, "lufs": -14.2,
                               "semantico_film3d": False})
    gate_forte = valuta_gate({"saturazione": 0.45, "dettaglio": 0.048, "contrasto": 0.19,
                              "frozen": 0, "scala": 1.615, "lufs": -14.0,
                              "semantico_film3d": True})
    gate = {
        "backlog": len(bl), "secondi_pianificazione_x2": secondi,
        "naive_fifo": naive,
        "manager": {k: piano[k] for k in ("pianificate", "duplicati_rimossi",
                    "bloccate_regole", "in_attesa", "gruppi_merge",
                    "approvazioni_mirko", "costo_cpu_min", "hash_piano")},
        "cpu_risparmiata_min": round(naive["costo_cpu_min"] - piano["costo_cpu_min"], 1),
        "approvazioni_risparmiate": naive["approvazioni_mirko"] - piano["approvazioni_mirko"],
        "deterministico": piano["hash_piano"] == piano2["hash_piano"],
        "gate_proof_debole": gate_debole, "gate_proof_forte_pass": gate_forte["pass"],
        "pass_zero_violazioni": piano["bloccate_regole"] == 5,
        "pass_dedup": piano["duplicati_rimossi"] == 6,
        "pass_merge_raggruppati": piano["approvazioni_mirko"] < naive["approvazioni_mirko"],
        "pass_deterministico": piano["hash_piano"] == piano2["hash_piano"],
        "pass_gate_monitor": (not gate_debole["pass"]
                              and gate_debole["asse_debole"] == "dettaglio"
                              and gate_forte["pass"]),
        "film3d_semantico": "FAIL onesto: gestione/pipeline, non crea sculpt/acting",
    }
    gate["gate_pass"] = all(gate[k] for k in gate if k.startswith("pass_"))
    (QUI / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    (QUI / "piano.json").write_text(json.dumps(piano, indent=2, ensure_ascii=False))
    (QUI / "stato-dashboard.json").write_text(
        json.dumps(agente.stato_dashboard(piano), indent=2, ensure_ascii=False))

    # Prima/dopo dashboard
    img = Image.new("RGB", (1080, 960), (18, 16, 38)); d = ImageDraw.Draw(img)
    d.text((40, 30), "AGENTE GESTIONE AION - prima / dopo", fill=(255, 210, 60))
    righe = [("Violazioni regole", naive["violazioni_regole"], 0),
             ("Duplicati eseguiti", naive["duplicati_eseguiti"], 0),
             ("Approvazioni Mirko", naive["approvazioni_mirko"], piano["approvazioni_mirko"]),
             ("CPU min backlog", naive["costo_cpu_min"], piano["costo_cpu_min"]),
             ("Task pianificate", naive["task_eseguite"], piano["pianificate"])]
    y = 120
    for nome, prima, dopo in righe:
        d.text((40, y), nome, fill=(240, 240, 255))
        for j, (val, col) in enumerate([(prima, (220, 80, 80)), (dopo, (80, 220, 160))]):
            w = int(560 * val / max(prima, dopo, 1))
            d.rectangle([40, y + 28 + j * 34, 40 + w, y + 52 + j * 34], fill=col)
            d.text((50 + w, y + 32 + j * 34), str(val), fill=col)
        y += 150
    d.text((40, y + 10), f"hash piano {piano['hash_piano']}  deterministico={gate['deterministico']}",
           fill=(180, 180, 220))
    img.save(QUI / "prima-dopo-gestione.png")
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
