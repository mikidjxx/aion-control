"""Completamento4-30 AION: piano di completamento/ottimizzazione verso qualita' >=64.

Scansiona le cartelle agente reali, classifica le incomplete per asse debole e
costruisce un piano deterministico. La proiezione >=64 NON e' qualita' misurata:
il livello sale solo quando la proof fusa passa il gate Monitor.
"""
import hashlib, json, os

ASSI = {  # nome: (score attuale barra 55.1, peso, guadagno piano, azione concreta)
    "forme":     (45, 0.20, 15, "sculpt teste/mani + strand su GLB v004, mai subdivision mergiate"),
    "acting":    (52, 0.18, 13, "shapekey faccia/mascella, margini >=24px, camera vicina picchi"),
    "movimenti": (58, 0.14,  8, "IK foot-plant + fisica impulsi sul rig, jerk ridotto"),
    "shader":    (62, 0.14,  6, "PBR/texture/emissive in scena Godot, non solo post"),
    "ambienti":  (48, 0.14, 15, "profondita' 1/Z vera, shader ambienti + fog/SSR su depth reale"),
    "colori":    (74, 0.12,  2, "palette AION via ciano, LUT 64 strati dosata"),
    "suoni_vfx": (55, 0.08, 10, "particelle occluse da depth + audio sync -14 LUFS ogni proof"),
}
PAROLE = {
    "forme": ["sculpt", "strand", "mani", "forme", "geometry", "modelli", "voxel", "cloth"],
    "acting": ["acting", "qualita", "shapekey", "angolazioni", "animazioni", "palette"],
    "movimenti": ["fisica", "kinematics", "movimenti", "jolt", "recast", "rig"],
    "shader": ["shader", "pbr", "texture", "emissive", "materiali", "terrain"],
    "ambienti": ["ambienti", "fog", "volumetric", "ssr", "luci", "terrain", "procedural"],
    "colori": ["colori", "palette", "filtri", "post"],
    "suoni_vfx": ["particelle", "effekseer", "vfx", "audio", "suoni"],
}
VIETATE = ["carta", "spesa", "youtube-diretto", "everx", "minimax", "hunyuan", "kaggle-pubblicabile"]

def livello(assi):
    return round(sum(s * p for s, p in assi.values()), 2)

def classifica(nome):
    best, score = "ambienti", -1
    for asse, parole in PAROLE.items():
        n = sum(1 for p in parole if p in nome)
        if n > score:
            best, score = asse, n
    return best

def scan(base):
    cartelle = sorted(d for d in os.listdir(base)
                       if d.startswith("aion-") and os.path.isdir(os.path.join(base, d)))
    incomplete = []
    for d in cartelle:
        fs = [f.lower() for f in os.listdir(os.path.join(base, d))]
        manca = []
        if not any("gate.json" in f for f in fs): manca.append("gate")
        if not any("report" in f for f in fs): manca.append("report")
        if not any(f.endswith((".py", ".mjs", ".js")) for f in fs): manca.append("script")
        if not any(("prima-dopo" in f or "contact" in f) for f in fs): manca.append("prima-dopo")
        if manca:
            incomplete.append({"cartella": d, "manca": manca, "asse": classifica(d)})
    return cartelle, incomplete

def piano(base):
    cartelle, incomplete = scan(base)
    attuale = {a: (s, p) for a, (s, p, g, az) in ASSI.items()}
    proiettato = {a: (s + g, p) for a, (s, p, g, az) in ASSI.items()}
    # priorita': gap asse verso 85 x peso, completamento economico prima (meno pezzi mancanti)
    for t in incomplete:
        s, p, g, az = ASSI[t["asse"]]
        t["priorita"] = round((85 - s) * p / len(t["manca"]), 3)
        t["azione"] = az
    incomplete.sort(key=lambda t: (-t["priorita"], t["cartella"]))
    onde, onda, pesanti = [], [], 0
    for t in incomplete:  # max 4/onda, max 1 pesante (forme/ambienti) per onda
        pesante = t["asse"] in ("forme", "ambienti")
        if len(onda) >= 4 or (pesante and pesanti >= 1):
            onde.append(onda); onda, pesanti = [], 0
        onda.append(t["cartella"]); pesanti += 1 if pesante else 0
    if onda: onde.append(onda)
    return {
        "cartelle_totali": len(cartelle),
        "complete": len(cartelle) - len(incomplete),
        "incomplete": len(incomplete),
        "livello_attuale_misurato": livello(attuale),
        "livello_proiettato_piano": livello(proiettato),
        "obiettivo_minimo": 64,
        "assi": {a: {"attuale": s, "peso": p, "guadagno_piano": g, "proiettato": s + g, "azione": az}
                 for a, (s, p, g, az) in ASSI.items()},
        "prime_20_task": incomplete[:20],
        "onde": len(onde),
        "regole_dure_bloccate": VIETATE,
        "nota": "proiezione da piano, non qualita' misurata: barra sale solo a proof fusa gate Monitor PASS",
    }

if __name__ == "__main__":
    base = os.path.expanduser("~/workspace/your_files")
    p = piano(base)
    p["hash_piano"] = hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()[:16]
    print(json.dumps({k: p[k] for k in ("cartelle_totali", "complete", "incomplete",
          "livello_attuale_misurato", "livello_proiettato_piano", "onde", "hash_piano")}, indent=2))
