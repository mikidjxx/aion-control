"""OttimizzaAgenti5 — aiutante degli altri agenti AION (originale, stdlib).

Non sostituisce gli agenti: li aiuta prima che partano.
1) Dedup per hash contenuto (stesso lavoro mai due volte).
2) Pacchetti-aiuto condivisi: input costosi (plate, LUT64, gate, palette)
   preparati una volta e riusati da tutti gli agenti che li chiedono.
3) Admission control: max 1 job pesante alla volta (VM 4 vCPU, niente OOM),
   job leggeri in parallelo limitato; chat sempre reattiva.
4) Priorita' con punteggio 64 strati (8 famiglie x 8): dettaglio/acting
   pesano di piu' perche' sono il collo di bottiglia verso il benchmark.
5) Regole dure fail-closed: niente carta/spesa, niente YouTube diretto,
   EverX evitato, pubblicazione solo manuale.
6) Gate prima della consegna: asse debole nominato, rigenera solo il bocciato.
"""
from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field

VIETATE = ("carta", "pagamento", "youtube diretto", "everx", "minimax", "hunyuan")
PESI_64 = {  # 8 famiglie, somma pesi = 64 (regola Mirko: 64 strati, non 7)
    "dettaglio": 14, "acting": 12, "forme": 10, "shader": 8,
    "movimenti": 8, "ambienti": 5, "suoni": 4, "colori": 3,
}
assert sum(PESI_64.values()) == 64

@dataclass
class Task:
    agente: str
    campo: str
    titolo: str
    costo: float            # unita' di lavoro stimate (minuti CPU equivalenti)
    pesante: bool = False   # render/sculpt: serializzato
    aiuti: tuple = ()       # pacchetti condivisi richiesti
    punteggi: dict = field(default_factory=dict)  # famiglia -> 0..1

    @property
    def chiave(self) -> str:
        grezzo = f"{self.campo}|{self.titolo.strip().lower()}|{sorted(self.aiuti)}"
        return hashlib.sha256(grezzo.encode()).hexdigest()[:16]

    @property
    def priorita64(self) -> float:
        return sum(PESI_64[f] * min(1.0, max(0.0, self.punteggi.get(f, 0.0)))
                   for f in PESI_64)

    def vietata(self) -> str | None:
        t = self.titolo.lower()
        return next((v for v in VIETATE if v in t), None)

class AiutanteAgenti:
    """Prepara il terreno: dedup, aiuti condivisi, ordine, budget."""
    def __init__(self, costo_aiuto: float = 6.0, paralleli_leggeri: int = 3):
        self.costo_aiuto = costo_aiuto
        self.paralleli_leggeri = paralleli_leggeri
        self.cache_aiuti: dict[str, int] = {}   # aiuto -> riusi

    def pianifica(self, tasks: list[Task]) -> dict:
        bloccate, viste, uniche = [], {}, []
        for t in tasks:
            if (v := t.vietata()):
                bloccate.append({"agente": t.agente, "titolo": t.titolo, "regola": v})
            elif t.chiave in viste:
                viste[t.chiave]["duplicati_rimossi"] += 1
            else:
                viste[t.chiave] = {"duplicati_rimossi": 0}
                uniche.append(t)
        # pacchetti-aiuto: preparati una volta sola, riusati da tutti
        aiuti_richiesti = {}
        for t in uniche:
            for a in t.aiuti:
                aiuti_richiesti[a] = aiuti_richiesti.get(a, 0) + 1
        costo_aiuti = len(aiuti_richiesti) * self.costo_aiuto
        riusi = sum(n - 1 for n in aiuti_richiesti.values())
        # ordine: priorita' 64 decrescente; pesanti serializzati, leggeri a gruppi
        ordinate = sorted(uniche, key=lambda t: -t.priorita64)
        ondate, leggeri = [], []
        for t in ordinate:
            if t.pesante:
                if leggeri: ondate.append(leggeri); leggeri = []
                ondate.append([t])
            else:
                leggeri.append(t)
                if len(leggeri) == self.paralleli_leggeri:
                    ondate.append(leggeri); leggeri = []
        if leggeri: ondate.append(leggeri)
        lavoro = sum(t.costo for t in uniche) + costo_aiuti
        # modello tempo: ondata leggera = max dei costi (parallelo), pesante = costo
        tempo = sum(max(t.costo for t in o) for o in ondate) + costo_aiuti
        return {
            "task_in": len(tasks), "task_uniche": len(uniche),
            "duplicati_rimossi": sum(v["duplicati_rimossi"] for v in viste.values()),
            "bloccate_regole": bloccate,
            "aiuti_condivisi": aiuti_richiesti, "riusi_aiuti": riusi,
            "costo_aiuti_una_volta": costo_aiuti,
            "lavoro_totale": round(lavoro, 1), "tempo_modello": round(tempo, 1),
            "ondate": [[t.agente for t in o] for o in ondate],
            "ordine": [{"agente": t.agente, "campo": t.campo,
                        "priorita64": round(t.priorita64, 1),
                        "pesante": t.pesante} for t in ordinate],
        }

def baseline_naive(tasks: list[Task], costo_aiuto: float = 6.0) -> dict:
    """Senza aiutante: ognuno rifa' tutto, aiuti ricreati per agente, tutti
    partono insieme su 4 vCPU. Simulazione processor-sharing dichiarata:
    capacita' 4 unita', max 1/job; con >=2 job pesanti attivi insieme
    thrash RAM/swap storico AION -> velocita' globale x0.45."""
    restanti = [[t.costo + costo_aiuto * len(t.aiuti), t.pesante] for t in tasks]
    lavoro = sum(r[0] for r in restanti)
    tempo = 0.0
    while restanti:
        n = len(restanti)
        pesanti = sum(1 for r in restanti if r[1])
        capacita = 4.0 * (0.45 if pesanti >= 2 else 1.0)
        rate = min(1.0, capacita / n)
        dt = min(r[0] for r in restanti) / rate
        tempo += dt
        restanti = [[r[0] - rate * dt, r[1]] for r in restanti if r[0] - rate * dt > 1e-9]
    return {"lavoro_totale": round(lavoro, 1), "tempo_modello": round(tempo, 1)}
