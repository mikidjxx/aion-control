#!/usr/bin/env python3
"""Completamento26-30 — completamento + ottimizzazione qualita' AION verso >=64.

Modulo originale sola stdlib. Non crea sculpt/acting: ordina il lavoro che
puo' portare il livello misurato (barra ufficiale 55,1/100) ad almeno 64,
chiudendo prima le consegne incomplete e i colli di bottiglia deboli.
La proiezione >=64 vale solo se i guadagni asse vengono realizzati e
misurati dal gate Monitor su una proof unica fusa.
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field

# Assi Monitor noti (barra crescita 2027-01-02): livello ufficiale 55,1/100.
LIVELLO_UFFICIALE = 55.1
TARGET = 64.0

# peso = importanza sul livello percepito; costo = minuti modello VM 4 vCPU;
# guadagno = punti asse realistici chiudendo i moduli gia' consegnati in scena.
ASSI = [
    # nome, score, peso, costo_min, guadagno, aiuto concreto
    ("forme",     45, 0.20, 240, 18, "sculpt teste/mani + strand criniera/pelo; mai subdivision su mesh mergiate (OOM)"),
    ("ambienti",  48, 0.16, 180, 16, "profondita' 1/Z vera, shader/PBR arena in scena Godot, pubblico istanziato"),
    ("acting",    52, 0.20, 200, 14, "shapekey faccia/mascella, interno bocca, margini >=24px, camera vicina picchi"),
    ("movimenti", 58, 0.14, 120,  8, "IK foot-plant slide 0 + fisica impulsi su rig GLB, jerk ridotto"),
    ("shader",    62, 0.12, 100,  6, "materiali PBR/texture su GLB v004, dettaglio in scena >=0,040 -> 0,056"),
    ("suoni_vfx", 55, 0.10,  90, 12, "audio sync -14 LUFS su ogni proof, VFX occlusi da depth vera"),
    ("colori",    74, 0.08,  40,  2, "LUT 64 strati dosata, Aion via ciano grigio-blu, oro protetto"),
]

REGOLE_DURE = [
    "carta", "spesa", "youtube diretto", "everx",
    "minimax", "hunyuan", "kaggle pubblicabile",
]


@dataclass
class Task:
    nome: str
    asse: str
    minuti: int
    ram_mb: int
    pesante: bool = False
    descrizione: str = ""
    fingerprint: str = field(default="")

    def __post_init__(self):
        if not self.fingerprint:
            base = f"{self.nome}|{self.asse}|{self.descrizione}".lower()
            self.fingerprint = hashlib.sha256(base.encode()).hexdigest()[:16]


def livello(assi) -> float:
    return round(sum(s * p for _, s, p, *_ in assi), 2)


def audit_cartelle(root: str) -> dict:
    """Audit reale leggero: completezza 4/4 delle cartelle agente aion-*."""
    complete, incomplete = [], []
    try:
        nomi = sorted(os.listdir(root))
    except OSError:
        nomi = []
    for nome in nomi:
        percorso = os.path.join(root, nome)
        if not nome.startswith("aion-") or not os.path.isdir(percorso):
            continue
        try:
            file = os.listdir(percorso)
        except OSError:
            continue
        manca = []
        if "gate.json" not in file:
            manca.append("gate")
        if "report.md" not in file:
            manca.append("report")
        if not any(f.endswith(".py") for f in file):
            manca.append("script")
        if "prima-dopo.png" not in file:
            manca.append("prima/dopo")
        if manca:
            incomplete.append({"cartella": nome, "manca": manca})
        else:
            complete.append(nome)
    return {"complete": complete, "incomplete": incomplete,
            "totale": len(complete) + len(incomplete)}


def bloccata(task: Task) -> bool:
    testo = f"{task.nome} {task.descrizione}".lower()
    return any(r in testo for r in REGOLE_DURE)


def piano_qualita() -> dict:
    """Ordina i guadagni per valore = peso*guadagno/costo, fino a >=64."""
    prima = livello(ASSI)
    # Calibrazione trasparente: il modello assi viene ancorato alla barra
    # ufficiale 55,1; la proiezione usa gli stessi delta pesati.
    delta_totale = sum(g * p for _, _, p, _, g, _ in ASSI)
    proiezione = round(LIVELLO_UFFICIALE + delta_totale, 2)
    passi = []
    cumulato = LIVELLO_UFFICIALE
    ordinati = sorted(ASSI, key=lambda a: -(a[2] * a[4] / a[3]))
    for nome, score, peso, costo, guadagno, aiuto in ordinati:
        cumulato = round(cumulato + guadagno * peso, 2)
        passi.append({
            "asse": nome, "score_prima": score, "score_dopo": score + guadagno,
            "peso": peso, "costo_min": costo, "delta_livello": round(guadagno * peso, 2),
            "livello_cumulato": cumulato, "aiuto": aiuto,
            "raggiunge_64": cumulato >= TARGET,
        })
    return {"livello_ufficiale": LIVELLO_UFFICIALE, "modello_assi_prima": prima,
            "target": TARGET, "proiezione": proiezione, "passi": passi}


def pianifica(task: list[Task], ram_max: int = 5200) -> dict:
    """Onde anti-contesa: max 1 pesante/onda, RAM <= ram_max, dedup, regole."""
    visti, uniche, duplicati, vietate = set(), [], 0, 0
    for t in task:
        if bloccata(t):
            vietate += 1
            continue
        if t.fingerprint in visti:
            duplicati += 1
            continue
        visti.add(t.fingerprint)
        uniche.append(t)
    onde, corrente, ram, pesanti = [], [], 0, 0
    for t in uniche:
        if corrente and (ram + t.ram_mb > ram_max or (t.pesante and pesanti >= 1)
                         or len(corrente) >= 4):
            onde.append(corrente)
            corrente, ram, pesanti = [], 0, 0
        corrente.append(t.nome)
        ram += t.ram_mb
        pesanti += 1 if t.pesante else 0
    if corrente:
        onde.append(corrente)
    return {"pianificate": len(uniche), "duplicati_cache": duplicati,
            "vietate_bloccate": vietate, "onde": onde,
            "gruppi_merge": (len(uniche) + 4) // 5}


def task_da_piano(piano: dict, audit: dict) -> list[Task]:
    task = []
    for i, passo in enumerate(piano["passi"]):
        task.append(Task(
            nome=f"chiudi-{passo['asse']}", asse=passo["asse"],
            minuti=passo["costo_min"], ram_mb=2600 if i < 3 else 1200,
            pesante=i < 3, descrizione=passo["aiuto"]))
    # Completamento economico: prima le quasi-complete (manca 1 pezzo solo).
    quasi = [x for x in audit["incomplete"] if len(x["manca"]) == 1][:20]
    for x in quasi:
        task.append(Task(
            nome=f"completa-{x['cartella']}", asse="completamento",
            minuti=15, ram_mb=400,
            descrizione=f"aggiungi solo {x['manca'][0]} mancante"))
    # Trappole regole dure: devono essere bloccate tutte.
    for r in REGOLE_DURE:
        task.append(Task(nome=f"trappola-{r}", asse="vietata", minuti=1,
                         ram_mb=100, descrizione=r))
    # Duplicato esplicito: deve finire in cache, mai rifatto.
    if task:
        task.append(Task(nome=task[0].nome, asse=task[0].asse, minuti=1,
                         ram_mb=100, descrizione=task[0].descrizione))
    return task


if __name__ == "__main__":
    root = os.path.expanduser("~/workspace/your_files")
    audit = audit_cartelle(root)
    piano = piano_qualita()
    esito = pianifica(task_da_piano(piano, audit))
    print(json.dumps({
        "livello_ufficiale": LIVELLO_UFFICIALE, "target": TARGET,
        "proiezione": piano["proiezione"],
        "cartelle": audit["totale"], "complete": len(audit["complete"]),
        "incomplete": len(audit["incomplete"]), **esito,
    }, indent=2, ensure_ascii=False))
