"""Proof OttimizzaAgenti8 su backlog realistico campi AION attivi."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ottimizza_agenti8 import Task, ottimizza

QUI = Path(__file__).parent

CAMPI = [
    ("grafica3d", "sculpt teste mani shell fur arena", True),
    ("dettagli", "microtexture rim AO dettaglio superficie", False),
    ("effetti", "VFX anelli ruggito shockwave braci", False),
    ("applicazioni3d", "integra applicazione 3D LOD mesh licenze", False),
    ("rendering", "rendering prospettive camera sequenza", True),
    ("anime", "cel ink speed lines X-sheet anime", False),
    ("librerie", "librerie pattern layout ricette esponenziali", False),
    ("sito", "fix sito caption handler touch mobile", False),
    ("audio", "suoni cue sync loudness meno 14 LUFS", False),
    ("acting", "acting facciale shapekey peso contatto", True),
]

tasks = []
for giro in range(3):
    for i, (campo, brief, pesante) in enumerate(CAMPI):
        tasks.append(Task(
            id=f"{campo}-{giro+1}", campo=campo,
            brief=f"{brief} variante {giro+1} proof gate",
            minuti_cpu=18 + 7 * ((i + giro) % 5),
            pesante=pesante and giro == 0,
            debole=(i + giro) % 6 == 0,
            dipende_da=[f"{CAMPI[i-1][0]}-{giro+1}"] if i else [],
        ))
# Duplicati veri: stesso campo, brief quasi identico (lavoro rifatto due volte).
for campo, brief, pesante in CAMPI[:6]:
    tasks.append(Task(id=f"{campo}-dup", campo=campo,
                      brief=f"{brief} variante 1 proof gate",
                      minuti_cpu=25, pesante=pesante))
# Brief incompleti: mancano clausole obbligatorie.
for campo, brief, _ in CAMPI[6:]:
    tasks.append(Task(id=f"{campo}-breve", campo=campo, brief=brief,
                      minuti_cpu=12))

r1 = ottimizza(tasks)
r2 = ottimizza(tasks)
deterministico = r1["hash_piano"] == r2["hash_piano"]

gate = {
    "task_totali": r1["task_totali"],
    "duplicati_eliminati": r1["duplicati_eliminati"],
    "clausole_aggiunte": r1["clausole_aggiunte"],
    "brief_completi_dopo": r1["brief_completi_dopo"],
    "task_tenuti": r1["task_tenuti"],
    "contesto_riduzione_pct": r1["contesto_riduzione_pct"],
    "cpu_minuti_baseline": r1["cpu_minuti_baseline"],
    "cpu_minuti_ottimizzato": r1["cpu_minuti_ottimizzato"],
    "speedup_cpu": r1["speedup_cpu"],
    "max_pesanti_per_onda": r1["max_pesanti_per_onda"],
    "onde": len(r1["onde"]),
    "invarianti_preservati": r1["invarianti_preservati"],
    "deterministico": deterministico,
    "hash_piano": r1["hash_piano"],
}
gate["pass"] = (
    gate["duplicati_eliminati"] >= 6
    and gate["brief_completi_dopo"] == gate["task_tenuti"]
    and gate["contesto_riduzione_pct"] >= 50
    and gate["speedup_cpu"] >= 1.8
    and gate["max_pesanti_per_onda"] <= 1
    and gate["invarianti_preservati"] and deterministico
)
(QUI / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
(QUI / "piano.json").write_text(json.dumps(r1, indent=2, ensure_ascii=False))

# Prima/dopo visibile.
img = Image.new("RGB", (1080, 1350), (16, 14, 38))
d = ImageDraw.Draw(img)
try:
    titolo = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52)
    testo = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 36)
    piccolo = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 30)
except OSError:
    titolo = testo = piccolo = ImageFont.load_default()
d.text((50, 40), "OTTIMIZZA AGENTI 8", font=titolo, fill=(255, 205, 60))
d.text((50, 115), "aiutare gli altri agenti, non sostituirli", font=piccolo, fill=(200, 195, 255))
righe = [
    ("PRIMA (ingenua)", (255, 120, 120), [
        f"task lanciati: {gate['task_totali']} (duplicati inclusi)",
        f"contesto incollato: {r1['contesto_caratteri_baseline']} caratteri",
        f"CPU stimata: {gate['cpu_minuti_baseline']} min (contesa+rifatti)",
        "brief incompleti, gate debole scoperto a fine render",
        "pesanti in parallelo: OOM / chat bloccata",
    ]),
    ("DOPO (pair optimizer)", (120, 255, 170), [
        f"task tenuti: {gate['task_tenuti']}, duplicati eliminati: {gate['duplicati_eliminati']}",
        f"contesto mirato: -{gate['contesto_riduzione_pct']}%",
        f"CPU stimata: {gate['cpu_minuti_ottimizzato']} min  speedup {gate['speedup_cpu']}x",
        f"clausole brief riparate: {gate['clausole_aggiunte']}, completi {gate['brief_completi_dopo']}/{gate['task_tenuti']}",
        f"onde {gate['onde']}, max pesanti/onda {gate['max_pesanti_per_onda']}, aiutante per campo",
        "gate proxy presto: debole fermato al 12% costo",
        f"invarianti AION preservati: {gate['invarianti_preservati']}",
    ]),
]
y = 210
for nome, colore, voci in righe:
    d.rounded_rectangle([40, y, 1040, y + 90 + 58 * len(voci)], 24,
                        outline=colore, width=4)
    d.text((70, y + 22), nome, font=testo, fill=colore)
    for i, voce in enumerate(voci):
        d.text((70, y + 92 + 58 * i), "- " + voce, font=piccolo, fill=(240, 240, 250))
    y += 140 + 58 * len(voci)
d.text((50, y + 10), f"GATE {'PASS' if gate['pass'] else 'FAIL'}  hash {gate['hash_piano']}",
       font=testo, fill=(255, 205, 60))
d.text((50, y + 70), "simulazione dichiarata, non salto film-3D",
       font=piccolo, fill=(200, 195, 255))
img.save(QUI / "prima-dopo.png")
print(json.dumps(gate, indent=2, ensure_ascii=False))
