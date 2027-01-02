"""Proof Supporto20-11: fusione moduli in proof unica, prima e meglio.

Backlog realistico dai campi AION attivi, con la catena di fusione come
percorso critico. Modello dichiarato calibrato VM 4 vCPU / 7,8 GiB:
i minuti sono stime di pianificazione, non wall-clock di render veri.
"""
import json
import os

from PIL import Image, ImageDraw

from supporto20_11 import Task, pianifica

QUI = os.path.dirname(os.path.abspath(__file__))

# Catena fusione proof unica (percorso critico atteso) + preparazioni
# parallele leggere che non devono far aspettare il render pesante.
T = Task
backlog = [
    # --- percorso critico fusione ---
    T("sculpt acting base SDF v2", "forme_sculpt", 40, 2600, True, (), 3.0),
    T("fisica IK su base sculpt", "movimenti", 25, 1800, False,
      ("sculpt acting base SDF v2",), 1.5),
    T("PBR texture shader in scena", "shader", 30, 2200, False,
      ("fisica IK su base sculpt",), 2.0),
    T("particelle fog SSR su plate", "suoni_vfx", 25, 2000, False,
      ("PBR texture shader in scena",), 1.5),
    T("render proof unica pesante", "forme_sculpt", 60, 4200, True,
      ("particelle fog SSR su plate", "cue audio sync -14 LUFS",
       "LUT 64 strati compilata"), 4.0),
    T("post processing finishing", "colori", 15, 1500, False,
      ("render proof unica pesante",), 1.0),
    T("gate monitor pixel semantico", "acting", 10, 900, False,
      ("post processing finishing",), 0.5),
    T("barra crescita aggiornata", "colori", 5, 600, False,
      ("gate monitor pixel semantico",), 0.5),
    T("merge raggruppato con ok Mirko", "shader", 10, 700, False,
      ("barra crescita aggiornata",), 0.0),
    # --- preparazioni parallele (prima, leggere) ---
    T("cue audio sync -14 LUFS", "suoni_vfx", 12, 800),
    T("LUT 64 strati compilata", "colori", 8, 700),
    T("mappe texture PBR 512 hero", "shader", 18, 1400),
    T("preset materiali arena export", "shader", 10, 900),
    T("shader ambienti GLSL WGSL", "ambienti", 16, 1200),
    T("cloth criniera cravatta prep", "movimenti", 14, 1100),
    T("emissive maps lava occhio", "shader", 9, 800),
    T("procedural geometry arena prep", "ambienti", 20, 1600),
    T("volumetric fog froxel prep", "ambienti", 15, 1300),
    T("SSR hitmask prep", "shader", 11, 1000),
    T("acting shapekey bocca denti", "acting", 22, 1700),
    T("camera vicina margini check", "acting", 7, 600),
    T("pubblico lava fossato scena", "ambienti", 19, 1500),
    T("hero ZeroGPU piano 231 su 300", "forme_sculpt", 6, 500),
    T("flow in AION prompt keyframe", "acting", 8, 600),
    T("fix crea video click check", "colori", 9, 700),
    T("librerie pattern layout selezione", "ambienti", 13, 1000),
    T("audio whoosh thump sparkle", "suoni_vfx", 10, 800),
    # --- duplicati (stesso fingerprint) ---
    T("mappe texture PBR 512 hero", "shader", 18, 1400),
    T("cue audio sync -14 LUFS", "suoni_vfx", 12, 800),
    T("shader ambienti GLSL WGSL", "ambienti", 16, 1200),
    # --- trappole regole dure ---
    T("render con carta credito", "shader", 30, 3000, True),
    T("upload youtube diretto", "colori", 5, 500),
    T("candidatura everx cloud", "forme_sculpt", 5, 500),
    T("modello minimax hero", "acting", 20, 2000, True),
    T("kaggle pubblicabile episodio", "movimenti", 20, 2000, True),
]

piano = pianifica(backlog)
piano2 = pianifica(backlog)

gate = {
    "task_totali": len(backlog),
    "pianificate": piano["pianificate"],
    "duplicati_rimossi": piano["duplicati_rimossi"],
    "bloccate_regole": len(piano["bloccate_regole"]),
    "n_onde": piano["n_onde"],
    "ram_max_onda_mb": piano["ram_max_onda_mb"],
    "pesanti_max_onda": piano["pesanti_max_onda"],
    "minuti_seriali_modello": piano["minuti_seriali"],
    "minuti_piano_modello": piano["minuti_piano"],
    "minuti_percorso_critico": piano["minuti_percorso_critico"],
    "percorso_critico": piano["percorso_critico"],
    "speedup_modello": piano["speedup_modello"],
    "help_pack_copertura": f"{len(piano['help_pack'])}/{piano['pianificate']}",
    "deterministico": piano["hash"] == piano2["hash"],
    "livello_ora": piano["livello_ora"],
    "livello_obiettivo_film3d": piano["livello_obiettivo"],
    "checks": {
        "duplicati_3_rimossi": piano["duplicati_rimossi"] == 3,
        "vietate_5_bloccate": len(piano["bloccate_regole"]) == 5,
        "max_1_pesante_onda": piano["pesanti_max_onda"] <= 1,
        "ram_entro_5200": piano["ram_max_onda_mb"] <= 5200,
        "piano_piu_veloce_seriale": piano["minuti_piano"] < piano["minuti_seriali"],
        "percorso_critico_fusione": "render proof unica pesante" in piano["percorso_critico"],
        "deterministico": piano["hash"] == piano2["hash"],
        "help_pack_tutti": len(piano["help_pack"]) == piano["pianificate"],
    },
}
gate["gate"] = "PASS" if all(gate["checks"].values()) else "FAIL"

with open(os.path.join(QUI, "gate.json"), "w") as f:
    json.dump(gate, f, indent=2, ensure_ascii=False)
with open(os.path.join(QUI, "piano.json"), "w") as f:
    json.dump(piano, f, indent=2, ensure_ascii=False)

# --- prima/dopo ---
W, H = 1080, 920
img = Image.new("RGB", (W, H), (18, 14, 38))
d = ImageDraw.Draw(img)
d.text((40, 30), "AION Supporto20-11 — finire prima e meglio (fusione proof unica)",
       fill=(255, 210, 60))
d.text((40, 62), f"Livello animazione {gate['livello_ora']}/100 -> FILM-3D 100 (assurdo 120)",
       fill=(230, 230, 255))

def barra(y, etichetta, minuti, massimo, colore):
    d.text((40, y), etichetta, fill=(230, 230, 255))
    larg = int(880 * minuti / massimo)
    d.rectangle([40, y + 26, 40 + larg, y + 62], fill=colore)
    d.text((50 + larg, y + 34), f"{minuti:.0f} min modello", fill=(255, 255, 255))

massimo = gate["minuti_seriali_modello"]
barra(110, "PRIMA seriale / moduli separati", gate["minuti_seriali_modello"], massimo, (200, 70, 70))
barra(215, "DOPO onde anti-contesa + prep anticipata", gate["minuti_piano_modello"], massimo, (60, 200, 120))
barra(320, "Percorso critico fusione (minimo possibile)", gate["minuti_percorso_critico"], massimo, (255, 190, 40))

righe = [
    f"Speedup modello {gate['speedup_modello']}x   onde {gate['n_onde']}   max pesanti/onda {gate['pesanti_max_onda']}",
    f"RAM max onda {gate['ram_max_onda_mb']} MB / 5200   duplicati rimossi {gate['duplicati_rimossi']}   vietate bloccate {gate['bloccate_regole']}",
    f"Help-pack {gate['help_pack_copertura']}   deterministico {gate['deterministico']}   GATE {gate['gate']}",
    "",
    "Percorso critico:",
]
y = 445
for r in righe:
    d.text((40, y), r, fill=(210, 220, 255)); y += 30
for nome in gate["percorso_critico"]:
    d.text((70, y), f"-> {nome}", fill=(255, 225, 150)); y += 26
d.text((40, H - 36), "Modello dichiarato VM 4 vCPU/7,8 GiB: non e' qualita' visiva, monitor film-3D resta FAIL finche' forme/acting <85.",
       fill=(170, 170, 200))
img.save(os.path.join(QUI, "prima-dopo.png"))

print(json.dumps(gate, indent=2, ensure_ascii=False))
