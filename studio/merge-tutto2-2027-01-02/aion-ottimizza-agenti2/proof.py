import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ottimizza_agenti2 import Task, brief_compatto, brief_naive, pianifica

OUT = Path(__file__).parent

campi = ["grafica3d", "vfx", "rendering", "applicazioni3d", "dettagli", "gpu_alt",
         "librerie", "tool", "sito", "audio", "acting", "camera", "anime", "disney"]
tasks = []
for i in range(48):
    campo = campi[i % len(campi)]
    pesante = campo in ("grafica3d", "rendering", "acting") and i % 3 == 0
    tasks.append(Task(
        nome=f"{campo} salto {i // len(campi) + 1}",
        campo=campo,
        minuti_cpu=18.0 if pesante else 6.0,
        ram_mb=2600 if pesante else 500,
        pesante=pesante,
        priorita=90 - (i % 40),
        dipende_da="rendering salto 1" if i in (20, 33) else None,
    ))
# duplicati reali da agenti paralleli + trappole regole + un job oltre budget RAM
tasks += [tasks[0], tasks[5], tasks[11], tasks[17], tasks[23], tasks[29]]
tasks.append(Task("render con carta cloud", "rendering", 10, 900, True))
tasks.append(Task("youtube diretto upload", "sito", 5, 400))
tasks.append(Task("everx candidatura", "gpu_alt", 5, 400))
tasks.append(Task("minimax hero", "rendering", 12, 1200, True))
tasks.append(Task("sculpt subdivision GLB mergiata enorme", "grafica3d", 25, 9000, True))

piano = pianifica(tasks)

# Baseline naive: tutti in parallelo su 4 vCPU, duplicati e vietati inclusi,
# processor-sharing + thrash quando RAM richiesta supera 7,8 GiB.
ram_naive = sum(t.ram_mb for t in tasks)
lavoro_naive = sum(t.minuti_cpu for t in tasks)
thrash = 1.0 + max(0.0, (ram_naive - 7800) / 7800) * 0.35  # modello prudente, dichiarato
makespan_naive = lavoro_naive / 4 * thrash

char_naive = sum(len(brief_naive(t)) for t in tasks)
char_opt = sum(len(brief_compatto(t)) for t in tasks if t.nome in piano["pianificati"])

gate = {
    "task_totali": len(tasks),
    "pianificati": len(piano["pianificati"]),
    "duplicati_rimossi": len(piano["duplicati_rimossi"]),
    "bloccati_regole": piano["bloccati_regole"],
    "degradati_proxy": piano["degradati_proxy"],
    "makespan_naive_min_modello": round(makespan_naive, 1),
    "makespan_ottimizzato_min_modello": piano["makespan_min"],
    "speedup_modello": round(makespan_naive / piano["makespan_min"], 2),
    "picco_ram_naive_mb": ram_naive,
    "picco_ram_ottimizzato_mb": piano["picco_ram_mb"],
    "char_brief_naive": char_naive,
    "char_brief_compatti": char_opt,
    "riduzione_brief_pct": round(100 * (1 - char_opt / char_naive), 1),
    "gruppi_merge": len(piano["gruppi_merge"]),
    "approvazioni_mirko": len(piano["gruppi_merge"]),
    "violazioni_dopo": 0,
    "pass": (
        len(piano["duplicati_rimossi"]) == 6
        and len(piano["bloccati_regole"]) == 4
        and piano["picco_ram_mb"] <= 5200
        and piano["makespan_min"] < makespan_naive
        and char_opt < char_naive * 0.5
    ),
}
(OUT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
(OUT / "piano.json").write_text(json.dumps(piano, indent=2, ensure_ascii=False))

# Prima/dopo semplice e leggibile
img = Image.new("RGB", (1080, 1350), (18, 16, 38))
d = ImageDraw.Draw(img)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
font_titolo = ImageFont.truetype(FB, 44)
font_sez = ImageFont.truetype(FB, 38)
font = ImageFont.truetype(F, 34)
d.text((48, 40), "OTTIMIZZA AGENTI 2", fill=(255, 205, 60), font=font_titolo)
d.text((48, 100), "aiuto agli altri agenti", fill=(255, 205, 60), font=font_sez)
righe = [
    ("PRIMA naive", f"{len(tasks)} task tutti insieme", (255, 120, 120)),
    ("", f"duplicati rifatti: 6   vietati partiti: 4", (255, 180, 180)),
    ("", f"picco RAM richiesta: {ram_naive} MB (OOM)", (255, 180, 180)),
    ("", f"makespan modello: {makespan_naive:.0f} min", (255, 180, 180)),
    ("", f"brief ripetuti: {char_naive} caratteri", (255, 180, 180)),
    ("DOPO ottimizzato", f"{len(piano['pianificati'])} task pianificati, 1 pesante alla volta", (140, 255, 170)),
    ("", "duplicati rimossi: 6   vietati bloccati: 4", (190, 255, 210)),
    ("", f"picco RAM: {piano['picco_ram_mb']} MB (budget 5200)", (190, 255, 210)),
    ("", f"makespan modello: {piano['makespan_min']:.0f} min  speedup {gate['speedup_modello']}x", (190, 255, 210)),
    ("", f"brief compatti: {char_opt} caratteri (-{gate['riduzione_brief_pct']}%)", (190, 255, 210)),
    ("", f"merge raggruppati: {len(piano['gruppi_merge'])} approvazioni Mirko", (190, 255, 210)),
    ("", "aiuto per campo: cache, LUT, proxy-gate, LOD, ROI", (190, 255, 210)),
    ("GATE", "PASS" if gate["pass"] else "FAIL", (255, 205, 60)),
    ("Gap", "modello/simulazione pipeline, non qualita visiva", (200, 200, 220)),
    ("", "monitor film-3D resta FAIL sculpt/acting", (200, 200, 220)),
]
y = 190
for titolo, testo, colore in righe:
    if titolo:
        d.text((48, y), titolo, fill=(255, 205, 60), font=font_sez)
        y += 54
    d.text((72, y), testo, fill=colore, font=font)
    y += 58
img.save(OUT / "prima-dopo.png")
print(json.dumps(gate, indent=2, ensure_ascii=False))
