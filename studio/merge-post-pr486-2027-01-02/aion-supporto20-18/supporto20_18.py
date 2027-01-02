"""Supporto20-18 AION: finire prima e meglio.

Modulo originale sola stdlib. Aiuta le attivita' esistenti invece di duplicarle:
- percorso critico DAG: parte prima cio' che sblocca il resto;
- onde anti-contesa: max 1 job pesante, max 4 task, RAM <= 5.200 MB;
- help-pack per asse debole (helper nominato + consiglio concreto AION);
- dedup per fingerprint (duplicato = cache/helper, mai rifatto);
- regole dure fail-closed (niente carta/spesa, YouTube diretto in pausa,
  EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile);
- gate proxy presto: il debole si scopre al 5% del costo, retry solo
  segmento bocciato max 3 poi escalation Mirko;
- merge raggruppati ~5 task = 1 approvazione.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field

RAM_BUDGET_MB = 5200
MAX_PESANTI_ONDA = 1
MAX_TASK_ONDA = 4

# Priorita' 64 strati (regola Mirko): somma 64.
PESI64 = {
    "forme": 12, "acting": 12, "ambienti": 10, "dettaglio": 10,
    "shader": 6, "movimenti": 6, "suoni": 4, "colori": 4,
}
assert sum(PESI64.values()) == 64

# Livello animazione barra crescita: 55,1/100 -> 100 FILM-3D (120 assurdo).
ASSI = {"forme": 45, "ambienti": 48, "acting": 52, "suoni": 55,
        "movimenti": 58, "shader": 62, "colori": 74, "dettaglio": 60}

HELPER = {
    "forme": ("Grafica3D1/DisneyReplica3",
              "sculpt topologia pulita + strand veri in scena; mai subdivision su mesh mergiate (=OOM)"),
    "acting": ("Qualita2/Agente4",
               "shapekey + interno bocca/denti, camera vicina, margini >=24px, scala 1,615"),
    "ambienti": ("RenderProsp/ShaderAmbienti",
                 "profondita' 1/Z vera, pubblico/lava/fossato in scena, 1 megalodonte"),
    "dettaglio": ("DettagliGrafica2/filtri64",
                  "dettaglio in scena >=0,040 poi 0,056, 64 micro-strati compilati LUT"),
    "shader": ("GraficaSup2/MaterialiPBR",
               "32 materiali PBR in scena Godot/Blender, non solo post"),
    "movimenti": ("GruppoA/FisicaMovimenti",
                  "foot IK + easing/spring, penetrazione suolo 0, jerk basso"),
    "suoni": ("pyloudnorm/EffettiSpeciali",
              "audio sync -14 LUFS su ogni proof, cue sui beat"),
    "colori": ("DettagliGrafica2",
               "LUT via ciano: Aion grigio-blu, oro protetto, occhio destro rivale rosso"),
}

VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax",
           "hunyuan", "kaggle pubblicabile", "pagamento")

INVARIANTI = ("Aion sinistra 2,6m 1 dente oro cravatta oro; rivale destra 4,2m "
              "scala 1,615 solo occhio destro anatomico rosso, sinistro cicatrice; "
              "arena vulcano, fossato turchese, esattamente 1 megalodonte; niente testo")


@dataclass
class Task:
    id: str
    titolo: str
    campo: str
    minuti: float
    ram_mb: int
    pesante: bool = False
    deps: list = field(default_factory=list)
    debole: bool = False

    @property
    def fingerprint(self) -> str:
        t = unicodedata.normalize("NFKD", self.titolo.lower())
        t = re.sub(r"[^a-z0-9]+", " ", t).strip()
        return hashlib.sha256(f"{self.campo}|{t}".encode()).hexdigest()[:16]


def vietata(task: Task) -> bool:
    testo = f"{task.titolo} {task.campo}".lower()
    return any(v in testo for v in VIETATE)


def help_pack(task: Task) -> dict:
    helper, consiglio = HELPER.get(task.campo, HELPER["dettaglio"])
    return {
        "task": task.id, "campo": task.campo, "helper": helper,
        "consiglio": consiglio, "invarianti": INVARIANTI,
        "benchmark": "Mecha Cat sat 0,337 dettaglio 0,0562 contrasto 0,155",
        "gate_proxy": "proxy al 5% del costo; FAIL -> retry solo segmento, max 3, poi Mirko",
        "budget": f"RAM onda <={RAM_BUDGET_MB} MB, max {MAX_PESANTI_ONDA} pesante",
    }


def percorso_critico(tasks: list[Task]) -> dict:
    """Lunghezza (minuti) del cammino piu' lungo a valle di ogni task."""
    per_id = {t.id: t for t in tasks}
    figli = {t.id: [] for t in tasks}
    for t in tasks:
        for d in t.deps:
            if d in figli:
                figli[d].append(t.id)
    memo = {}

    def cp(tid: str) -> float:
        if tid not in memo:
            memo[tid] = per_id[tid].minuti + max(
                (cp(f) for f in figli[tid]), default=0.0)
        return memo[tid]

    return {t.id: cp(t.id) for t in tasks}


def pianifica(tasks: list[Task]) -> dict:
    bloccate, viste, duplicati, valide = [], {}, [], []
    for t in tasks:
        if vietata(t):
            bloccate.append(t.id)
        elif t.fingerprint in viste:
            duplicati.append(t.id)  # diventa cache/helper, non lavoro rifatto
        else:
            viste[t.fingerprint] = t.id
            valide.append(t)

    cp = percorso_critico(valide)

    def priorita(t: Task) -> float:
        gap = max(0, 85 - ASSI.get(t.campo, 60))
        return cp[t.id] + PESI64.get(t.campo, 4) * gap / 10.0

    # Help-pack: task debole soccorsa costa -25% (mai redo intero).
    minuti_eff = {t.id: t.minuti * (0.75 if t.debole else 1.0) for t in valide}
    per_id = {t.id: t for t in valide}
    fatte, onde = set(), []
    restanti = list(valide)
    while restanti:
        pronte = [t for t in restanti
                  if all(d in fatte or d not in per_id for d in t.deps)]
        if not pronte:  # ciclo dipendenze: sblocca la piu' critica
            pronte = [max(restanti, key=priorita)]
        pronte.sort(key=priorita, reverse=True)
        onda, ram, pesanti = [], 0, 0
        for t in pronte:
            if len(onda) >= MAX_TASK_ONDA:
                break
            if t.pesante and pesanti >= MAX_PESANTI_ONDA:
                continue
            if ram + t.ram_mb > RAM_BUDGET_MB and onda:
                continue
            onda.append(t)
            ram += t.ram_mb
            pesanti += int(t.pesante)
        onde.append({
            "task": [t.id for t in onda],
            "ram_mb": ram,
            "pesanti": pesanti,
            "minuti": round(max(minuti_eff[t.id] for t in onda), 1),
        })
        fatte.update(t.id for t in onda)
        restanti = [t for t in restanti if t.id not in fatte]

    makespan = round(sum(o["minuti"] for o in onde), 1)
    naive = round(sum(t.minuti for t in valide), 1)  # seriale FIFO senza aiuto
    piano = {
        "pianificate": len(valide),
        "duplicati_cache": duplicati,
        "bloccate_regole": bloccate,
        "onde": onde,
        "ram_max_onda_mb": max((o["ram_mb"] for o in onde), default=0),
        "pesanti_max_onda": max((o["pesanti"] for o in onde), default=0),
        "makespan_min": makespan,
        "naive_seriale_min": naive,
        "speedup_modello": round(naive / makespan, 2) if makespan else 0,
        "help_pack": [help_pack(t) for t in valide],
        "gruppi_merge": (len(valide) + 4) // 5,
        "livello_animazione": "55,1/100 -> 100 FILM-3D (120 assurdo)",
    }
    piano["hash"] = hashlib.sha256(
        json.dumps(piano, sort_keys=True).encode()).hexdigest()[:16]
    return piano
