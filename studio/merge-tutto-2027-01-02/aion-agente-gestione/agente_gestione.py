"""AION AgenteGestione — agente interno di gestione del motore AION.

Orchestratore deterministico originale, zero spend, nessuna chiamata esterna:
gestisce backlog, dedup, priorita' sull'asse debole, regole dure di Mirko,
merge raggruppati e gate monitor prima della consegna.

Regole dure (fail-closed):
- niente carta, niente spesa;
- niente YouTube diretto (upload manuale Mirko / Buffer con suo ok);
- servizi vietati/evitati: EverX, MiniMax, Hunyuan (UE), Kaggle per
  episodi pubblicabili;
- merge raggruppato: ogni 3 tool oppure circa ogni 5 task, una approvazione;
- ogni proof passa gate pixel + semantico, FAIL torna con asse debole nominato;
- rigenerare solo il segmento bocciato, mai a raffica.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

SERVIZI_VIETATI = {"everx", "minimax", "hunyuan", "kaggle-pubblicabile", "modal-carta"}
CAMPI = (
    "grafica3d", "effetti-speciali", "applicazioni3d", "rendering",
    "dettagli", "gpu-replace", "tool", "librerie", "sito", "supervisore",
)
# Pesi asse debole dal monitor benchmark Mecha Cat (dettaglio = collo di bottiglia)
PESO_ASSE = {"dettaglio": 1.0, "acting": 0.9, "forme": 0.9, "suoni": 0.8,
             "shader": 0.7, "movimenti": 0.7, "ambienti": 0.6, "colori": 0.5}
GATE = {"saturazione_min": 0.30, "dettaglio_min": 0.025, "dettaglio_target": 0.0562,
        "contrasto_min": 0.14, "frozen_max": 0, "scala": 1.615, "lufs": -14.0}


@dataclass
class Task:
    id: str
    titolo: str
    campo: str
    impatto: float                 # 0..1 impatto visibile atteso
    costo_cpu_min: float
    asse: str = "dettaglio"
    tipo: str = "task"             # task | tool
    dipendenze: tuple = ()
    richiede_carta: bool = False
    youtube_diretto: bool = False
    servizio: str = ""
    hash_contenuto: str = ""

    def chiave_dedup(self) -> str:
        base = self.hash_contenuto or f"{self.campo}|{self.titolo.strip().lower()}"
        return hashlib.sha256(base.encode()).hexdigest()[:16]


@dataclass
class Decisione:
    task_id: str
    esito: str                     # pianificata | duplicato | bloccata | in-attesa-dipendenze
    motivo: str
    punteggio64: float = 0.0
    gruppo_merge: int | None = None


def punteggio64(t: Task, pronte: set) -> float:
    """Precisione 64 strati: 8 famiglie x 8 punti (principio Mirko 64 non 7)."""
    famiglie = [
        t.impatto,                                   # impatto visibile
        PESO_ASSE.get(t.asse, 0.5),                  # asse debole monitor
        1.0 / (1.0 + t.costo_cpu_min / 30.0),        # costo CPU inverso
        1.0 if all(d in pronte for d in t.dipendenze) else 0.0,  # dipendenze
        1.0 if t.campo in CAMPI else 0.0,            # campo noto
        0.8 if t.tipo == "tool" else 0.6,            # tool riusabile
        1.0,                                         # zero spend verificato a monte
        0.9,                                         # invarianti arena nel gate
    ]
    return round(sum(famiglie) * 8.0, 2)             # 0..64


def valuta_gate(metriche: dict) -> dict:
    """Gate monitor: pixel + semantico. FAIL nomina l'asse debole."""
    assi = {
        "saturazione": metriche.get("saturazione", 0) >= GATE["saturazione_min"],
        "dettaglio": metriche.get("dettaglio", 0) >= GATE["dettaglio_min"],
        "contrasto": metriche.get("contrasto", 0) >= GATE["contrasto_min"],
        "frozen": metriche.get("frozen", 1) <= GATE["frozen_max"],
        "scala": abs(metriche.get("scala", 0) - GATE["scala"]) <= 0.15,
        "audio": abs(metriche.get("lufs", 0) - GATE["lufs"]) <= 1.5,
        "semantico_film3d": bool(metriche.get("semantico_film3d", False)),
    }
    deboli = [a for a, ok in assi.items() if not ok]
    return {"pass": not deboli, "assi": assi, "asse_debole": deboli[0] if deboli else None,
            "azione": "consegna a Mirko" if not deboli
                      else f"torna all'agente: rafforza {deboli[0]}, rigenera solo segmento bocciato"}


class AgenteGestione:
    """Gestisce AION dall'interno: backlog -> piano -> merge -> gate -> report."""

    def __init__(self, budget_cpu_min: float = 480.0, slot_paralleli: int = 8):
        self.budget_cpu_min = budget_cpu_min
        self.slot_paralleli = slot_paralleli
        self.audit: list[dict] = []

    def _blocca(self, t: Task) -> str | None:
        if t.richiede_carta:
            return "regola Mirko: niente carta"
        if t.youtube_diretto:
            return "YouTube diretto in pausa: upload manuale/Buffer con ok Mirko"
        if t.servizio.lower() in SERVIZI_VIETATI:
            return f"servizio vietato/evitato: {t.servizio}"
        return None

    def pianifica(self, backlog: list[Task]) -> dict:
        decisioni: list[Decisione] = []
        viste: dict[str, str] = {}
        accettate: list[Task] = []
        for t in backlog:                                   # 1) regole dure + dedup
            motivo = self._blocca(t)
            if motivo:
                decisioni.append(Decisione(t.id, "bloccata", motivo)); continue
            chiave = t.chiave_dedup()
            if chiave in viste:
                decisioni.append(Decisione(t.id, "duplicato",
                                           f"stesso contenuto di {viste[chiave]}")); continue
            viste[chiave] = t.id
            accettate.append(t)

        pronte: set = set()
        piano: list[Task] = []
        rimanenti = list(accettate)
        while rimanenti:                                    # 2) priorita' + dipendenze
            disponibili = [t for t in rimanenti
                           if all(d in pronte for d in t.dipendenze)]
            if not disponibili:
                for t in rimanenti:
                    decisioni.append(Decisione(t.id, "in-attesa-dipendenze",
                                               "dipendenza mancante/ciclica"))
                break
            disponibili.sort(key=lambda t: (-punteggio64(t, pronte), t.id))
            scelta = disponibili[0]
            piano.append(scelta); pronte.add(scelta.id); rimanenti.remove(scelta)

        # 3) budget CPU VM + gruppi merge (3 tool / ~5 task = 1 approvazione)
        costo = 0.0; gruppi: list[list[str]] = []; corrente: list[str] = []
        tool_nel_gruppo = 0
        for t in piano:
            if costo + t.costo_cpu_min > self.budget_cpu_min:
                decisioni.append(Decisione(t.id, "in-attesa-dipendenze",
                                           "budget CPU giornata esaurito, slitta"))
                continue
            costo += t.costo_cpu_min
            corrente.append(t.id)
            tool_nel_gruppo += 1 if t.tipo == "tool" else 0
            if tool_nel_gruppo >= 3 or len(corrente) >= 5:
                gruppi.append(corrente); corrente = []; tool_nel_gruppo = 0
        if corrente:
            gruppi.append(corrente)
        gruppo_di = {tid: i + 1 for i, g in enumerate(gruppi) for tid in g}
        for t in piano:
            if t.id in gruppo_di:
                decisioni.append(Decisione(t.id, "pianificata",
                                           f"campo {t.campo}, asse {t.asse}",
                                           punteggio64(t, pronte), gruppo_di[t.id]))

        decisioni.sort(key=lambda d: d.task_id)
        esito = {
            "task_totali": len(backlog),
            "pianificate": sum(d.esito == "pianificata" for d in decisioni),
            "duplicati_rimossi": sum(d.esito == "duplicato" for d in decisioni),
            "bloccate_regole": sum(d.esito == "bloccata" for d in decisioni),
            "in_attesa": sum(d.esito == "in-attesa-dipendenze" for d in decisioni),
            "gruppi_merge": len(gruppi),
            "approvazioni_mirko": len(gruppi),
            "costo_cpu_min": round(costo, 1),
            "budget_cpu_min": self.budget_cpu_min,
            "ordine_piano": [t.id for t in piano if t.id in gruppo_di],
            "gruppi": gruppi,
            "decisioni": [vars(d) for d in decisioni],
        }
        esito["hash_piano"] = hashlib.sha256(
            json.dumps(esito, sort_keys=True).encode()).hexdigest()[:16]
        self.audit.append({"hash_piano": esito["hash_piano"],
                           "pianificate": esito["pianificate"]})
        return esito

    def stato_dashboard(self, piano: dict) -> dict:
        """Dati pronti per una futura sezione #gestione del sito (solo dati)."""
        return {"titolo": "Agente gestione AION", "hash_piano": piano["hash_piano"],
                "pianificate": piano["pianificate"], "gruppi_merge": piano["gruppi_merge"],
                "bloccate_regole": piano["bloccate_regole"],
                "duplicati_rimossi": piano["duplicati_rimossi"],
                "regole": ["niente carta", "niente YouTube diretto", "EverX evitato",
                           "merge ogni 3 tool / ~5 task", "gate monitor prima consegna"]}
