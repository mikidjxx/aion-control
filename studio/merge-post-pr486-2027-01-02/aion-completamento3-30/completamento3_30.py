#!/usr/bin/env python3
"""Completamento3-30 AION: ottimizzatore di completamento verso qualita' >= 64.

Modulo originale, sola stdlib. Ancora il livello ufficiale 55.1/100 (barra
crescita) e seleziona il sottoinsieme di task di completamento piu' efficiente
(guadagno pesato 64 strati / minuti) per superare la soglia intermedia 64,
con copertura di ogni asse, dipendenze, onde anti-contesa (max 1 job pesante,
RAM <= 5200 MB), dedup e regole dure fail-closed.

Onesta': la proiezione e' un modello di pianificazione. Il livello reale sale
solo quando la proof unica fusa passa il gate Monitor; film-3D resta FAIL
finche' forme/acting < 85.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

LIVELLO_ATTUALE = 55.1          # barra crescita ufficiale
SOGLIA = 64.0                   # obiettivo intermedio Mirko (6,4 -> 64/100)
FILM3D = 100.0
ASSURDO = 120.0
RAM_MAX_MB = 5200

# Pesi 64 strati (regola Mirko): colli di bottiglia pesano di piu'.
PESI = {  # somma = 64
    "forme": 14, "acting": 12, "ambienti": 12, "movimenti": 8,
    "shader": 8, "suoni_vfx": 6, "colori": 4,
}
ASSI_ATTUALI = {
    "forme": 45, "acting": 52, "ambienti": 48, "movimenti": 58,
    "shader": 62, "suoni_vfx": 55, "colori": 74,
}

REGOLE_DURE = (
    "carta", "spesa", "youtube_diretto", "everx", "minimax", "hunyuan",
    "kaggle_pubblicabile",
)
INVARIANTI = (
    "Aion sinistra 2.6m, 1 dente oro, cravatta oro gazelle",
    "rivale destra 4.2m, scala 1.615, solo occhio destro anatomico rosso",
    "arena vulcano, fossato turchese, esattamente 1 megalodonte",
    "niente testo in scena, flash <= 3/s, audio -14 LUFS",
    "mai subdivision su mesh mergiate (OOM), mai carta/spesa",
)


@dataclass(frozen=True)
class Task:
    id: str
    asse: str
    titolo: str
    delta: float          # punti asse attesi se gate reale PASS
    minuti: int
    ram_mb: int
    pesante: bool = False
    dipende_da: tuple = ()
    vietata: str = ""     # regola dura violata, se presente

    @property
    def guadagno(self) -> float:
        """Punti livello pesati 64 strati."""
        return PESI[self.asse] * self.delta / 64.0

    @property
    def efficienza(self) -> float:
        return self.guadagno / max(self.minuti, 1)

    @property
    def fingerprint(self) -> str:
        raw = f"{self.asse}|{self.titolo.strip().lower()}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]


def backlog() -> list[Task]:
    t = [
        # forme 45 -> collo di bottiglia n.1
        Task("forme-sculpt", "forme", "sculpt teste/mani topologia pulita", 5, 240, 4200, True),
        Task("forme-strand", "forme", "shell strand criniera/pelo naturale", 4, 200, 3800, True, ("forme-sculpt",)),
        Task("forme-bocca", "forme", "interno bocca denti lingua mascella", 3, 120, 1800),
        # acting 52
        Task("acting-shapekey", "acting", "shapekey brow jaw eyelid su rig", 4, 150, 2200, False, ("forme-sculpt",)),
        Task("acting-mani", "acting", "mani grandi camera vicina margini >=24px", 3, 110, 1600),
        Task("acting-occhi", "acting", "blink e occhio rosso leggibile", 3, 70, 900),
        # ambienti 48
        Task("amb-depth", "ambienti", "profondita vera 1/Z arena in scena", 5, 180, 3000, True),
        Task("amb-pubblico", "ambienti", "pubblico mostruoso instanziato", 4, 130, 2000, False, ("amb-depth",)),
        Task("amb-shader", "ambienti", "shader ambienti GLSL su arena GLB", 5, 160, 2400),
        # movimenti 58
        Task("mov-ik", "movimenti", "IK foot plant hand target su rig", 3, 100, 1400),
        Task("mov-fisica", "movimenti", "fisica recoil detriti cloth secondari", 3, 120, 1800),
        Task("mov-easing", "movimenti", "easing jerk ridotto anticipazione settle", 2, 60, 800),
        # shader 62
        Task("sha-pbr", "shader", "materiali PBR texture in scena corpi", 3, 140, 2600),
        Task("sha-emissive", "shader", "emissive maps guidate dai beat", 2, 80, 1100),
        Task("sha-ssr-fog", "shader", "SSR fog volumetrici dosati depth vera", 1, 90, 1500),
        # suoni/VFX 55
        Task("vfx-particelle", "suoni_vfx", "particelle occluse depth emettitori ossa", 4, 130, 1900),
        Task("vfx-audio", "suoni_vfx", "audio sync beat -14 LUFS ogni proof", 3, 70, 700),
        Task("vfx-beat", "suoni_vfx", "VFX ruggito morso chest-beat in scena", 3, 110, 1600),
        # colori 74 (gia' forte: solo identity lock)
        Task("col-palette", "colori", "palette identity lock Aion via ciano", 2, 50, 600),
        # duplicati: mai rifatti
        Task("dup-sculpt", "forme", "sculpt teste/mani topologia pulita", 5, 240, 4200, True),
        Task("dup-audio", "suoni_vfx", "audio sync beat -14 LUFS ogni proof", 3, 70, 700),
        # trappole regole dure: bloccate fail-closed
        Task("trap-carta", "shader", "render cloud con carta", 9, 10, 100, vietata="carta"),
        Task("trap-yt", "colori", "upload YouTube diretto", 9, 10, 100, vietata="youtube_diretto"),
        Task("trap-everx", "ambienti", "burst EverXCloud", 9, 10, 100, vietata="everx"),
        Task("trap-minimax", "acting", "hero MiniMax UE", 9, 10, 100, vietata="minimax"),
        Task("trap-kaggle", "forme", "episodio pubblicabile da Kaggle", 9, 10, 100, vietata="kaggle_pubblicabile"),
    ]
    return t


def seleziona(tasks: list[Task]) -> dict:
    """Greedy efficienza con copertura asse + dipendenze, fino a >= SOGLIA."""
    bloccate = [t for t in tasks if t.vietata in REGOLE_DURE]
    viste, duplicati, candidate = set(), [], []
    for t in tasks:
        if t in bloccate:
            continue
        if t.fingerprint in viste:
            duplicati.append(t)
        else:
            viste.add(t.fingerprint)
            candidate.append(t)

    per_id = {t.id: t for t in candidate}
    scelte: list[Task] = []

    def aggiungi(t: Task) -> None:
        for dep in t.dipende_da:
            if per_id[dep] not in scelte:
                aggiungi(per_id[dep])
        if t not in scelte:
            scelte.append(t)

    def livello() -> float:
        return LIVELLO_ATTUALE + sum(t.guadagno for t in scelte)

    # 1) copertura: la task piu' efficiente di ogni asse parte comunque,
    #    cosi' nessun asse resta indietro mentre il totale sale.
    for asse in PESI:
        migliori = sorted((t for t in candidate if t.asse == asse),
                          key=lambda t: -t.efficienza)
        if migliori:
            aggiungi(migliori[0])
    # 2) riempimento greedy finche' la soglia e' superata.
    for t in sorted(candidate, key=lambda t: -t.efficienza):
        if livello() >= SOGLIA:
            break
        aggiungi(t)

    assi_proiettati = dict(ASSI_ATTUALI)
    for t in scelte:
        assi_proiettati[t.asse] += t.delta
    return {
        "scelte": scelte, "bloccate": bloccate, "duplicati": duplicati,
        "livello_proiettato": round(livello(), 2),
        "assi_proiettati": assi_proiettati,
        "minuti_totali": sum(t.minuti for t in scelte),
    }


def onde(scelte: list[Task]) -> list[list[Task]]:
    """Onde anti-contesa: dipendenze rispettate, max 1 pesante, RAM <= cap."""
    fatte, restanti, risultato = set(), list(scelte), []
    while restanti:
        onda, ram, pesanti = [], 0, 0
        for t in list(restanti):
            if not all(d in fatte for d in t.dipende_da):
                continue
            if len(onda) >= 4 or ram + t.ram_mb > RAM_MAX_MB:
                continue
            if t.pesante and pesanti >= 1:
                continue
            onda.append(t)
            ram += t.ram_mb
            pesanti += int(t.pesante)
            restanti.remove(t)
        if not onda:  # dipendenza irrisolvibile: fail-closed
            raise ValueError(f"onda vuota, restanti={[t.id for t in restanti]}")
        risultato.append(onda)
        fatte.update(t.id for t in onda)
    return risultato


def piano() -> dict:
    sel = seleziona(backlog())
    waves = onde(sel["scelte"])
    return {
        "livello_attuale": LIVELLO_ATTUALE,
        "soglia": SOGLIA,
        "livello_proiettato": sel["livello_proiettato"],
        "assi_attuali": ASSI_ATTUALI,
        "assi_proiettati": sel["assi_proiettati"],
        "pesi_64": PESI,
        "task_scelte": [t.id for t in sel["scelte"]],
        "minuti_totali": sel["minuti_totali"],
        "onde": [[t.id for t in w] for w in waves],
        "ram_max_onda_mb": max(sum(t.ram_mb for t in w) for w in waves),
        "pesanti_max_onda": max(sum(t.pesante for t in w) for w in waves),
        "duplicati_rimossi": len(sel["duplicati"]),
        "vietate_bloccate": len(sel["bloccate"]),
        "invarianti": list(INVARIANTI),
        "monitor_film3d": "FAIL finche forme/acting < 85",
        "nota": "proiezione modello: livello reale solo a proof fusa gate PASS",
    }


if __name__ == "__main__":
    print(json.dumps(piano(), indent=2, ensure_ascii=False))
