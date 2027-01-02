"""Completamento28-30 AION: chiude consegne incomplete e ottimizza verso qualita' >=64/100.

Modulo originale sola stdlib. Non crea sculpt/acting: ordina il completamento
(pezzo mancante prima di lavoro nuovo), applica priorita' 64 strati (regola
Mirko), onde anti-contesa (max 1 job pesante, RAM <=5200 MB), dedup e regole
dure fail-closed. La qualita' sale solo con proof fusa e gate Monitor reale.
"""
import hashlib, json, os

ASSI = {  # livello barra crescita 55,1/100 (Monitor, 2027-01-02)
    "forme": 45, "ambienti": 48, "acting": 52, "movimenti": 58,
    "shader": 62, "colori": 74, "suoni_vfx": 55,
}
# Target minimo per superare 64 di media assi con margine (cartoon 3D credibile = 70)
TARGET = {"forme": 63, "ambienti": 64, "acting": 67, "movimenti": 66,
          "shader": 68, "colori": 76, "suoni_vfx": 65}
PESI64 = {"forme": 14, "ambienti": 12, "acting": 13, "movimenti": 8,
          "shader": 7, "colori": 4, "suoni_vfx": 6}  # somma 64
assert sum(PESI64.values()) == 64

VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax",
           "hunyuan", "kaggle pubblicabile")

def media_assi(assi):
    return round(sum(assi.values()) / len(assi), 2)

def audit_cartelle(root):
    """Conta complete/quasi/incomplete tra le cartelle agente aion-*."""
    out = {"totali": 0, "complete": 0, "quasi": 0, "incomplete": 0,
           "manca": {"gate": 0, "report": 0, "script": 0, "prima_dopo": 0},
           "quasi_nomi": []}
    if not os.path.isdir(root):
        return out
    for nome in sorted(os.listdir(root)):
        p = os.path.join(root, nome)
        if not nome.startswith("aion-") or not os.path.isdir(p):
            continue
        try:
            files = os.listdir(p)
        except OSError:
            continue
        out["totali"] += 1
        ha = {
            "gate": any(f == "gate.json" or f.endswith("-gate.json") for f in files),
            "report": any(f == "report.md" or f.endswith("-report.md") for f in files),
            "script": any(f.endswith((".py", ".mjs", ".js")) for f in files),
            "prima_dopo": any("prima-dopo" in f and f.endswith(".png") for f in files),
        }
        n = sum(ha.values())
        for k, v in ha.items():
            if not v:
                out["manca"][k] += 1
        if n == 4:
            out["complete"] += 1
        elif n == 3:
            out["quasi"] += 1
            out["quasi_nomi"].append(nome)
        else:
            out["incomplete"] += 1
    return out

def piano_completamento(audit):
    """Task ordinate: chiusura quasi-finite, poi colli di bottiglia verso >=64."""
    task = []
    for nome in audit["quasi_nomi"][:40]:
        task.append({"task": f"chiudi {nome} (solo pezzo mancante)",
                     "asse": "completamento", "minuti": 6, "ram_mb": 300,
                     "pesante": False, "valore": 90})
    aiuti = {
        "forme": "sculpt teste/mani + strand, mai subdivision su mesh mergiate (OOM)",
        "ambienti": "profondita' 1/Z vera, pubblico/lava in scena Godot",
        "acting": "shapekey + interno bocca, margini >=24px, camera vicina picchi",
        "movimenti": "IK foot-plant slide 0 + fisica impulsi su rig GLB",
        "shader": "materiali PBR in scena, dettaglio >=0,040 poi 0,056",
        "colori": "palette/LUT 64 strati, Aion via ciano",
        "suoni_vfx": "audio sync -14 LUFS + VFX in scena, frozen 0",
    }
    for asse, cur in ASSI.items():
        gap = TARGET[asse] - cur
        if gap > 0:
            task.append({"task": f"{asse} {cur}->{TARGET[asse]}: {aiuti[asse]}",
                         "asse": asse, "minuti": 45 + gap * 4,
                         "ram_mb": 2600 if asse in ("forme", "ambienti") else 1200,
                         "pesante": asse in ("forme", "ambienti"),
                         "valore": round(PESI64[asse] * gap / max(1, gap), 1) + gap})
    task.append({"task": "fusione proof unica + gate Monitor + barra aggiornata",
                 "asse": "fusione", "minuti": 60, "ram_mb": 3200,
                 "pesante": True, "valore": 120})
    # dedup fingerprint + regole dure
    viste, pulite, bloccate = set(), [], 0
    for t in task:
        if any(v in t["task"].lower() for v in VIETATE):
            bloccate += 1; continue
        fp = hashlib.sha256(t["task"].encode()).hexdigest()[:12]
        if fp in viste:
            continue
        viste.add(fp); pulite.append(t)
    pulite.sort(key=lambda t: -t["valore"] / max(1, t["minuti"] / 30))
    # onde anti-contesa: max 1 pesante, max 4 task, RAM <=5200
    onde, onda, ram, pesanti = [], [], 0, 0
    for t in pulite:
        if onda and (len(onda) >= 4 or ram + t["ram_mb"] > 5200
                     or (t["pesante"] and pesanti >= 1)):
            onde.append(onda); onda, ram, pesanti = [], 0, 0
        onda.append(t); ram += t["ram_mb"]; pesanti += int(t["pesante"])
    if onda:
        onde.append(onda)
    return {"task": pulite, "onde": onde, "bloccate": bloccate,
            "ram_max_onda": max((sum(t["ram_mb"] for t in o) for o in onde), default=0),
            "pesanti_max_onda": max((sum(t["pesante"] for t in o) for o in onde), default=0)}

if __name__ == "__main__":
    root = os.path.expanduser("~/workspace/your_files")
    a = audit_cartelle(root)
    p = piano_completamento(a)
    print(json.dumps({"audit": {k: v for k, v in a.items() if k != "quasi_nomi"},
                      "media_attuale": media_assi(ASSI),
                      "media_target": media_assi(TARGET),
                      "task": len(p["task"]), "onde": len(p["onde"]),
                      "ram_max_onda": p["ram_max_onda"]}, indent=1))
