"""AION Studio Replica — meccanismi originali ispirati a workflow di studio.

Tre sottosistemi gratuiti, zero dipendenze, pensati per vivere dentro AION:
1. PrestoLike   : viewport animazione realtime (canali posa, scrub, onion skin,
                  cache di valutazione con dirty-channel, playblast).
2. ShotGridLike : tracking produzione (shot/task/versioni/stati/dipendenze,
                  gate di pubblicazione, dashboard JSON).
3. UnrealLike   : previs realtime (scene graph, istanze, frustum culling,
                  LOD per distanza, sequencer con tagli camera, budget draw).

Nessun codice, asset o marchio proprietario: solo i *meccanismi* utili,
riimplementati da zero per il motore AION. Licenza: uso interno AION-STUDIO.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import dataclass, field


# ---------------------------------------------------------------- PrestoLike
def _smoothstep(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


@dataclass
class Channel:
    """Un canale di posa animato da keyframe (come un controllo rig)."""
    name: str
    keys: list  # [(tempo_s, valore), ...] ordinati
    dirty: bool = True
    _cache: dict = field(default_factory=dict)

    def value(self, t: float) -> float:
        if not self.keys:
            return 0.0
        if t <= self.keys[0][0]:
            return self.keys[0][1]
        if t >= self.keys[-1][0]:
            return self.keys[-1][1]
        for (t0, v0), (t1, v1) in zip(self.keys, self.keys[1:]):
            if t0 <= t <= t1:
                u = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
                # ease in/out morbida: anticipazione e settle leggibili
                return v0 + (v1 - v0) * _smoothstep(u)
        return self.keys[-1][1]

    def set_key(self, t: float, v: float) -> None:
        self.keys = sorted([k for k in self.keys if abs(k[0] - t) > 1e-9] + [(t, v)])
        self.dirty = True
        self._cache.clear()


class PoseRig:
    """Rig di posa con cache: lo scrub rivaluta solo i canali dirty/nuovi frame."""

    def __init__(self, channels: dict):
        self.channels = channels
        self._frame_cache: dict = {}
        self.evaluations = 0
        self.cache_hits = 0

    def pose(self, t: float, fps: int = 24) -> dict:
        frame = round(t * fps)
        dirty = any(c.dirty for c in self.channels.values())
        if not dirty and frame in self._frame_cache:
            self.cache_hits += 1
            return dict(self._frame_cache[frame])
        pose = {}
        for name, ch in self.channels.items():
            pose[name] = ch.value(frame / fps)
            self.evaluations += 1
            ch.dirty = False
        self._frame_cache[frame] = dict(pose)
        return pose

    def onion_skin(self, t: float, fps: int = 24, span: int = 2) -> list:
        """Pose fantasma prima/dopo per leggere archi e spacing (onion skin)."""
        return [self.pose(t + k / fps, fps) for k in range(-span, span + 1) if k != 0]

    def scrub_benchmark(self, seconds: float = 3.0, fps: int = 24, passes: int = 6):
        """Scrub avanti/indietro ripetuto: misura cache vs rivalutazione totale."""
        frames = int(seconds * fps)
        t0 = time.perf_counter()
        for _ in range(passes):
            for f in list(range(frames)) + list(range(frames - 1, -1, -1)):
                self.pose(f / fps, fps)
        cached_s = time.perf_counter() - t0
        naive_evals = passes * frames * 2 * len(self.channels)
        return {
            "frames_scrubbed": passes * frames * 2,
            "channel_evaluations": self.evaluations,
            "naive_evaluations": naive_evals,
            "cache_hits": self.cache_hits,
            "eval_reduction_x": round(naive_evals / max(1, self.evaluations), 2),
            "scrub_seconds": round(cached_s, 4),
            "scrub_fps_equiv": round(passes * frames * 2 / max(cached_s, 1e-9)),
        }


# -------------------------------------------------------------- ShotGridLike
STATUSES = ["todo", "wip", "review", "approved", "published", "blocked"]
ALLOWED = {
    "todo": {"wip", "blocked"},
    "wip": {"review", "blocked", "todo"},
    "review": {"approved", "wip", "blocked"},
    "approved": {"published", "wip"},
    "published": set(),
    "blocked": {"todo", "wip"},
}


@dataclass
class Task:
    shot: str
    step: str            # layout / anim / vfx / light / comp / qa
    status: str = "todo"
    depends_on: list = field(default_factory=list)   # ["SHOT.step", ...]
    versions: list = field(default_factory=list)
    notes: list = field(default_factory=list)

    @property
    def id(self) -> str:
        return f"{self.shot}.{self.step}"


class ProductionTracker:
    """Tracking shot/task/versioni con gate di pubblicazione fail-closed."""

    def __init__(self, project: str):
        self.project = project
        self.tasks: dict = {}

    def add_task(self, shot, step, depends_on=()):
        task = Task(shot, step, depends_on=list(depends_on))
        self.tasks[task.id] = task
        return task

    def transition(self, task_id: str, new_status: str) -> dict:
        task = self.tasks[task_id]
        if new_status not in ALLOWED[task.status]:
            return {"ok": False, "reason": f"{task.status}->{new_status} non consentita"}
        if new_status == "wip":
            unmet = [d for d in task.depends_on
                     if self.tasks[d].status not in ("approved", "published")]
            if unmet:
                return {"ok": False, "reason": f"dipendenze non approvate: {unmet}"}
        task.status = new_status
        return {"ok": True, "task": task_id, "status": new_status}

    def publish_version(self, task_id: str, note: str = "") -> dict:
        task = self.tasks[task_id]
        version = f"{task.shot}_{task.step}_v{len(task.versions) + 1:03d}"
        digest = hashlib.sha256((version + note).encode()).hexdigest()[:10]
        task.versions.append({"version": version, "hash": digest, "note": note})
        if note:
            task.notes.append(note)
        return task.versions[-1]

    def publish_gate(self, shot: str) -> dict:
        """Pubblicabile solo se ogni step dello shot e' approved/published e QA ok."""
        shot_tasks = [t for t in self.tasks.values() if t.shot == shot]
        blockers = [t.id for t in shot_tasks if t.status not in ("approved", "published")]
        qa = self.tasks.get(f"{shot}.qa")
        if qa is None or qa.status not in ("approved", "published"):
            blockers.append(f"{shot}.qa (gate QA mancante/non approvato)")
        return {"shot": shot, "publishable": not blockers, "blockers": sorted(set(blockers))}

    def dashboard(self) -> dict:
        by_status = {s: 0 for s in STATUSES}
        for t in self.tasks.values():
            by_status[t.status] += 1
        shots = sorted({t.shot for t in self.tasks.values()})
        return {
            "project": self.project,
            "tasks_total": len(self.tasks),
            "by_status": by_status,
            "versions_total": sum(len(t.versions) for t in self.tasks.values()),
            "shots": {s: self.publish_gate(s) for s in shots},
        }


# ---------------------------------------------------------------- UnrealLike
@dataclass
class Instance:
    kind: str            # crowd / ember / rock / torch / crystal
    x: float             # coordinate mondo (metri, arena Ø42m)
    y: float
    z: float             # profondita'
    tris: int = 800

    def lod(self, cam_z: float) -> int:
        d = abs(self.z - cam_z)
        return 0 if d < 18 else (1 if d < 34 else 2)

    def tris_at_lod(self, cam_z: float) -> int:
        return int(self.tris * (1.0, 0.35, 0.10)[self.lod(cam_z)])


class RealtimeScene:
    """Previs realtime: culling + LOD + istancing -> budget draw call/triangoli."""

    def __init__(self, instances):
        self.instances = instances

    def frame_budget(self, cam_x=0.0, cam_z=-14.0, fov_half_deg=32.0) -> dict:
        naive_tris = sum(i.tris for i in self.instances)
        visible, tris = [], 0
        for inst in self.instances:
            dz = inst.z - cam_z
            if dz <= 0.5:                       # dietro la camera
                continue
            half_w = math.tan(math.radians(fov_half_deg)) * dz
            if abs(inst.x - cam_x) > half_w + 2.0:   # fuori frustum
                continue
            visible.append(inst)
            tris += inst.tris_at_lod(cam_z)
        kinds_visible = {i.kind for i in visible}
        return {
            "instances_total": len(self.instances),
            "instances_visible": len(visible),
            "culled": len(self.instances) - len(visible),
            "naive_draw_calls": len(self.instances),
            "instanced_draw_calls": len(kinds_visible),   # 1 draw per tipo (instancing)
            "naive_tris": naive_tris,
            "budget_tris": tris,
            "tris_reduction_x": round(naive_tris / max(1, tris), 2),
            "lod_counts": {str(l): sum(1 for i in visible if i.lod(cam_z) == l)
                           for l in (0, 1, 2)},
        }


@dataclass
class CameraCut:
    shot: str
    t_start: float
    t_end: float
    move: str            # un solo movimento per shot (regola AION)
    focal_mm: int


class Sequencer:
    """Timeline tagli camera tipo sequencer realtime, 1 movimento per shot."""

    def __init__(self, cuts):
        self.cuts = sorted(cuts, key=lambda c: c.t_start)

    def validate(self) -> dict:
        errors = []
        for a, b in zip(self.cuts, self.cuts[1:]):
            if b.t_start < a.t_end:
                errors.append(f"sovrapposizione {a.shot}/{b.shot}")
            if abs(b.t_start - a.t_end) > 1e-6:
                errors.append(f"buco timeline {a.shot}->{b.shot}")
        for c in self.cuts:
            if "+" in c.move or "," in c.move:
                errors.append(f"{c.shot}: piu' di un movimento camera")
        return {"ok": not errors, "errors": errors,
                "cuts": [vars(c) for c in self.cuts],
                "duration_s": self.cuts[-1].t_end if self.cuts else 0}
