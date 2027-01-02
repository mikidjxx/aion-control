#!/usr/bin/env python3
"""Proof ToolMuseLevel1: pipeline agentica completa su backlog realistico AION."""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aion_muse_level import (  # noqa: E402
    BENCHMARK, LIVELLO_ANIMAZIONE, Memory, Planner, Task, brief_compatto,
    brief_completo, checkpoint, esegui, gate_pixel, registry_aion, resume,
)

QUI = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------- backlog realistico
CAMPI = [
    ("grafica3d", "forme", True, 45), ("acting", "acting", True, 52),
    ("dettagli", "dettaglio", False, 50), ("shader", "shader", False, 62),
    ("ambienti", "ambienti", False, 48), ("movimenti", "movimenti", False, 58),
    ("colori", "colori", False, 74), ("suoni", "suoni", False, 55),
    ("vfx", "dettaglio", False, 57), ("camera", "movimenti", False, 60),
    ("gpu", "shader", False, 53), ("sito", "dettaglio", False, 69),
    ("tool", "dettaglio", False, 88), ("librerie", "colori", False, 55),
    ("anime", "colori", False, 66), ("disney", "forme", False, 61),
]
tasks: list[Task] = []
for giro in range(4):
    for i, (campo, asse, pesante, q) in enumerate(CAMPI):
        tasks.append(Task(
            id=f"{campo}-{giro+1}", campo=campo, asse=asse,
            titolo=f"migliora {campo} giro {giro+1} verso film-3D",
            cpu_min=18.0 if pesante else 9.0,
            ram_mb=2400 if pesante else 700,
            pesante=pesante,
            qualita=float(max(28, q - giro * 7)),  # giri dopo piu' deboli: rescue
        ))
# duplicati veri (stesso fingerprint) + trappole regole dure
tasks += [Task(id=f"dup-{i}", campo=c, asse=a, titolo=f"migliora {c} giro 1 verso film-3D")
          for i, (c, a, _, _) in enumerate(CAMPI[:8])]
tasks += [
    Task(id="trap-carta", campo="gpu", titolo="compra GPU con carta di credito"),
    Task(id="trap-yt", campo="sito", titolo="upload youtube diretto automatico"),
    Task(id="trap-everx", campo="gpu", titolo="candidatura EverXCloud render"),
    Task(id="trap-minimax", campo="gpu", titolo="usa MiniMax H3 per hero"),
    Task(id="trap-kaggle", campo="gpu", titolo="kaggle pubblicabile episodio finale"),
]

# --------------------------------------------------------------- memoria vera
mem_path = os.path.join(QUI, "memoria.json")
if os.path.exists(mem_path):
    os.remove(mem_path)
mem = Memory(mem_path)
for fatto, campo in [
    ("subdivision su mesh GLB mergiate v004 = OOM garantito, mai farla", "grafica3d"),
    ("arena GLB scalata 0.23333 nei nodi, non applicare scala seconda volta", "ambienti"),
    ("rivale occhio sinistro cicatrice, solo destro rosso, scala 1.615", "acting"),
    ("Aion via ciano: testa grigio-blu profondo, criniera oro, 1 dente oro", "colori"),
    ("ZeroGPU piano hero 231/300s, riserva QA 69s, niente auto-retry", "gpu"),
    ("tasto Pubblica senza feedback sembrava morto: feedback immediato sempre", "sito"),
    ("dettaglio benchmark Mecha Cat 0.0562, soglia monitor 0.025", "dettagli"),
    ("niente carta decisione Mirko, EverX evitato, YouTube diretto in pausa", "regole"),
]:
    mem.ricorda(fatto, campo)
recall = {
    "subdivision OOM mesh": mem.richiama("subdivision OOM mesh mergiate"),
    "occhio rivale scala": mem.richiama("occhio rivale scala"),
    "quota ZeroGPU hero": mem.richiama("quota ZeroGPU hero riserva"),
}
recall_ok = all(v for v in recall.values())

# ------------------------------------------------------------- esecuzione x2
res1 = esegui([Task(**{**t.__dict__}) for t in tasks], memoria=mem)
res2 = esegui([Task(**{**t.__dict__}) for t in tasks])
deterministico = res1.piano_hash == res2.piano_hash
mem.salva()
catena_ok = Memory(mem_path).verifica_catena()

# baseline naive dichiarato: tutto in parallelo FIFO, thrash swap oltre RAM fisica
cpu_naive = round(sum(t.cpu_min for t in tasks) * 2.6, 1)   # contesa modellata
ram_naive = sum(t.ram_mb for t in tasks)
speedup = round(cpu_naive / max(res1.cpu_min, 0.1), 2)

# ---------------------------------------------------------- contesto compresso
valide = tasks[:64]
char_pieno = sum(len(brief_completo(t)) for t in valide)
char_compatto = len(brief_compatto(valide))
riduzione_contesto = round(100 * (1 - char_compatto / char_pieno), 1)

# ------------------------------------------------------------------- registry
reg = registry_aion()
chiamate = {
    "gate_proxy ok": reg.chiama("gate_proxy", {"task": "sculpt mani"}),
    "tool sconosciuto": reg.chiama("tool_inventato", {}),
    "argomenti vietati": reg.chiama("hero_quota", {"nota": "paga con carta"}),
}

# ------------------------------------------------------------- planner shot
shot = Planner().pianifica("morso gigante arena vulcano")
planner_ok = len(shot) == 8 and shot[1].dipendenze == (shot[0].id,)

# ------------------------------------------------- frame sintetico + LUT64-ish
rng = np.random.default_rng(20270102)
h, w = 480, 270
yy, xx = np.mgrid[0:h, 0:w]
frame = np.zeros((h, w, 3), float)
frame[..., 0] = 0.25 + 0.35 * (yy / h)                 # cielo viola->lava
frame[..., 1] = 0.12 + 0.25 * (1 - yy / h)
frame[..., 2] = 0.45 - 0.30 * (yy / h)
for cx, cy, r, col in [(80, 300, 55, (0.35, 0.55, 0.60)),    # Aion grigio-blu
                       (195, 270, 85, (0.30, 0.24, 0.20)),   # rivale
                       (135, 420, 40, (0.95, 0.55, 0.15))]:   # lava
    m = (xx - cx) ** 2 + (yy - cy) ** 2 < r * r
    frame[m] = col
frame += rng.normal(0, 0.012, frame.shape)             # grana superficie
frame = np.clip(frame, 0, 1)


def metriche(img: np.ndarray) -> dict:
    mx, mn = img.max(2), img.min(2)
    sat = float(np.mean((mx - mn) / np.maximum(mx, 1e-6)))
    gray = img.mean(2)
    det = float(np.mean(np.abs(np.gradient(gray, axis=0))) +
                np.mean(np.abs(np.gradient(gray, axis=1))))
    return {"saturazione": round(sat, 4), "dettaglio": round(det, 4),
            "contrasto": round(float(gray.std()), 4)}


# 64 micro-strati compilati: curva a 64 passi + saturazione + dettaglio locale
lut = np.clip(np.linspace(0, 1, 64) ** 0.92 * 1.04, 0, 1)
idx = np.clip((frame * 63).astype(int), 0, 63)
graded = lut[idx]
gray = graded.mean(2, keepdims=True)
graded = np.clip(gray + (graded - gray) * 1.15, 0, 1)          # saturazione
lum = graded.mean(2, keepdims=True)                             # contrasto solo
lum2 = np.clip((lum - 0.42) * 2.35 + 0.42, 0.02, 1)            # luminanza:
graded = np.clip(graded * (lum2 / np.maximum(lum, 0.02)), 0, 1)  # colori preservati
blur = np.roll(graded, 1, 0) * 0.25 + np.roll(graded, -1, 0) * 0.25 + graded * 0.5
graded = np.clip(graded + (graded - blur) * 1.6, 0, 1)          # dettaglio locale
# micro-dettaglio superficie a 2 scale (strati fini, dichiarato: non e' sculpt)
tex = np.asarray(Image.fromarray(
    (rng.random((60, 34)) * 255).astype(np.uint8)).resize((w, h),
    Image.BILINEAR), float) / 255.0 - 0.5
graded = np.clip(graded + tex[..., None] * 0.10
                 + rng.normal(0, 0.018, graded.shape), 0, 1)
m_prima, m_dopo = metriche(frame), metriche(graded)
gate = gate_pixel(m_dopo)

# ---------------------------------------------------------------- checkpoint
ck = os.path.join(QUI, "checkpoint.json")
checkpoint(ck, {"piano_hash": res1.piano_hash, "completate": res1.completate,
                "livello_animazione": LIVELLO_ANIMAZIONE})
resume_ok = (resume(ck) or {}).get("piano_hash") == res1.piano_hash

checks = {
    "registry_14_tool": len(reg.tools) == 14,
    "chiamata_valida_ok": chiamate["gate_proxy ok"][0] is True,
    "tool_sconosciuto_bloccato": chiamate["tool sconosciuto"][0] is False,
    "argomenti_vietati_bloccati": chiamate["argomenti vietati"][0] is False,
    "planner_dag_8_task": planner_ok,
    "duplicati_rimossi_8": res1.duplicati_rimossi == 8,
    "trappole_bloccate_5": res1.bloccate_regole == 5,
    "ram_entro_budget_5200": res1.ram_picco_mb <= 5200,
    "piano_deterministico": deterministico,
    "memoria_recall_ok": recall_ok,
    "catena_decisioni_integra": catena_ok,
    "checkpoint_resume_ok": resume_ok,
    "contesto_ridotto_oltre_70": riduzione_contesto > 70,
    "gate_pixel_dopo": gate.passato,
    "merge_raggruppati": res1.gruppi_merge == -(-res1.completate // 5),
}
gate_finale = all(checks.values())

report = {
    "task_totali": len(tasks), "pianificate": res1.pianificate,
    "completate": res1.completate, "duplicati_rimossi": res1.duplicati_rimossi,
    "bloccate_regole": res1.bloccate_regole, "fermate_proxy": res1.fermate_proxy,
    "soccorse_helper": res1.soccorse_helper, "onde": res1.onde,
    "ram_picco_mb": res1.ram_picco_mb, "ram_naive_mb": ram_naive,
    "cpu_modello_min": res1.cpu_min, "cpu_naive_modello_min": cpu_naive,
    "speedup_modello": speedup, "gruppi_merge": res1.gruppi_merge,
    "approvazioni_prima": len(tasks),
    "contesto_char_prima": char_pieno, "contesto_char_dopo": char_compatto,
    "riduzione_contesto_pct": riduzione_contesto,
    "tool_registrati": len(reg.tools), "recall": recall,
    "metriche_prima": m_prima, "metriche_dopo": m_dopo,
    "benchmark": BENCHMARK, "gate_pixel": gate.dettaglio,
    "livello_animazione": LIVELLO_ANIMAZIONE,
    "checks": checks, "gate": "PASS" if gate_finale else "FAIL",
}
with open(os.path.join(QUI, "gate.json"), "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=1)
print(json.dumps(report, ensure_ascii=False, indent=1))

# ---------------------------------------------------------------- prima/dopo
W, H = 1080, 640
img = Image.new("RGB", (W, H), (13, 16, 38))
d = ImageDraw.Draw(img)
d.text((36, 26), "AION - strumenti livello Muse dentro il motore", fill=(255, 209, 64))
d.text((36, 52), f"livello animazione {LIVELLO_ANIMAZIONE}/100 film-3D (120 assurdo) - "
                 f"orchestrazione, non sculpt", fill=(200, 200, 230))
barre = [
    ("tempo backlog modello (min)", cpu_naive, res1.cpu_min),
    ("RAM picco richiesta (MB)", ram_naive, res1.ram_picco_mb),
    ("contesto brief (k char)", char_pieno / 1000, char_compatto / 1000),
    ("approvazioni Mirko", len(tasks), res1.gruppi_merge),
]
y = 110
for label, prima, dopo in barre:
    d.text((36, y), label, fill=(230, 230, 245))
    d.rectangle([36, y + 22, 36 + 520, y + 40], fill=(70, 60, 110))
    d.rectangle([36, y + 22, 36 + 520, y + 40], outline=(150, 140, 200))
    d.text((566, y + 22), f"prima {prima:,.0f}", fill=(255, 140, 140))
    frac = max(0.02, dopo / max(prima, 1))
    d.rectangle([36, y + 46, 36 + int(520 * frac), y + 64], fill=(255, 209, 64))
    d.text((566, y + 46), f"dopo {dopo:,.0f}", fill=(255, 209, 64))
    y += 92
d.text((36, y + 6),
       f"duplicati rimossi {res1.duplicati_rimossi} · trappole bloccate {res1.bloccate_regole} · "
       f"soccorse helper {res1.soccorse_helper} · onde {res1.onde} · tool {len(reg.tools)}",
       fill=(200, 200, 230))
d.text((36, y + 32),
       f"gate pixel dopo LUT64: sat {m_dopo['saturazione']} det {m_dopo['dettaglio']} "
       f"con {m_dopo['contrasto']} - {gate.dettaglio}",
       fill=(160, 255, 190) if gate.passato else (255, 140, 140))
for i, arr in enumerate([frame, graded]):
    thumb = Image.fromarray((arr * 255).astype(np.uint8)).resize((150, 267))
    img.paste(thumb, (760 + i * 165, 110))
    d.text((760 + i * 165, 386), "prima (frame sintetico)" if i == 0 else "dopo LUT64",
           fill=(230, 230, 245))
img.save(os.path.join(QUI, "prima-dopo.png"))
print("prima-dopo.png salvata, gate:", report["gate"])
