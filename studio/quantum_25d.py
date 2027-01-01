"""Quantum AION guardato: ottimizzazione combinatoria, mai render.

Batch 3 (2027-01-02):
1. Open Quantum Public: $50 Spark/90 giorni, no carta, QPU reali, ma
   circuiti/risultati pubblici/non confidenziali: solo problemi
   non sensibili anonimizzati, costo stimato prima, mai top-up.
2. Simulatori qBraid/Pasqal: qBraid Free 100 CPU-h/mese, 100 job/giorno
   per simulatore (25 GPU-sim), 15GB; Pasqal Explorer EMU_FREE CPU,
   max 10 concorrenti. QPU qBraid a crediti: guard zero-spese.
3. EuroHPC Quantum Access Pilot: candidatura gratuita industria UE,
   cut-off mensili, progetti 3/6 mesi, pacchetto proposta generato.

Onesto: QPU non accelera render/video/immagini. Uso AION possibile:
QUBO per palette/layout/quote/scheduling, sempre confrontato con
simulated annealing classico interno; se classico vince, resta classico.
"""
from __future__ import annotations
import itertools, json, math, random, re

SENSIBILI = re.compile(r"(token|secret|password|api[_ -]?key|iban|email|"
                       r"cliente|personale|proprietari|segreto)", re.I)
# Prezzi Public ufficiali 2027-01-02: task + shot (USD).
BACKENDS = {
 "rigetti-cepheus-1-108q": dict(task=.18, shot=.000255, qubit=108),
 "iqm-garnet": dict(task=.18, shot=.00087, qubit=20),
 "iqm-emerald": dict(task=.18, shot=.00096, qubit=54),
 "aqt-ibex-q1": dict(task=.18, shot=.0141, qubit=12),
 "ionq-forte-1": dict(task=.18, shot=.048, qubit=36),
}
NODI = [
 dict(id="open-quantum-public", stato="da-attivare", tipo="qpu-reale-pubblica",
      quota="$50 Spark/90 giorni no carta, scadenza 90d dal claim",
      nota="solo non sensibile; attribuzione lavori tecnici; mai top-up"),
 dict(id="qbraid-simulator-free", stato="attivo-verificato", tipo="simulatore",
      quota="100 CPU-h/mese, 100 job/giorno/simulatore, 25 circuiti GPU-sim, 15GB",
      nota="live 2027-01-02 Free, crediti 0, usage billing OFF, QIR Bell costo 0; QPU bloccate"),
 dict(id="pasqal-emu-free", stato="da-attivare", tipo="simulatore-analogico",
      quota="EMU_FREE CPU, max 10 job concorrenti, coda bassa priorita'",
      nota="Explorer free; FRESNEL/contratto fuori"),
 dict(id="eurohpc-quantum-pilot", stato="manuale", tipo="candidatura-qpu-ue",
      quota="gratis se approvata, cut-off mensili, progetto 3/6 mesi",
      nota="industria UE ammessa; quota dipende da proposta/sistema"),
 dict(id="ibm-open", stato="manuale", tipo="qpu-reale",
      quota="10 min/28 giorni; promo 180 min/12 mesi se idoneo",
      nota="carta verifica possibile: stop se richiesta; learning/exploration"),
 dict(id="dwave-leap-trial", stato="manuale", tipo="demo",
      quota="trial demo, nessun token API problemi arbitrari",
      nota="LaunchPad 3 mesi solo candidatura qualificata"),
 dict(id="quantum-inspire", stato="manuale", tipo="qpu-reale",
      quota="free", nota="termini non commerciali: escluso pubblicazione"),
 dict(id="classico-interno", stato="attivo-verificato", tipo="simulated-annealing",
      quota="illimitata VM", nota="baseline obbligatoria e fallback"),
]

def costo_open_quantum(backend: str, shots: int) -> float:
    if backend not in BACKENDS: raise ValueError("backend sconosciuto")
    if not 1 <= shots <= 100000: raise ValueError("shots fuori range")
    b=BACKENDS[backend]; return round(b["task"]+b["shot"]*shots, 6)

def guard_pubblico(descrizione: str, backend: str, shots: int,
                   saldo_spark: float, conferma_pubblico: bool=False) -> tuple[bool,str]:
    if SENSIBILI.search(descrizione or ""):
        return False, "bloccato: possibile dato sensibile/proprietario in Public Compute"
    if not conferma_pubblico:
        return False, "bloccato: serve conferma esplicita circuito/risultato pubblico"
    costo=costo_open_quantum(backend, shots)
    if costo > saldo_spark:
        return False, f"bloccato: costo ${costo} > saldo Spark ${saldo_spark}; mai top-up"
    return True, f"ok pubblico non sensibile, costo stimato ${costo}"

def energia(qubo: dict, x: tuple[int,...]) -> float:
    e=0.0
    for (i,j),w in qubo.items(): e += w*x[i]*(x[j] if j>=0 else 1)
    return e

def risolvi_classico(qubo: dict, n: int, seed: int=7) -> dict:
    """Simulated annealing deterministico; esatto per n<=20 come controllo."""
    rng=random.Random(seed); x=[rng.randint(0,1) for _ in range(n)]
    best=tuple(x); be=energia(qubo,best)
    for step in range(4000):
        i=rng.randrange(n); y=x.copy(); y[i]^=1
        d=energia(qubo,tuple(y))-energia(qubo,tuple(x))
        if d<=0 or rng.random()<math.exp(-d/max(.01,1-step/4000)):
            x=y
            if energia(qubo,tuple(x))<be: best,be=tuple(x),energia(qubo,tuple(x))
    esatto=None
    if n<=20:
        esatto=min((energia(qubo,c),c) for c in itertools.product([0,1],repeat=n))
        if esatto[0]<be: best,be=esatto[1],esatto[0]
    return dict(soluzione=list(best), energia=round(be,6), metodo="simulated-annealing+controllo-esatto" if esatto else "simulated-annealing")

def qaoa_qasm(n: int, gamma: float=.5, beta: float=.5) -> str:
    """Circuito QAOA generico senza dati: solo struttura anonimizzata."""
    lines=["OPENQASM 3.0;",'include "stdgates.inc";',f"qubit[{n}] q;",f"bit[{n}] c;"]
    lines += [f"h q[{i}];" for i in range(n)]
    lines += [f"rz({gamma}) q[{i}];" for i in range(n)]
    lines += [f"rx({beta}) q[{i}];" for i in range(n)]
    lines += [f"c[{i}] = measure q[{i}];" for i in range(n)]
    return "\n".join(lines)+"\n"

def pacchetto_eurohpc() -> dict:
    return dict(
      titolo="AION combinatorial optimisation for animation layout scheduling",
      applicant="Mirko / AION-STUDIO, Italy (industry/SME status to confirm in portal)",
      durata_mesi=3, uso="pilot testing/development, non-sensitive synthetic QUBO",
      problema="palette/layout/quota scheduling encoded as QUBO; classical SA baseline",
      risorse="request smallest QPU-hour range for selected system; shots/depth in portal form",
      dati="synthetic/public only; no personal/proprietary data",
      deliverable="benchmark QPU vs classical SA: energy, shots, queue, reproducibility",
      nota="QPU does not accelerate rendering/video; feasibility experiment only",
      portale="https://access.eurohpc-ju.europa.eu/calls/59")

def stato() -> dict:
    return dict(nodi=NODI, regola="zero spese/carta; Public solo non sensibile; "
                "QPU mai render/video; baseline classica obbligatoria")
if __name__=="__main__": print(json.dumps(stato(),indent=1,ensure_ascii=False))
