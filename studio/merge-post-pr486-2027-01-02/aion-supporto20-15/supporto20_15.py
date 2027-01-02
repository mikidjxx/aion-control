"""Supporto20-15 AION: finire prima e meglio.

Angolo specifico (diverso dai generici scheduler): "finish-line coach".
- percorso critico: parte prima cio' che sblocca piu' lavoro a valle;
- WIP limit: max 1 pesante + 3 leggeri, RAM <= 5200 MB (riserva chat);
- Definition of Done prima di partire (prima/dopo+gate+report+script);
- gate proxy al 5% del costo: il debole si scopre presto, retry solo segmento;
- scope-cut: se la scadenza stringe, si taglia il cosmetico, mai forme/acting;
- regole dure fail-closed: niente carta/spesa, YouTube diretto in pausa,
  EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
Solo stdlib. Nessun sotto-agente.
"""
from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field

RAM_BUDGET_MB = 5200
VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax", "hunyuan", "kaggle pubblicabile")
ASSI_DEBOLI = {"forme": 45, "ambienti": 48, "acting": 52, "suoni_vfx": 55,
               "movimenti": 58, "shader": 62, "colori": 74}
HELPER = {
    "forme": "sculpt topologia pulita + strand veri; mai subdivision su mesh mergiate (OOM)",
    "ambienti": "profondita' 1/Z vera, pubblico/lava/fossato in scena",
    "acting": "shapekey + interno bocca/denti, margini >=24px, scala 1,615",
    "shader": "materiali PBR in scena, dettaglio >=0,040 poi 0,056",
    "movimenti": "IK foot-plant + fisica impulsi, penetrazione suolo 0",
    "suoni_vfx": "VFX in scena su sculpt, audio sync -14 LUFS ogni proof",
    "colori": "LUT 64 strati, via ciano Aion, occhio destro rivale rosso",
    "gpu": "GPUReplace + hero ZeroGPU 231/300 + Flow dentro AION, niente carta",
    "sito": "tasti con feedback immediato + gate click prima del merge",
}
DOD = ("prima/dopo", "gate.json", "report.md", "script motore", "gap onesto dichiarato")


@dataclass
class Task:
    id: str
    campo: str
    minuti: float
    ram_mb: int
    pesante: bool = False
    deps: tuple = ()
    valore: float = 1.0          # guadagno barra animazione atteso
    debole: bool = False         # rischio FAIL al gate finale
    duplicato_di: str = ""


def fingerprint(t: Task) -> str:
    base = t.duplicato_di or t.id.removesuffix("-copia")
    return hashlib.sha256(f"{t.campo}|{base}".encode()).hexdigest()[:12]


def bloccata(t: Task) -> bool:
    testo = (t.id + " " + t.campo).lower()
    return any(v in testo for v in VIETATE)


def percorso_critico(tasks):
    """Lunghezza (minuti) del cammino piu' lungo a valle di ogni task."""
    figli = {t.id: [] for t in tasks}
    for t in tasks:
        for d in t.deps:
            if d in figli:
                figli[d].append(t.id)
    by_id = {t.id: t for t in tasks}
    memo = {}
    def cp(tid):
        if tid not in memo:
            memo[tid] = by_id[tid].minuti + max([cp(f) for f in figli[tid]] or [0])
        return memo[tid]
    return {t.id: cp(t.id) for t in tasks}


def priorita(t: Task, cp: dict) -> float:
    gap = max(0, 85 - ASSI_DEBOLI.get(t.campo, 60)) / 40.0
    return (cp[t.id] / 60.0) * (1 + gap) * t.valore / max(t.minuti, 1)


def help_pack(t: Task) -> dict:
    return {"task": t.id, "helper": HELPER.get(t.campo, "gate proxy presto, retry solo segmento"),
            "dod": list(DOD), "proxy_al_5pct": True,
            "invarianti": "Aion sx 2,6m 1 dente oro; rivale dx 4,2m scala 1,615 solo occhio dx rosso; 1 megalodonte; niente testo"}


def pianifica(tasks):
    """Onde anti-contesa ordinate per percorso critico. Ritorna piano + scarti."""
    visti, uniche, duplicati, vietate = set(), [], 0, 0
    for t in tasks:
        if bloccata(t):
            vietate += 1; continue
        fp = fingerprint(t)
        if t.duplicato_di or fp in visti:
            duplicati += 1; continue
        visti.add(fp); uniche.append(t)
    cp = percorso_critico(uniche)
    fatte, restanti, onde = set(), list(uniche), []
    while restanti:
        pronte = [t for t in restanti if all(d in fatte or d not in {x.id for x in uniche} for d in t.deps)]
        if not pronte:
            pronte = restanti[:1]
        pronte.sort(key=lambda t: -priorita(t, cp))
        onda, ram, pesanti = [], 0, 0
        for t in pronte:
            if len(onda) >= 4: break
            if t.pesante and pesanti >= 1: continue
            if ram + t.ram_mb > RAM_BUDGET_MB and onda: continue
            onda.append(t); ram += t.ram_mb; pesanti += int(t.pesante)
        onde.append({"task": [t.id for t in onda], "ram_mb": ram,
                     "minuti_onda": max(t.minuti for t in onda)})
        for t in onda:
            fatte.add(t.id); restanti.remove(t)
    return {"onde": onde, "pianificate": len(uniche), "duplicati_cache": duplicati,
            "vietate_bloccate": vietate, "makespan_min": round(sum(o["minuti_onda"] for o in onde), 1),
            "ram_max_onda_mb": max(o["ram_mb"] for o in onde),
            "help_pack": [help_pack(t) for t in uniche]}


def scope_cut(tasks, minuti_disponibili):
    """Taglia il cosmetico (colori/post a basso valore), protegge forme/acting/ambienti."""
    protetti = {"forme", "acting", "ambienti"}
    ordinate = sorted(tasks, key=lambda t: (t.campo in protetti, t.valore / max(t.minuti, 1)), reverse=True)
    tenute, totale = [], 0.0
    for t in ordinate:
        if totale + t.minuti <= minuti_disponibili or t.campo in protetti:
            tenute.append(t.id); totale += t.minuti
    return {"tenute": tenute, "tagliate": [t.id for t in tasks if t.id not in tenute],
            "minuti_tenute": round(totale, 1)}


def simula_naive(tasks):
    """Baseline dichiarata: FIFO, niente dedup/blocco/proxy, debole scoperto a fine
    lavoro con redo 60%, contesa: RAM richiesta oltre fisica -> thrash x1,8 sul tempo."""
    lavoro = sum(t.minuti for t in tasks)
    redo = sum(t.minuti * 0.6 for t in tasks if t.debole)
    ram_picco = sum(t.ram_mb for t in tasks[:12])
    # Modello dichiarato: tanti agenti insieme su 4 vCPU -> parallelismo
    # effettivo solo 1,2x per contesa/thrash (load osservato >20 su 4 core).
    makespan = (lavoro + redo) / 1.2
    return {"makespan_min": round(makespan, 1), "ram_picco_mb": ram_picco,
            "redo_min": round(redo, 1), "difetti_sfuggiti": sum(1 for t in tasks if t.debole)}
