#!/usr/bin/env python3
"""
ToolMuseLevel2 - Strato strumenti "livello Muse" dentro AION (originale, sola stdlib).

Obiettivo Mirko (2027-01-02): inserire dentro AION tutti gli strumenti che servono
per arrivare a una tecnologia a livello Muse: registro tool con schema, policy
fail-closed, memoria persistente con ricerca, pianificatore DAG con dedup e
admission control, caricatore skill, registro connettori con quota ledger,
compattazione contesto, approvazioni raggruppate e audit consegne.

Nessun codice/asset proprietario copiato: meccanismi generali reimplementati
originalmente per il motore AION. Zero spend, niente carta, niente YouTube
diretto, EverX evitato, MiniMax/Hunyuan vietati UE, Kaggle mai pubblicabile.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import time
from dataclasses import dataclass, field, asdict
from typing import Any, Callable, Optional

# ---------------------------------------------------------------- invarianti
INVARIANTI = [
    "Aion sinistra 2,6m, 1 dente oro, cravatta oro con gazzelle, via ciano",
    "Rivale destra 4,2m scala 1,615, solo occhio destro anatomico rosso, sinistro cicatrice",
    "Arena vulcano O42m, fossato turchese, esattamente 1 megalodonte, niente testo",
    "Conversazione con Mirko sempre in italiano; inglese solo contenuti pubblici",
    "Niente carta/spesa, niente YouTube diretto, EverX evitato",
    "Merge raggruppati ~5 task, sempre con approvazione Mirko",
]
BENCHMARK = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155,
             "lufs": -14.0, "livello_animazione": 55.1, "obiettivo_film3d": 100}

REGOLE_DURE = [
    (r"\b(carta|pagament|acquist|abbonament|spend)", "niente carta/spesa"),
    (r"youtube.*(dirett|upload|pubblic|oauth)", "YouTube diretto in pausa"),
    (r"everx", "EverX evitato per decisione Mirko"),
    (r"(minimax|hunyuan)", "modelli vietati da Italia/UE"),
    (r"kaggle.*(pubblic|episod|commercial)", "Kaggle solo interno/non commerciale"),
    (r"(password|api[_-]?key|token segret|secret)", "mai segreti in chiaro"),
]
REDACT = [re.compile(p, re.I) for p in
          (r"(sk-[A-Za-z0-9]{8,})", r"(ghp_[A-Za-z0-9]{8,})",
           r"(\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b)")]


def fingerprint(testo: str) -> str:
    norm = re.sub(r"\s+", " ", testo.strip().lower())
    return hashlib.sha256(norm.encode()).hexdigest()[:16]


def redigi(testo: str) -> str:
    for rx in REDACT:
        testo = rx.sub("[REDATTO]", testo)
    return testo


def viola_regole(testo: str) -> Optional[str]:
    t = testo.lower()
    for pattern, motivo in REGOLE_DURE:
        if re.search(pattern, t):
            return motivo
    return None


# ---------------------------------------------------------------- registro tool
@dataclass
class Tool:
    nome: str
    descrizione: str
    parametri: dict          # nome -> {"tipo": str, "obbligatorio": bool}
    rischio: str = "basso"   # basso | medio | alto (alto = serve approvazione)
    costo_min: float = 1.0
    fn: Optional[Callable] = field(default=None, repr=False)


TIPI = {"str": str, "int": int, "float": (int, float), "bool": bool,
        "list": list, "dict": dict}


class RegistroTool:
    """Equivalente originale del tool-calling: schema, validazione, policy."""

    def __init__(self):
        self.tool: dict[str, Tool] = {}
        self.chiamate: list[dict] = []

    def registra(self, tool: Tool) -> None:
        if tool.nome in self.tool:
            raise ValueError(f"tool duplicato: {tool.nome}")
        self.tool[tool.nome] = tool

    def catalogo(self) -> list[dict]:
        return [{"nome": t.nome, "descrizione": t.descrizione,
                 "parametri": t.parametri, "rischio": t.rischio}
                for t in sorted(self.tool.values(), key=lambda x: x.nome)]

    def chiama(self, nome: str, args: dict, approvato: bool = False) -> dict:
        esito = {"tool": nome, "ok": False, "motivo": "", "risultato": None}
        tool = self.tool.get(nome)
        if tool is None:
            esito["motivo"] = f"tool sconosciuto: {nome}"
        else:
            motivo = viola_regole(nome + " " + json.dumps(args, ensure_ascii=False))
            if motivo:
                esito["motivo"] = f"bloccato regole dure: {motivo}"
            elif tool.rischio == "alto" and not approvato:
                esito["motivo"] = "rischio alto: serve approvazione Mirko"
            else:
                err = self._valida(tool, args)
                if err:
                    esito["motivo"] = err
                else:
                    try:
                        esito["risultato"] = tool.fn(**args) if tool.fn else "ok (dry-run)"
                        esito["ok"] = True
                    except Exception as e:  # il tool non deve mai crashare il motore
                        esito["motivo"] = f"errore tool: {type(e).__name__}: {e}"
        esito["args_redatti"] = redigi(json.dumps(args, ensure_ascii=False))
        self.chiamate.append({k: esito[k] for k in ("tool", "ok", "motivo")})
        return esito

    @staticmethod
    def _valida(tool: Tool, args: dict) -> Optional[str]:
        for k in args:
            if k not in tool.parametri:
                return f"parametro non in schema: {k}"
        for k, spec in tool.parametri.items():
            if spec.get("obbligatorio") and k not in args:
                return f"parametro obbligatorio mancante: {k}"
            if k in args:
                tipo = TIPI.get(spec.get("tipo", "str"), str)
                if isinstance(args[k], bool) and tipo is int:
                    return f"tipo errato per {k}: bool non e' int"
                if not isinstance(args[k], tipo):
                    return f"tipo errato per {k}: atteso {spec.get('tipo')}"
        return None


# ---------------------------------------------------------------- memoria
class Memoria:
    """Memoria persistente: stato atomico + log decisioni append-only hash-chain
    + ricerca per parole chiave (equivalente originale di memory_search)."""

    def __init__(self, percorso: str):
        self.percorso = percorso
        self.log = percorso + ".decisioni.jsonl"
        self.note: list[dict] = []
        if os.path.exists(percorso):
            with open(percorso, encoding="utf-8") as f:
                self.note = json.load(f).get("note", [])

    def salva(self) -> None:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(self.percorso) or ".")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"note": self.note}, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.percorso)  # atomico: mai stato corrotto a meta'

    def ricorda(self, testo: str, tag: str = "") -> dict:
        nota = {"id": fingerprint(testo + tag), "testo": redigi(testo),
                "tag": tag, "ts": int(time.time())}
        if any(n["id"] == nota["id"] for n in self.note):
            return {**nota, "duplicato": True}
        self.note.append(nota)
        self.salva()
        self._log("ricorda", nota["id"])
        return nota

    def cerca(self, query: str, max_risultati: int = 5) -> list[dict]:
        parole = [p for p in re.findall(r"\w+", query.lower()) if len(p) > 2]
        punteggi = []
        for n in self.note:
            testo = (n["testo"] + " " + n["tag"]).lower()
            score = sum(testo.count(p) for p in parole)
            if score:
                punteggi.append((score, n))
        punteggi.sort(key=lambda x: (-x[0], x[1]["id"]))
        return [{"score": s, **n} for s, n in punteggi[:max_risultati]]

    def _log(self, azione: str, dettaglio: str) -> None:
        prev = "0" * 16
        if os.path.exists(self.log):
            with open(self.log, encoding="utf-8") as f:
                righe = f.read().strip().splitlines()
            if righe:
                prev = json.loads(righe[-1])["hash"]
        voce = {"azione": azione, "dettaglio": dettaglio, "prev": prev}
        voce["hash"] = fingerprint(json.dumps(voce, sort_keys=True))
        with open(self.log, "a", encoding="utf-8") as f:
            f.write(json.dumps(voce, ensure_ascii=False) + "\n")

    def verifica_log(self) -> bool:
        if not os.path.exists(self.log):
            return True
        prev = "0" * 16
        with open(self.log, encoding="utf-8") as f:
            for riga in f:
                v = json.loads(riga)
                if v["prev"] != prev:
                    return False
                atteso = fingerprint(json.dumps(
                    {"azione": v["azione"], "dettaglio": v["dettaglio"],
                     "prev": v["prev"]}, sort_keys=True))
                if atteso != v["hash"]:
                    return False
                prev = v["hash"]
        return True


# ---------------------------------------------------------------- skill
class SkillLoader:
    """Carica skill markdown (frontmatter nome/descrizione) e le seleziona
    per pertinenza, come il sistema skill di un agente moderno."""

    def __init__(self):
        self.skill: list[dict] = []

    def carica_testo(self, testo: str, origine: str = "inline") -> dict:
        nome, desc = origine, ""
        m = re.match(r"---\s*\n(.*?)\n---", testo, re.S)
        if m:
            for riga in m.group(1).splitlines():
                if riga.startswith("name:"):
                    nome = riga.split(":", 1)[1].strip()
                if riga.startswith("description:"):
                    desc = riga.split(":", 1)[1].strip()
        skill = {"nome": nome, "descrizione": desc, "origine": origine,
                 "caratteri": len(testo)}
        self.skill.append(skill)
        return skill

    def seleziona(self, task: str, max_skill: int = 3) -> list[dict]:
        parole = set(re.findall(r"\w+", task.lower()))
        ranked = []
        for s in self.skill:
            testo = (s["nome"] + " " + s["descrizione"]).lower()
            score = len(parole & set(re.findall(r"\w+", testo)))
            if score:
                ranked.append((score, s))
        ranked.sort(key=lambda x: (-x[0], x[1]["nome"]))
        return [s for _, s in ranked[:max_skill]]


# ---------------------------------------------------------------- connettori/quota
class QuotaLedger:
    """Quota fail-closed: mai bruciare quota hero senza piano e riserva QA."""

    def __init__(self, limiti: dict[str, float]):
        self.limiti = dict(limiti)
        self.usato = {k: 0.0 for k in limiti}

    def prenota(self, risorsa: str, quantita: float, riserva: float = 0.0) -> dict:
        if risorsa not in self.limiti:
            return {"ok": False, "motivo": f"risorsa sconosciuta: {risorsa}"}
        disponibile = self.limiti[risorsa] - self.usato[risorsa] - riserva
        if quantita > disponibile:
            return {"ok": False,
                    "motivo": f"quota insufficiente {risorsa}: richiesti {quantita}, "
                              f"disponibili {disponibile} (riserva {riserva} protetta)"}
        self.usato[risorsa] += quantita
        return {"ok": True, "usato": self.usato[risorsa],
                "rimasto": self.limiti[risorsa] - self.usato[risorsa]}


class RegistroConnettori:
    """Connettori dichiarati con stato e regole: mai fingere una connessione."""

    def __init__(self):
        self.connettori: dict[str, dict] = {}

    def registra(self, nome: str, stato: str, nota: str = "") -> None:
        self.connettori[nome] = {"nome": nome, "stato": stato, "nota": nota}

    def usa(self, nome: str) -> dict:
        c = self.connettori.get(nome)
        if c is None:
            return {"ok": False, "motivo": f"connettore non registrato: {nome}"}
        if c["stato"] != "connesso":
            return {"ok": False, "motivo": f"{nome} non connesso ({c['stato']}): {c['nota']}"}
        return {"ok": True, "connettore": nome}


# ---------------------------------------------------------------- pianificatore
@dataclass
class Task:
    titolo: str
    campo: str
    minuti: float = 30.0
    ram_mb: float = 800.0
    pesante: bool = False
    dipendenze: list = field(default_factory=list)
    valore: float = 1.0  # peso 64 strati normalizzato


class Pianificatore:
    """DAG + dedup + regole dure + admission control (max 1 pesante, budget RAM)
    + merge raggruppati: l'orchestrazione che evita contesa/OOM/chat bloccata."""

    def __init__(self, budget_ram_mb: float = 5200.0, task_per_merge: int = 5):
        self.budget_ram = budget_ram_mb
        self.task_per_merge = task_per_merge

    def pianifica(self, tasks: list[Task]) -> dict:
        visti, uniche, duplicati, bloccate = {}, [], 0, []
        for t in tasks:
            motivo = viola_regole(t.titolo)
            if motivo:
                bloccate.append({"titolo": t.titolo, "motivo": motivo})
                continue
            fp = fingerprint(t.campo + "|" + t.titolo)
            if fp in visti:
                duplicati += 1
                continue
            visti[fp] = t
            uniche.append(t)
        # ordine: dipendenze prima, poi valore/minuto decrescente
        ordinate, fatte, restanti = [], set(), list(uniche)
        while restanti:
            pronte = [t for t in restanti
                      if all(d in fatte or d not in visti for d in t.dipendenze)]
            if not pronte:  # ciclo: sblocca con la migliore, segnalando
                pronte = restanti[:1]
            pronte.sort(key=lambda t: -(t.valore / max(t.minuti, 1)))
            scelta = pronte[0]
            ordinate.append(scelta)
            fatte.add(fingerprint(scelta.campo + "|" + scelta.titolo))
            restanti.remove(scelta)
        # onde anti-contesa
        onde, onda, ram_onda, pesanti_onda = [], [], 0.0, 0
        for t in ordinate:
            if onda and (ram_onda + t.ram_mb > self.budget_ram
                         or (t.pesante and pesanti_onda >= 1)):
                onde.append(onda)
                onda, ram_onda, pesanti_onda = [], 0.0, 0
            onda.append(t)
            ram_onda += t.ram_mb
            pesanti_onda += 1 if t.pesante else 0
        if onda:
            onde.append(onda)
        gruppi_merge = [ordinate[i:i + self.task_per_merge]
                        for i in range(0, len(ordinate), self.task_per_merge)]
        piano = {
            "pianificate": len(ordinate), "duplicati_rimossi": duplicati,
            "bloccate_regole": bloccate, "onde": len(onde),
            "max_ram_onda_mb": max((sum(t.ram_mb for t in o) for o in onde), default=0),
            "max_pesanti_onda": max((sum(1 for t in o if t.pesante) for o in onde), default=0),
            "gruppi_merge": len(gruppi_merge),
            "approvazioni_mirko": len(gruppi_merge),
            "ordine": [t.titolo for t in ordinate],
        }
        piano["hash"] = fingerprint(json.dumps(piano, sort_keys=True, ensure_ascii=False))
        return piano


# ---------------------------------------------------------------- contesto
def compatta_contesto(testo: str, budget_caratteri: int = 4000) -> dict:
    """Compattazione: invarianti sempre in testa, poi righe piu' informative
    (numeri/decisioni) fino a budget. Mai perdere le regole dure."""
    testa = "INVARIANTI AION:\n" + "\n".join("- " + i for i in INVARIANTI)
    righe = [r.strip() for r in testo.splitlines() if r.strip()]
    def punteggio(r: str) -> int:
        return (3 if re.search(r"\d", r) else 0) + \
               (2 if re.search(r"(decis|regola|mai|sempre|gate|fail|pass)", r, re.I) else 0)
    righe.sort(key=lambda r: -punteggio(r))
    scelto, totale = [], len(testa)
    for r in righe:
        if totale + len(r) + 1 > budget_caratteri:
            continue
        scelto.append(redigi(r))
        totale += len(r) + 1
    compatto = testa + "\n---\n" + "\n".join(scelto)
    return {"testo": compatto, "caratteri_prima": len(testo),
            "caratteri_dopo": len(compatto),
            "riduzione_pct": round(100 * (1 - len(compatto) / max(len(testo), 1)), 1)}


# ---------------------------------------------------------------- audit consegne
def audit_consegne(cartelle: list[str]) -> dict:
    """Una consegna agente e' completa solo con gate+report+script+prima/dopo."""
    complete, incomplete = 0, []
    for c in cartelle:
        try:
            file = os.listdir(c)
        except OSError:
            incomplete.append({"cartella": c, "manca": ["cartella"]})
            continue
        manca = []
        if not any(f == "gate.json" for f in file):
            manca.append("gate.json")
        if not any(f.endswith("report.md") for f in file):
            manca.append("report.md")
        if not any(f.endswith((".py", ".mjs", ".js")) for f in file):
            manca.append("script")
        if not any("prima-dopo" in f for f in file):
            manca.append("prima-dopo")
        if manca:
            incomplete.append({"cartella": os.path.basename(c), "manca": manca})
        else:
            complete += 1
    return {"totale": len(cartelle), "complete": complete, "incomplete": incomplete}


# ---------------------------------------------------------------- tool AION pronti
def registro_aion() -> RegistroTool:
    """Catalogo strumenti AION livello Muse, pronti da agganciare al motore."""
    r = RegistroTool()
    def _gate(saturazione: float, dettaglio: float, contrasto: float) -> dict:
        return {"pass_pixel": saturazione >= 0.30 and dettaglio >= 0.025
                and contrasto >= 0.14,
                "benchmark": BENCHMARK}
    r.registra(Tool("gate_benchmark", "Gate pixel+benchmark Mecha Cat",
                    {"saturazione": {"tipo": "float", "obbligatorio": True},
                     "dettaglio": {"tipo": "float", "obbligatorio": True},
                     "contrasto": {"tipo": "float", "obbligatorio": True}},
                    fn=_gate))
    r.registra(Tool("memoria_cerca", "Cerca nella memoria AION",
                    {"query": {"tipo": "str", "obbligatorio": True}}))
    r.registra(Tool("memoria_ricorda", "Salva una nota in memoria persistente",
                    {"testo": {"tipo": "str", "obbligatorio": True},
                     "tag": {"tipo": "str"}}))
    r.registra(Tool("pianifica_task", "Pianifica backlog con dedup/onde/merge",
                    {"task": {"tipo": "list", "obbligatorio": True}}))
    r.registra(Tool("quota_prenota", "Prenota quota hero fail-closed",
                    {"risorsa": {"tipo": "str", "obbligatorio": True},
                     "quantita": {"tipo": "float", "obbligatorio": True},
                     "riserva": {"tipo": "float"}}))
    r.registra(Tool("skill_seleziona", "Seleziona skill pertinenti al task",
                    {"task": {"tipo": "str", "obbligatorio": True}}))
    r.registra(Tool("contesto_compatta", "Compatta contesto preservando invarianti",
                    {"testo": {"tipo": "str", "obbligatorio": True},
                     "budget_caratteri": {"tipo": "int"}}))
    r.registra(Tool("audit_consegne", "Audit completezza consegne agenti",
                    {"cartelle": {"tipo": "list", "obbligatorio": True}}))
    r.registra(Tool("merge_raggruppato", "Prepara merge raggruppato (serve ok Mirko)",
                    {"gruppo": {"tipo": "str", "obbligatorio": True}},
                    rischio="alto"))
    r.registra(Tool("render_hero", "Render hero sculpt/acting (pesante, 1 alla volta)",
                    {"shot": {"tipo": "str", "obbligatorio": True}},
                    rischio="medio", costo_min=60))
    return r
