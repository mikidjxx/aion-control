"""SupportoAvanzato5 AION — supporto avanzato per tutte le task.

Modulo originale, solo stdlib. Non crea altri agenti in contesa: aiuta quelli
esistenti con triage, helper sull'asse debole, checkpoint/resume, budget
qualita' 64 strati, admission control e merge raggruppati.
Regole dure Mirko in codice, fail-closed: niente carta/spesa, niente YouTube
diretto, EverX evitato, MiniMax/Hunyuan vietati UE, Kaggle mai pubblicabile.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import asdict, dataclass, field

# Budget qualita' 64 strati (regola Mirko: 64 micro-strati, non 7 filtri).
PESI64 = {
    "dettaglio": 14, "acting": 12, "forme": 10, "shader": 8,
    "movimenti": 8, "ambienti": 5, "suoni": 4, "colori": 3,
}
assert sum(PESI64.values()) == 64

# Helper mirato per asse debole: chi aiuta chi, con consiglio concreto.
HELPER = {
    "dettaglio": ("DettagliGrafica2", "micro-dettaglio in scena, non solo post; target gradiente >=0.040 poi 0.056"),
    "acting": ("Qualita2", "beat tenuti leggibili, peso/contatto, camera vicina sui picchi, margini >=24px"),
    "forme": ("Sculpt", "forme rotonde scolpite, niente subdivision su mesh mergiate (OOM), smooth+bump bake"),
    "shader": ("GraficaSup2", "loader 32 materiali in scena Godot/Blender, rim fresnel, SSS finta"),
    "movimenti": ("GruppoA-Movimenti", "foot IK, easing/spring, jerk basso, frozen 0, scala 1.615"),
    "ambienti": ("RenderProsp3", "prospettiva 1/Z, parallasse vera, pubblico/lava/fossato, 1 megalodonte"),
    "suoni": ("ToolExtra1", "pyloudnorm -14 LUFS, sync cue entro 11ms, niente voci Orbit"),
    "colori": ("GraficaSup5", "LUT AION 64 strati compilata, clipping <=8%, Aion via ciano"),
    "vfx": ("EffettiSpeciali1", "anelli/beam/braci sincronizzati ai beat, flash <=3/s"),
    "sito": ("CampoSitoExtra1", "handler prima dei guard, feedback click immediato, touch 44px"),
    "tool": ("Tool-Install", "licenza commerciale Italia verificata, vendor fuori repo, gate prima merge"),
    "gpu": ("GPUReplace1", "plate cache+dirty tile+LUT64, hero ZeroGPU/Flow a quota, niente carta"),
    "librerie": ("LibrerieExp1", "ricette valide solo applicate in scena con gate monitor PASS"),
    "camera": ("RenderProsp1", "1 movimento camera per shot, dolly/arco/FOV, niente crop braccia"),
}

VIETATE = [
    ("carta", "niente carta/spesa (regola Mirko 2027-01-02)"),
    ("pagamento", "niente carta/spesa"),
    ("youtube diretto", "YouTube diretto in pausa"),
    ("everx", "EverX evitato per decisione Mirko"),
    ("minimax", "MiniMax vietato Italia/UE"),
    ("hunyuan", "Hunyuan vietato Italia/UE"),
    ("kaggle pubblicabile", "Kaggle solo interno/non commerciale"),
]

INVARIANTI = (
    "Aion sinistra 2.6m 1 dente oro cravatta oro via ciano; rivale destra 4.2m "
    "scala 1.615 solo occhio destro anatomico rosso, sinistro cicatrice; arena "
    "vulcano D42m fossato turchese esattamente 1 megalodonte; niente testo; "
    "flash <=3/s; benchmark Mecha Cat sat>=0.337 det>=0.0562 con>=0.155; "
    "audio -14 LUFS; frozen 0; conversazione italiano, inglese solo pubblico."
)

RAM_BUDGET_MB = 5200       # riserva per chat reattiva su VM 7.8 GiB
CORE_BUDGET = 3.2          # riserva 0.8 core alla chat
MAX_PESANTI_ONDA = 1
MAX_TASK_ONDA = 4
MERGE_OGNI = 5            # ~5 task = 1 approvazione Mirko


@dataclass
class Task:
    nome: str
    campo: str
    asse_debole: str
    score: float            # 0..100 ultimo gate noto
    cpu_min: float          # minuti CPU stimati a 1 core
    ram_mb: int
    pesante: bool = False
    dipendenze: list = field(default_factory=list)
    tentativi: int = 0


def _norm(testo: str) -> str:
    t = unicodedata.normalize("NFKD", testo.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def fingerprint(task: Task) -> str:
    chiave = f"{_norm(task.nome)}|{_norm(task.campo)}|{_norm(task.asse_debole)}"
    return hashlib.sha256(chiave.encode()).hexdigest()[:16]


def motivo_vietata(task: Task) -> str | None:
    testo = _norm(f"{task.nome} {task.campo}")
    for chiave, motivo in VIETATE:
        if _norm(chiave) in testo:
            return motivo
    return None


def priorita64(task: Task) -> float:
    """Priorita' valore/minuto pesata sui 64 strati: chi sblocca gli assi
    pesanti (dettaglio/acting/forme) e costa poco parte prima."""
    peso = PESI64.get(task.asse_debole, 6)
    urgenza = (100.0 - min(task.score, 100.0)) / 100.0
    return round(peso * (0.4 + urgenza) / max(task.cpu_min, 1.0) * 100, 4)


def brief_compatto(task: Task) -> str:
    helper, consiglio = HELPER.get(task.asse_debole, ("Supporto", "gate proxy prima del render pieno"))
    return (
        f"TASK {task.nome} [{task.campo}] asse debole={task.asse_debole} "
        f"score={task.score} helper={helper}: {consiglio}. "
        f"Budget cpu={task.cpu_min}min ram={task.ram_mb}MB pesante={task.pesante}. "
        f"Invarianti: {INVARIANTI} Output: prima/dopo+gate.json+report.md+script, "
        f"binari fuori repo, merge raggruppato con approvazione Mirko."
    )


def pianifica(tasks: list[Task]) -> dict:
    """Triage completo: dedup, regole dure, proxy-gate, helper, onde."""
    visti: dict[str, str] = {}
    duplicati, bloccate, pianificate = [], [], []
    for t in tasks:
        motivo = motivo_vietata(t)
        if motivo:
            bloccate.append({"nome": t.nome, "motivo": motivo})
            continue
        fp = fingerprint(t)
        if fp in visti:
            duplicati.append({"nome": t.nome, "duplicato_di": visti[fp]})
            continue
        visti[fp] = t.nome
        pianificate.append(t)

    # Proxy-gate presto: deboli irrecuperabili fermati al 5% del costo,
    # recuperabili soccorsi da helper (costo -25%, mai redo intero).
    voci = []
    for t in sorted(pianificate, key=priorita64, reverse=True):
        helper, consiglio = HELPER.get(t.asse_debole, ("Supporto", ""))
        if t.score < 30 and t.tentativi >= 3:
            stato, cpu_eff = "fermata_proxy_escalation_mirko", round(t.cpu_min * 0.05, 2)
        elif t.score < 70:
            stato, cpu_eff = "soccorso_helper", round(t.cpu_min * 0.75, 2)
        else:
            stato, cpu_eff = "diretta", t.cpu_min
        voci.append({
            **asdict(t), "fingerprint": fingerprint(t),
            "priorita64": priorita64(t), "stato": stato,
            "helper": helper if stato == "soccorso_helper" else None,
            "consiglio": consiglio if stato == "soccorso_helper" else None,
            "cpu_eff_min": cpu_eff, "brief": brief_compatto(t),
        })

    # Onde anti-contesa: max 1 pesante, max 4 task, RAM entro budget.
    onde, corrente, ram_onda, pesanti_onda = [], [], 0, 0
    for v in voci:
        if v["stato"] == "fermata_proxy_escalation_mirko":
            continue
        if corrente and (len(corrente) >= MAX_TASK_ONDA
                         or ram_onda + v["ram_mb"] > RAM_BUDGET_MB
                         or (v["pesante"] and pesanti_onda >= MAX_PESANTI_ONDA)):
            onde.append(corrente)
            corrente, ram_onda, pesanti_onda = [], 0, 0
        corrente.append(v["nome"])
        ram_onda += v["ram_mb"]
        pesanti_onda += 1 if v["pesante"] else 0
    if corrente:
        onde.append(corrente)

    nomi_eseguibili = [n for onda in onde for n in onda]
    gruppi_merge = [nomi_eseguibili[i:i + MERGE_OGNI]
                    for i in range(0, len(nomi_eseguibili), MERGE_OGNI)]
    piano = {
        "voci": voci, "duplicati": duplicati, "bloccate": bloccate,
        "onde": onde, "gruppi_merge": gruppi_merge,
        "approvazioni_mirko": len(gruppi_merge),
    }
    piano["hash"] = hashlib.sha256(
        json.dumps({k: piano[k] for k in ("onde", "duplicati", "bloccate")},
                   sort_keys=True).encode()).hexdigest()[:16]
    return piano


def checkpoint(piano: dict, onda_completata: int) -> dict:
    """Stato ripristinabile: se la chat si blocca si riparte da qui,
    senza rifare onde gia' completate (cache per fingerprint)."""
    fatte = [n for onda in piano["onde"][:onda_completata] for n in onda]
    stato = {"hash_piano": piano["hash"], "onda_completata": onda_completata,
             "task_fatte": fatte}
    stato["hash_stato"] = hashlib.sha256(
        json.dumps(stato, sort_keys=True).encode()).hexdigest()[:16]
    return stato


def riprendi(piano: dict, stato: dict) -> list[str]:
    atteso = checkpoint(piano, stato["onda_completata"])["hash_stato"]
    if atteso != stato["hash_stato"] or stato["hash_piano"] != piano["hash"]:
        raise ValueError("checkpoint non integro: ripartenza bloccata fail-closed")
    fatte = set(stato["task_fatte"])
    return [n for onda in piano["onde"] for n in onda if n not in fatte]
