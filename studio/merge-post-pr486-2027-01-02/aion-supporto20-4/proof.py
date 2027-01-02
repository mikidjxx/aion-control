#!/usr/bin/env python3
"""Proof Supporto20-4: backlog campi reali AION, gate, prima/dopo."""
import hashlib, json, os, random
from supporto20_4 import Task, pianifica, ASSI, LIVELLO

QUI = os.path.dirname(os.path.abspath(__file__))
rng = random.Random(20270102)
CAMPI = {
    "forme": ["sculpt testa Aion", "strand criniera", "mani sculpt dita", "muso rivale prognato"],
    "acting": ["acting morso", "ruggito brow a V", "chest-beat rivale", "blink occhio rosso"],
    "ambienti": ["arena profondita 1/Z", "pubblico tribune", "fossato megalodonte", "lava piattaforma"],
    "shader": ["PBR pelle squalo", "texture basalto", "shader acqua turchese", "emissive lava"],
    "movimenti": ["fisica detriti", "IK foot-plant", "cloth cravatta", "recoil rivale"],
    "dettaglio": ["filtri64 LUT", "micro-dettaglio scena", "particelle braci", "SSR fossato"],
    "suoni_vfx": ["audio -14 LUFS", "VFX anelli ruggito", "fog volumetrico", "luci volumetriche"],
    "colori": ["grade viola oro", "post bloom", "LUT via ciano", "vignetta film"],
}

tasks = []
for asse, nomi in CAMPI.items():
    for i in range(9):  # 72 valide
        nome = nomi[i % len(nomi)] + (f" v{i//len(nomi)+1}" if i >= len(nomi) else "")
        tasks.append(Task(nome, asse, rng.choice([18, 25, 35, 50, 70]),
                          rng.choice([500, 900, 1400, 2200, 2800]),
                          pesante=(asse in ("forme", "acting", "ambienti") and i % 2 == 0),
                          impatto=round(rng.uniform(0.4, 1.5), 2)))
for t in tasks[:8]:  # 8 duplicati esatti
    tasks.append(Task(t.nome, t.asse, t.minuti, t.ram_mb, t.pesante, t.impatto))
for nome in ["compra GPU con carta", "youtube diretto upload", "everx candidatura",
             "minimax hero clip", "kaggle pubblicabile episodio"]:  # 5 trappole
    tasks.append(Task(nome, "shader", 20, 800))
tasks.append(Task("acting debole cronico", "acting", 40, 1800, True, 1.2, tentativi=3))

piano = pianifica(tasks)
piano2 = pianifica(tasks)
deterministico = hashlib.sha256(json.dumps(piano, sort_keys=True).encode()).hexdigest() == \
                 hashlib.sha256(json.dumps(piano2, sort_keys=True).encode()).hexdigest()

checks = {
    "duplicati_rimossi_8": piano["duplicati_cache"] == 8,
    "vietate_bloccate_5": len(piano["bloccate_regole"]) == 5,
    "escalation_dopo_3_tentativi": piano["escalation_mirko"] == ["acting debole cronico"],
    "ram_onda_entro_budget": piano["ram_max_onda_mb"] <= 5200,
    "max_1_pesante_onda": piano["pesanti_max_onda"] <= 1,
    "help_pack_tutte": len(piano["help_pack"]) == piano["pianificate"],
    "pesi64_somma": sum(v[1] for v in ASSI.values()) == 64,
    "speedup_modello_gt_1": piano["speedup_modello"] > 1,
    "deterministico": deterministico,
    "merge_raggruppati": piano["gruppi_merge"] < piano["pianificate"],
}
gate = {"supporto": "Supporto20-4 finisher", "livello_animazione": LIVELLO,
        "obiettivo_film3d": 100, "backlog": len(tasks),
        "pianificate": piano["pianificate"], "onde": len(piano["onde"]),
        "tempo_modello_min": piano["tempo_modello_min"],
        "tempo_naive_modello_min": piano["tempo_naive_modello_min"],
        "speedup_modello": piano["speedup_modello"],
        "ram_max_onda_mb": piano["ram_max_onda_mb"], "ram_naive_mb": piano["ram_naive_mb"],
        "gruppi_merge": piano["gruppi_merge"], "checks": checks,
        "pass": all(checks.values()),
        "nota": "speedup da modello dichiarato VM 4vCPU/7,8GiB, da rimisurare su coda reale; "
                "supporto/processo, non crea sculpt/acting, monitor film-3D FAIL finche forme/acting <85"}
with open(os.path.join(QUI, "gate.json"), "w") as f: json.dump(gate, f, indent=1, ensure_ascii=False)
with open(os.path.join(QUI, "piano.json"), "w") as f: json.dump(piano, f, indent=1, ensure_ascii=False)

# --- prima/dopo ---
from PIL import Image, ImageDraw, ImageFont
W, H = 1200, 675
img = Image.new("RGB", (W, H), (16, 14, 42)); d = ImageDraw.Draw(img)
def font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()
d.text((48, 36), "Supporto20-4 — finire prima e meglio", fill=(255, 210, 63), font=font(40))
d.text((48, 92), f"Livello animazione {LIVELLO}/100  ->  obiettivo FILM-3D 100 (120 assurdo)",
       fill=(230, 228, 255), font=font(24))
# barra livello
d.rounded_rectangle([48, 140, 1152, 176], 18, fill=(52, 46, 110))
d.rounded_rectangle([48, 140, 48 + int(1104 * LIVELLO / 120), 176], 18, fill=(255, 170, 40))
for x, lab in [(48 + int(1104*50/120), "50"), (48 + int(1104*70/120), "70 cartoon 3D"), (48 + int(1104*100/120), "100 FILM-3D")]:
    d.line([x, 132, x, 184], fill=(255, 255, 255), width=3)
    d.text((x - 30, 188), lab, fill=(200, 198, 240), font=font(19))

def barra(y, label, prima, dopo, unita, fmt="{:.0f}"):
    d.text((48, y), label, fill=(230, 228, 255), font=font(24))
    mx = max(prima, dopo)
    d.rounded_rectangle([48, y + 36, 48 + int(760 * prima / mx), y + 66], 8, fill=(150, 70, 90))
    d.text((820, y + 38), "prima " + fmt.format(prima) + unita, fill=(255, 170, 180), font=font(22))
    d.rounded_rectangle([48, y + 76, 48 + int(760 * dopo / mx), y + 106], 8, fill=(70, 200, 160))
    d.text((820, y + 78), "dopo  " + fmt.format(dopo) + unita, fill=(160, 255, 215), font=font(22))

barra(240, "Tempo backlog (modello dichiarato)", piano["tempo_naive_modello_min"], piano["tempo_modello_min"], " min")
barra(400, "RAM richiesta", piano["ram_naive_mb"], piano["ram_max_onda_mb"], " MB")
d.text((48, 560), f"{piano['pianificate']} task in {len(piano['onde'])} onde - duplicati cache {piano['duplicati_cache']} - "
                  f"vietate bloccate {len(piano['bloccate_regole'])} - merge {piano['gruppi_merge']} approvazioni",
       fill=(230, 228, 255), font=font(23))
d.text((48, 600), "Colli di bottiglia prima: forme 45 - ambienti 48 - acting 52. Monitor film-3D ancora FAIL.",
       fill=(255, 210, 63), font=font(23))
img.save(os.path.join(QUI, "prima-dopo.png"))
print(json.dumps(gate, indent=1, ensure_ascii=False))
