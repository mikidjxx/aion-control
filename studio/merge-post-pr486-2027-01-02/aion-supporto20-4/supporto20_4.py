#!/usr/bin/env python3
"""Supporto20-4 — Finisher AION: supporta le attivita' per finire prima e meglio.

Modulo originale sola stdlib. Non crea un'altra proof scollegata e non
sostituisce gli agenti: li fa chiudere.
  1. Definition of Done prima di partire (gate/report/prima-dopo/script).
  2. Percorso critico sull'obiettivo: livello animazione 55,1/100 -> 100
     FILM-3D (120 assurdo); i colli di bottiglia forme/ambienti/acting
     partono prima del post cosmetico.
  3. Scope ladder: se una task e' lunga e a basso impatto si taglia lo
     "should/could", mai il "must" qualita' (forme/acting/dettaglio).
  4. Proxy-gate al 5% del costo: il debole si scopre presto, retry solo
     sul segmento bocciato, max 3 tentativi poi escalation a Mirko.
  5. Help-pack per asse debole con helper nominato e consiglio concreto.
  6. Dedup fingerprint (duplicato = cache/helper), regole dure fail-closed.
  7. Onde anti-contesa: max 1 job pesante, RAM <= 5.200 MB, riserva chat.
  8. Merge raggruppati ~5 task = 1 approvazione Mirko.
"""
from __future__ import annotations
import hashlib, json, re, unicodedata
from dataclasses import dataclass, field, asdict

LIVELLO = 55.1
OBIETTIVO = 100.0
RAM_BUDGET_MB = 5200
MAX_PESANTI_ONDA = 1
MAX_TASK_ONDA = 4

# asse: (score Monitor, peso 64 strati Mirko, helper, consiglio concreto)
ASSI = {
    "forme":     (45, 12, "Sculpt/Strand", "sculpt topologia pulita + strand veri, mai subdivision su mesh mergiate (=OOM)"),
    "ambienti":  (48, 10, "RenderProsp/ShaderAmbienti", "profondita' 1/Z vera, pubblico/lava/fossato in scena"),
    "acting":    (52, 12, "Qualita2/Agente4", "shapekey + interno bocca/denti, camera vicina, margini >=24px, scala 1,615"),
    "suoni_vfx": (55, 4,  "EffettiSpeciali/Audio", "VFX in scena su sculpt, audio sync -14 LUFS ogni proof"),
    "movimenti": (58, 6,  "Fisica/IK", "foot-plant IK penetrazione 0, follow-through cloth/criniera"),
    "shader":    (62, 6,  "MaterialiPBR/TexturePBR", "materiali in scena dettaglio >=0,040 poi 0,056, niente post cosmetico"),
    "dettaglio": (60, 10, "DettagliGrafica/Filtri64", "dettaglio in scena, 64 micro-strati compilati LUT"),
    "colori":    (74, 4,  "PostProcessing", "LUT via ciano Aion, oro/rosso occhio rivale protetti"),
}
assert sum(v[1] for v in ASSI.values()) == 64, "regola Mirko: pesi somma 64"

INVARIANTI = ("Aion sinistra 2,6m 1 dente oro cravatta oro via ciano; rivale destra "
              "4,2m scala 1,615 solo occhio destro anatomico rosso, sinistro cicatrice; "
              "esattamente 1 megalodonte; niente testo in scena; flash <=3/s")
SOGLIE = "benchmark Mecha Cat: saturazione >=0,337 dettaglio >=0,0562 contrasto >=0,155; monitor dettaglio >=0,025"

VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax", "hunyuan",
           "kaggle pubblicabile", "pagamento")

DOD = ("prima/dopo visibile", "gate JSON misurato", "report con gap onesto",
       "script/modulo riproducibile", "invarianti arena rispettati",
       "frozen 0", "audio -14 LUFS se video", "merge raggruppato con ok Mirko")


@dataclass
class Task:
    nome: str
    asse: str
    minuti: float
    ram_mb: int
    pesante: bool = False
    impatto: float = 1.0          # guadagno atteso sulla barra
    dipendenze: tuple = ()
    tentativi: int = 0

    @property
    def fingerprint(self) -> str:
        s = unicodedata.normalize("NFKD", self.nome.lower())
        s = re.sub(r"[^a-z0-9]+", " ", s).strip()
        return hashlib.sha256(f"{self.asse}|{s}".encode()).hexdigest()[:16]


def vietata(t: Task) -> str | None:
    n = t.nome.lower()
    for v in VIETATE:
        if v in n:
            return v
    return None


def priorita(t: Task) -> float:
    score, peso, _, _ = ASSI[t.asse]
    gap = max(0.0, 85.0 - score)                 # distanza da "vicino benchmark"
    collo = 1.5 if score < 55 else 1.0           # bonus colli di bottiglia
    return round(peso * gap * t.impatto * collo / max(t.minuti, 1.0), 4)


def scope_ladder(t: Task) -> tuple[float, str]:
    """Taglia lo scope, mai la qualita': lunga+basso impatto -> -30% minuti."""
    if t.minuti > 45 and t.impatto < 0.8 and t.asse not in ("forme", "acting"):
        return round(t.minuti * 0.7, 1), "scope ridotto -30% (must preservato)"
    return t.minuti, "scope pieno"


def help_pack(t: Task) -> dict:
    score, peso, helper, consiglio = ASSI[t.asse]
    minuti, nota = scope_ladder(t)
    return {
        "task": t.nome, "asse": t.asse, "score_asse": score, "peso64": peso,
        "helper": helper, "consiglio": consiglio, "nota_scope": nota,
        "minuti_pianificati": minuti,
        "proxy_gate": "gate economico al 5% del costo prima del render pieno",
        "rescue": "retry solo segmento bocciato, max 3, poi escalation Mirko",
        "invarianti": INVARIANTI, "soglie": SOGLIE, "definition_of_done": list(DOD),
    }


def pianifica(tasks: list[Task]) -> dict:
    """Finisher: triage -> percorso critico -> onde anti-contesa -> merge."""
    visti, pianificate, duplicati, bloccate, escalation = {}, [], [], [], []
    for t in tasks:
        v = vietata(t)
        if v:
            bloccate.append({"task": t.nome, "regola": v}); continue
        if t.tentativi >= 3:
            escalation.append(t.nome); continue
        if t.fingerprint in visti:
            duplicati.append(t.nome); continue
        visti[t.fingerprint] = t
        pianificate.append(t)

    pianificate.sort(key=lambda t: (-priorita(t), t.nome))

    onde, corrente, ram, pesanti = [], [], 0, 0
    for t in pianificate:
        if corrente and (len(corrente) >= MAX_TASK_ONDA
                         or ram + t.ram_mb > RAM_BUDGET_MB
                         or (t.pesante and pesanti >= MAX_PESANTI_ONDA)):
            onde.append(corrente); corrente, ram, pesanti = [], 0, 0
        corrente.append(t); ram += t.ram_mb; pesanti += int(t.pesante)
    if corrente:
        onde.append(corrente)

    # Modello dichiarato VM 4 vCPU/7,8 GiB: naive tutto insieme = thrash swap.
    minuti_eff = {t.nome: scope_ladder(t)[0] * (0.8 if ASSI[t.asse][0] < 60 else 1.0)
                  for t in pianificate}          # helper soccorre i deboli -20%
    makespan = sum(max((minuti_eff[t.nome] for t in onda), default=0) for onda in onde)
    naive_ram = sum(t.ram_mb for t in tasks)
    naive_min = sum(t.minuti for t in tasks) / 4 * (3.2 if naive_ram > 7800 else 1.0)

    return {
        "livello": LIVELLO, "obiettivo": OBIETTIVO,
        "pianificate": len(pianificate), "duplicati_cache": len(duplicati),
        "bloccate_regole": bloccate, "escalation_mirko": escalation,
        "onde": [[t.nome for t in o] for o in onde],
        "ram_max_onda_mb": max((sum(t.ram_mb for t in o) for o in onde), default=0),
        "pesanti_max_onda": max((sum(t.pesante for t in o) for o in onde), default=0),
        "help_pack": [help_pack(t) for t in pianificate],
        "tempo_modello_min": round(makespan, 1),
        "tempo_naive_modello_min": round(naive_min, 1),
        "speedup_modello": round(naive_min / makespan, 2) if makespan else 0,
        "ram_naive_mb": naive_ram,
        "gruppi_merge": (len(pianificate) + 4) // 5,
        "ordine_critico": [t.nome for t in pianificate[:8]],
    }


if __name__ == "__main__":
    demo = [Task("sculpt testa Aion", "forme", 60, 2400, True, 1.4),
            Task("post cosmetico lungo", "colori", 90, 900, False, 0.4),
            Task("acting morso camera vicina", "acting", 50, 2200, True, 1.3),
            Task("compra GPU con carta", "shader", 10, 100)]
    print(json.dumps(pianifica(demo), indent=1, ensure_ascii=False)[:1200])
