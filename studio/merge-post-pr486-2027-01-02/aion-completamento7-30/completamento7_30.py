"""Completamento7-30 AION: piano minimo verificabile per portare il livello
animazione da 55.1 ad almeno 64, senza fingere che sia gia' raggiunto.

Regole Mirko codificate fail-closed: niente carta/spesa, YouTube diretto in
pausa, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile,
64 micro-strati di precisione, merge raggruppati ~5 task con approvazione.
"""
from dataclasses import dataclass

ASSI = {  # barra crescita 2027-01-02, pesi somma 64 (regola Mirko)
    "forme":      {"score": 45, "peso": 12, "aiuto": "sculpt teste/mani + strand, mai subdivision su mesh mergiate (OOM)"},
    "ambienti":   {"score": 48, "peso": 10, "aiuto": "profondita' 1/Z vera, arena GLB, pubblico istanziato"},
    "acting":     {"score": 52, "peso": 12, "aiuto": "shapekey faccia/mascella, interno bocca, margini >=24px"},
    "movimenti":  {"score": 58, "peso": 8,  "aiuto": "IK foot-plant slide 0, fisica impulsi, jerk ridotto"},
    "shader":     {"score": 62, "peso": 8,  "aiuto": "PBR/texture in scena su GLB, dettaglio >=0.040 -> 0.056"},
    "suoni_vfx":  {"score": 55, "peso": 6,  "aiuto": "audio sync -14 LUFS, VFX in scena occlusi da depth"},
    "colori":     {"score": 74, "peso": 8,  "aiuto": "palette/LUT 64 strati, Aion via ciano, oro protetto"},
}
TARGET = 64.0
VIETATE = ("carta", "pagamento", "youtube diretto", "everx", "minimax", "hunyuan", "kaggle pubblicabile")

def livello(assi=ASSI):
    return round(sum(a["score"] * a["peso"] for a in assi.values()) / 64, 2)

@dataclass
class Task:
    nome: str; asse: str; guadagno: float; minuti: int; pesante: bool = False; ram_mb: int = 600

def pianifica(tasks, target=TARGET):
    """Greedy per guadagno pesato/minuto sugli assi deboli; onde max 1 pesante,
    RAM <=5200 MB; si ferma appena la proiezione raggiunge il target."""
    visti, vietate, cand = set(), [], []
    for t in tasks:
        if any(v in t.nome.lower() for v in VIETATE): vietate.append(t.nome); continue
        if t.nome in visti: continue
        visti.add(t.nome); cand.append(t)
    cand.sort(key=lambda t: -(t.guadagno * ASSI[t.asse]["peso"] / 64) / t.minuti)
    assi = {k: dict(v) for k, v in ASSI.items()}
    scelte = []
    for t in cand:
        if livello(assi) >= target: break
        assi[t.asse]["score"] = min(95, assi[t.asse]["score"] + t.guadagno)
        scelte.append(t)
    onde, onda, ram, pes = [], [], 0, 0
    for t in scelte:
        if onda and (ram + t.ram_mb > 5200 or (t.pesante and pes >= 1)):
            onde.append(onda); onda, ram, pes = [], 0, 0
        onda.append(t.nome); ram += t.ram_mb; pes += t.pesante
    if onda: onde.append(onda)
    return {"livello_ora": livello(), "livello_proiettato": livello(assi),
            "target": target, "raggiunto_proiezione": livello(assi) >= target,
            "assi_proiettati": {k: v["score"] for k, v in assi.items()},
            "scelte": [t.nome for t in scelte], "onde": onde,
            "vietate_bloccate": vietate, "minuti": sum(t.minuti for t in scelte),
            "gruppi_merge": (len(scelte) + 4) // 5}
