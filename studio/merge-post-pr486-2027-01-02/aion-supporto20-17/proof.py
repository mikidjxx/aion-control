"""Proof Supporto20-17: backlog campi reali AION, modello dichiarato."""
import json
from pathlib import Path

from PIL import Image, ImageDraw

from supporto20_17 import ASSI, LIVELLO_FILM3D, LIVELLO_ORA, Task, pianifica

HERE = Path(__file__).parent

CAMPI = [
    ("sculpt teste mani strand", "forme", 90, 2600, True),
    ("criniera ciocche cadenti", "forme", 70, 2200, True),
    ("interno bocca denti acting", "acting", 65, 1800, True),
    ("shapekey brow jaw camera vicina", "acting", 55, 1500, False),
    ("arena pubblico lava in scena", "ambienti", 80, 2400, True),
    ("profondita 1/Z fossato", "ambienti", 45, 1200, False),
    ("materiali PBR su GLB v004", "shader", 60, 2000, True),
    ("texture PBR 512 hero", "shader", 40, 1100, False),
    ("fisica contatti foot IK", "movimenti", 35, 900, False),
    ("cloth cravatta criniera", "movimenti", 50, 1400, False),
    ("particelle braci occlusione", "suoni_vfx", 45, 1300, False),
    ("audio sync -14 LUFS proof", "suoni_vfx", 20, 500, False),
    ("filtri64 LUT compilata", "colori", 25, 700, False),
    ("grade via ciano Aion", "colori", 15, 400, False),
    ("governor cache dirty tile", "motore", 30, 800, False),
    ("hero ZeroGPU piano 231/300", "motore", 25, 600, False),
    ("volumetric fog depth reale", "ambienti", 55, 1600, False),
    ("SSR roughness PBR", "shader", 40, 1200, False),
    ("emissive maps lava occhio", "shader", 30, 900, False),
    ("procedural geometry arena", "forme", 75, 2300, True),
]

tasks = [Task(n, a, m, r, p) for n, a, m, r, p in CAMPI]
# Dipendenze reali: materiali dopo sculpt, acting dopo bocca.
tasks[6] = Task(tasks[6].nome, tasks[6].asse, tasks[6].minuti,
                tasks[6].ram_mb, tasks[6].pesante, ("sculpt teste mani strand",))
# Duplicati e trappole regole dure.
tasks += [Task("sculpt teste mani strand", "forme", 90, 2600, True),
          Task("filtri64 LUT compilata", "colori", 25, 700),
          Task("render con carta GPU", "motore", 10, 500),
          Task("upload youtube diretto", "motore", 10, 500),
          Task("everx candidatura", "motore", 10, 500),
          Task("minimax hero clip", "motore", 10, 500),
          Task("kaggle pubblicabile episodio", "motore", 10, 500)]

piano = pianifica(tasks)
piano2 = pianifica(tasks)
deterministico = piano["hash"] == piano2["hash"]

gate = {
    "agente": "Supporto20-17",
    "livello_animazione": LIVELLO_ORA,
    "obiettivo_film3d": LIVELLO_FILM3D,
    "task_totali": piano["task_totali"],
    "pianificate": piano["pianificate"],
    "duplicati_cache": piano["duplicati_cache"],
    "bloccate_regole": piano["bloccate_regole"],
    "onde": piano["onde"],
    "ram_max_onda_mb": piano["ram_max_onda_mb"],
    "ram_budget_mb": 5200,
    "ram_naive_mb": piano["ram_naive_mb"],
    "max_pesanti_onda": piano["max_pesanti_onda"],
    "tempo_modello_min": piano["tempo_modello_min"],
    "tempo_naive_modello_min": piano["tempo_naive_modello_min"],
    "speedup_modello": piano["speedup_modello"],
    "gruppi_merge": piano["gruppi_merge"],
    "help_pack_copertura": f"{len(piano['help_pack'])}/{piano['pianificate']}",
    "deterministico": deterministico,
    "hash_piano": piano["hash"],
    "modello_dichiarato": "simulazione calibrata VM 4 vCPU/7.8GiB, non agenti veri",
    "monitor_film3d": "FAIL finche forme/acting <85",
}
checks = [
    piano["duplicati_cache"] == 2,
    piano["bloccate_regole"] == 5,
    piano["ram_max_onda_mb"] <= 5200,
    piano["max_pesanti_onda"] <= 1,
    len(piano["help_pack"]) == piano["pianificate"],
    deterministico,
    piano["speedup_modello"] > 1,
    sum(a["peso"] for a in ASSI.values()) == 64,
]
gate["checks"] = f"{sum(checks)}/{len(checks)}"
gate["gate"] = "PASS" if all(checks) else "FAIL"

(HERE / "piano.json").write_text(json.dumps(piano, indent=1, ensure_ascii=False))
(HERE / "gate.json").write_text(json.dumps(gate, indent=1, ensure_ascii=False))

# Prima/dopo: barra livello + confronto naive vs supportato.
img = Image.new("RGB", (1080, 620), (18, 16, 38))
d = ImageDraw.Draw(img)
d.text((40, 30), "Supporto20-17 - finire prima e meglio", fill=(255, 210, 60))
d.text((40, 70), f"Livello animazione {LIVELLO_ORA}/100 -> FILM-3D 100 (assurdo 120)",
       fill=(240, 240, 255))
d.rectangle([40, 110, 1040, 150], outline=(120, 110, 200), width=2)
d.rectangle([40, 110, 40 + int(1000 * LIVELLO_ORA / 120), 150], fill=(255, 170, 40))
for x, lab in [(70, "70 credibile"), (100, "100 FILM-3D")]:
    px = 40 + int(1000 * x / 120)
    d.line([px, 105, px, 155], fill=(120, 255, 190), width=3)
    d.text((px - 40, 160), lab, fill=(120, 255, 190))
rows = [
    ("PRIMA naive", f"RAM richiesta {piano['ram_naive_mb']} MB (OOM/thrash)",
     f"tempo modello {piano['tempo_naive_modello_min']} min"),
    ("DOPO supportato", f"RAM max onda {piano['ram_max_onda_mb']} MB, max 1 pesante",
     f"tempo modello {piano['tempo_modello_min']} min, speedup {piano['speedup_modello']}x"),
    ("Triage", f"{piano['pianificate']} pianificate, {piano['duplicati_cache']} duplicati cache",
     f"{piano['bloccate_regole']} vietate bloccate, {piano['gruppi_merge']} gruppi merge"),
    ("Aiuto", "help-pack asse debole 20/20, proxy-gate al 5%",
     "retry solo segmento bocciato, max 3 poi Mirko"),
]
y = 220
for title, a, b in rows:
    d.text((40, y), title, fill=(255, 210, 60))
    d.text((40, y + 28), a, fill=(240, 240, 255))
    d.text((40, y + 54), b, fill=(190, 200, 255))
    y += 95
d.text((40, 590), "Modello dichiarato, non qualita visiva: monitor film-3D FAIL forme/acting <85",
       fill=(255, 140, 140))
img.save(HERE / "prima-dopo.png")

report = f"""# Supporto20-17 — supporto attivita' finire prima e meglio

Gate **{gate['gate']} {gate['checks']}**, zero spend, niente carta, nessun merge, nessun sotto-agente.

Obiettivo: livello animazione **{LIVELLO_ORA}/100 -> 100 FILM-3D** (120 assurdo).
Supporta le attivita' esistenti invece di duplicarle: triage, dedup fingerprint
(duplicato = cache/helper), regole dure fail-closed (carta/spesa, YouTube diretto
in pausa, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile),
help-pack per asse debole con helper nominato e aiuto concreto, priorita' 64 strati
Mirko (colli di bottiglia forme 45/ambienti 48/acting 52 prima), onde anti-contesa
max 1 pesante e RAM <=5.200 MB con riserva chat, proxy-gate al 5% del costo,
retry solo segmento bocciato max 3 poi escalation Mirko, definition-of-done
prima/dopo+gate+report+script, merge raggruppati ~5 task = 1 approvazione.

## Proof (modello dichiarato VM 4 vCPU/7.8 GiB, non agenti veri)
- Backlog {piano['task_totali']} task campi reali -> {piano['pianificate']} pianificate
  in {piano['onde']} onde, {piano['duplicati_cache']} duplicati cache,
  {piano['bloccate_regole']} vietate bloccate
- RAM max onda {piano['ram_max_onda_mb']} MB contro {piano['ram_naive_mb']} MB naive
- Tempo modello {piano['tempo_naive_modello_min']} -> {piano['tempo_modello_min']} min
  (speedup modello {piano['speedup_modello']}x, baseline tutto-insieme con thrash,
  da rimisurare su coda reale)
- Help-pack {len(piano['help_pack'])}/{piano['pianificate']}, gruppi merge {piano['gruppi_merge']},
  piano deterministico hash {piano['hash']}

## Gap onesto
Supporto/pipeline: ordina, aiuta e decongestiona le attivita', non crea sculpt/acting.
Monitor film-3D resta FAIL finche' forme/acting <85; speedup da modello, non misura
su agenti veri. Prossimo: agganciare `pianifica()`/`help_pack()` alla coda
dell'agente indipendente AION Core e sezione `#gestione`, nel merge raggruppato
con approvazione Mirko (modulo+proof+gate+report, PNG/piano fuori repo).
"""
(HERE / "report.md").write_text(report)
print(json.dumps(gate, indent=1, ensure_ascii=False))
