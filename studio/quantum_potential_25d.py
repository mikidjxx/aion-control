"""Potenzialita' quantum AION batch 3 (2027-01-02): oltre i nodi noti.

Quandela ESCLUSO per scelta di Mirko: mai reintrodurlo.
Onesto: nessuna QPU accelera render/video/immagini. Valore reale oggi:
1. Scheduler H24 quantum-inspired ESATTO (branch&bound QUBO) per quote
   condivise/conflitti, con adapter OR-Tools CP-SAT Apache-2.0 opzionale
   (install pesante ~248MB: solo PC/Tesser, mai obbligatorio in VM).
2. Simulatore QAOA statevector locale numpy (RAM guard 16*2^n byte):
   misura probabilita' ottimo vs classico, zero quota, H24.
3. Nuovi nodi verificati: Quanter Free (simulatore API, termini
   commerciali non trovati -> quarantena sintetico) e CINECA SOL/TGCC
   HPC Italia/UE (manuale, accesso in arrivo / open research gratuito).
   Azure Quantum escluso: workspace pay-as-you-go + storage a consumo.
"""
from __future__ import annotations
import itertools, json, math, random, time
from functools import lru_cache

NODI_NUOVI = [
 dict(id="scheduler-h24-esatto", stato="attivo-verificato", tipo="quantum-inspired-locale",
      quota="illimitata VM, n<=28 esatto", licenza="codice AION; OR-Tools Apache-2.0 opzionale",
      nota="quote/conflitti H24; batte greedy/SA o dichiara pari; mai QPU render"),
 dict(id="qaoa-statevector-locale", stato="attivo-verificato", tipo="simulatore-locale",
      quota="illimitata VM, n<=16 RAM guard", licenza="numpy BSD; dimod/dwave-samplers Apache-2.0 opzionali",
      nota="benchmark probabilita' ottimo; simulazione classica, nessun vantaggio quantistico rivendicato"),
 dict(id="quanter-free-quarantena", stato="manuale", tipo="simulatore-api",
      quota="Free no carta: 300 esperimenti/mese, 40 CPU-h/mese, 26 qubit, API piccoli circuiti senza key",
      licenza="termini commerciali NON trovati 2027-01-02",
      nota="quarantena: solo circuiti sintetici non sensibili, mai automatico/commerciale finche' termini non verificati; QPU reali non ancora disponibili"),
 dict(id="cineca-sol-hpc", stato="manuale", tipo="qpu-hpc-italia",
      quota="SOL Pasqal a CINECA Bologna via Leonardo/Slurm; chi/costo/come: coming soon (doc Pasqal)",
      licenza="accesso HPC pubblico IT/UE, condizioni da call",
      nota="pacchetto candidatura pronto; TGCC Francia free open-research R&D UE via eDARI/EuroHPC"),
 dict(id="azure-quantum-escluso", stato="bloccato", tipo="qpu-cloud",
      quota="crediti solo candidatura; workspace pay-as-you-go, storage a consumo",
      licenza="termini Azure", nota="escluso zero-spese/carta: mai attivare senza scelta esplicita Mirko"),
]

# --- Scheduler H24: selezione job sotto quote condivise + conflitti ---
# job: (id, valore, {risorsa: consumo}, ora preferita)
JOBS_H24 = [
 ("ltx-hero",100,{"zerogpu":156},6),("wan-keyshot",80,{"zerogpu":75},7),
 ("zimage-keyframe",55,{"zerogpu":60},8),("qwen-keyframe",60,{"zerogpu":120},8),
 ("clod-img-1",40,{"clod":1},9),("clod-img-2",38,{"clod":1},10),
 ("clod-img-3",36,{"clod":1},11),("clod-img-4",34,{"clod":1},12),
 ("clod-img-5",32,{"clod":1},13),("clod-video-test",70,{"clod_video":1},14),
 ("gemini-qa-batch",65,{"gemini":40},9),("groq-storyboard",50,{"groq":20},5),
 ("vaaya-tts-en",45,{"vaaya_tts":1500},15),("flow-manuale-5clip",85,{"manuale_min":35},10),
 ("vids-manuale",75,{"manuale_min":25,"vids_pool":1},16),
 ("render-cpu-pesante",90,{"ram_gb":5,"cpu_h":3},2),
 ("render-cpu-leggero",60,{"ram_gb":2,"cpu_h":2},4),
 ("llama-locale",35,{"ram_gb":3,"cpu_h":1},3),
 ("tesser-dev-test",40,{"tesser_usd":0.2},18),
 ("qbraid-sim-batch",30,{"qbraid_job":20},20),
 ("openquantum-esperimento",45,{"spark_usd":0.21},21),
 ("perplexity-research",40,{"manuale_min":15},17),
]
CAPS = {"zerogpu":300,"clod":5,"clod_video":1,"gemini":400,"groq":90,
        "vaaya_tts":5000,"manuale_min":60,"vids_pool":25,"ram_gb":6,
        "cpu_h":10,"tesser_usd":1.0,"qbraid_job":100,"spark_usd":50}
CONFLITTI = [("render-cpu-pesante","llama-locale",60),
             ("flow-manuale-5clip","vids-manuale",25),
             ("ltx-hero","qwen-keyframe",10)]
PENALITA_QUOTA = 10.0  # dura: cap rispettati  # per unita' normalizzata oltre cap

def obiettivo(sel, jobs=JOBS_H24, caps=CAPS, conflitti=CONFLITTI):
    idx={j[0]:i for i,j in enumerate(jobs)}; val=0.0; uso={}
    for i,j in enumerate(jobs):
        if sel[i]:
            val+=j[1]
            for r,c in j[2].items(): uso[r]=uso.get(r,0)+c
    for r,c in uso.items():
        if c>caps[r]: val-=PENALITA_QUOTA*100*(c-caps[r])/caps[r]
    for a,b,p in conflitti:
        if sel[idx[a]] and sel[idx[b]]: val-=p
    return round(val,3)

def greedy(jobs=JOBS_H24,caps=CAPS):
    ordine=sorted(range(len(jobs)),key=lambda i:-jobs[i][1])
    sel=[0]*len(jobs); best=obiettivo(sel,jobs,caps)
    for i in ordine:
        sel[i]=1
        if obiettivo(sel,jobs,caps)<=best: sel[i]=0
        else: best=obiettivo(sel,jobs,caps)
    return sel,best

def annealing(jobs=JOBS_H24,caps=CAPS,seed=7,passi=4000):
    rng=random.Random(seed); sel=[rng.randint(0,1) for _ in jobs]
    best=sel[:]; bo=obiettivo(sel,jobs,caps)
    for s in range(passi):
        i=rng.randrange(len(jobs)); sel[i]^=1; o=obiettivo(sel,jobs,caps)
        if o>=bo or rng.random()<math.exp((o-bo)/max(1.0,20*(1-s/passi))):
            if o>bo: best,bo=sel[:],o
        else: sel[i]^=1
    return best,bo

def esatto(jobs=JOBS_H24,caps=CAPS):
    """Branch&bound ordinato, bound con penalita' conflitti accumulate."""
    n=len(jobs); assert n<=28, "oltre 28 usare OR-Tools CP-SAT o annealing"
    ordine=sorted(range(n),key=lambda i:-jobs[i][1])
    oj=[jobs[i] for i in ordine]
    pos={j[0]:k for k,j in enumerate(oj)}
    confl=[(pos[a],pos[b],p) for a,b,p in CONFLITTI if a in pos and b in pos]
    suff=[0]*(n+1)
    for i in range(n-1,-1,-1): suff[i]=suff[i+1]+max(0,oj[i][1])
    best=[0]*n; bo=obiettivo(best,jobs,caps); sel=[0]*n; uso={}
    def rec(i,valore,pen_confl):
        nonlocal best,bo
        if valore-pen_confl+suff[i]<=bo: return
        if i==n:
            full=[0]*n
            for k in range(n): full[ordine[k]]=sel[k]
            o=obiettivo(full,jobs,caps)
            if o>bo: best,bo=full[:],o
            return
        # ramo prendi, con potatura quota dura se penalita' supera margine
        sel[i]=1; pen=pen_confl+sum(p for a,b,p in confl if b==i and sel[a])
        for r,c in oj[i][2].items(): uso[r]=uso.get(r,0)+c
        pen_q=sum(PENALITA_QUOTA*100*(uso[r]-caps[r])/caps[r] for r in uso if uso[r]>caps[r])
        if valore+oj[i][1]-pen-pen_q+suff[i+1]>bo:
            rec(i+1,valore+oj[i][1],pen)
        for r,c in oj[i][2].items(): uso[r]-=c
        sel[i]=0; rec(i+1,valore,pen_confl)
    rec(0,0.0,0.0); return best,bo

@lru_cache(maxsize=1)
def piano_h24():
    t0=time.time(); g,go=greedy(); tg=time.time()-t0
    t0=time.time(); a,ao=annealing(); ta=time.time()-t0
    t0=time.time(); e,eo=esatto(); te=time.time()-t0
    uso={}
    for i,j in enumerate(JOBS_H24):
        if e[i]:
            for r,c in j[2].items(): uso[r]=round(uso.get(r,0)+c,3)
    return dict(greedy=dict(valore=go,secondi=round(tg,4)),
        annealing=dict(valore=ao,secondi=round(ta,4)),
        esatto=dict(valore=eo,secondi=round(te,4),
                    job=[JOBS_H24[i][0] for i in range(len(JOBS_H24)) if e[i]],
                    uso=uso,caps=CAPS,
                    zerogpu_residuo=CAPS["zerogpu"]-uso.get("zerogpu",0)))

# --- QAOA statevector locale (numpy opzionale, fallback puro) ---
def ram_statevector_mb(n): return round(16*(2**n)/1048576,3)
def guard_qaoa(n,ram_mb_max=256):
    if n>16: return False,f"bloccato n={n}>16: statevector {ram_statevector_mb(n)}MB, usare MPS/qBraid"
    if ram_statevector_mb(n)>ram_mb_max: return False,"bloccato RAM statevector"
    return True,f"ok n={n} RAM {ram_statevector_mb(n)}MB"

def qaoa_probabilita_ottimo(qubo,n,gamma=0.6,beta=0.4):
    """QAOA p=1 esatto su statevector; qubo {(i,j):w} con j=-1 lineare.
    Ritorna (probabilita' soluzione ottima, energia attesa)."""
    ok,msg=guard_qaoa(n)
    if not ok: raise ValueError(msg)
    import numpy as np
    dim=2**n; energie=np.zeros(dim)
    for x in range(dim):
        bits=[(x>>i)&1 for i in range(n)]; e=0.0
        for (i,j),w in qubo.items(): e+=w*bits[i]*(bits[j] if j>=0 else 1)
        energie[x]=e
    psi=np.full(dim,1/math.sqrt(dim),dtype=complex)
    psi*=np.exp(-1j*gamma*energie)
    # mixer RX(beta) su ogni qubit via reshape
    c,s=math.cos(beta),-1j*math.sin(beta)
    t=psi.reshape([2]*n)
    for q in range(n):
        t=np.moveaxis(t,q,0).reshape(2,-1)
        t=np.stack([c*t[0]+s*t[1],s*t[0]+c*t[1]])
        t=np.moveaxis(t.reshape([2]+[2]*(n-1)),0,q)
    psi=t.reshape(dim); prob=np.abs(psi)**2
    ottimo=energie.min()
    return round(float(prob[energie==ottimo].sum()),4),round(float((prob*energie).sum()),3),round(float(ottimo),3)

def guard_quanter(sintetico=True,commerciale=False,automatico=False):
    if commerciale: return False,"bloccato: termini commerciali Quanter non verificati"
    if automatico: return False,"bloccato: Quanter mai automatico finche' termini/quota non verificati su account"
    if not sintetico: return False,"bloccato: solo circuiti sintetici non sensibili"
    return True,"ok test manuale sintetico free no carta"

def pacchetto_cineca():
    return dict(titolo="AION QUBO scheduling/layout su SOL CINECA",
      applicant="Mirko / AION-STUDIO, Italia (status PMI/industria da confermare)",
      sistema="SOL Pasqal via Leonardo Slurm --qpu=PASQAL_LOCAL; TGCC RUBY alternativa free open research",
      problema="QUBO sintetico scheduling quote/layout, baseline esatta/SA interna",
      dati="sintetici/non sensibili", deliverable="benchmark energia/shot/coda vs classico",
      nota="accesso CINECA coming soon in doc Pasqal; QPU mai render/video",
      fonti=["https://docs.pasqal.com/hpc-access/access-qpus/",
             "https://docs.pasqal.com/hpc-access/cineca/apply/"])

def stato():
    return dict(nodi=NODI_NUOVI,piano_h24=piano_h24(),benchmark_stress=benchmark_stress(),qaoa=qaoa_benchmark(),
      regola="zero spese/carta; Quandela escluso; QPU mai render; classico esatto prima, quantum solo benchmark")

if __name__=="__main__": print(json.dumps(stato(),indent=1,ensure_ascii=False))


@lru_cache(maxsize=1)
def benchmark_stress():
    """Quota stretta (ZeroGPU 200s, manuale 40min): greedy si blocca su LTX."""
    caps=dict(CAPS,zerogpu=200,manuale_min=40)
    g,go=greedy(caps=caps); a,ao=annealing(caps=caps); e,eo=esatto(caps=caps)
    return dict(caps_stretti=dict(zerogpu=200,manuale_min=40),
      greedy=go,annealing=ao,esatto=eo,delta_esatto_vs_greedy=round(eo-go,3),
      job_esatto=[JOBS_H24[i][0] for i in range(len(JOBS_H24)) if e[i]])


@lru_cache(maxsize=1)
def qaoa_benchmark():
    """Griglia gamma/beta su sotto-QUBO 8 job vs uniforme e ottimo classico."""
    qubo={(i,-1):-JOBS_H24[i][1]/10 for i in range(8)}
    qubo[(0,3)]=8; qubo[(2,3)]=6
    best=None
    for gi in range(1,13):
        for bi in range(1,7):
            pr,att,ott=qaoa_probabilita_ottimo(qubo,8,gamma=gi*0.1,beta=bi*0.1)
            if best is None or pr>best[0]: best=(pr,att,ott,gi*0.1,bi*0.1)
    return dict(n=8,prob_ottimo_qaoa=best[0],prob_uniforme=round(1/256,4),
      energia_attesa=best[1],energia_ottima_classica=best[2],
      gamma=round(best[3],2),beta=round(best[4],2),ram_mb=ram_statevector_mb(8),
      nota="QAOA p=1 simulato classicamente: benchmark, nessun vantaggio quantistico")
