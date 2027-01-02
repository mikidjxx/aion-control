"""AION SupportoAvanzato1 — supporto avanzato a tutte le task.

Modulo originale stdlib pura. Non crea un altro render: aiuta ogni agente
prima, durante e dopo la task.
- Prima: brief compatto con invarianti, asse debole, helper mirato, budget.
- Durante: admission control (max 1 pesante, RAM/core budget, riserva chat),
  dedup hash, cache input condivisi, regole dure fail-closed.
- Dopo: gate proxy->hero, retry solo segmento bocciato (max 3, poi Mirko),
  consegna standard prima/dopo+gate+report+script, merge raggruppati ~5 task.
Priorita' 64 strati (regola Mirko): 8 famiglie x 8 micro-controlli.
"""
from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field

INVARIANTI = [
    "Aion sinistra 2.6m, 1 dente oro, cravatta oro gazelle, via ciano",
    "Rivale destra 4.2m scala 1.615, solo occhio destro anatomico rosso, sinistro cicatrice",
    "Arena vulcano, fossato turchese, esattamente 1 megalodonte, niente testo",
    "Benchmark Mecha Cat: sat>=0.337 dettaglio>=0.056 contrasto>=0.155, frozen 0, audio -14 LUFS",
    "Conversazione Mirko italiano; inglese solo contenuti pubblici",
]
REGOLE_DURE = ["carta", "spesa", "youtube diretto", "everx", "minimax", "hunyuan",
               "kaggle pubblicabile", "password in chat"]
# 64 strati: peso per famiglia (somma 64)
FAMIGLIE_64 = {"dettaglio": 14, "acting": 12, "forme": 10, "shader": 8,
               "movimenti": 8, "ambienti": 5, "suoni": 4, "colori": 3}
HELPER = {
    "dettaglio": "DettagliGrafica2 (dettaglio 0.055) + filtri64 LUT",
    "acting": "Qualita2 peso/contatto + shapekey + camera vicina margini>=24px",
    "forme": "Sculpt teste/mani + shell-strand, mai subdivision mesh mergiate (OOM)",
    "shader": "Loader 32 materiali in scena Godot/Blender, non solo post",
    "movimenti": "Foot IK + easing/spring, jerk basso, frozen 0",
    "ambienti": "Parallasse 1/Z, pubblico/lava/cielo, profondita vera",
    "suoni": "pyloudnorm -14 LUFS, sync cue <=11ms",
    "colori": "LUT AION 64 strati, clipping <=8%, via ciano Aion",
    "gpu": "GPUReplace1-5 + ZeroGPU hero 231/300s + Flow #flow, niente carta",
    "sito": "Fix staging CampoSitoExtra1/2, touch 44px, caption salvata",
    "tool": "Merge ogni 3 tool, licenza commerciale Italia verificata",
    "crea-video": "Tasti con feedback immediato, guard dati non pronti, checklist",
}
BUDGET = {"core": 3.2, "ram_mb": 5200, "pesanti_max": 1, "leggeri_max": 3,
          "riserva_chat_core": 0.8}

@dataclass
class Task:
    nome: str
    campo: str
    asse_debole: str = "dettaglio"
    pesante: bool = False
    cpu_min: float = 30.0
    ram_mb: float = 800.0
    valore: float = 5.0  # 0..10 impatto qualita visibile
    dipendenze: list = field(default_factory=list)
    testo: str = ""
    def fingerprint(self) -> str:
        raw = f"{self.campo}|{self.asse_debole}|{self.testo or self.nome}".lower()
        return hashlib.sha256(raw.encode()).hexdigest()[:16]
    def vietata(self) -> str | None:
        t = (self.nome + " " + self.testo).lower()
        return next((r for r in REGOLE_DURE if r in t), None)
    def punteggio64(self) -> float:
        base = FAMIGLIE_64.get(self.asse_debole, 6)
        return round(base * (0.5 + self.valore / 10.0), 2)

def brief_compatto(task: Task) -> str:
    helper = HELPER.get(task.asse_debole) or HELPER.get(task.campo, "gate monitor + asse debole")
    righe = [f"TASK {task.nome} [{task.campo}] asse debole: {task.asse_debole}",
             f"HELPER: {helper}",
             f"BUDGET: cpu~{task.cpu_min:.0f}min ram~{task.ram_mb:.0f}MB pesante={task.pesante}",
             "INVARIANTI: " + "; ".join(INVARIANTI),
             "CONSEGNA: prima/dopo PNG + proof + gate.json + report.md + script; "
             "retry solo segmento bocciato max 3 poi escalation Mirko; "
             "merge raggruppato con approvazione Mirko; zero spend, niente carta."]
    return "\n".join(righe)

def pianifica(tasks: list[Task]) -> dict:
    """Dedup, blocco regole, onde anti-contesa, merge raggruppati."""
    visti, uniche, duplicati, bloccate = {}, [], [], []
    for t in tasks:
        if t.vietata():
            bloccate.append({"nome": t.nome, "regola": t.vietata()}); continue
        fp = t.fingerprint()
        if fp in visti:
            duplicati.append({"nome": t.nome, "duplicato_di": visti[fp]}); continue
        visti[fp] = t.nome; uniche.append(t)
    # priorita: punteggio64 per minuto CPU, pesanti colli di bottiglia prima
    uniche.sort(key=lambda t: -(t.punteggio64() / max(t.cpu_min, 1)))
    onde, corrente, ram_onda, pesanti_onda = [], [], 0.0, 0
    for t in uniche:
        pieno = (len(corrente) >= 1 + BUDGET["leggeri_max"]
                 or ram_onda + t.ram_mb > BUDGET["ram_mb"]
                 or (t.pesante and pesanti_onda >= BUDGET["pesanti_max"]))
        if pieno and corrente:
            onde.append(corrente); corrente, ram_onda, pesanti_onda = [], 0.0, 0
        corrente.append(t); ram_onda += t.ram_mb; pesanti_onda += int(t.pesante)
    if corrente: onde.append(corrente)
    gruppi_merge = [ [t.nome for t in uniche[i:i+5]] for i in range(0, len(uniche), 5) ]
    return {
        "pianificate": [t.nome for t in uniche],
        "duplicati_rimossi": duplicati, "bloccate_regole": bloccate,
        "onde": [[t.nome for t in o] for o in onde],
        "max_pesanti_per_onda": max((sum(t.pesante for t in o) for o in onde), default=0),
        "picco_ram_onda_mb": max((sum(t.ram_mb for t in o) for o in onde), default=0),
        "gruppi_merge": gruppi_merge, "approvazioni_mirko": len(gruppi_merge),
        "brief": {t.nome: brief_compatto(t) for t in uniche},
        "helper_assegnati": {t.nome: HELPER.get(t.asse_debole) or HELPER.get(t.campo, "gate monitor")
                             for t in uniche},
    }

def retry_decisione(tentativi: int, gate_pass: bool) -> str:
    if gate_pass: return "consegna"
    return "retry_solo_segmento_bocciato" if tentativi < 3 else "escalation_mirko"
