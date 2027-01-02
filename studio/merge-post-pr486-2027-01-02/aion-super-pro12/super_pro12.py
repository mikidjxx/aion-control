#!/usr/bin/env python3
"""SuperPro12 AION: super agente pro che aiuta gli altri agenti verso l'obiettivo.

Obiettivo Mirko: livello animazione 55,1/100 -> 70 cartoon 3D credibile ->
85 vicino benchmark -> 100 FILM-3D Mecha Cat -> 120 assurdo automatizzato.
Non crea un'altra proof scollegata: soccorre gli agenti sull'asse debole,
ordina le onde anti-contesa e blocca le regole dure prima dello spawn.
Solo stdlib. Nessuna carta, nessuno spend, nessun merge automatico.
"""
import hashlib, json, re
from dataclasses import dataclass, field

LIVELLO_ORA = 55.1
TRAGUARDI = [(50, "primitive+"), (70, "cartoon 3D credibile"),
             (85, "vicino benchmark"), (100, "FILM-3D Mecha Cat"),
             (120, "assurdo automatizzato")]
# Score Monitor/Supervisori registrati 2027-01-02
ASSI = {"forme": 45, "ambienti": 48, "acting": 52, "suoni_vfx": 55,
        "movimenti": 58, "shader": 62, "colori": 74}
# Priorita' 64 strati (regola Mirko): somma = 64
PESI64 = {"forme": 12, "acting": 12, "dettaglio": 10, "shader": 8,
          "movimenti": 8, "ambienti": 6, "camera": 4, "suoni_vfx": 2, "colori": 2}
RAM_BUDGET_MB = 5200

AIUTI = {
    "forme": ("Sculpt/strand in scena Godot/Blender, topologia pulita; "
              "VIETATA subdivision su mesh mergiate (OOM)"),
    "ambienti": "Profondita' 1/Z vera, pubblico/lava/fossato in scena, 1 megalodonte",
    "acting": "Shapekey + interno bocca/denti, margini >=24px, camera vicina ai picchi",
    "suoni_vfx": "Audio sync -14 LUFS ogni proof, VFX in scena su sculpt non post",
    "movimenti": "Foot IK + easing/spring, frozen 0, scala rivale/Aion 1,615",
    "shader": "Loader 32 materiali in scena, dettaglio >=0,040 poi 0,056",
    "colori": "LUT 64 strati, Aion via ciano, saturazione >=0,30 clipping <=8%",
    "dettaglio": "DettagliGrafica2 + filtri64, gate pixel prima del render pieno",
    "camera": "Un movimento per shot, soggetti 25-60% quadro",
    "gpu": "GPUReplace + ZeroGPU 231/300s + Flow in AION, niente carta",
    "sito": "Tasti con feedback immediato, test click, touch 44px",
}
VIETATE = [r"\bcarta\b", r"youtube\s+diretto", r"everx", r"minimax",
           r"hunyuan", r"kaggle.*pubblic", r"\bspesa\b", r"pagament"]

@dataclass
class Task:
    nome: str
    campo: str
    minuti: float
    ram_mb: int
    pesante: bool = False
    dipendenze: list = field(default_factory=list)

    @property
    def fingerprint(self):
        return hashlib.sha256(f"{self.nome}|{self.campo}".encode()).hexdigest()[:12]

def vietata(t):
    testo = f"{t.nome} {t.campo}".lower()
    return any(re.search(p, testo) for p in VIETATE)

def help_pack(t):
    asse = t.campo if t.campo in AIUTI else "dettaglio"
    return {"task": t.nome, "asse_debole": asse, "aiuto": AIUTI[asse],
            "invarianti": "Aion sx 2,6m 1 dente oro cravatta oro; rivale dx 4,2m "
                          "scala 1,615 solo occhio dx rosso; 1 megalodonte; niente testo",
            "soglie": "sat>=0,30 dettaglio>=0,025->0,056 contrasto>=0,14 frozen 0",
            "budget": f"max 1 pesante, RAM<={RAM_BUDGET_MB}MB, retry solo segmento bocciato max 3"}

def pianifica(tasks):
    """Dedup + regole dure + onde anti-contesa + priorita' 64 strati."""
    visti, duplicati, bloccate, valide = {}, [], [], []
    for t in tasks:
        if vietata(t):
            bloccate.append(t.nome); continue
        if t.fingerprint in visti:
            duplicati.append(t.nome); continue
        visti[t.fingerprint] = t; valide.append(t)
    # priorita': asse debole pesato 64 strati, valore/minuto
    def prio(t):
        debolezza = 100 - ASSI.get(t.campo, 55)
        return -(PESI64.get(t.campo, 4) * debolezza / max(t.minuti, 1))
    valide.sort(key=prio)
    onde, fatte = [], set()
    restanti = list(valide)
    while restanti:
        onda, ram, pesanti = [], 0, 0
        for t in list(restanti):
            if any(d not in fatte for d in t.dipendenze):
                continue
            if t.pesante and pesanti >= 1:
                continue
            if ram + t.ram_mb > RAM_BUDGET_MB or len(onda) >= 4:
                continue
            onda.append(t); ram += t.ram_mb; pesanti += t.pesante
            restanti.remove(t)
        if not onda:  # dipendenza fantasma: sblocca la prima dichiarandolo
            onda = [restanti.pop(0)]
        onde.append(onda); fatte.update(t.nome for t in onda)
    return {"onde": [[t.nome for t in o] for o in onde],
            "duplicati": duplicati, "bloccate": bloccate,
            "help_pack": [help_pack(t) for t in valide],
            "ram_max_onda": max((sum(t.ram_mb for t in o) for o in onde), default=0),
            "pianificate": len(valide)}

def prossimo_traguardo(livello=LIVELLO_ORA):
    for soglia, nome in TRAGUARDI:
        if livello < soglia:
            return soglia, nome
    return TRAGUARDI[-1]
