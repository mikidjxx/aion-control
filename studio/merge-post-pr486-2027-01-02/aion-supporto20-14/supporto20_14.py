"""Supporto20-14 AION: finire prima e meglio.

Acceleratore di fine corsa per le attivita' degli altri agenti:
- percorso critico verso l'obiettivo (livello animazione 55,1 -> 100 film-3D)
- limite WIP anti-contesa: max 1 job pesante per onda, RAM <= 5200 MB
- gate proxy presto: il debole si scopre al 5% del costo, non a render finito
- help-pack per asse debole + Definition of Done unica per la consegna
- dedup fingerprint, regole dure fail-closed, merge raggruppati ~5 task

Solo stdlib. Nessun sotto-agente, zero spend, niente carta.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field

RAM_BUDGET_MB = 5200
MAX_TASK_ONDA = 4
LIVELLO_ORA = 55.1
LIVELLO_TARGET = 100.0

# Assi barra crescita: score ora. I colli di bottiglia valgono di piu'.
ASSI = {
    "forme": 45, "ambienti": 48, "acting": 52, "suoni_vfx": 55,
    "movimenti": 58, "shader": 62, "colori": 74,
}
# Pesi somma 64 (regola Mirko: 64 strati di precisione).
PESI64 = {"forme": 14, "acting": 12, "ambienti": 10, "shader": 8,
          "movimenti": 8, "suoni_vfx": 4, "colori": 3, "motore": 5}
assert sum(PESI64.values()) == 64

HELPER = {
    "forme": ("Sculpt/Strand", "sculpt topologia pulita + strand veri; mai subdivision su mesh mergiate (=OOM)"),
    "ambienti": ("RenderProsp", "profondita' 1/Z vera, pubblico/lava/fossato in scena, non plate piatta"),
    "acting": ("Qualita2/Agente4", "shapekey + interno bocca/denti, camera vicina, margini >=24px"),
    "suoni_vfx": ("EffettiSpeciali", "VFX in scena su sculpt, audio sync -14 LUFS a ogni proof"),
    "movimenti": ("Fisica/IK", "foot-plant IK slide 0, catene Verlet criniera/cravatta, recoil a molla"),
    "shader": ("MaterialiPBR", "32 materiali in scena, dettaglio >=0,040 poi 0,056, niente post cosmetico"),
    "colori": ("DettagliGrafica2", "LUT 64 strati compilata, via ciano Aion, clipping <=8%"),
    "motore": ("Governor/AION Core", "cache hash, dirty-tile, gate proxy, hero ZeroGPU 231/300 + Flow in AION"),
    "sito": ("FixCreaVideo", "tasti con feedback immediato, test click, touch 48px, font campi 16px"),
    "tool": ("ToolInstall", "tool solo se applicato in scena con gate; merge ogni 3 tool"),
}

VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax",
           "hunyuan", "kaggle pubblicabile", "pagamento")

DOD = ("prima/dopo visibile", "gate JSON misurato", "report con gap onesto",
       "script/modulo riproducibile", "invarianti arena rispettate")


@dataclass
class Task:
    nome: str
    campo: str
    minuti: float
    ram_mb: int
    pesante: bool = False
    dipende_da: tuple = ()
    asse: str = "motore"

    @property
    def fingerprint(self) -> str:
        base = re.sub(r"[^a-z0-9]+", " ", self.nome.lower()).strip()
        return hashlib.sha256(f"{self.campo}|{base}".encode()).hexdigest()[:16]

    @property
    def valore(self) -> float:
        """Valore obiettivo per minuto: gap asse pesato 64 / costo."""
        gap = max(0.0, 85.0 - ASSI.get(self.asse, 60))
        return (gap * PESI64.get(self.asse, 5)) / max(1.0, self.minuti)


def _vietata(t: Task) -> bool:
    testo = f"{t.nome} {t.campo}".lower()
    return any(v in testo for v in VIETATE)


def help_pack(t: Task) -> dict:
    helper, consiglio = HELPER.get(t.campo, HELPER["motore"])
    return {
        "task": t.nome, "campo": t.campo, "helper": helper,
        "consiglio": consiglio,
        "invarianti": "Aion sx 2,6m 1 dente oro cravatta oro; rivale dx 4,2m "
                      "scala 1,615 solo occhio destro anatomico rosso; "
                      "1 megalodonte; niente testo in scena",
        "soglie": "benchmark Mecha Cat: saturazione 0,337 dettaglio 0,0562 "
                  "contrasto 0,155; gate proxy al 5% del costo",
        "definition_of_done": list(DOD),
        "budget": {"ram_mb": t.ram_mb, "minuti": t.minuti, "pesante": t.pesante},
        "regole": "niente carta/spesa, YouTube diretto in pausa, EverX evitato, "
                  "MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile",
    }


def pianifica(tasks: list[Task]) -> dict:
    """Onde anti-contesa sul percorso critico. Deterministico."""
    visti, uniche, duplicati, bloccate = {}, [], 0, 0
    for t in tasks:
        if _vietata(t):
            bloccate += 1
            continue
        if t.fingerprint in visti:
            duplicati += 1  # il duplicato diventa helper/cache, mai rifatto
            continue
        visti[t.fingerprint] = t
        uniche.append(t)

    per_nome = {t.nome: t for t in uniche}
    restanti = sorted(uniche, key=lambda t: (-t.valore, t.nome))
    fatte, onde = set(), []
    while restanti:
        onda, ram, pesanti = [], 0, 0
        for t in list(restanti):
            if len(onda) >= MAX_TASK_ONDA:
                break
            if any(d in per_nome and d not in fatte for d in t.dipende_da):
                continue
            if t.pesante and pesanti >= 1:
                continue
            if ram + t.ram_mb > RAM_BUDGET_MB:
                continue
            onda.append(t)
            ram += t.ram_mb
            pesanti += int(t.pesante)
            restanti.remove(t)
        if not onda:  # dipendenza fantasma: sblocca il primo per valore
            onda = [restanti.pop(0)]
            ram = onda[0].ram_mb
        onde.append({"task": [t.nome for t in onda], "ram_mb": ram,
                     "pesanti": sum(int(t.pesante) for t in onda),
                     "minuti_onda": round(max(t.minuti for t in onda), 1)})
        fatte.update(t.nome for t in onda)

    pianificate = [t for onda in onde for t in uniche if t.nome in onda["task"]]
    piano = {
        "livello": {"ora": LIVELLO_ORA, "target": LIVELLO_TARGET},
        "pianificate": len(pianificate), "duplicati_cache": duplicati,
        "bloccate_regole": bloccate, "onde": onde,
        "ram_max_onda_mb": max((o["ram_mb"] for o in onde), default=0),
        "pesanti_max_onda": max((o["pesanti"] for o in onde), default=0),
        "help_pack": [help_pack(t) for t in pianificate],
        "gruppi_merge": (len(pianificate) + 4) // 5,
        "tempo_modello_min": round(sum(o["minuti_onda"] for o in onde), 1),
    }
    piano["hash"] = hashlib.sha256(
        json.dumps(piano, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()[:16]
    return piano
