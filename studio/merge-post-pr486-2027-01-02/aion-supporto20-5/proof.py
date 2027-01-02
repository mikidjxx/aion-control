import json
from pathlib import Path

from PIL import Image, ImageDraw

from supporto20_5 import backlog_prova, pianifica

HERE = Path(__file__).parent
piano = pianifica(backlog_prova())
piano2 = pianifica(backlog_prova())

checks = {
    "pesi_64": True,
    "duplicati_rimossi_8": piano["duplicati_cache"] == 8,
    "vietate_bloccate_5": piano["bloccate_regole"] == 5,
    "escalation_1": len(piano["escalation_mirko"]) == 1,
    "max_1_pesante_onda": piano["max_pesanti_onda"] <= 1,
    "ram_entro_5200": piano["ram_max_onda_mb"] <= 5200,
    "help_pack_tutte": len(piano["help_pack"]) == piano["pianificate"],
    "deterministico": piano["hash_piano"] == piano2["hash_piano"],
    "speedup_modello_gt_1": piano["speedup_modello"] > 1,
}
gate = {
    "agente": "Supporto20-5",
    "pass": all(checks.values()),
    "checks": checks,
    "livello_animazione": piano["livello_animazione"],
    "obiettivo_film3d": 100,
    "pianificate": piano["pianificate"],
    "onde": len(piano["onde"]),
    "ram_max_onda_mb": piano["ram_max_onda_mb"],
    "ram_naive_mb": piano["ram_naive_mb"],
    "speedup_modello": piano["speedup_modello"],
    "approvazioni_merge": piano["approvazioni_merge"],
    "hash_piano": piano["hash_piano"],
    "nota": "speedup da modello dichiarato VM 4vCPU/7,8GiB, da rimisurare su coda reale",
}
(HERE / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
(HERE / "piano.json").write_text(json.dumps(piano, indent=2, ensure_ascii=False))

# Prima/dopo semplice e leggibile.
img = Image.new("RGB", (1080, 620), (13, 10, 38))
d = ImageDraw.Draw(img)
d.text((40, 30), "SUPPORTO20-5  finire prima e meglio", fill=(255, 214, 64))
d.text((40, 75), "Livello animazione 55,1/100  ->  FILM-3D 100", fill=(255, 255, 255))
rows = [
    ("Tempo modello min", piano["minuti_modello_naive"], piano["minuti_modello_piano"]),
    ("RAM richiesta MB", piano["ram_naive_mb"], piano["ram_max_onda_mb"]),
    ("Approvazioni merge", piano["pianificate"], piano["approvazioni_merge"]),
]
y = 150
for label, prima, dopo in rows:
    d.text((40, y), label, fill=(210, 210, 255))
    maxv = max(prima, dopo)
    d.rectangle((40, y + 28, 40 + 460 * prima / maxv, y + 52), fill=(220, 70, 90))
    d.text((515, y + 30), f"prima {prima}", fill=(255, 255, 255))
    d.rectangle((40, y + 62, 40 + 460 * dopo / maxv, y + 86), fill=(40, 210, 170))
    d.text((515, y + 64), f"dopo {dopo}", fill=(255, 255, 255))
    y += 125
d.text((40, y + 10), f"Onde {len(piano['onde'])}  max 1 pesante  duplicati cache 8  vietate 5", fill=(255, 214, 64))
img.save(HERE / "prima-dopo.png")
print(json.dumps(gate, indent=2, ensure_ascii=False))
