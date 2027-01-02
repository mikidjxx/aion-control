#!/usr/bin/env python3
"""SuperPro4 — super agente pro che aiuta gli altri agenti AION verso l'obiettivo.

Non fa un'altra proof scollegata: fa il coach degli altri agenti.
Prima: help-pack mirato sull'asse debole + invarianti + soglie benchmark.
Durante: onde anti-contesa (max 1 pesante, RAM <= 5200 MB, riserva chat),
         checkpoint/resume, rescue sul segmento bocciato.
Dopo:  retry solo segmento debole (max 3, poi escalation Mirko),
       consegna standard, merge raggruppati ~5 task = 1 approvazione.

Obiettivo: livello animazione 55,1/100 -> 70 cartoon 3D credibile ->
85 vicino benchmark -> 100 FILM-3D Mecha Cat -> 120 assurdo automatizzato.
Solo stdlib. Zero spend, niente carta.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

LIVELLO_ORA = 55.1
TRAGUARDI = [(50, "primitive+"), (70, "cartoon 3D credibile"),
             (85, "vicino benchmark"), (100, "FILM-3D Mecha Cat"),
             (120, "assurdo automatizzato")]
# Assi Monitor/Supervisori (score /100): i blocchi veri sono forme/ambienti/acting.
ASSI = {"forme_sculpt": 45, "ambienti": 48, "acting": 52, "suoni_vfx": 55,
        "movimenti": 58, "shader": 62, "colori": 74}
BENCHMARK = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155,
             "lufs": -14.0, "scala_rivale_aion": 1.615, "margine_px_min": 24}
INVARIANTI = ("Aion sinistra 2,6m, 1 dente oro, cravatta oro gazelle, via ciano; "
              "rivale destra 4,2m scala 1,615, solo occhio destro anatomico "
              "rosso, sinistro cicatrice; arena vulcano O42m, fossato turchese, "
              "esattamente 1 megalodonte; niente testo; 1 movimento camera/shot; "
              "flash max 3/s; audio -14 LUFS; frozen 0.")
# Priorita' 64 strati (regola Mirko): somma = 64.
PESI_64 = {"dettaglio": 14, "acting": 12, "forme": 10, "shader": 8,
           "movimenti": 8, "ambienti": 5, "suoni": 4, "colori": 3}
RAM_BUDGET_MB = 5200          # VM 7,8 GiB, riserva per chat reattiva
MAX_PESANTI_ONDA = 1
MAX_TENTATIVI = 3

# Aiuto concreto per asse debole: helper gia' provato in AION + consiglio.
AIUTI = {
    "forme":    ("Sculpt/DisneyReplica3 ZBrush-like",
                 "sculpt topologia pulita + strand veri in scena; MAI subdivision su mesh mergiate (=OOM)"),
    "acting":   ("Qualita2 + camera vicina",
                 "shapekey + interno bocca/denti, margini >=24px, beat tenuti leggibili"),
    "dettaglio": ("DettagliGrafica2 + filtri64",
                  "micro-dettaglio in scena prima del post; dettaglio >=0,040 poi 0,056"),
    "shader":   ("GraficaSup2 + loader 32 materiali",
                 "materiali in scena Godot/Blender, non solo post; rim fresnel oro/rosso"),
    "ambienti": ("RenderProsp + GraficaSup4",
                 "profondita' 1/Z vera, pubblico/lava/fossato in scena, niente 2.5D piatto"),
    "movimenti": ("Gruppo A movimenti (MediaPipe/IK/easing)",
                  "foot plant, jerk basso, squash-stretch volume conservato, frozen 0"),
    "suoni":    ("pyloudnorm/soundfile (tool Extra1)",
                 "audio sync -14 LUFS su ogni proof, cue sui beat"),
    "colori":   ("GraficaSup5 + LUT AION",
                 "saturazione >=0,30 senza clipping, Aion via ciano"),
    "vfx":      ("EffettiSpeciali + DisneyReplica5 comp",
                 "VFX in scena su sculpt, anelli/beam/braci sincronizzati ai picchi"),
    "camera":   ("RenderProsp camera",
                 "1 movimento/shot, push-in sui picchi, soggetti 25-60% del quadro"),
    "gpu":      ("GPUReplace1-5 + ZeroGPU/Flow",
                 "hero 231/300s ZeroGPU + Flow in AION; volume locale; niente carta"),
    "sito":     ("FixCreaVideo1-3",
                 "tasti con feedback immediato, busy guard, test click prima del merge"),
    "tool":     ("Tool-Check/Search/Install",
                 "tool solo se applicato in scena con gate; merge ogni 3 tool"),
    "librerie": ("LibrerieExp + selezione top256",
                 "ricette valide solo applicate Godot/Blender con gate monitor PASS"),
}
# Memoria fallimenti reali: iniettata solo se pertinente al campo.
FALLIMENTI = {
    "forme": "subdivision mesh mergiate v004 = OOM garantito",
    "ambienti": "doppia scala arena: GLB gia' 0,23333, non riscalare in scena",
    "acting": "occhio rivale: sinistro cicatrice, solo destro rosso",
    "colori": "Aion troppo ciano/teal: correggere verso grigio-blu profondo",
    "gpu": "quota ZeroGPU 0s: niente auto-retry, solo segmento bocciato",
    "sito": "tasto senza feedback sembra morto: disabled+testo subito",
    "tool": "licenza codice != licenza pesi: verificare entrambe",
}
VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax",
           "hunyuan", "kaggle pubblicabile", "modal")


@dataclass
class Task:
    nome: str
    campo: str
    asse_debole: str
    minuti: float
    ram_mb: int
    pesante: bool = False
    tentativi: int = 0
    valore: float = 1.0

    @property
    def fingerprint(self) -> str:
        raw = f"{self.campo}|{self.asse_debole}|{self.nome.strip().lower()}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    @property
    def priorita(self) -> float:
        peso = PESI_64.get(self.asse_debole, 4)
        return self.valore * peso / max(self.minuti, 1.0)


def regola_violata(task: Task) -> str | None:
    testo = f"{task.nome} {task.campo}".lower()
    for v in VIETATE:
        if v in testo:
            return v
    return None


def help_pack(task: Task) -> dict:
    """Brief compatto per l'agente aiutato: invarianti una volta + aiuto mirato."""
    helper, consiglio = AIUTI.get(task.asse_debole,
                                  ("SupportoAvanzato", "gate proxy prima del render pieno"))
    return {
        "task": task.nome, "campo": task.campo, "asse_debole": task.asse_debole,
        "helper": helper, "consiglio": consiglio,
        "avviso_fallimento": FALLIMENTI.get(task.campo) or FALLIMENTI.get(task.asse_debole),
        "invarianti": INVARIANTI, "benchmark": BENCHMARK,
        "budget": {"ram_mb": min(task.ram_mb, RAM_BUDGET_MB),
                   "proxy_gate_costo_pct": 5, "max_tentativi": MAX_TENTATIVI},
        "output": "prima/dopo + gate.json + report.md + script (merge raggruppato)",
        "regole": "niente carta/spesa, YouTube diretto in pausa, EverX evitato, "
                  "merge solo con approvazione Mirko",
    }


def proxy_gate(score_asse: float, soglia: float = 40.0) -> dict:
    """Gate economico presto: il debole si scopre al 5% del costo, non a fine render."""
    return {"pass": score_asse >= soglia, "score": score_asse, "soglia": soglia,
            "azione": "render pieno" if score_asse >= soglia
                      else "rescue mirato asse debole, niente render pieno"}


def pianifica(tasks: list[Task]) -> dict:
    """Dedup + regole dure + onde anti-contesa + help-pack + merge raggruppati."""
    visti: dict[str, Task] = {}
    pianificate, duplicati, bloccate = [], [], []
    for t in tasks:
        if regola_violata(t):
            bloccate.append(t.nome)
            continue
        if t.fingerprint in visti:      # duplicato = cache/helper, mai rifatto
            duplicati.append(t.nome)
            continue
        visti[t.fingerprint] = t
        pianificate.append(t)
    pianificate.sort(key=lambda t: -t.priorita)

    onde: list[list[Task]] = []
    for t in pianificate:
        for onda in onde:
            pesanti = sum(1 for x in onda if x.pesante)
            ram = sum(x.ram_mb for x in onda)
            if (not t.pesante or pesanti < MAX_PESANTI_ONDA) \
                    and ram + t.ram_mb <= RAM_BUDGET_MB and len(onda) < 4:
                onda.append(t)
                break
        else:
            onde.append([t])

    packs = [help_pack(t) for t in pianificate]
    merge = [ [t.nome for t in pianificate[i:i + 5]]
              for i in range(0, len(pianificate), 5) ]
    piano = {
        "livello_animazione": LIVELLO_ORA, "traguardi": TRAGUARDI, "assi": ASSI,
        "pianificate": [t.nome for t in pianificate],
        "duplicati_cache": duplicati, "bloccate_regole": bloccate,
        "onde": [[t.nome for t in o] for o in onde],
        "ram_max_onda_mb": max((sum(x.ram_mb for x in o) for o in onde), default=0),
        "pesanti_max_onda": max((sum(1 for x in o if x.pesante) for o in onde), default=0),
        "help_pack": packs, "pacchetti_merge": merge,
        "approvazioni_mirko": len(merge),
    }
    piano["hash"] = hashlib.sha256(
        json.dumps(piano, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
    return piano


def rescue(task: Task, score_asse: float) -> dict:
    """Soccorso sul solo segmento bocciato; dopo 3 tentativi escalation a Mirko."""
    task.tentativi += 1
    if task.tentativi > MAX_TENTATIVI:
        return {"azione": "escalation Mirko", "tentativi": task.tentativi}
    helper, consiglio = AIUTI.get(task.asse_debole, ("SupportoAvanzato", "scope ridotto"))
    return {"azione": "retry segmento bocciato", "tentativi": task.tentativi,
            "helper": helper, "consiglio": consiglio,
            "costo_pct": 25, "score_prima": score_asse}
