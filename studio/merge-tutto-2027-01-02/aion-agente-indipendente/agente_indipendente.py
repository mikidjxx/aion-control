#!/usr/bin/env python3
"""
AION Core Agent — agente indipendente DENTRO AION.

Non e' un sotto-agente di Muse e non dipende dalla chat: e' un modulo
autonomo del motore AION (zero dipendenze, solo stdlib) che gestisce AION
da dentro:
  - coda task con priorita', dipendenze e instradamento per campo;
  - gate qualita' benchmark (pixel + semantico): FAIL torna indietro con
    l'asse debole nominato, mai presentato come miglioramento;
  - regole dure di Mirko applicate in codice (niente carta, niente spesa,
    niente YouTube diretto, EverX evitato, pubblicazione manuale,
    merge raggruppati: ogni 3 tool / circa 5 task, con approvazione);
  - ledger quota fail-closed (quota esaurita = task bloccata, no retry);
  - auto-audit: duplicati, task stantie, campi scoperti;
  - memoria propria persistente (stato atomico) e registro decisioni
    append-only con catena hash (manomissione rilevabile);
  - guardia carico CPU / spazio disco prima di avviare lavoro pesante.

Uso da motore/sito:
    from agente_indipendente import AgenteIndipendenteAION
    agente = AgenteIndipendenteAION("aion-core-state.json")
    agente.aggiungi_task("Sculpt teste", "grafica3d", priorita=9)
    piano = agente.tick()          # cosa partire ora, cosa e' bloccato e perche'
    agente.registra_esito(task_id, metriche={...}, semantico={...})
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
from dataclasses import dataclass, field, asdict

# ---------------------------------------------------------------- costanti
CAMPI = (
    "grafica3d", "vfx", "rendering", "applicazioni3d", "dettagli",
    "gpu_alt", "librerie", "tool", "sito", "audio", "acting", "camera",
)
# Concorrenza massima per campo (VM 4 vCPU: il rendering pesante si serializza)
CONCORRENZA = {c: 2 for c in CAMPI}
CONCORRENZA.update({"rendering": 1, "grafica3d": 1})

# Gate monitor benchmark (Mecha Cat): soglie minime, non il traguardo
SOGLIE_PIXEL = {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14}
ASSI_SEMANTICI = ("forme", "materiali", "acting", "camera", "audio")

# Regole dure: parole che rendono una task vietata a priori
VIETATO = {
    "carta": "niente carta (regola Mirko)",
    "pagamento": "niente spesa",
    "acquista": "niente spesa",
    "youtube diretto": "YouTube diretto in pausa",
    "everx": "EverX evitato per decisione Mirko",
    "pubblica automaticamente": "pubblicazione sempre manuale di Mirko",
}

MERGE_OGNI_TOOL = 3      # regola tool: merge raggruppato ogni 3 tool
MERGE_OGNI_TASK = 5      # regola generale: merge circa ogni 5 task
MAX_TENTATIVI = 3        # oltre: escalation, niente retry a raffica


def _hash(obj) -> str:
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


@dataclass
class Task:
    titolo: str
    campo: str
    priorita: int = 5
    dipende_da: list = field(default_factory=list)
    e_tool: bool = False
    costo_quota: float = 0.0        # secondi quota (es. ZeroGPU)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:10])
    stato: str = "in_coda"          # in_coda|in_corso|fatta|bocciata|bloccata|vietata
    tentativi: int = 0
    asse_debole: str = ""
    creata: float = field(default_factory=time.time)
    aggiornata: float = field(default_factory=time.time)

    @property
    def chiave(self) -> str:
        return _hash([self.titolo.strip().lower(), self.campo])[:16]


class AgenteIndipendenteAION:
    """Il gestore interno di AION: decide, instrada, boccia, raggruppa."""

    def __init__(self, percorso_stato: str, quota_totale: float = 300.0,
                 carico_max: float = 12.0):
        # carico_max: soglia loadavg oltre cui il lavoro pesante aspetta.
        # VM contesa con molti agenti: alzare; PC Mirko: tarare sul suo hw.
        self.carico_max = carico_max
        self.percorso_stato = percorso_stato
        self.percorso_log = percorso_stato + ".decisioni.jsonl"
        if os.path.exists(percorso_stato):
            with open(percorso_stato, encoding="utf-8") as f:
                s = json.load(f)
            self.agent_id = s["agent_id"]
            self.tasks = {t["id"]: Task(**t) for t in s["tasks"]}
            self.quota_usata = s["quota_usata"]
            self.quota_totale = s["quota_totale"]
            self.pronti_merge = s["pronti_merge"]
            self.ultimo_hash_log = s["ultimo_hash_log"]
        else:
            self.agent_id = "aion-core-" + uuid.uuid4().hex[:8]
            self.tasks = {}
            self.quota_usata = 0.0
            self.quota_totale = quota_totale
            self.pronti_merge = []
            self.ultimo_hash_log = "GENESI"
            self._decidi("nascita", {"agent_id": self.agent_id})
            self._salva()

    # ------------------------------------------------------------ memoria
    def _salva(self):
        tmp = self.percorso_stato + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({
                "agent_id": self.agent_id,
                "tasks": [asdict(t) for t in self.tasks.values()],
                "quota_usata": self.quota_usata,
                "quota_totale": self.quota_totale,
                "pronti_merge": self.pronti_merge,
                "ultimo_hash_log": self.ultimo_hash_log,
            }, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.percorso_stato)  # scrittura atomica

    def _decidi(self, tipo: str, dati: dict):
        voce = {"ts": round(time.time(), 3), "tipo": tipo, "dati": dati,
                "prev": self.ultimo_hash_log}
        voce["hash"] = _hash(voce)
        self.ultimo_hash_log = voce["hash"]
        with open(self.percorso_log, "a", encoding="utf-8") as f:
            f.write(json.dumps(voce, ensure_ascii=False) + "\n")

    def verifica_registro(self) -> bool:
        """Catena hash integra? Manomissione o buchi -> False."""
        prev = "GENESI"
        if not os.path.exists(self.percorso_log):
            return True
        with open(self.percorso_log, encoding="utf-8") as f:
            for riga in f:
                v = json.loads(riga)
                if v["prev"] != prev or v["hash"] != _hash(
                        {k: v[k] for k in ("ts", "tipo", "dati", "prev")}):
                    return False
                prev = v["hash"]
        return prev == self.ultimo_hash_log

    # -------------------------------------------------------------- intake
    def aggiungi_task(self, titolo, campo, priorita=5, dipende_da=None,
                      e_tool=False, costo_quota=0.0) -> Task:
        if campo not in CAMPI:
            raise ValueError(f"campo sconosciuto: {campo}")
        t = Task(titolo=titolo, campo=campo, priorita=priorita,
                 dipende_da=list(dipende_da or []), e_tool=e_tool,
                 costo_quota=costo_quota)
        basso = titolo.lower()
        for parola, motivo in VIETATO.items():
            if parola in basso:
                t.stato, t.asse_debole = "vietata", motivo
                self.tasks[t.id] = t
                self._decidi("task_vietata", {"titolo": titolo, "motivo": motivo})
                self._salva()
                return t
        # anti-duplicato: stessa chiave attiva gia' in coda/in corso
        for altra in self.tasks.values():
            if altra.chiave == t.chiave and altra.stato in ("in_coda", "in_corso"):
                t.stato, t.asse_debole = "bloccata", f"duplicato di {altra.id}"
                break
        self.tasks[t.id] = t
        self._decidi("task_aggiunta", {"id": t.id, "titolo": titolo,
                                       "campo": campo, "stato": t.stato})
        self._salva()
        return t

    # ------------------------------------------------------------ planning
    def _guardia_risorse(self) -> dict:
        try:
            carico = os.getloadavg()[0]
        except OSError:
            carico = 0.0
        st = os.statvfs(os.path.dirname(os.path.abspath(self.percorso_stato)))
        disco_libero_gb = st.f_bavail * st.f_frsize / 1e9
        return {"carico_cpu": round(carico, 2),
                "disco_libero_gb": round(disco_libero_gb, 2),
                "pesante_ok": carico < self.carico_max and disco_libero_gb > 1.0}

    def tick(self) -> dict:
        """Un ciclo decisionale autonomo: chi parte, chi aspetta, perche'."""
        guardia = self._guardia_risorse()
        in_corso = [t for t in self.tasks.values() if t.stato == "in_corso"]
        per_campo = {c: sum(1 for t in in_corso if t.campo == c) for c in CAMPI}
        candidate = sorted(
            (t for t in self.tasks.values() if t.stato in ("in_coda", "bocciata")),
            key=lambda t: (-t.priorita, t.creata))
        partire, aspettare = [], []
        for t in candidate:
            motivi = []
            if any(self.tasks[d].stato != "fatta" for d in t.dipende_da
                   if d in self.tasks):
                motivi.append("dipendenze non fatte")
            if per_campo[t.campo] >= CONCORRENZA[t.campo]:
                motivi.append(f"campo {t.campo} saturo")
            if t.campo in ("rendering", "grafica3d") and not guardia["pesante_ok"]:
                motivi.append("guardia CPU/disco")
            if t.costo_quota and self.quota_usata + t.costo_quota > self.quota_totale:
                motivi.append("quota insufficiente (fail-closed)")
            if t.tentativi >= MAX_TENTATIVI:
                motivi.append("tentativi esauriti: escalation a Mirko")
            if motivi:
                aspettare.append({"id": t.id, "titolo": t.titolo, "motivi": motivi})
            else:
                t.stato, t.aggiornata = "in_corso", time.time()
                per_campo[t.campo] += 1
                partire.append({"id": t.id, "titolo": t.titolo, "campo": t.campo})
        self._decidi("tick", {"partire": [p["id"] for p in partire],
                              "aspettare": len(aspettare), "guardia": guardia})
        self._salva()
        return {"partire": partire, "aspettare": aspettare, "guardia": guardia,
                "quota": {"usata": self.quota_usata, "totale": self.quota_totale}}

    # -------------------------------------------------------- esiti e gate
    def registra_esito(self, task_id: str, metriche: dict,
                       semantico: dict) -> dict:
        """Gate monitor: pixel + semantico. FAIL = bocciata con asse debole."""
        t = self.tasks[task_id]
        t.tentativi += 1
        falliti = [f"{k} {metriche.get(k, 0)}<{v}"
                   for k, v in SOGLIE_PIXEL.items() if metriche.get(k, 0) < v]
        falliti += [f"semantico:{a}" for a in ASSI_SEMANTICI
                    if not semantico.get(a, False)]
        if falliti:
            t.stato = "bocciata"
            t.asse_debole = falliti[0]
            esito = {"gate": "FAIL", "assi_deboli": falliti,
                     "azione": "torna in coda con asse nominato"
                     if t.tentativi < MAX_TENTATIVI else "escalation a Mirko"}
        else:
            t.stato, t.asse_debole = "fatta", ""
            if t.costo_quota:
                self.quota_usata += t.costo_quota  # quota solo a gate PASS
            self.pronti_merge.append(t.id)
            esito = {"gate": "PASS", "assi_deboli": []}
        t.aggiornata = time.time()
        self._decidi("esito", {"id": t.id, "titolo": t.titolo, **esito})
        self._salva()
        return esito

    # ------------------------------------------------- merge raggruppati
    def pacchetto_merge(self) -> dict | None:
        """Pronto un merge raggruppato? 3 tool oppure circa 5 task.
        L'agente prepara, Mirko approva: mai merge automatico."""
        tool = [i for i in self.pronti_merge if self.tasks[i].e_tool]
        if len(tool) >= MERGE_OGNI_TOOL:
            ids, tipo = tool[:MERGE_OGNI_TOOL], "tool x3"
        elif len(self.pronti_merge) >= MERGE_OGNI_TASK:
            ids, tipo = self.pronti_merge[:MERGE_OGNI_TASK], "task x5"
        else:
            return None
        pacchetto = {"tipo": tipo, "task": [
            {"id": i, "titolo": self.tasks[i].titolo,
             "campo": self.tasks[i].campo} for i in ids],
            "richiede_approvazione_mirko": True}
        self.pronti_merge = [i for i in self.pronti_merge if i not in ids]
        self._decidi("pacchetto_merge_pronto", pacchetto)
        self._salva()
        return pacchetto

    # ------------------------------------------------------------ audit
    def audit(self, stantia_secondi: float = 3600) -> dict:
        ora = time.time()
        attive = [t for t in self.tasks.values()
                  if t.stato in ("in_coda", "in_corso", "bocciata")]
        campi_coperti = sorted({t.campo for t in attive})
        rapporto = {
            "agent_id": self.agent_id,
            "task_totali": len(self.tasks),
            "per_stato": {s: sum(1 for t in self.tasks.values() if t.stato == s)
                          for s in ("in_coda", "in_corso", "fatta",
                                    "bocciata", "bloccata", "vietata")},
            "campi_senza_lavoro": [c for c in CAMPI if c not in campi_coperti],
            "stantie": [t.titolo for t in attive
                        if ora - t.aggiornata > stantia_secondi],
            "quota": {"usata": self.quota_usata, "totale": self.quota_totale,
                      "rimasta": self.quota_totale - self.quota_usata},
            "registro_integro": self.verifica_registro(),
        }
        self._decidi("audit", rapporto)
        self._salva()
        return rapporto
