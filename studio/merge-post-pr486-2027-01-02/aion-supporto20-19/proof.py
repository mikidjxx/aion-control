"""Proof Supporto20-19: backlog campi reali AION, modello dichiarato VM 4vCPU/7,8GiB."""
import hashlib, json, os
from supporto20_19 import pianifica, ASSI

CAMPI = [("forme", "sculpt teste/mani strand", 90, 2600, True),
         ("acting", "shapekey morso camera vicina", 70, 2200, True),
         ("ambienti", "arena profondita pubblico lava", 80, 2400, True),
         ("shader", "PBR in scena dettaglio", 55, 1600, False),
         ("movimenti", "IK fisica foot plant", 45, 1200, False),
         ("suoni_vfx", "VFX particelle audio sync", 50, 1400, False),
         ("colori", "LUT 64 strati grade", 30, 800, False),
         ("motore", "governor fusione proof unica", 65, 1800, True),
         ("forme", "criniera groom ciocche", 75, 2300, True),
         ("acting", "interno bocca denti acting", 60, 2000, True)]
tasks = []
for i in range(7):
    for asse, titolo, minuti, ram, pesante in CAMPI:
        tasks.append({"campo": asse, "asse": asse, "titolo": f"{titolo} #{i+1}",
                      "minuti": minuti, "ram_mb": ram, "pesante": pesante})
for asse, titolo, minuti, ram, pesante in CAMPI[:8]:  # duplicati esatti
    tasks.append({"campo": asse, "asse": asse, "titolo": f"{titolo} #1",
                  "minuti": minuti, "ram_mb": ram, "pesante": pesante})
for v in ["comprare GPU con carta", "upload youtube diretto", "candidatura everx",
          "modello minimax video", "kaggle pubblicabile episodio"]:
    tasks.append({"campo": "motore", "asse": "motore", "titolo": v, "minuti": 20,
                  "ram_mb": 500, "pesante": False})
for i in range(3):  # deboli cronici: fermati al proxy, non a render finito
    tasks.append({"campo": "forme", "asse": "forme", "titolo": f"post cosmetico debole {i+1}",
                  "minuti": 120, "ram_mb": 2000, "pesante": True,
                  "tentativi": 3, "proxy_score": 0.3})

piano = pianifica(tasks)
piano2 = pianifica(tasks)
deterministico = json.dumps(piano, sort_keys=True) == json.dumps(piano2, sort_keys=True)

# Modello tempo dichiarato: naive tutto insieme = thrash swap (RAM richiesta >> fisica);
# ottimizzato = onde con max 1 pesante, lavoro utile senza duplicati/deboli/vietate.
ram_naive = sum(t["ram_mb"] for t in tasks)
minuti_naive = sum(t["minuti"] for t in tasks) * 2.6  # thrash/contesa, dichiarato
minuti_ott = sum(max(t["minuti"] for t in
                      [x for x in tasks if x["titolo"] in onda]) for onda in piano["onde"])
gate = {
    "backlog": len(tasks), **{k: piano[k] for k in
        ("pianificate", "duplicati_cache", "bloccate_regole", "fermate_proxy",
         "ram_max_onda_mb", "pesanti_max_onda", "help_pack", "merge_gruppi")},
    "onde": len(piano["onde"]), "ram_naive_mb": ram_naive,
    "minuti_naive_modello": round(minuti_naive), "minuti_ottimizzato_modello": minuti_ott,
    "speedup_modello": round(minuti_naive / minuti_ott, 2),
    "livello_animazione": 55.1, "obiettivo_film3d": 100, "assi": ASSI,
    "deterministico": deterministico,
}
gate["PASS"] = (gate["bloccate_regole"] == 5 and gate["duplicati_cache"] == 8
                and gate["fermate_proxy"] == 3 and gate["pesanti_max_onda"] <= 1
                and gate["ram_max_onda_mb"] <= 5200 and deterministico
                and gate["help_pack"] == gate["pianificate"])
qui = os.path.dirname(os.path.abspath(__file__))
json.dump(gate, open(os.path.join(qui, "gate.json"), "w"), indent=2, ensure_ascii=False)
json.dump(piano, open(os.path.join(qui, "piano.json"), "w"), indent=2, ensure_ascii=False)

from PIL import Image, ImageDraw
img = Image.new("RGB", (1080, 620), (18, 16, 42)); d = ImageDraw.Draw(img)
d.text((40, 30), "SUPPORTO20-19  finire prima e meglio", fill=(255, 205, 60))
d.text((40, 70), "PRIMA: tutto insieme, duplicati, deboli scoperti tardi", fill=(255, 120, 120))
d.rectangle([40, 110, 40 + 950, 150], fill=(200, 60, 60))
d.text((40, 160), f"RAM richiesta {ram_naive} MB (OOM)  tempo modello {round(minuti_naive)} min", fill=(255,255,255))
d.text((40, 220), "DOPO: onde max 1 pesante, help-pack asse debole, kill proxy presto", fill=(120, 255, 160))
w = int(950 * minuti_ott / minuti_naive)
d.rectangle([40, 260, 40 + w, 300], fill=(60, 200, 120))
d.text((40, 310), f"RAM max onda {gate['ram_max_onda_mb']} MB  tempo modello {minuti_ott} min  speedup {gate['speedup_modello']}x", fill=(255,255,255))
d.text((40, 370), f"pianificate {gate['pianificate']}  duplicati cache {gate['duplicati_cache']}  bloccate {gate['bloccate_regole']}  fermate proxy {gate['fermate_proxy']}", fill=(255,255,255))
d.text((40, 410), "Livello animazione 55,1/100 -> FILM-3D 100 (forme 45 acting 52 prima)", fill=(255, 205, 60))
d.rectangle([40, 450, 40 + int(950 * 0.551), 485], fill=(255, 170, 40))
d.rectangle([40 + int(950 * 0.551), 450, 990, 485], outline=(255,255,255))
d.text((40, 520), "Gate PASS" if gate["PASS"] else "Gate FAIL", fill=(120,255,160) if gate["PASS"] else (255,120,120))
img.save(os.path.join(qui, "prima-dopo.png"))
print(json.dumps(gate, indent=2, ensure_ascii=False))
