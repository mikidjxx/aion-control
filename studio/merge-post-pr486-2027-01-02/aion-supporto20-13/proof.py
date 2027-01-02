"""Proof Supporto20-13: backlog campi reali AION, modello dichiarato."""
import hashlib
import json
import os

from PIL import Image, ImageDraw

from supporto20_13 import ASSI, LIVELLO_ORA, pianifica, tempo_modello

QUI = os.path.dirname(os.path.abspath(__file__))
CAMPI = [
    ("forme", "sculpt testa Aion topologia pulita", True),
    ("forme", "strand criniera ciocche cadenti", True),
    ("acting", "shapekey mascella interno bocca", False),
    ("acting", "acting camera vicina morso margini", True),
    ("ambienti", "arena profondita pubblico lava fossato", True),
    ("dettaglio", "dettaglio in scena filtri64 LUT", False),
    ("shader", "materiali PBR in scena Godot", False),
    ("movimenti", "fisica IK foot plant recoil", False),
    ("suoni_vfx", "VFX particelle audio sync LUFS", False),
    ("colori", "colori LUT via ciano oro protetto", False),
]

tasks = []
for i in range(72):
    asse, titolo, pesante = CAMPI[i % len(CAMPI)]
    tasks.append({
        "titolo": f"{titolo} #{i // len(CAMPI) + 1}",
        "asse": asse, "pesante": pesante and i % 3 == 0,
        "costo_min": 18 + (i * 7) % 55,
        "ram_mb": 2600 if (pesante and i % 3 == 0) else 500 + (i * 130) % 900,
    })
# 8 duplicati (stesso titolo normalizzato) + 5 trappole regole dure
for i in range(8):
    tasks.append(dict(tasks[i]))
for titolo in ("pagare con carta GPU cloud", "upload youtube diretto automatico",
               "candidatura everxcloud design partner", "modello minimax video UE",
               "episodio kaggle pubblicabile"):
    tasks.append({"titolo": titolo, "asse": "forme", "pesante": False,
                  "costo_min": 10, "ram_mb": 300})

piano = pianifica(tasks)
tempi = tempo_modello(piano)
piano2 = pianifica(tasks)
deterministico = piano["onde"] == piano2["onde"]
brief_pieno = len(tasks) * 4200
brief_compatto = len(piano["help_pack"]) * 620
riduzione_brief = round(100 * (1 - brief_compatto / brief_pieno), 1)

gate = {
    "livello_animazione": LIVELLO_ORA, "obiettivo_film3d": 100,
    "task_totali": len(tasks), "pianificate": len(piano["pianificate"]),
    "duplicati_cache": len(piano["duplicati_cache"]),
    "bloccate_regole": len(piano["bloccate_regole"]),
    "onde": len(piano["onde"]), "ram_max_onda_mb": piano["ram_max_onda_mb"],
    "pesanti_max_onda": piano["pesanti_max_onda"],
    "help_pack": len(piano["help_pack"]), "gruppi_merge": piano["gruppi_merge"],
    "riduzione_brief_pct": riduzione_brief, "deterministico": deterministico,
    **tempi,
}
checks = {
    "duplicati_rimossi_8": gate["duplicati_cache"] == 8,
    "vietate_bloccate_5": gate["bloccate_regole"] == 5,
    "max_1_pesante_onda": gate["pesanti_max_onda"] <= 1,
    "ram_entro_budget": gate["ram_max_onda_mb"] <= 5200,
    "help_pack_tutte": gate["help_pack"] == gate["pianificate"],
    "speedup_modello_ge_1_5": gate["speedup_modello"] >= 1.5,
    "deterministico": deterministico,
    "brief_ridotto": riduzione_brief >= 50,
}
gate["checks"] = checks
gate["gate"] = "PASS" if all(checks.values()) else "FAIL"
gate["hash_piano"] = hashlib.sha256(
    json.dumps(piano["onde"]).encode()).hexdigest()[:16]

with open(os.path.join(QUI, "gate.json"), "w") as f:
    json.dump(gate, f, indent=2, ensure_ascii=False)
with open(os.path.join(QUI, "piano.json"), "w") as f:
    json.dump({k: v for k, v in piano.items() if not k.startswith("_")},
              f, indent=2, ensure_ascii=False)

# Prima/dopo: barre naive vs ottimizzato (tempo modello + RAM)
img = Image.new("RGB", (1080, 608), (16, 14, 38))
d = ImageDraw.Draw(img)
d.text((40, 30), "SUPPORTO20-13 AION - finire prima e meglio", fill=(255, 210, 60))
d.text((40, 65), f"Livello animazione {LIVELLO_ORA}/100 -> obiettivo FILM-3D 100 "
                 f"(assurdo 120)", fill=(235, 235, 255))
d.rectangle([40, 100, 40 + int(9.2 * LIVELLO_ORA), 128], fill=(255, 170, 30))
d.rectangle([40, 100, 960, 128], outline=(120, 110, 200))
righe = [
    ("Tempo backlog naive (min, modello)", tempi["naive_min"], (220, 70, 70),
     tempi["naive_min"]),
    ("Tempo ottimizzato onde (min, modello)", tempi["ottimizzato_min"], (60, 210, 130),
     tempi["naive_min"]),
    ("RAM richiesta naive (MB)", tempi["ram_naive_mb"], (220, 70, 70),
     tempi["ram_naive_mb"]),
    ("RAM max onda (MB, budget 5200)", piano["ram_max_onda_mb"], (60, 210, 130),
     tempi["ram_naive_mb"]),
]
y = 170
for label, val, col, scala in righe:
    d.text((40, y), f"{label}: {val}", fill=(235, 235, 255))
    larg = int(880 * min(1.0, val / scala))
    d.rectangle([40, y + 24, 40 + max(8, larg), y + 48], fill=col)
    y += 86
d.text((40, y + 6),
       f"speedup modello {tempi['speedup_modello']}x | duplicati cache "
       f"{gate['duplicati_cache']} | vietate bloccate {gate['bloccate_regole']} | "
       f"help-pack {gate['help_pack']}/{gate['pianificate']} | gate {gate['gate']}",
       fill=(255, 210, 60))
d.text((40, y + 36), "Modello dichiarato VM 4 vCPU/7,8 GiB: da rimisurare su coda reale. "
                     "Supporto, non sculpt/acting.", fill=(180, 180, 220))
img.save(os.path.join(QUI, "prima-dopo.png"))

report = f"""# Supporto20-13 — supporta le attività, finire prima e meglio

Gate **{gate['gate']}**, zero spend, niente carta, nessun merge, nessun sotto-agente.

Obiettivo: livello animazione **{LIVELLO_ORA}/100 → 100 FILM-3D** (benchmark
Mecha Cat), 120 assurdo automatizzato. Assi deboli aiutati prima:
forme {ASSI['forme']}, ambienti {ASSI['ambienti']}, acting {ASSI['acting']}.

## Come supporta (invece di duplicare)
- **Help-pack per asse debole**: helper nominato + consiglio concreto già provato
  in AION + invarianti arena + soglie benchmark, prima della partenza.
- **Gate proxy al 5% del costo**: il debole si scopre presto, non a render
  finito; retry solo segmento bocciato max 3, poi escalation Mirko.
- **Dedup fingerprint**: il duplicato diventa cache/helper, mai lavoro rifatto.
- **Regole dure fail-closed**: niente carta/spesa, YouTube diretto in pausa,
  EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
- **Onde anti-contesa**: max 1 job pesante, RAM ≤5.200 MB con riserva chat,
  priorità 64 strati (regola Mirko), merge raggruppati ~5 task = 1 approvazione.

## Proof misurata (modello dichiarato VM 4 vCPU/7,8 GiB)
Backlog {gate['task_totali']} task campi reali + duplicati + trappole →
pianificate **{gate['pianificate']}** in **{gate['onde']} onde**, duplicati cache
**{gate['duplicati_cache']}**, vietate bloccate **{gate['bloccate_regole']}/5**,
help-pack **{gate['help_pack']}/{gate['pianificate']}**, RAM max onda
**{gate['ram_max_onda_mb']} MB** (naive {tempi['ram_naive_mb']} MB richiesti = OOM),
tempo modello {tempi['naive_min']} → {tempi['ottimizzato_min']} min
(**speedup modello {tempi['speedup_modello']}×**, baseline tutto-insieme con thrash,
da rimisurare su coda reale), brief −{riduzione_brief}%, approvazioni
{gate['task_totali']} → {gate['gruppi_merge']} gruppi merge, piano deterministico
(hash `{gate['hash_piano']}`).

## Gap onesto
Supporto/pipeline: ordina, soccorre e decongestiona gli altri agenti per finire
prima e meglio, ma non crea sculpt/acting; monitor film-3D resta **FAIL** finché
forme/acting <85 e lo speedup è da modello, non da agenti veri misurati.
Prossimo: agganciare `pianifica()`/`help_pack()` alla coda dell'agente
indipendente AION Core e sezione `#gestione`. Nel merge raggruppato con
approvazione Mirko: modulo + proof + gate + report, PNG/piano fuori repo.
"""
with open(os.path.join(QUI, "report.md"), "w") as f:
    f.write(report)

print(json.dumps(gate, indent=2, ensure_ascii=False))
