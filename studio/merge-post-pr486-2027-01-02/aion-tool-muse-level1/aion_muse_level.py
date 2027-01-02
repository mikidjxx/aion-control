#!/usr/bin/env python3
"""
AION Muse-Level Toolkit — strumenti originali dentro AION per arrivare a una
tecnologia di livello Muse (orchestrazione agentica), senza copiare codice
proprietario e senza dipendenze esterne (solo stdlib).

Cosa inserisce nel motore, come moduli veri e riusabili:
  1. ToolRegistry   — registro strumenti con schema, costo, permessi, regole dure
  2. Planner        — scomposizione obiettivo -> DAG task con dipendenze/priorita' 64
  3. Memory         — memoria persistente fatti+decisioni, richiamo per pertinenza
  4. ContextPack    — compressione contesto: invarianti una volta + delta mirato
  5. Verifier       — gate proxy + gate finale fail-closed, asse debole nominato
  6. Scheduler      — admission control anti-contesa (max 1 pesante, budget RAM)
  7. Executor       — esecuzione con dedup hash, cache, retry solo segmento bocciato
  8. DecisionLog    — registro decisioni append-only con catena hash verificabile
  9. Checkpoint     — stato atomico: se la chat si blocca si riparte senza rifare
 10. MergePlanner   — merge raggruppati ~5 task = 1 approvazione Mirko

Onesta': e' il sistema nervoso agentico deterministico. Non e' un LLM e non
crea sculpt/acting: decide, ricorda, pianifica, verifica e decongestiona.
Un cervello LLM gratuito (Groq/OpenRouter) puo' proporre task, ma l'autorita'
finale resta a gate + regole dure qui dentro.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from dataclasses import dataclass, field, asdict

# ---------------------------------------------------------------- invarianti
INVARIANTI = {
    "aion": "sinistra 2.6m, testa squalo grigio-blu (via ciano), criniera oro, "
            "1 dente oro, smoking nero/navy bordi oro, cravatta oro gazzelle",
    "rivale": "destra 4.2m gorilla originale, scala 1.615, occhio sinistro "
              "anatomico cicatrice chiusa, solo occhio destro rosso",
    "arena": "vulcano larga scura assurda, isola vuota, fossato turchese, "
             "esattamente 1 megalodonte, pubblico mostruoso, lava",
    "camera": "1 movimento semplice per shot, soggetti grandi, margini >=24px",
    "audio": "sync beat, loudness -14 LUFS, niente voci ORBIT per ora",
    "testo": "niente testo/cartelli nelle immagini, flash <=3/s",
}
BENCHMARK = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155,
             "soglia_dettaglio_monitor": 0.025, "lufs": -14.0}
LIVELLO_ANIMAZIONE = 55.1  # barra crescita: obiettivo film-3D 100, assurdo 120

# priorita' 64 strati (regola Mirko): somma = 64
PRIORITA_64 = {"dettaglio": 14, "acting": 12, "forme": 10, "shader": 8,
               "movimenti": 8, "ambienti": 5, "suoni": 4, "colori": 3}
assert sum(PRIORITA_64.values()) == 64

REGOLE_DURE = [
    (r"\bcarta\b|pagamento|spesa|abbonamento", "niente carta/spesa"),
    (r"youtube.*dirett|upload.*youtube", "YouTube diretto in pausa"),
    (r"everx", "EverX evitato per decisione Mirko"),
    (r"minimax|hunyuan", "MiniMax/Hunyuan vietati UE"),
    (r"kaggle.*pubblic", "Kaggle mai pubblicabile (solo interno)"),
    (r"multi.?account|bypass.*quota", "niente trucchi quota/multi-account"),
]

HELPER_ASSE = {
    "dettaglio": "DettagliGrafica2 + filtri64 micro-strati",
    "acting": "Qualita2 shapekey + camera vicina picchi",
    "forme": "sculpt topologia pulita + strand veri (mai subdivision mesh mergiate)",
    "shader": "loader 32 materiali in scena Godot/Blender",
    "movimenti": "foot IK + easing/spring + jerk check",
    "ambienti": "prospettiva 1/Z vera + pubblico/lava in scena",
    "suoni": "pyloudnorm -14 LUFS + cue sync",
    "colori": "LUT AION 64 strati, via ciano Aion",
    "gpu": "GPUReplace + ZeroGPU 231/300 + Flow dentro AION",
    "sito": "tasti con feedback immediato + test click",
}


def _hash(obj) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(raw).hexdigest()[:16]


def viola_regole(testo: str) -> str | None:
    t = testo.lower()
    for pattern, motivo in REGOLE_DURE:
        if re.search(pattern, t):
            return motivo
    return None


# ------------------------------------------------------------------- strumenti
@dataclass
class Tool:
    nome: str
    campo: str
    descrizione: str
    cpu_min: float
    ram_mb: int
    pesante: bool = False
    permessi: tuple = ("leggi", "scrivi_workspace")

    def valida_chiamata(self, argomenti: dict) -> tuple[bool, str]:
        if not isinstance(argomenti, dict):
            return False, "argomenti non dict"
        motivo = viola_regole(json.dumps(argomenti, ensure_ascii=False))
        if motivo:
            return False, f"regola dura: {motivo}"
        return True, "ok"


class ToolRegistry:
    """Registro strumenti livello-Muse: schema, costo, permessi, fail-closed."""

    def __init__(self):
        self.tools: dict[str, Tool] = {}

    def registra(self, tool: Tool) -> None:
        if tool.nome in self.tools:
            raise ValueError(f"tool duplicato: {tool.nome}")
        self.tools[tool.nome] = tool

    def chiama(self, nome: str, argomenti: dict) -> tuple[bool, str]:
        tool = self.tools.get(nome)
        if tool is None:
            return False, f"tool sconosciuto: {nome}"
        return tool.valida_chiamata(argomenti)

    def catalogo(self) -> list[dict]:
        return [asdict(t) for t in sorted(self.tools.values(), key=lambda x: x.nome)]


def registry_aion() -> ToolRegistry:
    r = ToolRegistry()
    for nome, campo, desc, cpu, ram, pesante in [
        ("pianifica", "gestione", "obiettivo -> DAG task dipendenze/priorita64", 0.2, 60, False),
        ("memoria_richiama", "gestione", "richiamo fatti pertinenti da memoria AION", 0.1, 80, False),
        ("contesto_comprimi", "gestione", "brief compatto invarianti una volta + delta", 0.1, 60, False),
        ("gate_proxy", "qualita", "gate economico al 5% costo, asse debole nominato", 0.3, 120, False),
        ("gate_finale", "qualita", "gate pixel+semantico fail-closed benchmark Mecha Cat", 0.5, 200, False),
        ("render_proxy", "grafica", "render proxy bassa risoluzione per validare shot", 4.0, 900, True),
        ("render_hero", "grafica", "render hero sculpt/strand una corsia sola", 18.0, 2600, True),
        ("grade_lut64", "colori", "64 micro-strati compilati LUT precisione Mirko", 1.2, 400, False),
        ("audio_check", "suoni", "loudness -14 LUFS + sync cue", 0.4, 150, False),
        ("dedup_cache", "gestione", "dedup hash + cache plate/pose/materiali", 0.1, 100, False),
        ("scheduler_onde", "gestione", "onde anti-contesa max1 pesante budget RAM", 0.1, 60, False),
        ("checkpoint", "gestione", "stato atomico resume senza rifare lavoro", 0.1, 60, False),
        ("merge_raggruppa", "gestione", "pacchetti merge ~5 task 1 approvazione Mirko", 0.1, 60, False),
        ("hero_quota", "gpu", "router quota ZeroGPU/Flow fail-closed niente carta", 0.2, 80, False),
    ]:
        r.registra(Tool(nome, campo, desc, cpu, ram, pesante))
    return r


# ----------------------------------------------------------------------- task
@dataclass
class Task:
    id: str
    campo: str
    titolo: str
    asse: str = "dettaglio"
    cpu_min: float = 10.0
    ram_mb: int = 600
    pesante: bool = False
    qualita: float = 60.0          # score atteso 0..100 prima dell'aiuto
    dipendenze: tuple = ()
    tentativi: int = 0

    @property
    def fingerprint(self) -> str:
        return _hash({"campo": self.campo, "titolo": self.titolo.strip().lower(),
                      "asse": self.asse})

    @property
    def priorita(self) -> float:
        peso = PRIORITA_64.get(self.asse, 4)
        return peso * max(self.qualita, 1) / max(self.cpu_min, 0.1)


class Planner:
    """Scompone un obiettivo in DAG: prima gate proxy, poi lavoro, poi gate finale."""

    TEMPLATE = [
        ("forme", "sculpt teste/mani topologia pulita", "forme", True, 55),
        ("acting", "shapekey faccia + interno bocca/denti", "acting", True, 52),
        ("shader", "materiali 32 in scena + rim/SSS", "shader", False, 62),
        ("ambienti", "arena profondita 1/Z pubblico lava fossato", "ambienti", False, 48),
        ("movimenti", "rig IK peso contatto jerk basso", "movimenti", False, 58),
        ("colori", "grade LUT64 via ciano saturazione benchmark", "colori", False, 74),
        ("suoni", "cue sync loudness -14 LUFS", "suoni", False, 55),
        ("dettaglio", "micro-dettaglio superficie dettaglio >=0.040", "dettaglio", False, 50),
    ]

    def pianifica(self, obiettivo: str) -> list[Task]:
        motivo = viola_regole(obiettivo)
        if motivo:
            raise ValueError(f"obiettivo vietato: {motivo}")
        tasks, prev = [], None
        for i, (campo, titolo, asse, pesante, q) in enumerate(self.TEMPLATE):
            tid = f"shot-{i+1}-{campo}"
            tasks.append(Task(tid, campo, f"{titolo} [{obiettivo}]", asse,
                              cpu_min=16.0 if pesante else 8.0,
                              ram_mb=2400 if pesante else 700,
                              pesante=pesante, qualita=float(q),
                              dipendenze=(prev,) if prev else ()))
            prev = tid
        return tasks


# --------------------------------------------------------------------- memoria
class Memory:
    """Memoria persistente: fatti richiamabili + decisioni con catena hash."""

    def __init__(self, path: str | None = None):
        self.path = path
        self.fatti: list[dict] = []
        self.decisioni: list[dict] = []
        if path and os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            self.fatti, self.decisioni = data["fatti"], data["decisioni"]

    def ricorda(self, fatto: str, campo: str = "generale") -> None:
        self.fatti.append({"fatto": fatto, "campo": campo, "id": _hash(fatto)})

    def richiama(self, query: str, k: int = 3) -> list[str]:
        parole = set(re.findall(r"[a-zà-ù0-9]+", query.lower()))
        scored = []
        for f in self.fatti:
            overlap = len(parole & set(re.findall(r"[a-zà-ù0-9]+", f["fatto"].lower())))
            if overlap:
                scored.append((overlap, f["fatto"]))
        return [t for _, t in sorted(scored, reverse=True)[:k]]

    def decidi(self, decisione: str) -> str:
        prev = self.decisioni[-1]["hash"] if self.decisioni else "GENESI"
        entry = {"decisione": decisione, "prev": prev}
        entry["hash"] = _hash(entry)
        self.decisioni.append(entry)
        return entry["hash"]

    def verifica_catena(self) -> bool:
        prev = "GENESI"
        for e in self.decisioni:
            if e["prev"] != prev or e["hash"] != _hash(
                    {"decisione": e["decisione"], "prev": e["prev"]}):
                return False
            prev = e["hash"]
        return True

    def salva(self) -> None:
        if not self.path:
            return
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(self.path) or ".")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump({"fatti": self.fatti, "decisioni": self.decisioni},
                      fh, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)  # atomico: mai stato mezzo scritto


# -------------------------------------------------------------------- contesto
def brief_completo(task: Task) -> str:
    inv = "\n".join(f"- {k}: {v}" for k, v in INVARIANTI.items())
    return (f"CONTESTO AION COMPLETO\n{inv}\nBenchmark: {BENCHMARK}\n"
            f"Regole: niente carta, YouTube diretto pausa, EverX evitato, "
            f"MiniMax/Hunyuan vietati, Kaggle mai pubblicabile.\n"
            f"TASK {task.id} [{task.campo}/{task.asse}]: {task.titolo}\n"
            f"Helper asse debole: {HELPER_ASSE.get(task.asse, '-')}\n"
            f"Consegna: prima/dopo + gate + report + script, merge raggruppato.")


def brief_compatto(tasks: list[Task]) -> str:
    """Invarianti una volta sola + delta per task: stesso contenuto, meno contesto."""
    inv = "; ".join(f"{k}={v}" for k, v in INVARIANTI.items())
    testa = (f"AION invarianti: {inv}. Benchmark {BENCHMARK}. "
             f"Regole dure: niente carta/YouTube diretto/EverX/MiniMax/Hunyuan/Kaggle-pubblicabile. "
             f"Consegna prima/dopo+gate+report+script.\n")
    righe = [f"- {t.id} [{t.campo}/{t.asse}] {t.titolo} | helper: "
             f"{HELPER_ASSE.get(t.asse, '-')}" for t in tasks]
    return testa + "\n".join(righe)


# -------------------------------------------------------------------- verifier
@dataclass
class EsitoGate:
    passato: bool
    asse_debole: str | None
    dettaglio: str


def gate_proxy(task: Task, soglia: float = 45.0) -> EsitoGate:
    """Gate economico prima del render pieno: il debole si scopre al 5% del costo."""
    if task.qualita < soglia:
        return EsitoGate(False, task.asse,
                         f"qualita attesa {task.qualita:.0f} < {soglia:.0f}: "
                         f"helper {HELPER_ASSE.get(task.asse, '-')}")
    return EsitoGate(True, None, "proxy ok")


def gate_pixel(metriche: dict) -> EsitoGate:
    """Gate pixel fail-closed contro benchmark Mecha Cat (soglie monitor)."""
    if metriche["dettaglio"] < BENCHMARK["soglia_dettaglio_monitor"]:
        return EsitoGate(False, "dettaglio",
                         f"dettaglio {metriche['dettaglio']:.4f} < soglia monitor "
                         f"{BENCHMARK['soglia_dettaglio_monitor']}")
    if metriche["saturazione"] < 0.30:
        return EsitoGate(False, "colori", f"saturazione {metriche['saturazione']:.3f} < 0.30")
    if metriche["contrasto"] < 0.14:
        return EsitoGate(False, "shader", f"contrasto {metriche['contrasto']:.3f} < 0.14")
    return EsitoGate(True, None, "pixel PASS (semantico film-3D da giudicare a parte)")


# ------------------------------------------------------------------- scheduler
def pianifica_onde(tasks: list[Task], budget_ram: int = 5200,
                   max_leggeri: int = 3) -> list[list[Task]]:
    """Onde anti-contesa: max 1 pesante, RAM entro budget, dipendenze rispettate."""
    rimanenti = {t.id: t for t in tasks}
    fatte: set[str] = set()
    onde: list[list[Task]] = []
    while rimanenti:
        pronti = [t for t in rimanenti.values()
                  if all(d in fatte or d not in {x.id for x in tasks}
                         for d in t.dipendenze)]
        if not pronti:  # dipendenza fantasma: sblocca il piu' prioritario, dichiarandolo
            pronti = [max(rimanenti.values(), key=lambda t: t.priorita)]
        pronti.sort(key=lambda t: -t.priorita)
        onda, ram, pesanti, leggeri = [], 0, 0, 0
        for t in pronti:
            if t.pesante and pesanti >= 1:
                continue
            if not t.pesante and leggeri >= max_leggeri:
                continue
            if ram + t.ram_mb > budget_ram and onda:
                continue
            onda.append(t)
            ram += t.ram_mb
            pesanti += int(t.pesante)
            leggeri += int(not t.pesante)
        for t in onda:
            fatte.add(t.id)
            del rimanenti[t.id]
        onde.append(onda)
    return onde


# -------------------------------------------------------------------- executor
@dataclass
class Risultato:
    pianificate: int = 0
    duplicati_rimossi: int = 0
    bloccate_regole: int = 0
    fermate_proxy: int = 0
    soccorse_helper: int = 0
    completate: int = 0
    onde: int = 0
    ram_picco_mb: int = 0
    cpu_min: float = 0.0
    gruppi_merge: int = 0
    piano_hash: str = ""


def esegui(tasks: list[Task], memoria: Memory | None = None,
           budget_ram: int = 5200) -> Risultato:
    """Pipeline completa: regole -> dedup -> proxy/helper -> onde -> merge gruppi."""
    res = Risultato()
    visti: dict[str, Task] = {}
    valide: list[Task] = []
    for t in tasks:
        if viola_regole(t.titolo):
            res.bloccate_regole += 1
            continue
        if t.fingerprint in visti:      # duplicato = cache/helper, mai rifatto
            res.duplicati_rimossi += 1
            continue
        visti[t.fingerprint] = t
        valide.append(t)

    pronte: list[Task] = []
    for t in valide:
        esito = gate_proxy(t)
        if not esito.passato:
            t.tentativi += 1
            if t.tentativi > 3:          # escalation Mirko, non loop infinito
                res.fermate_proxy += 1
                continue
            t.qualita = min(100.0, t.qualita + 18.0)   # helper asse debole
            t.cpu_min *= 0.85                          # rescue mirato, non redo
            res.soccorse_helper += 1
            if not gate_proxy(t).passato:
                res.fermate_proxy += 1
                continue
        pronte.append(t)

    onde = pianifica_onde(pronte, budget_ram=budget_ram)
    res.onde = len(onde)
    res.pianificate = len(pronte)
    res.completate = sum(len(o) for o in onde)
    res.ram_picco_mb = max((sum(t.ram_mb for t in o) for o in onde), default=0)
    # tempo modello: onda = max cpu dei task in parallelo (processor sharing dichiarato)
    res.cpu_min = round(sum(max(t.cpu_min for t in o) for o in onde), 1)
    res.gruppi_merge = -(-res.completate // 5)         # ~5 task = 1 approvazione
    res.piano_hash = _hash([[t.id for t in o] for o in onde])
    if memoria is not None:
        memoria.decidi(f"piano {res.piano_hash}: {res.completate} task, "
                       f"{res.onde} onde, {res.gruppi_merge} gruppi merge")
    return res


def checkpoint(path: str, stato: dict) -> None:
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(stato, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def resume(path: str) -> dict | None:
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)
