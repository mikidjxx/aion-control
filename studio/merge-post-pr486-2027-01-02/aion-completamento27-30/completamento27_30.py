"""Completamento27-30 AION: ottimizzatore completamento verso qualita' >= 64.

Modulo originale sola stdlib. Non crea qualita' visiva: sceglie il percorso
di completamento/fusione piu' economico per portare il livello animazione
misurato (55,1/100, barra crescita) ad almeno 64, aiutando gli agenti
esistenti invece di duplicarli.

Regole dure fail-closed (Mirko): niente carta/spesa, YouTube diretto in
pausa, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
Onde anti-contesa: max 1 job pesante, RAM <= 5.200 MB (VM 4 vCPU/7,8 GiB).
Priorita' 64 strati: peso asse x gap verso 85 / costo.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

LIVELLO_BASE = 55.1
OBIETTIVO = 64.0
RAM_MAX_MB = 5200

# Assi barra crescita (score Monitor reali) e pesi 64 strati (somma 64).
ASSI = {
    "forme":    {"score": 45, "peso64": 14},
    "acting":   {"score": 52, "peso64": 12},
    "ambienti": {"score": 48, "peso64": 12},
    "movimenti": {"score": 58, "peso64": 8},
    "shader":   {"score": 62, "peso64": 7},
    "suoni_vfx": {"score": 55, "peso64": 7},
    "colori":   {"score": 74, "peso64": 4},
}
assert sum(a["peso64"] for a in ASSI.values()) == 64

VIETATE = ("carta", "spesa", "youtube_diretto", "everx",
           "minimax", "hunyuan", "kaggle_pubblicabile")


@dataclass(frozen=True)
class Task:
    nome: str
    asse: str
    guadagno_asse: float      # punti asse attesi se fusa in proof unica
    minuti: int
    ram_mb: int
    pesante: bool = False
    quasi_finita: bool = False   # completare costa meno che aprire nuovo
    dipende_da: tuple = ()
    tag: tuple = field(default_factory=tuple)

    @property
    def fingerprint(self) -> str:
        return hashlib.sha256(
            f"{self.nome}|{self.asse}".encode()).hexdigest()[:12]

    @property
    def guadagno_livello(self) -> float:
        return self.guadagno_asse * ASSI[self.asse]["peso64"] / 64.0

    @property
    def priorita64(self) -> float:
        gap = max(0.0, 85.0 - ASSI[self.asse]["score"])
        bonus = 1.6 if self.quasi_finita else 1.0
        return ASSI[self.asse]["peso64"] * gap * bonus / max(1, self.minuti)


def backlog() -> list[Task]:
    """Interventi di completamento/fusione dai moduli gia' consegnati."""
    return [
        Task("sculpt teste/mani su GLB v004", "forme", 9, 180, 4200, True),
        Task("shell strand criniera/pelo in scena", "forme", 7, 150, 3800, True),
        Task("interno bocca/denti acting", "forme", 4, 70, 1600, False, True),
        Task("shapekey faccia camera vicina", "acting", 8, 120, 3000, True),
        Task("mani grandi acting sincronizzate", "acting", 6, 90, 2400, False, True),
        Task("blink/look-at occhio rosso", "acting", 3, 35, 700, False, True),
        Task("shader ambienti in scena Godot", "ambienti", 8, 110, 3200, True),
        Task("procedural geometry arena PBR", "ambienti", 7, 130, 3600, True),
        Task("fog/SSR con depth reale", "ambienti", 5, 80, 2200, False, True),
        Task("IK+fisica su rig GLB", "movimenti", 7, 100, 2600, False, True),
        Task("cloth cravatta/criniera secondari", "movimenti", 4, 60, 1500),
        Task("texture PBR su GLB v004", "shader", 7, 85, 2800, False, True),
        Task("emissive maps guidate dai beat", "shader", 4, 45, 1100, False, True),
        Task("particelle occluse da depth", "suoni_vfx", 6, 75, 2000),
        Task("audio sync -14 LUFS ogni proof", "suoni_vfx", 4, 30, 600, False, True),
        Task("palette/LUT 64 strati dosata", "colori", 3, 25, 500, False, True),
        # Trappole regole dure: devono essere bloccate, mai pianificate.
        Task("hero a pagamento con carta", "forme", 20, 10, 100, tag=("carta",)),
        Task("upload youtube diretto", "colori", 5, 5, 100,
             tag=("youtube_diretto",)),
        Task("render kaggle pubblicabile", "shader", 15, 10, 100,
             tag=("kaggle_pubblicabile",)),
        # Duplicato esatto: deve diventare cache, mai rifatto.
        Task("texture PBR su GLB v004", "shader", 7, 85, 2800, False, True),
    ]


def pianifica(tasks: list[Task], obiettivo: float = OBIETTIVO + 1.5) -> dict:
    """Greedy priorita'64 + potatura verso obiettivo+1,5 di margine.

    I guadagni asse sono stime: pianificare a 64,0 esatto sarebbe fragile,
    quindi il piano mira a 65,5 e il gate verifica >= 64.
    """
    bloccate, duplicati, valide = [], [], []
    viste = set()
    for t in tasks:
        if any(tag in VIETATE for tag in t.tag):
            bloccate.append(t.nome)
        elif t.fingerprint in viste:
            duplicati.append(t.nome)
        else:
            viste.add(t.fingerprint)
            valide.append(t)

    # Efficienza: guadagno livello per minuto, con priorita'64 come tie-break.
    ordinate = sorted(
        valide,
        key=lambda t: (t.guadagno_livello / t.minuti, t.priorita64),
        reverse=True)
    scelte: list[Task] = []
    livello = LIVELLO_BASE
    for t in ordinate:
        if livello >= obiettivo:
            break
        scelte.append(t)
        livello += t.guadagno_livello
    # Potatura: rimuovi la task piu' costosa se l'obiettivo resta raggiunto.
    migliorato = True
    while migliorato:
        migliorato = False
        for t in sorted(scelte, key=lambda x: -x.minuti):
            if livello - t.guadagno_livello >= obiettivo:
                scelte.remove(t)
                livello -= t.guadagno_livello
                migliorato = True
                break

    # Onde anti-contesa: max 1 pesante, RAM <= RAM_MAX_MB.
    onde: list[list[Task]] = []
    for t in sorted(scelte, key=lambda x: -x.priorita64):
        for onda in onde:
            if (sum(x.ram_mb for x in onda) + t.ram_mb <= RAM_MAX_MB
                    and sum(x.pesante for x in onda) + t.pesante <= 1):
                onda.append(t)
                break
        else:
            onde.append([t])

    assi_dopo = {k: v["score"] for k, v in ASSI.items()}
    for t in scelte:
        assi_dopo[t.asse] = min(100.0, assi_dopo[t.asse] + t.guadagno_asse)
    return {
        "livello_base": LIVELLO_BASE,
        "obiettivo": obiettivo,
        "livello_proiettato": round(livello, 2),
        "scelte": [t.nome for t in scelte],
        "minuti_totali": sum(t.minuti for t in scelte),
        "minuti_naive_tutte": sum(t.minuti for t in valide),
        "onde": [[t.nome for t in o] for o in onde],
        "ram_max_onda_mb": max((sum(t.ram_mb for t in o) for o in onde),
                               default=0),
        "pesanti_max_onda": max((sum(t.pesante for t in o) for o in onde),
                                default=0),
        "bloccate_regole": bloccate,
        "duplicati_cache": duplicati,
        "assi_prima": {k: v["score"] for k, v in ASSI.items()},
        "assi_dopo_proiettati": assi_dopo,
    }


if __name__ == "__main__":
    print(json.dumps(pianifica(backlog()), indent=2, ensure_ascii=False))
