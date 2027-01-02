import json, os
from PIL import Image, ImageDraw
from completamento21_30 import ASSI, pianifica

HERE = os.path.dirname(os.path.abspath(__file__))
p = pianifica()
p2 = pianifica()
deterministico = p == p2

# Prima/dopo: assi attuali vs proiettati dal piano di completamento.
W, H = 1080, 760
img = Image.new("RGB", (W, H), (18, 16, 38)); d = ImageDraw.Draw(img)
d.text((40, 28), "AION Completamento21-30  qualita' >= 64 (proiezione piano)", fill=(255, 210, 80))
d.text((40, 58), f"Livello {p['livello_iniziale']} -> {p['livello_proiettato']} / 100   target {p['target']}", fill=(240, 240, 255))
y = 110
for asse, (score, peso) in ASSI.items():
    proj = p["assi_proiettati"][asse]
    d.text((40, y), f"{asse} (peso {peso}/64)", fill=(200, 200, 230))
    d.rectangle([40, y + 22, 40 + score * 9, y + 40], fill=(120, 90, 200))
    d.rectangle([40, y + 44, 40 + proj * 9, y + 62], fill=(255, 170, 40))
    d.text((60 + proj * 9, y + 44), f"{score} -> {proj}", fill=(255, 255, 255))
    y += 86
d.text((40, y + 6), f"Scelti {len(p['scelti'])} completamenti, {p['minuti_totali']} min modello, {len(p['onde'])} onde", fill=(180, 255, 200))
img.save(os.path.join(HERE, "prima-dopo.png"))

gate = {
    "pass_piano": bool(p["livello_proiettato"] >= 64 and deterministico
                       and p["ram_max_onda"] <= 5200 and p["pesanti_max_onda"] <= 1
                       and len(p["vietate_bloccate"]) == 4),
    "livello_iniziale": p["livello_iniziale"],
    "livello_proiettato": p["livello_proiettato"], "target": 64,
    "assi_proiettati": p["assi_proiettati"],
    "scelti": p["scelti"], "minuti_totali": p["minuti_totali"],
    "onde": len(p["onde"]), "ram_max_onda": p["ram_max_onda"],
    "pesanti_max_onda": p["pesanti_max_onda"],
    "duplicati_rimossi": p["duplicati_rimossi"],
    "vietate_bloccate": p["vietate_bloccate"],
    "deterministico": deterministico,
    "monitor_film3d": "FAIL finche' proof unica fusa non rimisura assi >= piano (forme/acting <85)",
    "zero_spend": True, "merge": False,
}
json.dump(gate, open(os.path.join(HERE, "gate.json"), "w"), indent=2, ensure_ascii=False)
json.dump(p, open(os.path.join(HERE, "piano.json"), "w"), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))
