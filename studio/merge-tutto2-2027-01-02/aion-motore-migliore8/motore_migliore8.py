"""AION Engine Governor — MotoreMigliore8.

Soluzione originale per far funzionare meglio il motore senza GPU e senza
riscrivere i renderer esistenti:

1. single-flight DAG: stage identici per contenuto vengono eseguiti una volta;
2. fingerprint ricorsivi: cambiando un input si ricalcola solo il downstream;
3. quality gate anticipato: uno shot debole viene fermato prima degli stage
   costosi (VFX/grade/QA finale), non dopo;
4. admission control: concorrenza e token pesanti limitati in base al carico
   reale della macchina, per evitare OOM/thrashing quando molti agenti o
   render partono insieme;
5. critical-path scheduling: a parita' di livello partono prima gli stage che
   sbloccano il percorso piu' lungo.

Il modulo e' indipendente da Blender/Godot: gli adapter del motore devono
solo descrivere gli stage (id, costo stimato, dipendenze, input canonico) e
fornire l'esecutore reale. Qui l'esecutore di proof e' deterministico e leggero.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from typing import Callable, Iterable


def _canonical(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Stage:
    id: str
    kind: str
    cost: float
    deps: tuple[str, ...] = ()
    input: object = None
    heavy: bool = False
    proxy_quality: float | None = None


@dataclass
class RunResult:
    outputs: dict[str, str]
    executed_ids: list[str]
    cache_hit_ids: list[str]
    rejected_ids: list[str]
    duplicate_occurrences: int
    executed_work: float
    submitted_work: float
    peak_tokens: int
    capacity_tokens: int
    modelled_makespan: float
    plan_hash: str
    waves: list[list[str]] = field(default_factory=list)


class EngineGovernor:
    """Governor deterministico con cache persistente tra run."""

    def __init__(self, quality_threshold: float = 0.025):
        self.quality_threshold = quality_threshold
        self.cache: dict[str, str] = {}

    @staticmethod
    def capacity_for_load(loadavg: float | None = None, cpu_count: int | None = None) -> int:
        cpu = max(1, cpu_count or os.cpu_count() or 1)
        load = os.getloadavg()[0] if loadavg is None else loadavg
        ratio = load / cpu
        if ratio >= 2.0:
            return 2
        if ratio >= 1.0:
            return 3
        return 4

    @staticmethod
    def _index(stages: Iterable[Stage]) -> tuple[list[Stage], dict[str, Stage], int]:
        submitted = list(stages)
        by_id: dict[str, Stage] = {}
        for stage in submitted:
            by_id.setdefault(stage.id, stage)
        return submitted, by_id, len(submitted) - len(by_id)

    def fingerprints(self, stages: Iterable[Stage]) -> dict[str, str]:
        _, by_id, _ = self._index(stages)
        memo: dict[str, str] = {}
        visiting: set[str] = set()

        def visit(stage_id: str) -> str:
            if stage_id in memo:
                return memo[stage_id]
            if stage_id in visiting:
                raise ValueError(f"ciclo nel DAG allo stage {stage_id}")
            if stage_id not in by_id:
                raise KeyError(f"dipendenza mancante: {stage_id}")
            visiting.add(stage_id)
            stage = by_id[stage_id]
            dep_fps = [visit(dep) for dep in stage.deps]
            fp = _sha(_canonical({
                "kind": stage.kind,
                "input": stage.input,
                "deps": dep_fps,
            }))
            visiting.remove(stage_id)
            memo[stage_id] = fp
            return fp

        for stage_id in by_id:
            visit(stage_id)
        return memo

    @staticmethod
    def _levels(by_id: dict[str, Stage]) -> dict[str, int]:
        memo: dict[str, int] = {}

        def level(stage_id: str) -> int:
            if stage_id not in memo:
                deps = by_id[stage_id].deps
                memo[stage_id] = 0 if not deps else 1 + max(level(d) for d in deps)
            return memo[stage_id]

        return {stage_id: level(stage_id) for stage_id in by_id}

    @staticmethod
    def _critical_paths(by_id: dict[str, Stage]) -> dict[str, float]:
        children: dict[str, list[str]] = {stage_id: [] for stage_id in by_id}
        for stage in by_id.values():
            for dep in stage.deps:
                children[dep].append(stage.id)
        memo: dict[str, float] = {}

        def path(stage_id: str) -> float:
            if stage_id not in memo:
                tail = max((path(child) for child in children[stage_id]), default=0.0)
                memo[stage_id] = by_id[stage_id].cost + tail
            return memo[stage_id]

        return {stage_id: path(stage_id) for stage_id in by_id}

    def plan(self, stages: Iterable[Stage], loadavg: float | None = None) -> dict:
        submitted, by_id, duplicate_ids = self._index(stages)
        fps = self.fingerprints(submitted)
        levels = self._levels(by_id)
        critical = self._critical_paths(by_id)
        capacity = self.capacity_for_load(loadavg)

        # Single-flight: un solo rappresentante per fingerprint.
        representative: dict[str, str] = {}
        aliases: dict[str, str] = {}
        for stage_id in sorted(by_id):
            fp = fps[stage_id]
            if fp in representative:
                aliases[stage_id] = representative[fp]
            else:
                representative[fp] = stage_id
                aliases[stage_id] = stage_id
        canonical_ids = sorted(set(aliases.values()))

        waves: list[list[str]] = []
        peak_tokens = 0
        modelled_makespan = 0.0
        max_level = max((levels[s] for s in canonical_ids), default=-1)
        for level in range(max_level + 1):
            ready = [s for s in canonical_ids if levels[s] == level]
            ready.sort(key=lambda s: (-critical[s], s))
            wave: list[str] = []
            tokens = 0
            for stage_id in ready:
                need = 2 if by_id[stage_id].heavy else 1
                if wave and tokens + need > capacity:
                    waves.append(wave)
                    peak_tokens = max(peak_tokens, tokens)
                    modelled_makespan += max(by_id[s].cost for s in wave)
                    wave, tokens = [], 0
                wave.append(stage_id)
                tokens += need
            if wave:
                waves.append(wave)
                peak_tokens = max(peak_tokens, tokens)
                modelled_makespan += max(by_id[s].cost for s in wave)

        plan_doc = {
            "capacity_tokens": capacity,
            "waves": waves,
            "aliases": aliases,
            "fingerprints": {s: fps[s] for s in sorted(fps)},
        }
        return {
            **plan_doc,
            "by_id": by_id,
            "submitted": submitted,
            "duplicate_id_occurrences": duplicate_ids,
            "peak_tokens": peak_tokens,
            "modelled_makespan": modelled_makespan,
            "plan_hash": _sha(_canonical(plan_doc)),
        }

    def run(
        self,
        stages: Iterable[Stage],
        executor: Callable[[Stage, dict[str, str]], str],
        loadavg: float | None = None,
    ) -> RunResult:
        plan = self.plan(stages, loadavg=loadavg)
        by_id: dict[str, Stage] = plan["by_id"]
        aliases: dict[str, str] = plan["aliases"]
        fps: dict[str, str] = plan["fingerprints"]

        outputs: dict[str, str] = {}
        executed: list[str] = []
        cache_hits: list[str] = []
        rejected: list[str] = []
        rejected_set: set[str] = set()
        executed_work = 0.0

        # L'esecuzione di proof e' sequenziale per determinismo; le wave del
        # piano sono il contratto di concorrenza per gli adapter reali.
        for wave in plan["waves"]:
            for stage_id in wave:
                stage = by_id[stage_id]
                dep_ids = [aliases[d] for d in stage.deps]
                if any(d in rejected_set for d in dep_ids):
                    rejected.append(stage_id)
                    rejected_set.add(stage_id)
                    continue
                fp = fps[stage_id]
                if fp in self.cache:
                    outputs[stage_id] = self.cache[fp]
                    cache_hits.append(stage_id)
                else:
                    dep_outputs = {d: outputs[d] for d in dep_ids}
                    outputs[stage_id] = executor(stage, dep_outputs)
                    self.cache[fp] = outputs[stage_id]
                    executed.append(stage_id)
                    executed_work += stage.cost
                if (
                    stage.proxy_quality is not None
                    and stage.proxy_quality < self.quality_threshold
                ):
                    rejected_set.add(stage_id)

        # Gli alias condividono l'output del rappresentante single-flight.
        for stage_id, representative in aliases.items():
            if representative in outputs:
                outputs[stage_id] = outputs[representative]

        submitted = plan["submitted"]
        return RunResult(
            outputs=outputs,
            executed_ids=executed,
            cache_hit_ids=cache_hits,
            rejected_ids=rejected,
            duplicate_occurrences=(
                plan["duplicate_id_occurrences"]
                + (len(aliases) - len(set(aliases.values())))
            ),
            executed_work=executed_work,
            submitted_work=sum(s.cost for s in submitted),
            peak_tokens=plan["peak_tokens"],
            capacity_tokens=plan["capacity_tokens"],
            modelled_makespan=plan["modelled_makespan"],
            plan_hash=plan["plan_hash"],
            waves=plan["waves"],
        )
