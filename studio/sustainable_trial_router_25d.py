"""Agente sostenibilita' AION: trial automatici A/B tra soluzioni integrate.

Metodo: ogni capacita' ha candidati con qualita' attesa, costo quota,
latenza e guard commerciale. Un bandit UCB deterministico assegna la
maggior parte del lavoro al migliore noto e una piccola fetta di quota
(trial budget) a esperimenti automatici 'try' con input sintetici
sicuri. Ogni esito aggiorna media qualita'/costo; chi vince viene
promosso, chi perde declassato, con rollback automatico se la qualita'
crolla. Scheduler H24: trial solo fuori dalle finestre critiche e
mai oltre pacing/reserva serale. Zero spese: costo = quota, mai euro.
Kaggle/Quandela/Oracle/Anyscale mai candidati commerciali.
"""
import math, random
from dataclasses import dataclass, field

FORBIDDEN = {"kaggle", "quandela", "oracle", "anyscale", "modal"}

# capacita -> candidati (qualita attesa 0-100, costo quota per job, unita)
CANDIDATES = {
    "immagini": [
        {"nodo": "clod-flux-schnell", "qualita": 88, "costo": 1, "quota_giorno": 4, "commerciale": "da-confermare"},
        {"nodo": "hf-zimage", "qualita": 86, "costo": 60, "quota_giorno": 60, "commerciale": "si"},
        {"nodo": "hf-qwen-image", "qualita": 90, "costo": 120, "quota_giorno": 120, "commerciale": "si"},
        {"nodo": "procedurale-locale", "qualita": 45, "costo": 0, "quota_giorno": None, "commerciale": "si"},
    ],
    "video": [
        {"nodo": "hf-ltx-hero", "qualita": 92, "costo": 156, "quota_giorno": 156, "commerciale": "si"},
        {"nodo": "hf-wan", "qualita": 84, "costo": 75, "quota_giorno": 75, "commerciale": "si"},
        {"nodo": "flow-manuale", "qualita": 90, "costo": 1, "quota_giorno": 5, "commerciale": "da-confermare", "manuale": True},
        {"nodo": "godot-locale", "qualita": 55, "costo": 0, "quota_giorno": None, "commerciale": "si"},
    ],
    "cervello": [
        {"nodo": "gemini-famiglia", "qualita": 90, "costo": 1, "quota_giorno": 1050, "commerciale": "si"},
        {"nodo": "groq", "qualita": 84, "costo": 1, "quota_giorno": 90, "commerciale": "si"},
        {"nodo": "clod-chat", "qualita": 82, "costo": 1, "quota_giorno": 45, "commerciale": "da-confermare"},
        {"nodo": "vaaya", "qualita": 80, "costo": 1000, "quota_giorno": 180000, "commerciale": "si"},
        {"nodo": "openrouter-free", "qualita": 83, "costo": 1, "quota_giorno": 40, "commerciale": "si"},
        {"nodo": "template-locale", "qualita": 50, "costo": 0, "quota_giorno": None, "commerciale": "si"},
    ],
    "audio": [
        {"nodo": "vaaya-kokoro-en", "qualita": 86, "costo": 300, "quota_giorno": 4500, "commerciale": "si"},
        {"nodo": "kokoro-locale", "qualita": 82, "costo": 0, "quota_giorno": None, "commerciale": "si"},
        {"nodo": "piper-locale", "qualita": 74, "costo": 0, "quota_giorno": None, "commerciale": "si"},
    ],
    "cpu": [
        {"nodo": "vm-locale", "qualita": 80, "costo": 0, "quota_giorno": None, "commerciale": "si"},
        {"nodo": "tesser", "qualita": 78, "costo": 10, "quota_giorno": 600, "commerciale": "si", "finito": True},
        {"nodo": "onnx-locale", "qualita": 76, "costo": 0, "quota_giorno": None, "commerciale": "si"},
    ],
}

TRIAL_FRACTION = 0.15      # max 15% dei job sono esperimenti try
TRIAL_HOURS_ROME = (2, 6, 10, 14, 20, 23)  # fuori fascia Flow 15-18 e picchi
PROMOTE_MARGIN = 3.0       # punti qualita/costo per promuovere
ROLLBACK_DROP = 15.0       # crollo qualita -> rollback al precedente


@dataclass
class Arm:
    nodo: str
    qualita_attesa: float
    costo: float
    quota_giorno: float | None
    commerciale: str
    manuale: bool = False
    finito: bool = False
    prove: int = 0
    qualita_media: float = field(default=0.0)
    fallimenti: int = 0
    usato_oggi: float = 0.0

    @property
    def valore(self):
        q = self.qualita_media if self.prove else self.qualita_attesa
        return q - 8 * math.log1p(self.costo / 10) - 5 * (self.fallimenti / max(1, self.prove))

    def ucb(self, totale_prove):
        if not self.prove:
            return 1e9  # ogni candidato va provato almeno una volta
        return self.valore + 12 * math.sqrt(math.log(totale_prove + 2) / self.prove)

    def disponibile(self, uso_commerciale=True):
        if any(f in self.nodo for f in FORBIDDEN) or self.finito:
            return False
        if uso_commerciale and self.commerciale != "si":
            return False
        return self.quota_giorno is None or self.usato_oggi + self.costo <= self.quota_giorno


class SustainableTrialRouter:
    """Input automatici try + scelta produzione, con ledger esperimenti."""

    def __init__(self, seed=7):
        self.rng = random.Random(seed)
        self.arms = {cap: [Arm(c["nodo"], c["qualita"], c["costo"], c["quota_giorno"],
                                c["commerciale"], c.get("manuale", False), c.get("finito", False))
                           for c in cands] for cap, cands in CANDIDATES.items()}
        self.ledger = []
        self.champion = {cap: max([x for x in a if x.disponibile() and not x.manuale],
                                  key=lambda x: x.valore).nodo
                         for cap, a in self.arms.items()}

    def _pool(self, cap, uso_commerciale):
        return [a for a in self.arms[cap] if a.disponibile(uso_commerciale) and not a.manuale]

    def choose(self, cap, ora_roma, uso_commerciale=True, job_index=0):
        """Ritorna (nodo, tipo) tipo=produzione|try. Try solo in finestre
        trial e entro TRIAL_FRACTION; produzione = champion disponibile."""
        pool = self._pool(cap, uso_commerciale)
        if not pool:
            locali = [a for a in self.arms[cap] if a.quota_giorno is None]
            return (locali[-1].nodo, "fallback-locale") if locali else (None, "scoperto")
        is_trial_slot = ora_roma in TRIAL_HOURS_ROME and (job_index % 7 == 0)
        totale = sum(a.prove for a in pool)
        if is_trial_slot:
            champ_q = max(a.qualita_attesa for a in pool)
            pool_try = [a for a in pool if a.quota_giorno is not None
                        and a.qualita_attesa >= champ_q - 25] or pool
            arm = max(pool_try, key=lambda a: a.ucb(totale))
            return arm.nodo, "try"
        champ = [a for a in pool if a.nodo == self.champion[cap]]
        arm = champ[0] if champ else max(pool, key=lambda a: a.valore)
        return arm.nodo, "produzione"

    def record(self, cap, nodo, qualita_misurata, ok=True):
        arm = next(a for a in self.arms[cap] if a.nodo == nodo)
        arm.prove += 1
        arm.usato_oggi += arm.costo
        if ok:
            arm.qualita_media += (qualita_misurata - arm.qualita_media) / arm.prove
        else:
            arm.fallimenti += 1
        self.ledger.append({"capacita": cap, "nodo": nodo, "qualita": qualita_misurata, "ok": ok})
        self._maybe_promote(cap)
        return arm

    def _maybe_promote(self, cap):
        pool = [a for a in self.arms[cap] if a.prove >= 3 and a.disponibile()]
        if not pool:
            return
        best = max(pool, key=lambda a: a.valore)
        champ = next((a for a in self.arms[cap] if a.nodo == self.champion[cap]), None)
        if champ and champ.prove >= 3 and champ.qualita_media < champ.qualita_attesa - ROLLBACK_DROP:
            self.champion[cap] = best.nodo  # rollback automatico
            self.ledger.append({"evento": "rollback", "capacita": cap, "nuovo": best.nodo})
        elif best.nodo != self.champion[cap] and champ and best.valore > champ.valore + PROMOTE_MARGIN:
            self.champion[cap] = best.nodo
            self.ledger.append({"evento": "promozione", "capacita": cap, "nuovo": best.nodo})

    def reset_day(self):
        for arms in self.arms.values():
            for a in arms:
                a.usato_oggi = 0.0

    def dashboard(self):
        return {cap: {"champion": self.champion[cap],
                      "candidati": [{"nodo": a.nodo, "prove": a.prove,
                                     "qualita_media": round(a.qualita_media, 1) if a.prove else None,
                                     "valore": round(a.valore, 1), "costo": a.costo,
                                     "fallimenti": a.fallimenti} for a in arms]}
                for cap, arms in self.arms.items()}


def simulate(days=30, seed=7):
    """Simula input automatici: ogni giorno job per capacita', qualita'
    vera nascosta = attesa + rumore + deriva (un nodo migliora, uno peggiora).
    Confronta router adattivo vs scelta fissa iniziale."""
    rng = random.Random(seed)
    router = SustainableTrialRouter(seed)
    deriva = {"hf-zimage": +0.4, "gemini-famiglia": -0.8, "hf-wan": +0.3}
    jobs_day = {"immagini": 6, "video": 4, "cervello": 40, "audio": 8, "cpu": 20}
    tot_adaptive = tot_fixed = n = try_jobs = 0
    fixed = dict(router.champion)
    fixed_used = {}
    for day in range(days):
        router.reset_day(); fixed_used = {}
        for cap, njobs in jobs_day.items():
            for j in range(njobs):
                ora = (j * 24 // max(1, njobs)) % 24
                nodo, tipo = router.choose(cap, ora, job_index=j + day)
                if nodo is None:
                    continue
                arm = next(a for a in router.arms[cap] if a.nodo == nodo)
                vera = arm.qualita_attesa + deriva.get(nodo, 0) * day + rng.gauss(0, 4)
                ok = rng.random() > 0.05
                router.record(cap, nodo, max(0, min(100, vera)) if ok else 0, ok)
                tot_adaptive += vera if ok else 20
                farm = next(a for a in router.arms[cap] if a.nodo == fixed[cap])
                if farm.quota_giorno is not None and fixed_used.get(cap,0) + farm.costo > farm.quota_giorno:
                    farm = [a for a in router.arms[cap] if a.quota_giorno is None][-1]
                fixed_used[cap] = fixed_used.get(cap,0) + farm.costo
                tot_fixed += (farm.qualita_attesa + deriva.get(farm.nodo, 0) * day) if ok else 20
                n += 1
                try_jobs += tipo == "try"
    return {"giorni": days, "job": n, "try": try_jobs,
            "qualita_media_adattiva": round(tot_adaptive / n, 2),
            "qualita_media_fissa": round(tot_fixed / n, 2),
            "champion_finali": router.champion,
            "eventi": [e for e in router.ledger if "evento" in e],
            "dashboard": router.dashboard()}
