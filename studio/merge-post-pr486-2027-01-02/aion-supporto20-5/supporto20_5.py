"""Supporto20-5 AION: aiuta le attivita a finire prima e meglio.

Modulo originale, sola stdlib. Non crea qualita visiva da solo: ordina il
lavoro sul percorso critico, elimina duplicati, blocca regole dure, assegna
un helper concreto sull'asse debole e limita la contesa CPU/RAM.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass

# Barra Mirko: livello animazione 55,1/100, film-3D=100, assurdo=120.
ASSI = {
    "forme": 45,
    "ambienti": 48,
    "acting": 52,
    "suoni_vfx": 55,
    "movimenti": 58,
    "shader": 62,
    "colori": 74,
}
# Regola Mirko: precisione/priorita in 64 strati, somma esattamente 64.
PESI_64 = {
    "forme": 14,
    "acting": 12,
    "ambienti": 10,
    "shader": 8,
    "movimenti": 8,
    "suoni_vfx": 7,
    "colori": 5,
}

HELPER = {
    "forme": "Sculpt/strand in scena; mai subdivision su mesh mergiate (OOM)",
    "ambienti": "Profondita 1/Z vera, pubblico/lava/fossato in scena",
    "acting": "Shapekey + interno bocca/denti, margini >=24px, camera vicina",
    "suoni_vfx": "VFX in scena su sculpt, audio sync -14 LUFS ogni proof",
    "movimenti": "IK/fisica: piedi ancorati, penetrazione suolo zero",
    "shader": "Materiali PBR in scena, dettaglio >=0,040 poi 0,056",
    "colori": "LUT 64 strati compilata, via ciano Aion, clipping <=8%",
}

VIETATE = ("carta", "youtube diretto", "everx", "minimax", "hunyuan", "kaggle pubblicabile")
INVARIANTI = (
    "Aion sinistra 2,6m, 1 dente oro, cravatta oro; rivale destra 4,2m, "
    "scala 1,615, solo occhio destro anatomico rosso; 1 megalodonte; niente testo"
)


@dataclass(frozen=True)
class Task:
    nome: str
    asse: str
    minuti: float
    ram_mb: int
    pesante: bool = False
    dipendenze: tuple[str, ...] = ()
    tentativi: int = 0

    @property
    def fingerprint(self) -> str:
        raw = f"{self.nome.strip().lower()}|{self.asse}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    @property
    def valore(self) -> float:
        """Guadagno atteso verso 85, pesato 64, per minuto CPU."""
        gap = max(0, 85 - ASSI[self.asse])
        return round(gap * PESI_64[self.asse] / max(self.minuti, 1.0), 4)


def help_pack(task: Task) -> dict:
    return {
        "task": task.nome,
        "asse_debole": task.asse,
        "score_asse": ASSI[task.asse],
        "helper": HELPER[task.asse],
        "invarianti": INVARIANTI,
        "gate": "proxy presto; FAIL torna con asse debole, retry solo segmento bocciato",
        "budget": {"minuti": task.minuti, "ram_mb": task.ram_mb, "pesante": task.pesante},
    }


def pianifica(tasks: list[Task], ram_budget_mb: int = 5200) -> dict:
    """Piano deterministico a onde: max 1 pesante, RAM limitata, dipendenze ok."""
    assert sum(PESI_64.values()) == 64
    viste: dict[str, Task] = {}
    duplicati, bloccate, escalation = [], [], []
    candidate: list[Task] = []
    for task in tasks:
        testo = task.nome.lower()
        if any(v in testo for v in VIETATE):
            bloccate.append(task.nome)
        elif task.tentativi >= 3:
            escalation.append(task.nome)
        elif task.fingerprint in viste:
            duplicati.append(task.nome)  # duplicato = cache/helper, mai rifatto
        else:
            viste[task.fingerprint] = task
            candidate.append(task)

    # Percorso critico prima: valore obiettivo/minuto decrescente.
    candidate.sort(key=lambda t: (-t.valore, t.nome))
    nomi = {t.nome for t in candidate}
    fatte: set[str] = set()
    onde: list[list[Task]] = []
    restanti = candidate[:]
    while restanti:
        onda: list[Task] = []
        ram = 0
        pesanti = 0
        for task in restanti:
            deps = [d for d in task.dipendenze if d in nomi]
            if any(d not in fatte for d in deps):
                continue
            if task.pesante and pesanti >= 1:
                continue
            if ram + task.ram_mb > ram_budget_mb:
                continue
            if len(onda) >= 4:
                continue
            onda.append(task)
            ram += task.ram_mb
            pesanti += int(task.pesante)
        if not onda:  # dipendenza impossibile: sblocca il migliore, dichiarato
            onda = [restanti[0]]
        onde.append(onda)
        fatte.update(t.nome for t in onda)
        restanti = [t for t in restanti if t not in onda]

    # Modello dichiarato VM 4 vCPU/7,8GiB: naive tutto insieme = thrash swap.
    minuti_naive = sum(t.minuti for t in candidate) * 3.4
    minuti_piano = sum(max(t.minuti for t in onda) for onda in onde)
    piano = {
        "livello_animazione": 55.1,
        "obiettivo_film3d": 100,
        "pianificate": len(candidate),
        "duplicati_cache": len(duplicati),
        "bloccate_regole": len(bloccate),
        "escalation_mirko": escalation,
        "onde": [[t.nome for t in onda] for onda in onde],
        "ram_max_onda_mb": max(sum(t.ram_mb for t in onda) for onda in onde),
        "ram_naive_mb": sum(t.ram_mb for t in candidate),
        "max_pesanti_onda": max(sum(t.pesante for t in onda) for onda in onde),
        "minuti_modello_naive": round(minuti_naive, 1),
        "minuti_modello_piano": round(minuti_piano, 1),
        "speedup_modello": round(minuti_naive / minuti_piano, 2),
        "help_pack": [help_pack(t) for t in candidate],
        "approvazioni_merge": (len(candidate) + 4) // 5,
    }
    piano["hash_piano"] = hashlib.sha256(
        json.dumps(piano["onde"], sort_keys=True).encode()
    ).hexdigest()[:16]
    return piano


def backlog_prova() -> list[Task]:
    campi = [
        ("sculpt teste mani", "forme", True),
        ("strand criniera pelo", "forme", True),
        ("arena profondita pubblico", "ambienti", True),
        ("acting morso ruggito", "acting", True),
        ("vfx particelle audio", "suoni_vfx", False),
        ("ik fisica contatti", "movimenti", False),
        ("pbr texture shader", "shader", False),
        ("colori lut64 post", "colori", False),
        ("fog ssr volumetriche", "ambienti", False),
        ("cloth procedural emissive", "forme", False),
    ]
    tasks: list[Task] = []
    for giro in range(7):
        for nome, asse, pesante in campi:
            deps = ()
            if giro and nome.startswith("acting"):
                deps = (f"sculpt teste mani #{giro-1}",)
            tasks.append(Task(
                nome=f"{nome} #{giro}", asse=asse,
                minuti=18 + giro * 3 + (14 if pesante else 0),
                ram_mb=2600 if pesante else 650,
                pesante=pesante, dipendenze=deps,
            ))
    # 8 duplicati esatti, 5 trappole vietate, 1 debole oltre tentativi.
    tasks += tasks[:8]
    tasks += [
        Task("pagare con carta gpu", "shader", 5, 100),
        Task("youtube diretto upload", "colori", 5, 100),
        Task("everx candidatura", "shader", 5, 100),
        Task("minimax hero", "acting", 5, 100),
        Task("kaggle pubblicabile episodio", "forme", 5, 100),
        Task("proof debole cronica", "forme", 30, 900, tentativi=3),
    ]
    return tasks


if __name__ == "__main__":
    print(json.dumps(pianifica(backlog_prova()), indent=2, ensure_ascii=False))
