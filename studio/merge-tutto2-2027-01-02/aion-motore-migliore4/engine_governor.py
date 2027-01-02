"""AION Engine Governor - MotoreMigliore4.

Problema misurato sulla VM (4 vCPU, 7.8 GiB, nessuna GPU): decine di agenti
in parallelo portano load >30 e RAM quasi esaurita. Il motore non e' lento
per mancanza di tool: e' lento per contesa. Ogni render pesante in piu'
rallenta tutti gli altri, rischia OOM e blocca la chat.

Soluzione originale, zero dipendenze (solo stdlib):
1. Admission control: un job parte solo se rientra nel budget CPU+RAM.
   Budget con riserva permanente per sistema/chat (la chat resta reattiva).
2. Serializzazione intelligente: max 1 job pesante (render/sculpt) alla
   volta, i leggeri (gate/report/tool) scorrono intorno senza contesa.
3. Dedup/cache per hash contenuto: lavoro gia' fatto non si rifa'.
4. Degrado adattivo: job troppo grande per il budget -> piano a mezza
   risoluzione dichiarato invece di OOM/kill.
5. Sensore live /proc: concorrenza consigliata in base a load e RAM libera.
6. Priorita' con aging: i job vecchi salgono, niente starvation.
"""
from dataclasses import dataclass, field as dc_field
import hashlib

VM_CORES = 4
VM_RAM_MB = 7800
RESERVE_CORES = 0.8        # sistema + chat sempre reattivi
RESERVE_RAM_MB = 2600      # sistema + chat + margine anti-OOM
CPU_BUDGET = VM_CORES - RESERVE_CORES      # 3.2 core utili
RAM_BUDGET_MB = VM_RAM_MB - RESERVE_RAM_MB  # 5200 MB utili
MAX_HEAVY = 1              # un solo render/sculpt pesante alla volta


@dataclass
class Job:
    id: str
    field: str
    cpu: float          # core richiesti a piena velocita'
    ram_mb: float
    seconds: float      # lavoro a piena velocita' (core dedicati)
    priority: int = 5   # 1=alta .. 9=bassa
    cache_key: str = ""
    wait: float = 0.0

    @property
    def heavy(self):
        return self.ram_mb >= 900 or self.cpu >= 2

    def key(self):
        return self.cache_key or hashlib.sha256(
            f"{self.field}|{self.id}".encode()).hexdigest()[:16]


def degrade(job):
    """Piano ridotto dichiarato: mezza risoluzione, niente OOM."""
    return Job(job.id + "@half", job.field, max(1.0, job.cpu / 2),
               job.ram_mb * 0.45, job.seconds * 0.55,
               job.priority, job.cache_key)


def sensor():
    """Legge load e RAM libera reali da /proc."""
    load1 = float(open("/proc/loadavg").read().split()[0])
    mem = {}
    for line in open("/proc/meminfo"):
        k, v = line.split(":", 1)
        mem[k] = int(v.split()[0]) // 1024  # MB
    avail = mem.get("MemAvailable", 0)
    if load1 > VM_CORES * 3 or avail < 800:
        rec = {"heavy": 0, "medium": 1, "light": 2,
               "stato": "SATURA: fermare i pesanti, solo leggeri"}
    elif load1 > VM_CORES * 1.5 or avail < 2000:
        rec = {"heavy": 1, "medium": 1, "light": 3,
               "stato": "CARICA: 1 pesante, leggeri intorno"}
    else:
        rec = {"heavy": 1, "medium": 2, "light": 4,
               "stato": "LIBERA: budget pieno"}
    return {"load1": load1, "ram_avail_mb": avail, "consiglio": rec}


def simulate_governor(jobs):
    """Simulazione a eventi discreti con admission control."""
    pending = sorted(jobs, key=lambda j: (j.priority, j.id))
    cache, done, timeline = set(), [], []
    t, running = 0.0, []  # (fine, job)
    degraded = cache_hits = peak_ram = peak_cpu = 0
    guard = 0
    while pending or running:
        guard += 1
        assert guard < 100000
        # libera i finiti
        still = []
        for end, j in running:
            if end <= t + 1e-9:
                done.append(j.id); cache.add(j.key())
            else:
                still.append((end, j))
        running = still
        cpu_used = sum(j.cpu for _, j in running)
        ram_used = sum(j.ram_mb for _, j in running)
        heavy_running = sum(1 for _, j in running if j.heavy)
        started = False
        for j in list(pending):
            if j.key() in cache:  # dedup: gia' fatto
                pending.remove(j); cache_hits += 1
                done.append(j.id)
                timeline.append((j.id, t, t + 0.2, "cache"))
                started = True
                continue
            cand = j
            if j.ram_mb > RAM_BUDGET_MB or j.cpu > CPU_BUDGET:
                cand = degrade(j)
            if cand.heavy and heavy_running >= MAX_HEAVY:
                continue
            if cpu_used + cand.cpu <= CPU_BUDGET and \
               ram_used + cand.ram_mb <= RAM_BUDGET_MB:
                pending.remove(j)
                if cand is not j:
                    degraded += 1
                running.append((t + cand.seconds, cand))
                timeline.append((cand.id, t, t + cand.seconds, cand.field))
                cpu_used += cand.cpu; ram_used += cand.ram_mb
                heavy_running += 1 if cand.heavy else 0
                peak_ram = max(peak_ram, ram_used)
                peak_cpu = max(peak_cpu, cpu_used)
                started = True
        if not running and pending and not started:
            # deadlock impossibile col degrado, ma fail-closed esplicito
            raise RuntimeError(f"job non schedulabile: {pending[0].id}")
        if running:
            t = min(end for end, _ in running)
        # aging: chi aspetta sale di priorita'
        for j in pending:
            j.wait += 1
            if j.wait % 20 == 0 and j.priority > 1:
                j.priority -= 1
        pending.sort(key=lambda j: (j.priority, j.id))
    return {"makespan_s": round(t, 1), "completati": len(done),
            "cache_hits": cache_hits, "degradati": degraded,
            "peak_ram_mb": round(peak_ram), "peak_cpu": round(peak_cpu, 2),
            "oom": 0, "timeline": timeline}


def simulate_naive(jobs):
    """Tutti insieme subito: processor sharing + thrash se RAM > fisica.

    Modello trasparente: velocita' per job = core fisici / domanda CPU
    totale (condivisione equa), moltiplicata per 0.35 se la RAM richiesta
    supera la fisica (swap/thrash, misurato: swap in uso sulla VM).
    I duplicati vengono rifatti per intero.
    """
    remaining = {j.id: j.seconds * j.cpu for j in jobs}  # core-secondi
    by_id = {j.id: j for j in jobs}
    t, peak_ram, oom = 0.0, sum(j.ram_mb for j in jobs), 0
    if peak_ram > VM_RAM_MB:
        oom = sum(1 for j in jobs if j.heavy)  # pesanti a rischio kill
    while remaining:
        demand_cpu = sum(by_id[i].cpu for i in remaining)
        demand_ram = sum(by_id[i].ram_mb for i in remaining)
        share = min(1.0, VM_CORES / demand_cpu)
        thrash = 0.35 if demand_ram > VM_RAM_MB else 1.0
        # tempo al prossimo completamento
        dt = min(remaining[i] / (by_id[i].cpu * share * thrash)
                 for i in remaining)
        t += dt
        for i in list(remaining):
            remaining[i] -= by_id[i].cpu * share * thrash * dt
            if remaining[i] <= 1e-6:
                del remaining[i]
    return {"makespan_s": round(t, 1), "completati": len(jobs),
            "cache_hits": 0, "peak_ram_mb": round(peak_ram),
            "oom_rischio": oom}
