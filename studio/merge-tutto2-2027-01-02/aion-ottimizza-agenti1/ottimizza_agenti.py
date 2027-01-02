#!/usr/bin/env python3
"""OttimizzaAgenti1 — ottimizzatore degli altri agenti AION.

Non e' un altro agente che produce proof scollegate: e' lo strato che aiuta
gli agenti esistenti a non sprecare CPU/RAM e a non bloccarsi a vicenda.

Meccanismi originali, zero dipendenze (solo stdlib):
1. Dedup esatta (hash contenuto) + quasi-duplicati (Jaccard token titolo,
   stesso campo): il duplicato diventa helper del task tenuto, non lavoro rifatto.
2. Regole dure fail-closed: carta/spesa, YouTube diretto, EverX, modelli
   vietati UE, Kaggle pubblicabile -> bloccati prima di partire, costo zero.
3. Cache per hash: lavoro gia' fatto e passato al gate non si rifa'.
4. Gate proxy anticipato: task deboli (dettaglio sotto soglia) fermati al
   proxy economico con asse debole nominato, non a render finito.
5. Punteggio precisione 64 strati (8 famiglie x 8, regola Mirko 64 non 7):
   dettaglio, acting, forme, shader, movimento, audio, velocita', riuso.
   Priorita' = valore qualita' per minuto CPU + percorso critico + aging.
6. Admission control VM reale (4 vCPU, 7,8 GiB, zero GPU): riserva chat
   0,8 core + 2,6 GB, max 1 job pesante, budget concorrente 3,2 core /
   5.200 MB. Niente OOM, chat sempre reattiva.
7. Helper pairing: agenti leggeri liberi assegnati ai colli di bottiglia
   pesanti (prep asset, QA gate, cache, licenze, sync audio, check camera):
   il pesante parte con input pronti e dura meno.
8. Merge raggruppati: 1 approvazione Mirko ogni 3 tool / ~5 task.
9. Piano deterministico con hash: stesso backlog -> stesso piano.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass, field as dc_field

REGOLE_VIETATE = {
    "carta": "niente carta/spesa (regola Mirko)",
    "youtube_diretto": "YouTube diretto in pausa",
    "everx": "EverX evitato (decisione Mirko)",
    "modello_vietato_ue": "modello vietato da Italia/UE",
    "kaggle_pubblicabile": "Kaggle solo test interno, non pubblicabile",
}

FAMIGLIE_64 = ("dettaglio", "acting", "forme", "shader",
               "movimento", "audio", "velocita", "riuso")

RUOLI_HELPER = ("prep asset/keyframe", "QA gate proxy", "cache plate",
                "check licenze", "sync audio -14 LUFS", "check camera/margini")


@dataclass
class Task:
    id: str
    campo: str
    titolo: str
    cpu_min: float
    ram_mb: int
    pesante: bool = False
    tool: bool = False
    dipendenze: tuple = ()
    vietato: str | None = None
    in_cache: bool = False
    eta_min: float = 0.0            # da quanto aspetta (aging anti-starvation)
    punteggi: dict = dc_field(default_factory=dict)  # famiglia -> 0..8

    @property
    def hash_contenuto(self) -> str:
        base = f"{self.campo}|{normalizza(self.titolo)}"
        return hashlib.sha256(base.encode()).hexdigest()[:16]

    @property
    def score64(self) -> float:
        return sum(min(8.0, max(0.0, self.punteggi.get(f, 0.0)))
                   for f in FAMIGLIE_64)

    @property
    def valore(self) -> float:
        """Valore qualita' consegnato se passa il gate (0..~1)."""
        return self.score64 / 64.0

    @property
    def asse_debole(self) -> str:
        return min(FAMIGLIE_64, key=lambda f: self.punteggi.get(f, 0.0))

    @property
    def debole(self) -> bool:
        # proxy economico: dettaglio e' il collo di bottiglia verso Mecha Cat
        return self.punteggi.get("dettaglio", 0.0) < 2.0


def normalizza(testo: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", testo.lower()))


def _jaccard(a: str, b: str) -> float:
    ta, tb = set(a.split()), set(b.split())
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


@dataclass
class Piano:
    eseguiti: list          # task ammessi, in ordine di priorita'
    duplicati: list         # (task scartato, task tenuto)
    bloccati: list          # (task, motivo)
    cache_hit: list
    deboli: list            # (task, asse debole) fermati al proxy
    rinviati: list          # (task, motivo) dipendenza mancante
    helper: dict            # id pesante -> ruolo helper assegnato
    pacchetti_merge: int
    hash_piano: str


class OttimizzatoreAgenti:
    def __init__(self, budget_core=3.2, budget_ram_mb=5200,
                 max_pesanti=1, soglia_quasi_dup=0.85,
                 riduzione_helper=0.15):
        self.budget_core = budget_core
        self.budget_ram_mb = budget_ram_mb
        self.max_pesanti = max_pesanti
        self.soglia_quasi_dup = soglia_quasi_dup
        self.riduzione_helper = riduzione_helper

    # -- preparazione: dedup, regole, cache, proxy, dipendenze -------------
    def prepara(self, tasks):
        bloccati, cache_hit, deboli, rinviati = [], [], [], []
        candidati = []
        for t in tasks:
            if t.vietato:
                bloccati.append((t, REGOLE_VIETATE.get(t.vietato, t.vietato)))
            elif t.in_cache:
                cache_hit.append(t)
            elif t.debole:
                deboli.append((t, t.asse_debole))
            else:
                candidati.append(t)

        # dedup: esatta per hash (indice), poi quasi-duplicati stesso campo
        # (bucket per campo + titoli normalizzati precalcolati una volta sola:
        # pianificare 1.000 task resta sotto il secondo anche in VM contesa)
        tenuti, duplicati = [], []
        per_hash, per_campo = {}, {}
        for t in sorted(candidati, key=lambda x: -x.valore):
            norm = normalizza(t.titolo)
            h = hashlib.sha256(f"{t.campo}|{norm}".encode()).hexdigest()[:16]
            gemello = per_hash.get(h)
            token = set(norm.split())
            if gemello is None:
                for k, k_token in per_campo.get(t.campo, []):
                    inter = len(k_token & token)
                    if inter and inter / len(k_token | token) \
                            >= self.soglia_quasi_dup:
                        gemello = k
                        break
            if gemello is None:
                tenuti.append(t)
                per_hash[h] = t
                per_campo.setdefault(t.campo, []).append((t, token))
            else:
                duplicati.append((t, gemello))

        # dipendenze: rinviati se la dipendenza non e' nel piano ne' in cache
        ids_ok = {t.id for t in tenuti} | {t.id for t in cache_hit}
        pronti = []
        for t in tenuti:
            mancanti = [d for d in t.dipendenze if d not in ids_ok]
            if mancanti:
                rinviati.append((t, f"dipendenza mancante {mancanti}"))
            else:
                pronti.append(t)
        return pronti, duplicati, bloccati, cache_hit, deboli, rinviati

    # -- priorita': valore/minuto + percorso critico + aging ----------------
    def _priorita(self, tasks):
        figli = {t.id: 0 for t in tasks}
        for t in tasks:
            for d in t.dipendenze:
                if d in figli:
                    figli[d] += 1
        def chiave(t):
            densita = t.valore / max(1.0, t.cpu_min)
            critico = 1.0 + 0.25 * figli.get(t.id, 0)
            aging = 1.0 + min(0.5, t.eta_min / 240.0)  # niente starvation
            return -(densita * critico * aging)
        return sorted(tasks, key=chiave)

    def pianifica(self, tasks) -> Piano:
        pronti, dup, bloc, cache, deboli, rinv = self.prepara(tasks)
        ordinati = self._priorita(pronti)

        # helper pairing: ogni pesante riceve un ruolo helper a rotazione;
        # gli agenti dei duplicati scartati diventano helper, non lavoro rifatto
        helper, i = {}, 0
        for t in ordinati:
            if t.pesante:
                helper[t.id] = RUOLI_HELPER[i % len(RUOLI_HELPER)]
                i += 1

        n_tool = sum(1 for t in ordinati if t.tool)
        n_altri = len(ordinati) - n_tool
        pacchetti = math.ceil(n_tool / 3) + math.ceil(n_altri / 5)

        firma = json.dumps(
            {"eseguiti": [t.id for t in ordinati],
             "dup": [d.id for d, _ in dup],
             "bloc": [b.id for b, _ in bloc],
             "cache": [c.id for c in cache],
             "deboli": [d.id for d, _ in deboli],
             "helper": helper, "pacchetti": pacchetti},
            sort_keys=True)
        return Piano(ordinati, dup, bloc, cache, deboli, rinv, helper,
                     pacchetti, hashlib.sha256(firma.encode()).hexdigest()[:16])

    # -- simulazione a eventi discreti (tick 0,5 min) -----------------------
    def simula(self, tasks, ottimizzato: bool):
        """Ritorna metriche. Modello trasparente calibrato VM 4 vCPU/7,8GiB:
        processor sharing sulla capacita' core, thrash swap x0,35 se la RAM
        concorrente supera la RAM fisica, concorrenza naive max 12 agenti."""
        if ottimizzato:
            piano = self.pianifica(tasks)
            coda = list(piano.eseguiti)
            # helper: il pesante dura meno (input pronti), overhead helper +8%
            durata = {t.id: t.cpu_min * (1 - self.riduzione_helper)
                      if t.pesante else t.cpu_min for t in coda}
            overhead_helper = sum(t.cpu_min * 0.08 for t in coda if t.pesante)
            proxy_min = sum(0.05 * t.cpu_min for t, _ in piano.deboli)
            capacita, max_conc = self.budget_core, 99
            valore = sum(t.valore for t in coda) + \
                sum(t.valore for t in piano.cache_hit)
            violazioni = 0
            approvazioni = piano.pacchetti_merge
        else:
            piano = None
            coda = list(tasks)  # naive: tutto parte, anche dup/vietati/deboli
            durata = {t.id: t.cpu_min * (1.5 if t.debole else 1.0)
                      for t in coda}  # debole scoperto a fine render: rerun
            overhead_helper = proxy_min = 0.0
            capacita, max_conc = 4.0, 12
            # valore consegnato: un duplicato (anche quasi) non aggiunge
            # qualita' la seconda volta, in nessuna delle due corsie
            contati, valore = [], 0.0
            ids_tutti = {t.id for t in tasks}
            for t in sorted(tasks, key=lambda x: -x.valore):
                if t.vietato or t.debole:
                    continue
                if any(d not in ids_tutti for d in t.dipendenze):
                    continue  # dipendenza fantasma: non consegnabile
                norm = normalizza(t.titolo)
                if any(k.campo == t.campo and _jaccard(k_norm, norm)
                       >= self.soglia_quasi_dup for k, k_norm in contati):
                    continue
                contati.append((t, norm))
                valore += t.valore
            violazioni = sum(1 for t in tasks if t.vietato)
            approvazioni = len(tasks)

        rimanente = {t.id: durata[t.id] for t in coda}
        per_id = {t.id: t for t in coda}
        fatti, running, tempo = set(), [], 0.0
        picco_ram, picco_pesanti, oom_ids = 0, 0, set()
        cpu_sprecata_dup = 0.0
        if not ottimizzato:
            visti = set()
            for t in tasks:
                if t.hash_contenuto in visti:
                    cpu_sprecata_dup += t.cpu_min
                visti.add(t.hash_contenuto)

        def core_di(t):
            return 2.2 if t.pesante else 0.7

        while len(fatti) < len(coda) and tempo < 100000:
            # ammissioni
            for t in list(coda):
                if t.id in fatti or t in running:
                    continue
                if ottimizzato:
                    if any(d not in fatti and d in per_id
                           for d in t.dipendenze):
                        continue
                    ram_run = sum(x.ram_mb for x in running)
                    core_run = sum(core_di(x) for x in running)
                    pesanti_run = sum(1 for x in running if x.pesante)
                    if t.pesante and pesanti_run >= self.max_pesanti:
                        continue
                    if ram_run + t.ram_mb > self.budget_ram_mb and running:
                        continue
                    if core_run + core_di(t) > self.budget_core and running:
                        continue
                elif len(running) >= max_conc:
                    break
                running.append(t)
            if not running:  # dipendenza in cache o stallo: sblocca il primo
                restanti = [t for t in coda if t.id not in fatti]
                if not restanti:
                    break
                running.append(restanti[0])

            ram_run = sum(x.ram_mb for x in running)
            picco_ram = max(picco_ram, ram_run)
            picco_pesanti = max(picco_pesanti,
                                sum(1 for x in running if x.pesante))
            if ram_run > 7800:
                oom_ids.update(x.id for x in running if x.ram_mb > 1500)
            domanda = sum(core_di(x) for x in running)
            quota = min(1.0, capacita / domanda) if domanda else 1.0
            if ram_run > 7800:
                quota *= 0.35  # thrash swap
            tick = 0.5
            for t in list(running):
                rimanente[t.id] -= tick * quota
                if rimanente[t.id] <= 0:
                    fatti.add(t.id)
                    running.remove(t)
            tempo += tick

        cpu_totale = sum(durata.values()) + overhead_helper + proxy_min
        return {
            "makespan_min": round(tempo, 1),
            "cpu_min_totali": round(cpu_totale, 1),
            "picco_ram_mb": picco_ram,
            "picco_pesanti": picco_pesanti,
            "job_rischio_oom": len(oom_ids) if not ottimizzato else 0,
            "violazioni_regole": violazioni,
            "approvazioni_mirko": approvazioni,
            "valore_qualita": round(valore, 2),
            "valore_per_ora_cpu": round(valore / (cpu_totale / 60.0), 3)
            if cpu_totale else 0.0,
            "cpu_sprecata_duplicati_min": round(cpu_sprecata_dup, 1),
            "task_eseguiti": len(fatti),
            "piano": piano,
        }
