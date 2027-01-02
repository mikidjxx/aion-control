"""Proof MotoreMigliore8: governor DAG/cache/gate anticipato/admission.

Scenario reale del motore, in miniatura deterministica: 18 shot arena che
condividono arena/materiali/luci; ogni shot ha layout, posa, proxy qualità,
VFX, grade, audio e QA. Quattro shot sono deboli al proxy. Nel secondo run
cambiano solo 3 pose: deve ricalcolarsi solo il loro downstream.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from motore_migliore8 import EngineGovernor, Stage

HERE = Path(__file__).resolve().parent
WEAK = {3, 7, 11, 15}
CHANGED = {1, 5, 9}
SHOTS = 18


def build_stages(changed: bool = False) -> list[Stage]:
    stages: list[Stage] = []
    for shot in range(SHOTS):
        # Stage condivisi ripetuti per ogni shot, come succede quando task
        # parallele chiedono la stessa arena/materiali/luci.
        stages += [
            Stage("arena", "arena", 18, input={"arena": "vulcano-42m", "megalodonte": 1}, heavy=True),
            Stage("materiali", "materiali", 14, deps=("arena",), input={"set": "bake32"}, heavy=True),
            Stage("luci", "luci", 12, deps=("arena",), input={"rig": "key-fill-rim"}, heavy=True),
        ]
        pose_version = 2 if changed and shot in CHANGED else 1
        quality = 0.019 if shot in WEAK else 0.031 + (shot % 5) * 0.005
        stages += [
            Stage(f"shot{shot}-layout", "layout", 4, deps=("arena",),
                  input={"shot": shot, "scala": 1.615, "aion": "sx", "rivale": "dx"}),
            Stage(f"shot{shot}-posa", "posa", 8, deps=(f"shot{shot}-layout",),
                  input={"shot": shot, "versione": pose_version}),
            Stage(f"shot{shot}-proxy", "proxy", 2,
                  deps=(f"shot{shot}-posa", "luci"),
                  input={"shot": shot, "soglia_dettaglio": 0.025},
                  proxy_quality=quality),
            Stage(f"shot{shot}-vfx", "vfx", 16, deps=(f"shot{shot}-proxy",),
                  input={"shot": shot, "poteri": ["ruggito", "occhio"]}, heavy=True),
            Stage(f"shot{shot}-grade", "grade", 7,
                  deps=(f"shot{shot}-vfx", "materiali"),
                  input={"shot": shot, "strati": 64}),
            Stage(f"shot{shot}-audio", "audio", 5, deps=(f"shot{shot}-proxy",),
                  input={"shot": shot, "lufs": -14}),
            Stage(f"shot{shot}-qa", "qa", 3,
                  deps=(f"shot{shot}-grade", f"shot{shot}-audio"),
                  input={"shot": shot, "benchmark": "mecha-cat"}),
        ]
    return stages


def executor(stage: Stage, dep_outputs: dict[str, str]) -> str:
    """Lavoro deterministico leggero proporzionale al costo dichiarato."""
    seed = stage.id + "|" + "|".join(dep_outputs[d] for d in sorted(dep_outputs))
    digest = seed.encode()
    for _ in range(int(stage.cost) * 30):
        digest = hashlib.sha256(digest).digest()
    return digest.hex()


def reference_outputs(stages: list[Stage]) -> dict[str, str]:
    by_id = {}
    for stage in stages:
        by_id.setdefault(stage.id, stage)
    memo: dict[str, str] = {}

    def solve(stage_id: str) -> str:
        if stage_id not in memo:
            stage = by_id[stage_id]
            memo[stage_id] = executor(stage, {d: solve(d) for d in stage.deps})
        return memo[stage_id]

    return {stage_id: solve(stage_id) for stage_id in by_id}


def draw_dashboard(metrics: dict) -> None:
    img = Image.new("RGB", (1280, 720), (13, 16, 38))
    d = ImageDraw.Draw(img)
    bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    regular = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    title = ImageFont.truetype(bold, 38)
    head = ImageFont.truetype(bold, 25)
    body = ImageFont.truetype(regular, 22)
    small = ImageFont.truetype(regular, 19)

    d.text((48, 34), "AION Engine Governor — prima / dopo", font=title, fill=(255, 209, 102))
    d.text((48, 88), "Single-flight DAG + cache downstream + gate anticipato + admission control",
           font=body, fill=(225, 228, 255))

    # Barre lavoro totale su 2 run.
    base = metrics["baseline_work_2run"]
    gov = metrics["governor_work_2run"]
    d.text((48, 150), "Lavoro eseguito (unità stage, 2 run)", font=head, fill=(255, 255, 255))
    for i, (label, value, color) in enumerate([
        ("Prima: tutto, sempre", base, (239, 83, 80)),
        ("Dopo: Governor", gov, (64, 224, 208)),
    ]):
        y = 205 + i * 78
        d.text((48, y), label, font=body, fill=(235, 238, 255))
        d.rounded_rectangle((48, y + 34, 760, y + 62), radius=12, fill=(38, 43, 82))
        width = int(712 * value / base)
        d.rounded_rectangle((48, y + 34, 48 + width, y + 62), radius=12, fill=color)
        d.text((782, y + 30), f"{value:.0f}", font=head, fill=color)

    cards = [
        ("Riduzione lavoro", f"-{metrics['work_reduction_pct']:.1f}%"),
        ("Cache hit 2° run", f"{metrics['cache_hit_pct_run2']:.1f}%"),
        ("Shot deboli fermati presto", f"{metrics['weak_shots_stopped_early']}/4"),
        ("Concorrenza picco", f"{metrics['peak_tokens']}/{metrics['capacity_tokens']} token"),
        ("Output accettati identici", "SI" if metrics["accepted_outputs_identical"] else "NO"),
        ("Piano deterministico", "SI" if metrics["deterministic_plan"] else "NO"),
    ]
    for i, (label, value) in enumerate(cards):
        x = 48 + (i % 3) * 410
        y = 405 + (i // 3) * 118
        d.rounded_rectangle((x, y, x + 372, y + 94), radius=18, fill=(28, 32, 70),
                            outline=(92, 101, 190), width=2)
        d.text((x + 22, y + 16), label, font=small, fill=(190, 197, 255))
        d.text((x + 22, y + 45), value, font=head, fill=(255, 209, 102))

    d.text((48, 665), "Architettura motore: non crea sculpt/acting, libera CPU per qualità vera.",
           font=small, fill=(205, 210, 245))
    img.save(HERE / "prima-dopo.png")


def main() -> None:
    loadavg = os.getloadavg()[0]
    governor = EngineGovernor(quality_threshold=0.025)
    stages1 = build_stages(changed=False)
    stages2 = build_stages(changed=True)

    started = time.perf_counter()
    run1 = governor.run(stages1, executor, loadavg=loadavg)
    run2 = governor.run(stages2, executor, loadavg=loadavg)
    wall = time.perf_counter() - started

    # Determinismo del piano: stesso input, stesso hash.
    plan_a = EngineGovernor().plan(stages1, loadavg=loadavg)["plan_hash"]
    plan_b = EngineGovernor().plan(stages1, loadavg=loadavg)["plan_hash"]

    reference = reference_outputs(stages2)
    accepted_qa = [f"shot{s}-qa" for s in range(SHOTS) if s not in WEAK]
    identical = all(run2.outputs[q] == reference[q] for q in accepted_qa)

    weak_expensive = [
        stage_id for stage_id in run1.executed_ids + run2.executed_ids
        if any(stage_id == f"shot{s}-{kind}" for s in WEAK for kind in ("vfx", "grade", "qa"))
    ]
    eligible_run2 = len(run2.executed_ids) + len(run2.cache_hit_ids)
    baseline_work = run1.submitted_work + run2.submitted_work
    governor_work = run1.executed_work + run2.executed_work

    metrics = {
        "shots": SHOTS,
        "weak_shots": sorted(WEAK),
        "changed_shots_run2": sorted(CHANGED),
        "loadavg_at_start": round(loadavg, 2),
        "cpu_count": os.cpu_count(),
        "baseline_work_2run": baseline_work,
        "governor_work_2run": governor_work,
        "work_reduction_pct": round(100 * (1 - governor_work / baseline_work), 2),
        "run1_executed_work": run1.executed_work,
        "run1_submitted_work": run1.submitted_work,
        "run2_executed_work": run2.executed_work,
        "run2_submitted_work": run2.submitted_work,
        "run2_executed_stages": len(run2.executed_ids),
        "run2_cache_hits": len(run2.cache_hit_ids),
        "cache_hit_pct_run2": round(100 * len(run2.cache_hit_ids) / eligible_run2, 2),
        "duplicate_occurrences_avoided_run1": run1.duplicate_occurrences,
        "weak_shots_stopped_early": len(WEAK) - len({
            int(s.split("-")[0].removeprefix("shot")) for s in weak_expensive
        }),
        "weak_expensive_stages_executed": weak_expensive,
        "accepted_outputs_identical": identical,
        "deterministic_plan": plan_a == plan_b == run1.plan_hash,
        "peak_tokens": max(run1.peak_tokens, run2.peak_tokens),
        "capacity_tokens": run1.capacity_tokens,
        "modelled_makespan_run1": run1.modelled_makespan,
        "wall_seconds_proof": round(wall, 4),
    }
    checks = {
        "riduzione_lavoro_almeno_55pct": metrics["work_reduction_pct"] >= 55,
        "cache_hit_run2_almeno_80pct": metrics["cache_hit_pct_run2"] >= 80,
        "nessuno_stage_costoso_shot_deboli": not weak_expensive,
        "output_accettati_identici": identical,
        "piano_deterministico": metrics["deterministic_plan"],
        "admission_rispettata": metrics["peak_tokens"] <= metrics["capacity_tokens"],
        "solo_downstream_modificato_run2": len(run2.executed_ids) == len(CHANGED) * 6,
    }
    gate = {
        "task": "MotoreMigliore8",
        "soluzione": "AION Engine Governor: single-flight DAG, fingerprint downstream, gate qualita anticipato, admission control, critical-path scheduling",
        "gate": "PASS" if all(checks.values()) else "FAIL",
        "checks": checks,
        "metrics": metrics,
        "gap_onesto": (
            "Proof architettura su stage deterministici leggeri, non render film-3D: "
            "il Governor non crea sculpt/acting, ma impedisce lavoro duplicato, "
            "ferma shot deboli prima dei costi alti e limita la concorrenza che "
            "satura CPU/RAM. Va agganciato agli adapter reali Godot/Blender/runner."
        ),
    }
    (HERE / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False) + "\n")
    (HERE / "piano.json").write_text(json.dumps({
        "run1_waves": run1.waves,
        "run2_executed_ids": run2.executed_ids,
        "run2_cache_hit_ids": run2.cache_hit_ids,
        "run1_rejected_downstream": run1.rejected_ids,
        "plan_hash_run1": run1.plan_hash,
    }, indent=2, ensure_ascii=False) + "\n")
    draw_dashboard(metrics)
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
