"""Supporto20-17 AION: finire prima e meglio.

Modulo originale sola stdlib. Non crea un'altra proof scollegata:
supporta le attivita' esistenti con triage, dedup, regole dure,
help-pack sull'asse debole, onde anti-contesa, proxy-gate presto,
definition-of-done e merge raggruppati.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

# Barra crescita Mirko: livello animazione ora -> obiettivo film-3D.
LIVELLO_ORA = 55.1
LIVELLO_FILM3D = 100.0
LIVELLO_ASSURDO = 120.0

# Assi Monitor/Supervisori e pesi priorita' 64 strati (regola Mirko, somma 64).
ASSI = {
    "forme": {"score": 45, "peso": 12, "helper": "Sculpt/Strand",
              "aiuto": "sculpt topologia pulita + strand veri, mai subdivision su mesh mergiate (OOM)"},
    "ambienti": {"score": 48, "peso": 10, "helper": "RenderProsp/ShaderAmbienti",
                 "aiuto": "profondita' 1/Z vera, pubblico/lava/fossato in scena"},
    "acting": {"score": 52, "peso": 12, "helper": "Qualita2/Agente4",
               "aiuto": "shapekey + interno bocca/denti, camera vicina, margini >=24px"},
    "suoni_vfx": {"score": 55, "peso": 6, "helper": "EffettiSpeciali/Particelle",
                  "aiuto": "VFX in scena su sculpt, audio sync -14 LUFS ogni proof"},
    "movimenti": {"score": 58, "peso": 8, "helper": "Fisica/IK GruppoA",
                  "aiuto": "foot IK, fisica contatti, penetrazione suolo 0"},
    "shader": {"score": 62, "peso": 8, "helper": "MaterialiPBR/TexturePBR",
               "aiuto": "materiali in scena, dettaglio >=0.040 poi 0.056"},
    "colori": {"score": 74, "peso": 4, "helper": "DettagliGrafica2/Filtri64",
               "aiuto": "LUT 64 strati compilata, via ciano Aion, occhio destro rivale rosso"},
    "motore": {"score": 60, "peso": 4, "helper": "Governor/GPUReplace",
               "aiuto": "cache hash, dirty-tile, hero ZeroGPU 231/300 + Flow in AION"},
}
assert sum(a["peso"] for a in ASSI.values()) == 64

INVARIANTI = [
    "Aion sinistra 2.6m, 1 dente oro, cravatta oro con gazzelle",
    "rivale destra 4.2m scala 1.615, solo occhio destro anatomico rosso, sinistro cicatrice",
    "arena vulcano, fossato turchese, esattamente 1 megalodonte",
    "niente testo in scena, 1 movimento camera per shot, flash <=3/s",
    "benchmark Mecha Cat: saturazione 0.337, dettaglio 0.0562, contrasto 0.155",
]

# Regole dure fail-closed: mai partire, mai consumare CPU/quota.
VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax", "hunyuan",
           "kaggle pubblicabile", "password in chat")

RAM_BUDGET_MB = 5200  # riserva chat su VM 7.8 GiB
MAX_PESANTI_ONDA = 1
MAX_TASK_ONDA = 4


@dataclass
class Task:
    nome: str
    asse: str
    minuti: float
    ram_mb: int
    pesante: bool = False
    dipendenze: tuple = ()
    tentativi: int = 0

    @property
    def fingerprint(self) -> str:
        raw = f"{self.nome.strip().lower()}|{self.asse}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    @property
    def vietata(self) -> bool:
        n = self.nome.lower()
        return any(v in n for v in VIETATE)

    @property
    def priorita(self) -> float:
        """Valore obiettivo/minuto: colli di bottiglia prima (forme/acting)."""
        a = ASSI[self.asse]
        gap = max(0.0, 85.0 - a["score"])  # soglia monitor semantico
        return round(a["peso"] * gap / max(self.minuti, 1.0), 4)


def help_pack(task: Task) -> dict:
    a = ASSI[task.asse]
    return {
        "task": task.nome,
        "asse_debole": task.asse,
        "score_asse": a["score"],
        "helper": a["helper"],
        "aiuto_concreto": a["aiuto"],
        "invarianti": INVARIANTI,
        "budget": {"minuti": task.minuti, "ram_mb": task.ram_mb,
                   "pesante": task.pesante},
        "proxy_gate": "gate economico al 5% del costo prima del render pieno; "
                      "FAIL torna con asse debole nominato",
        "retry": "solo segmento bocciato, max 3 tentativi poi escalation Mirko",
        "definition_of_done": ["prima/dopo", "gate.json", "report.md", "script motore"],
        "merge": "raggruppato ~5 task = 1 approvazione Mirko",
    }


def pianifica(tasks: list[Task]) -> dict:
    """Triage + onde anti-contesa. Deterministico."""
    bloccate, duplicati, valide = [], [], []
    visti = {}
    for t in tasks:
        if t.vietata:
            bloccate.append(t.nome)
        elif t.fingerprint in visti:
            duplicati.append(t.nome)  # duplicato = cache/helper, mai rifatto
        elif t.tentativi >= 3:
            bloccate.append(t.nome + " (escalation Mirko: 3 tentativi)")
        else:
            visti[t.fingerprint] = t
            valide.append(t)

    # Ordine: priorita' obiettivo decrescente, dipendenze prima dei dipendenti.
    valide.sort(key=lambda t: (-t.priorita, t.nome))
    nomi = {t.nome for t in valide}
    ordinate, fatte = [], set()
    resto = list(valide)
    while resto:
        pronte = [t for t in resto
                  if all(d in fatte or d not in nomi for d in t.dipendenze)]
        if not pronte:  # ciclo: sblocca con la piu' prioritaria, dichiarato
            pronte = resto[:1]
        t = pronte[0]
        ordinate.append(t)
        fatte.add(t.nome)
        resto.remove(t)

    onde, onda, ram_onda, pesanti_onda = [], [], 0, 0
    for t in ordinate:
        if onda and (len(onda) >= MAX_TASK_ONDA
                     or ram_onda + t.ram_mb > RAM_BUDGET_MB
                     or (t.pesante and pesanti_onda >= MAX_PESANTI_ONDA)):
            onde.append(onda)
            onda, ram_onda, pesanti_onda = [], 0, 0
        onda.append(t)
        ram_onda += t.ram_mb
        pesanti_onda += 1 if t.pesante else 0
    if onda:
        onde.append(onda)

    # Modello tempo dichiarato (VM 4 vCPU): onda = max task pesante +
    # leggeri in parallelo limitato; naive tutto-insieme = thrash swap.
    tempo_onde = 0.0
    for onda in onde:
        pesanti = [t.minuti for t in onda if t.pesante]
        leggeri = sorted((t.minuti for t in onda if not t.pesante), reverse=True)
        tempo_onde += max(pesanti + [0]) + (leggeri[0] if leggeri else 0) * 0.5
    cpu_totale = sum(t.minuti for t in ordinate)
    ram_naive = sum(t.ram_mb for t in tasks)
    thrash = 3.5 if ram_naive > 7800 else 1.0
    tempo_naive = cpu_totale / 4 * thrash + sum(t.minuti for t in tasks
                                                if t.vietata) * 0.2

    piano = {
        "livello_animazione": LIVELLO_ORA,
        "obiettivo_film3d": LIVELLO_FILM3D,
        "task_totali": len(tasks),
        "pianificate": len(ordinate),
        "duplicati_cache": len(duplicati),
        "bloccate_regole": len(bloccate),
        "onde": len(onde),
        "ram_max_onda_mb": max((sum(t.ram_mb for t in o) for o in onde), default=0),
        "ram_naive_mb": ram_naive,
        "max_pesanti_onda": max((sum(1 for t in o if t.pesante) for o in onde), default=0),
        "tempo_modello_min": round(tempo_onde, 1),
        "tempo_naive_modello_min": round(tempo_naive, 1),
        "speedup_modello": round(tempo_naive / tempo_onde, 2) if tempo_onde else 0,
        "gruppi_merge": (len(ordinate) + 4) // 5,
        "help_pack": [help_pack(t) for t in ordinate],
        "onde_nomi": [[t.nome for t in o] for o in onde],
        "bloccate": bloccate,
        "duplicati": duplicati,
    }
    piano["hash"] = hashlib.sha256(
        json.dumps(piano["onde_nomi"], sort_keys=True).encode()).hexdigest()[:16]
    return piano
