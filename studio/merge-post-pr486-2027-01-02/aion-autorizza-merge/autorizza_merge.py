"""AutorizzaMerge AION: autorizzazione interna merge secondo regole Mirko.

Decide APPROVA / BLOCCA / ESCALATION_MIRKO su un pacchetto merge.
Non bypassa approvazioni piattaforma/connettore: e' la decisione interna
pre-autorizzata dalle regole di Mirko; se la piattaforma mostra una card,
quella resta fuori da questo modulo.
Solo stdlib, deterministico, fail-closed.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field

# Regole dure Mirko: mai auto-approvare se presenti.
VIETATI = (
    "carta", "spesa", "pagamento", "youtube diretto", "youtube_direct",
    "everx", "minimax", "hunyuan", "kaggle pubblicabile",
    "password", "segreto", "token in chiaro", "api key",
)
BINARI_VIETATI = (".mp4", ".png", ".jpg", ".jpeg", ".wav", ".glb", ".zip", ".bin")
MAX_TASK_GRUPPO = 8       # merge raggruppato ~5 task, tetto prudente
MAX_TOOL_GRUPPO = 3       # regola Mirko: merge ogni 3 tool
MAX_FILE = 300
MAX_BYTE = 2_000_000      # solo file leggeri nel repo


@dataclass
class Pacchetto:
    nome: str
    task: int = 5
    tool: int = 0
    file: list = field(default_factory=list)          # [(nome, byte), ...]
    test_python: bool = True
    test_json: bool = True
    test_js: bool = True
    grep_segreti_pulito: bool = True
    gate_presente: bool = True
    report_presente: bool = True
    prima_dopo_presente: bool = True
    script_presente: bool = True
    gate_pixel_pass: bool = True
    asse_debole_dichiarato: bool = True   # onesta': FAIL dichiarato, non nascosto
    descrizione: str = ""
    rollback: bool = True
    verifica_live_pianificata: bool = True
    tentativi: int = 1


def _testo(p: Pacchetto) -> str:
    return (p.nome + " " + p.descrizione).lower()


def valuta(p: Pacchetto) -> dict:
    blocchi, escalation, note = [], [], []

    for v in VIETATI:
        if v in _testo(p):
            blocchi.append(f"regola dura Mirko: '{v}' mai auto-approvato")
    if p.task > MAX_TASK_GRUPPO:
        escalation.append(f"gruppo troppo grande: {p.task} task > {MAX_TASK_GRUPPO}, serve ok Mirko o split")
    if p.tool > MAX_TOOL_GRUPPO:
        escalation.append(f"{p.tool} tool > {MAX_TOOL_GRUPPO}: regola merge ogni 3 tool")
    if len(p.file) > MAX_FILE:
        blocchi.append(f"troppi file: {len(p.file)} > {MAX_FILE}")
    byte_tot = sum(b for _, b in p.file)
    if byte_tot > MAX_BYTE:
        blocchi.append(f"pacchetto pesante: {byte_tot} byte > {MAX_BYTE}, binari fuori repo")
    for nome, _ in p.file:
        if nome.lower().endswith(BINARI_VIETATI):
            blocchi.append(f"binario nel repo: {nome} (proof/vendor fuori repo)")
    for campo, etichetta in (
        ("test_python", "test Python"), ("test_json", "test JSON"),
        ("test_js", "test JS"), ("grep_segreti_pulito", "grep segreti"),
    ):
        if not getattr(p, campo):
            blocchi.append(f"{etichetta} non PASS: mai merge senza test")
    for campo, etichetta in (
        ("gate_presente", "gate.json"), ("report_presente", "report.md"),
        ("prima_dopo_presente", "prima/dopo"), ("script_presente", "script motore"),
    ):
        if not getattr(p, campo):
            blocchi.append(f"consegna incompleta: manca {etichetta}")
    if not p.asse_debole_dichiarato:
        blocchi.append("asse debole/gap non dichiarato: niente merge che nasconde FAIL")
    if not p.gate_pixel_pass:
        note.append("gate pixel FAIL dichiarato onestamente: merge ammesso solo come modulo, non come salto qualita'")
    if not p.rollback:
        escalation.append("nessun piano rollback: serve ok Mirko")
    if not p.verifica_live_pianificata:
        escalation.append("nessuna verifica sito live pianificata dopo merge")
    if p.tentativi > 3:
        escalation.append(f"{p.tentativi} tentativi > 3: escalation Mirko (regola max 3)")

    if blocchi:
        decisione = "BLOCCA"
    elif escalation:
        decisione = "ESCALATION_MIRKO"
    else:
        decisione = "APPROVA"
    firma = hashlib.sha256(json.dumps(asdict(p), sort_keys=True, default=str).encode()).hexdigest()[:16]
    return {
        "pacchetto": p.nome, "decisione": decisione,
        "blocchi": blocchi, "escalation": escalation, "note": note,
        "file": len(p.file), "byte": byte_tot, "firma": firma,
        "regole": "gruppo ~5 task/3 tool, test PASS, segreti puliti, niente binari, gap dichiarato, niente carta/YouTube diretto/EverX",
    }


def autorizza(pacchetti: list[Pacchetto]) -> dict:
    esiti = [valuta(p) for p in pacchetti]
    return {
        "esiti": esiti,
        "approvati": sum(e["decisione"] == "APPROVA" for e in esiti),
        "bloccati": sum(e["decisione"] == "BLOCCA" for e in esiti),
        "escalation": sum(e["decisione"] == "ESCALATION_MIRKO" for e in esiti),
    }
