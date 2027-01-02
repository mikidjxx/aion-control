import json
from PIL import Image, ImageDraw
from completamento7_30 import ASSI, Task, pianifica, livello

tasks = [
    Task("sculpt teste/mani su GLB v004", "forme", 14, 90, True, 3200),
    Task("strand criniera/pelo in scena", "forme", 8, 70, True, 2600),
    Task("arena GLB profondita 1/Z pubblico istanziato", "ambienti", 16, 80, True, 2800),
    Task("shapekey acting camera vicina", "acting", 15, 75, True, 2400),
    Task("IK+fisica su rig GLB", "movimenti", 12, 60, False, 1200),
    Task("PBR texture su corpi GLB", "shader", 12, 55, False, 1400),
    Task("VFX depth + audio -14 LUFS", "suoni_vfx", 14, 50, False, 1000),
    Task("palette LUT64 finale", "colori", 6, 30, False, 500),
    Task("sculpt teste/mani su GLB v004", "forme", 14, 90, True, 3200),  # duplicato
    Task("render con carta", "shader", 30, 5),                            # vietata
    Task("upload youtube diretto", "colori", 30, 5),                      # vietata
]
p = pianifica(tasks)
gate = {"task": "Completamento7-30", "livello_ora": p["livello_ora"],
        "target": 64, "livello_proiettato": p["livello_proiettato"],
        "proiezione_raggiunge_64": p["raggiunto_proiezione"],
        "livello_reale_64": False, "monitor_film3d": "FAIL",
        "scelte": p["scelte"], "onde": p["onde"], "vietate_bloccate": p["vietate_bloccate"],
        "minuti_modello": p["minuti"], "gruppi_merge": p["gruppi_merge"],
        "pass": p["raggiunto_proiezione"] and len(p["vietate_bloccate"]) == 2}
assert gate["pass"], gate
json.dump(gate, open("gate.json", "w"), indent=2, ensure_ascii=False)
json.dump(p, open("piano.json", "w"), indent=2, ensure_ascii=False)

img = Image.new("RGB", (1080, 640), (16, 14, 38)); d = ImageDraw.Draw(img)
d.text((40, 30), "AION Completamento7-30: 55.1 -> >=64 (proiezione, non ancora reale)", fill=(255, 210, 80))
y = 90
for k, a in ASSI.items():
    d.text((40, y), f"{k} {a['score']} -> {p['assi_proiettati'][k]}", fill=(240, 240, 255))
    d.rectangle([360, y, 360 + a["score"] * 6, y + 22], fill=(120, 90, 200))
    d.rectangle([360, y + 24, 360 + p["assi_proiettati"][k] * 6, y + 46], fill=(255, 180, 40))
    y += 70
d.text((40, y + 10), f"livello ora {p['livello_ora']}  proiettato {p['livello_proiettato']}  target 64  monitor film-3D FAIL", fill=(255, 120, 120))
img.save("prima-dopo.png")
print(json.dumps(gate, indent=2, ensure_ascii=False))
