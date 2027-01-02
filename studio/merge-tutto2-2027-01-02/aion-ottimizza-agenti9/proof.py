"""Proof OttimizzaAgenti9: backlog realistico campi attivi AION."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ottimizza_agenti9 import AgentOptimizer, Task, SHARED_CONTEXT, PITFALLS

FIELDS = [
    ("grafica3d", "sculpt teste arena subdivision blender", 42, 2400, "plate-arena"),
    ("rendering", "render arena camera scala", 38, 2200, "plate-arena"),
    ("vfx", "vfx ruggito morso acting", 26, 1600, "plate-arena"),
    ("acting", "acting rivale occhio aion", 24, 1500, ""),
    ("sculpt", "sculpt mani rivale aion", 34, 2100, ""),
    ("dettagli", "dettagli filtri grafica", 14, 700, "lut64"),
    ("tool", "install tool licenze merge", 10, 500, ""),
    ("librerie", "librerie pattern arena", 12, 600, "pattern-lib"),
    ("gpu_alt", "gpu cache tile arena", 16, 800, "plate-arena"),
    ("audio", "audio cue sync acting", 8, 400, ""),
    ("sito", "sito merge camera", 9, 450, ""),
    ("anime", "anime cel acting camera", 15, 750, "lut64"),
]

tasks = []
for rep in range(5):                       # 60 task, ondate agenti paralleli
    for i, (f, name, minutes, ram, asset) in enumerate(FIELDS):
        tasks.append(Task(f"{name} variante{rep}", f, minutes, ram, asset,
                          weak=(rep == 4 and f in ("grafica3d", "rendering", "sculpt"))))
# duplicati veri (stesso lavoro chiesto a 2 agenti) + trappole regole dure
for f, name, minutes, ram, asset in FIELDS[:10]:
    tasks.append(Task(f"{name} variante0", f, minutes, ram, asset))
tasks += [
    Task("compra GPU con carta", "tool", 5, 300),
    Task("attiva youtube diretto upload", "sito", 5, 300),
    Task("candidatura everx cloud", "gpu_alt", 5, 300),
    Task("prova minimax video", "vfx", 5, 300),
]

opt = AgentOptimizer()
naive = opt.simulate(tasks, optimized=False)
best = AgentOptimizer().simulate(tasks, optimized=True)
hash1 = AgentOptimizer().plan_hash(tasks)
hash2 = AgentOptimizer().plan_hash(tasks)

# contesto: prima brief completo+fallimenti a ogni agente, dopo condiviso+delta
full_brief_chars = len(SHARED_CONTEXT) + sum(len(v) for v in PITFALLS.values()) + 900
ctx_before = full_brief_chars * len(tasks)
ctx_after = len(SHARED_CONTEXT) + sum(
    AgentOptimizer().context_for(t)["delta_chars"] for t in tasks)
warnings_avg = sum(len(AgentOptimizer().context_for(t)["warnings"]) for t in tasks) / len(tasks)

gate = {
    "backlog_task": len(tasks),
    "naive": naive,
    "ottimizzato": best,
    "speedup_makespan": round(naive["makespan_min"] / best["makespan_min"], 2),
    "cpu_work_risparmiato_pct": round(100 * (1 - best["cpu_work_min"] / naive["cpu_work_min"]), 1),
    "contesto_prima_chars": ctx_before,
    "contesto_dopo_chars": ctx_after,
    "contesto_risparmiato_pct": round(100 * (1 - ctx_after / ctx_before), 1),
    "avvisi_mirati_medi_per_agente": round(warnings_avg, 1),
    "avvisi_catalogo_totale": len(PITFALLS),
    "deterministico": hash1 == hash2,
    "plan_hash": hash1,
}
gate["checks"] = {
    "duplicati_rimossi>=10": best["duplicates_removed"] >= 10,
    "regole_dure_bloccate_4su4": best["blocked"] == 4,
    "proxy_ferma_deboli": best["proxy_stopped"] >= 3,
    "cache_asset_riusata": best["cache_hits"] >= 10,
    "peak_ram_entro_budget": best["peak_ram_mb"] <= 5200,
    "speedup>=1.8": gate["speedup_makespan"] >= 1.8,
    "contesto_risparmio>=60pct": gate["contesto_risparmiato_pct"] >= 60,
    "deterministico": gate["deterministico"],
}
gate["pass"] = all(gate["checks"].values())

here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "gate.json"), "w") as fh:
    json.dump(gate, fh, indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))

# --- prima/dopo --------------------------------------------------------------
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350
img = Image.new("RGB", (W, H), (16, 14, 38))
d = ImageDraw.Draw(img)
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
title = ImageFont.truetype(FB, 44)
lab = ImageFont.truetype(FR, 30)
val = ImageFont.truetype(FB, 34)
d.text((48, 40), "OttimizzaAgenti9 — aiuto agli agenti", font=title, fill=(255, 210, 63))
d.text((48, 104), f"backlog {len(tasks)} task campi reali AION · modello dichiarato",
       font=lab, fill=(190, 185, 230))

rows = [
    ("Tempo totale (min)", naive["makespan_min"], best["makespan_min"]),
    ("Lavoro CPU (min)", naive["cpu_work_min"], best["cpu_work_min"]),
    ("Picco RAM (MB)", naive["peak_ram_mb"], best["peak_ram_mb"]),
    ("Contesto agenti (k char)", ctx_before // 1000, ctx_after // 1000),
    ("Approvazioni Mirko", naive["merge_groups"], best["merge_groups"]),
]
y = 210
for name, before, after in rows:
    d.text((48, y), name, font=lab, fill=(235, 232, 255))
    bw = int(880 * before / max(before, 1))
    aw = max(14, int(880 * after / max(before, 1)))
    d.rounded_rectangle([48, y + 46, 48 + bw, y + 86], 10, fill=(124, 92, 255))
    d.text((60, y + 50), f"prima {before}", font=val, fill=(255, 255, 255))
    d.rounded_rectangle([48, y + 96, 48 + aw, y + 136], 10, fill=(255, 210, 63))
    if aw > 260:
        d.text((60, y + 100), f"dopo {after}", font=val, fill=(30, 24, 60))
    else:
        d.text((60 + aw, y + 100), f"dopo {after}", font=val, fill=(255, 210, 63))
    y += 190
d.text((48, y + 6),
       f"speedup {gate['speedup_makespan']}x · duplicati -{best['duplicates_removed']} · "
       f"bloccati {best['blocked']}/4 · proxy {best['proxy_stopped']} · cache {best['cache_hits']}",
       font=lab, fill=(140, 240, 200))
d.text((48, y + 52), "Gate PASS" if gate["pass"] else "Gate FAIL",
       font=val, fill=(140, 240, 200) if gate["pass"] else (255, 120, 120))
img.save(os.path.join(here, "prima-dopo.png"))
print("prima-dopo.png salvata, PASS =", gate["pass"])
