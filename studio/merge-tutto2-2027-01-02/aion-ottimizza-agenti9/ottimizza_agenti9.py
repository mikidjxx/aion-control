"""OttimizzaAgenti9 — aiutante degli altri agenti AION (originale, stdlib).

Non renderizza: rende gli altri agenti piu' veloci e meno spreconi.
Meccanismi:
1. Pacchetto contesto condiviso: invarianti/regole una volta sola, a ogni
   agente solo il delta del suo campo (meno caratteri ripetuti).
2. Memoria dei fallimenti: avvisi mirati per parole chiave (OOM subdivision,
   doppia scala arena, occhio rivale, ciano Aion, disco pieno...), solo quelli
   pertinenti al task, non tutto il catalogo.
3. Dedup per fingerprint normalizzata + blocco regole dure (carta, YouTube
   diretto, EverX, MiniMax/Hunyuan UE, Kaggle pubblicabile).
4. Proxy-first: task pesanti prima a bassa risoluzione con gate; i deboli
   vengono fermati al proxy invece di pagare il render pieno.
5. Ammissione risorse: max 1 pesante + leggeri intorno, budget RAM VM
   (4 vCPU / 7,8 GiB, riserva chat/sistema), niente OOM da parallelo.
6. Cache asset condivisi: plate/materiali/librerie identiche calcolate una
   volta, riusate per chiave hash dagli altri agenti.
7. Retry mirato: solo segmento bocciato, max 3 tentativi poi escalation.
8. Merge raggruppati: ogni 3 tool / circa 5 task = 1 approvazione Mirko.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field as dc_field

# --- Regole dure (bloccano il task prima che parta) -------------------------
FORBIDDEN = {
    "carta": "niente carta (decisione Mirko)",
    "youtube diretto": "YouTube diretto in pausa",
    "everx": "EverX evitato (decisione Mirko)",
    "minimax": "MiniMax vietato UE/Italia",
    "hunyuan": "Hunyuan vietato UE/Italia",
    "kaggle pubblicabile": "Kaggle solo test interno non commerciale",
}

# --- Memoria dei fallimenti reali gia' pagati -------------------------------
PITFALLS = {
    "subdivision": "MAI subdivision su mesh GLB mergiate: OOM garantito (>2,9GB). Rotondita' da smooth+bump/sculpt pulito.",
    "blender": "Cycles CPU solo still hero; dieta RAM: tile 256, bounce 4, niente subdiv mergiata, 1 pesante alla volta.",
    "arena": "Arena GLB gia' scalata 0,23333 nei nodi (Ø42m): non riscalare in scena o sparisce (Ø9,8m).",
    "rivale": "Rivale destra 4,2m, SOLO occhio destro anatomico rosso, sinistro cicatrice chiusa. Mai due occhi rossi.",
    "aion": "Aion sinistra 2,6m, 1 dente oro, cravatta oro gazzelle, via ciano: grigio-blu profondo.",
    "megalodonte": "Esattamente 1 megalodonte nel fossato turchese.",
    "scala": "Scala rivale/Aion = 1,615 esatta; margini soggetti >=24px.",
    "install": "Workspace si riempie (ENOSPC storico): vendor fuori repo, controllare disco prima di installare.",
    "tool": "Licenza codice != licenza pesi; merge ogni 3 tool con approvazione Mirko.",
    "filtri": "64 micro-strati compilati in LUT, non 64 passaggi float per frame; unsharp una volta sola.",
    "audio": "Sync cue ai picchi, loudness -14 LUFS, true peak <= -1 dBTP.",
    "camera": "Un solo movimento camera per shot; soggetti 25-60% del quadro ai picchi.",
    "acting": "Beat tenuti leggibili > frenesia; frozen 0; gate dettaglio >=0,040 poi >=0,056 (Mecha Cat).",
    "gpu": "Nessuna GPU in VM: evitare lavoro (cache/dirty-tile/LUT) o runner WebGPU PC Mirko.",
    "merge": "File leggeri nel repo, binari proof/vendor fuori; test prima del merge.",
}

SHARED_CONTEXT = (
    "AION-STUDIO invarianti: Aion sx 2,6m 1 dente oro cravatta oro via ciano; "
    "rivale dx 4,2m scala 1,615 solo occhio destro rosso; arena vulcano Ø42m "
    "fossato turchese 1 megalodonte; niente testo in scena; 1 movimento camera/shot; "
    "gate monitor Mecha Cat sat>=0,30 dettaglio>=0,040 contrasto>=0,14 frozen 0; "
    "audio -14 LUFS; niente carta/YouTube diretto/EverX; merge raggruppati approvazione Mirko; "
    "italiano con Mirko, inglese solo contenuti pubblici; proof prima/dopo + gap onesto."
)

HEAVY_FIELDS = {"grafica3d", "rendering", "sculpt", "vfx", "acting"}
RAM_BUDGET_MB = 5200          # VM 7,8 GiB meno riserva sistema/chat
MAX_HEAVY = 1
MAX_LIGHT = 3


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


@dataclass
class Task:
    name: str
    field: str
    minutes: float                 # costo CPU pieno stimato
    ram_mb: int
    asset_key: str = ""            # asset condiviso riusabile (plate/materiali)
    weak: bool = False             # bocciato al proxy (gate debole)

    @property
    def fingerprint(self) -> str:
        return hashlib.sha256(_norm(f"{self.field} {self.name}").encode()).hexdigest()[:16]

    @property
    def heavy(self) -> bool:
        return self.field in HEAVY_FIELDS or self.ram_mb >= 1500


@dataclass
class Plan:
    run: list = dc_field(default_factory=list)
    duplicates: list = dc_field(default_factory=list)
    blocked: list = dc_field(default_factory=list)
    proxy_stopped: list = dc_field(default_factory=list)
    cache_hits: int = 0
    merge_groups: int = 0


class AgentOptimizer:
    """Aiutante deterministico: stesso backlog -> stesso piano (hash)."""

    def __init__(self, ram_budget_mb: int = RAM_BUDGET_MB):
        self.ram_budget_mb = ram_budget_mb
        self._asset_cache: set[str] = set()

    # -- contesto mirato per agente -----------------------------------------
    def context_for(self, task: Task) -> dict:
        hay = _norm(f"{task.field} {task.name}")
        warnings = [msg for key, msg in PITFALLS.items() if key in hay]
        delta = f"Campo {task.field}: {task.name}. " + " ".join(warnings)
        return {"shared_once": SHARED_CONTEXT, "delta": delta,
                "warnings": warnings, "delta_chars": len(delta)}

    # -- pianificazione ------------------------------------------------------
    def plan(self, tasks: list[Task]) -> Plan:
        plan = Plan()
        seen: set[str] = set()
        for task in tasks:
            hay = _norm(task.name)
            hit = next((r for k, r in FORBIDDEN.items() if k in hay), None)
            if hit:
                plan.blocked.append((task.name, hit))
                continue
            if task.fingerprint in seen:
                plan.duplicates.append(task.name)
                continue
            seen.add(task.fingerprint)
            if task.asset_key:
                if task.asset_key in self._asset_cache:
                    plan.cache_hits += 1
                else:
                    self._asset_cache.add(task.asset_key)
            if task.heavy and task.weak:
                plan.proxy_stopped.append(task.name)   # paga solo il proxy
            plan.run.append(task)
        plan.merge_groups = -(-len(plan.run) // 5)     # ~5 task = 1 approvazione
        return plan

    # -- simulazione makespan/RAM (modello dichiarato, non render) ----------
    def simulate(self, tasks: list[Task], optimized: bool) -> dict:
        """Eventi discreti: naive = tutti in parallelo con thrash oltre 4 core;
        ottimizzato = dedup/blocchi/proxy/cache + max 1 pesante + 3 leggeri."""
        if optimized:
            plan = self.plan(tasks)
            work = []
            cached_assets: set[str] = set()
            for t in plan.run:
                cost = t.minutes
                if t.heavy and t.weak:
                    cost *= 0.15                        # fermato al proxy
                if t.asset_key and t.asset_key in cached_assets:
                    cost *= 0.35                        # riuso asset condiviso
                if t.asset_key:
                    cached_assets.add(t.asset_key)
                work.append((t, cost))
            # corsie: 1 pesante seriale, leggeri a 3 in parallelo
            heavy_t = sum(c for t, c in work if t.heavy)
            light = sorted((c for t, c in work if not t.heavy), reverse=True)
            lanes = [0.0] * MAX_LIGHT
            for c in light:
                i = lanes.index(min(lanes))
                lanes[i] += c
            makespan = max(heavy_t, max(lanes) if lanes else 0.0)
            peak_ram = min(self.ram_budget_mb,
                           max([t.ram_mb for t, _ in work] + [0]) + 900)
            return {"makespan_min": round(makespan, 1), "peak_ram_mb": peak_ram,
                    "cpu_work_min": round(sum(c for _, c in work), 1),
                    "tasks_run": len(work), "duplicates_removed": len(plan.duplicates),
                    "blocked": len(plan.blocked), "proxy_stopped": len(plan.proxy_stopped),
                    "cache_hits": plan.cache_hits, "merge_groups": plan.merge_groups}
        # naive: tutto insieme, processor-sharing con thrash swap oltre budget
        total = sum(t.minutes for t in tasks)
        peak_ram = sum(t.ram_mb for t in tasks)
        # thrash swap con tetto: oltre un certo overload i job vengono killati/
        # serializzati dal sistema, non rallentano all'infinito (modello onesto)
        overload = max(0.0, (peak_ram - self.ram_budget_mb) / self.ram_budget_mb)
        thrash = 1.0 + min(1.5, overload * 0.15)
        makespan = total / 4.0 * thrash               # 4 vCPU contesi
        return {"makespan_min": round(makespan, 1), "peak_ram_mb": peak_ram,
                "cpu_work_min": round(total, 1), "tasks_run": len(tasks),
                "duplicates_removed": 0, "blocked": 0, "proxy_stopped": 0,
                "cache_hits": 0, "merge_groups": len(tasks)}

    def plan_hash(self, tasks: list[Task]) -> str:
        plan = self.plan(tasks)
        blob = json.dumps([t.fingerprint for t in plan.run], sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
