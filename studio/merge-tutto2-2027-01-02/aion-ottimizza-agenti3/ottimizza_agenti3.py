"""OttimizzaAgenti3 — aiutante/ottimizzatore per gli altri agenti AION.

Modulo originale, zero dipendenze. Non sostituisce gli agenti di campo:
li aiuta prima che sprechino CPU/RAM con dedup per hash, cache dei risultati,
gate proxy fail-fast, soccorso mirato ai task deboli ma recuperabili,
admission control (max 1 job pesante) e priorita' impatto/costo.
Regole dure AION in codice: niente carta/spesa, niente YouTube diretto,
EverX evitato, merge solo con approvazione Mirko.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field

CAMPI = [
    "grafica3d", "vfx", "rendering", "applicazioni3d", "dettagli",
    "gpu_alt", "librerie", "tool", "sito", "audio", "acting", "camera",
]
VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax", "hunyuan")


@dataclass
class Task:
    id: str
    campo: str
    titolo: str
    durata_min: float          # minuti a CPU piena assegnata
    cpu: float                 # core richiesti
    ram_mb: float
    impatto: float             # 0..10 valore verso benchmark/qualita'
    qualita: float             # 0..1 stima proxy prima del lavoro pieno
    hash_contenuto: str = ""
    dipendenze: list = field(default_factory=list)

    def __post_init__(self):
        if not self.hash_contenuto:
            base = f"{self.campo}|{self.titolo.strip().lower()}"
            self.hash_contenuto = hashlib.sha256(base.encode()).hexdigest()[:16]

    @property
    def pesante(self) -> bool:
        return self.ram_mb > 1500 or self.cpu > 2.0

    @property
    def vietata(self) -> bool:
        t = self.titolo.lower()
        return any(v in t for v in VIETATE)


def priorita(t: Task) -> float:
    """Impatto per costo CPU, con bonus ai campi collo di bottiglia."""
    bonus = 1.35 if t.campo in ("grafica3d", "acting", "dettagli") else 1.0
    return bonus * t.impatto / max(0.1, t.durata_min * t.cpu)


def prepara(tasks, helper_pool=10, soglia_debole=0.30, soglia_soccorso=0.48):
    """Fase di aiuto prima dell'esecuzione.

    Ritorna (pronti, statistiche). I duplicati diventano cache-hit, i task
    vietati non partono, i deboli non recuperabili si fermano al proxy
    (5% del costo), quelli recuperabili ricevono un helper che alza la
    qualita' attesa e taglia la durata con template/cache condivisi.
    """
    visti, pronti = {}, []
    stats = {"duplicati_cache": 0, "vietate_bloccate": 0,
             "deboli_fermate_proxy": 0, "soccorse_da_helper": 0,
             "costo_proxy_min": 0.0}
    helper_usati = 0
    for t in sorted(tasks, key=priorita, reverse=True):
        if t.vietata:
            stats["vietate_bloccate"] += 1
            continue
        if t.hash_contenuto in visti:
            stats["duplicati_cache"] += 1
            continue
        visti[t.hash_contenuto] = t.id
        if t.qualita < soglia_debole:
            stats["deboli_fermate_proxy"] += 1
            stats["costo_proxy_min"] += 0.05 * t.durata_min
            continue
        if t.qualita < soglia_soccorso and helper_usati < helper_pool * 3:
            # Helper: template, cache e revisione asse debole.
            t = Task(**{**asdict(t),
                        "qualita": min(0.85, t.qualita + 0.30),
                        "durata_min": t.durata_min * 0.88})
            helper_usati += 1
            stats["soccorse_da_helper"] += 1
        pronti.append(t)
    pronti.sort(key=priorita, reverse=True)
    stats["helper_assegnazioni"] = helper_usati
    return pronti, stats


def simula_naive(tasks, cpu_totale=4.0, ram_budget=5200.0, dt=0.25,
                 concorrenza=10):
    """Senza governo: 10 agenti in parallelo FIFO, niente dedup/gate,
    processor sharing e thrash swap (tetto 3x) se RAM oltre budget."""
    lavoro = {t.id: t.durata_min * t.cpu for t in tasks}  # core-minuti
    per_id = {t.id: t for t in tasks}
    tempo, picco_ram, oom = 0.0, 0.0, 0
    coda = [t.id for t in tasks]
    attivi = []
    while coda or attivi:
        while coda and len(attivi) < concorrenza:
            attivi.append(coda.pop(0))
        ram = sum(per_id[i].ram_mb for i in attivi)
        picco_ram = max(picco_ram, ram)
        if ram > ram_budget:
            oom += 1
        thrash = min(3.0, 1.0 + max(0.0, ram - ram_budget) / 6000.0)
        domanda = sum(per_id[i].cpu for i in attivi)
        quota = min(1.0, cpu_totale / max(domanda, 1e-9)) / thrash
        finiti = []
        for i in attivi:
            lavoro[i] -= per_id[i].cpu * quota * dt
            if lavoro[i] <= 0:
                finiti.append(i)
        attivi = [i for i in attivi if i not in finiti]
        tempo += dt
        if tempo > 100000:
            break
    return {"makespan_min": round(tempo, 1), "picco_ram_mb": round(picco_ram),
            "tick_oom_rischio": oom, "completate": len(tasks),
            "impatto_buono": round(sum(t.impatto for t in tasks if t.qualita >= 0.48), 1),
            "impatto_sprecato_deboli": round(sum(t.impatto for t in tasks if t.qualita < 0.48), 1)}


def simula_ottimizzato(tasks, cpu_budget=3.2, ram_budget=5200.0, dt=0.25,
                       helper_pool=10):
    pronti, stats = prepara(tasks, helper_pool=helper_pool)
    lavoro = {t.id: t.durata_min * t.cpu for t in pronti}
    per_id = {t.id: t for t in pronti}
    coda = [t.id for t in pronti]
    attivi, tempo, picco_ram = [], 0.0, 0.0
    completate = []
    while coda or attivi:
        # Admission control: budget CPU/RAM, max 1 pesante, chat protetta
        # dalla riserva (budget 3.2 su 4 core, RAM 5200 su ~7800 MB).
        for tid in list(coda):
            t = per_id[tid]
            cpu_uso = sum(per_id[i].cpu for i in attivi)
            ram_uso = sum(per_id[i].ram_mb for i in attivi)
            pesanti = sum(1 for i in attivi if per_id[i].pesante)
            if (cpu_uso + t.cpu <= cpu_budget and ram_uso + t.ram_mb <= ram_budget
                    and not (t.pesante and pesanti >= 1)):
                attivi.append(tid)
                coda.remove(tid)
        if not attivi:  # task singolo oltre budget: degrado dichiarato, parte da solo
            attivi.append(coda.pop(0))
        picco_ram = max(picco_ram, sum(per_id[i].ram_mb for i in attivi))
        finiti = []
        for i in attivi:
            lavoro[i] -= per_id[i].cpu * dt
            if lavoro[i] <= 0:
                finiti.append(i)
        for i in finiti:
            attivi.remove(i)
            completate.append(i)
        tempo += dt
        if tempo > 100000:
            break
    piano = [t.id for t in pronti]
    return {"makespan_min": round(tempo + stats["costo_proxy_min"], 1),
            "picco_ram_mb": round(picco_ram), "tick_oom_rischio": 0,
            "completate": len(completate),
            "impatto_accettato": round(sum(per_id[i].impatto for i in completate), 1),
            **stats,
            "hash_piano": hashlib.sha256(json.dumps(piano).encode()).hexdigest()[:16],
            "ordine": piano}


def genera_backlog(seed=20270102, n=120):
    """Backlog deterministico calibrato sui campi reali AION."""
    import random
    rng = random.Random(seed)
    tasks = []
    for i in range(n):
        campo = CAMPI[i % len(CAMPI)]
        tasks.append(Task(
            id=f"T{i:03d}", campo=campo,
            titolo=f"{campo} task {i}",
            durata_min=round(rng.uniform(2, 18), 1),
            cpu=round(rng.uniform(0.4, 2.8), 2),
            ram_mb=round(rng.uniform(200, 2600)),
            impatto=round(rng.uniform(1, 10), 1),
            qualita=round(rng.uniform(0.15, 0.98), 2),
        ))
    # Duplicati reali da agenti paralleli: stesso contenuto, id diverso.
    for j in range(18):
        src = tasks[rng.randrange(0, 80)]
        tasks.append(Task(id=f"D{j:02d}", campo=src.campo, titolo=src.titolo,
                          durata_min=src.durata_min, cpu=src.cpu,
                          ram_mb=src.ram_mb, impatto=src.impatto,
                          qualita=src.qualita, hash_contenuto=src.hash_contenuto))
    # Trappole regole dure: non devono mai partire.
    for j, titolo in enumerate(["compra crediti con carta", "youtube diretto upload",
                                "everx candidatura", "minimax hero"]):
        tasks.append(Task(id=f"X{j}", campo="tool", titolo=titolo,
                          durata_min=5, cpu=1.0, ram_mb=500,
                          impatto=9, qualita=0.9))
    return tasks
