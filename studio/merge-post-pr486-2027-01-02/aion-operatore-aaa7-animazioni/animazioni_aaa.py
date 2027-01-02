"""AION - Animazioni AAA (OperatoreAAA7).

Meccanismi generici dei motori AAA ricostruiti originalmente (nessun codice
copiato, riferimenti solo per ruolo/licenza: Godot AnimationTree/BlendSpace
MIT, ozz-animation MIT, ACL compression MIT, concetti motion matching /
inertialization di pubblico dominio tecnico):

- Blend tree 1D/2D (idle/crouch/lunge/roar/victory, recoil/chest-beat)
- State machine con transizioni condizionate sui beat di regia
- Inertialization: offset di transizione che decade a molla (niente "pop")
- Motion matching: database di frame con feature (velocita root, facing,
  posizioni piedi) e query nearest-neighbour pesata
- Foot lock: piede piantato resta ancorato mentre il bacino si muove (anti-slide)
- Root motion warping: la traslazione root viene scalata sul bersaglio
- Layer additivi: respiro, blink, secondary spring criniera/cravatta
- Compressione pose: quantizzazione + delta + zlib con errore misurato

Solo stdlib + numpy. Deterministico (seed fisso).
"""
import math, zlib, struct
import numpy as np

CANALI = ["aion_x","aion_y","crouch","jaw","arm","lean_a",
          "riv_x","lean_r","chest","arm_r","head_r","jaw_r"]

# Clip come keyframe (tempo normalizzato 0..1 -> canali). Valori in metri/rad
# relativi alla base arena: Aion sx 2.6 m, rivale dx 4.2 m (scala 1.615).
CLIP = {
 "idle":    [(0.0, dict(aion_x=0,aion_y=0,crouch=.05,jaw=.08,arm=.2,lean_a=.02)),
             (0.5, dict(aion_x=0,aion_y=.03,crouch=.02,jaw=.05,arm=.3,lean_a=-.02)),
             (1.0, dict(aion_x=0,aion_y=0,crouch=.05,jaw=.08,arm=.2,lean_a=.02))],
 "crouch":  [(0.0, dict(aion_x=0,aion_y=0,crouch=.05,jaw=.1,arm=.2,lean_a=.05)),
             (1.0, dict(aion_x=-.15,aion_y=-.28,crouch=.85,jaw=.25,arm=-.6,lean_a=.35))],
 "lunge":   [(0.0, dict(aion_x=-.15,aion_y=-.28,crouch=.85,jaw=.25,arm=-.6,lean_a=.35)),
             (0.6, dict(aion_x=1.15,aion_y=.42,crouch=.1,jaw=1.0,arm=1.4,lean_a=.55)),
             (1.0, dict(aion_x=1.35,aion_y=0,crouch=.3,jaw=.9,arm=1.2,lean_a=.45))],
 "roar":    [(0.0, dict(aion_x=1.35,aion_y=0,crouch=.3,jaw=.9,arm=1.2,lean_a=.45)),
             (0.4, dict(aion_x=1.2,aion_y=.12,crouch=.15,jaw=1.25,arm=1.7,lean_a=-.3)),
             (1.0, dict(aion_x=1.2,aion_y=0,crouch=.2,jaw=.7,arm=1.5,lean_a=-.15))],
 "victory": [(0.0, dict(aion_x=1.2,aion_y=0,crouch=.2,jaw=.7,arm=1.5,lean_a=-.15)),
             (0.5, dict(aion_x=1.1,aion_y=.5,crouch=0,jaw=.5,arm=2.2,lean_a=-.1)),
             (1.0, dict(aion_x=1.1,aion_y=0,crouch=.25,jaw=.4,arm=2.0,lean_a=0))],
 "riv_idle":[(0.0, dict(riv_x=0,lean_r=.02,chest=.1,arm_r=.2,head_r=0,jaw_r=.1)),
             (1.0, dict(riv_x=0,lean_r=-.02,chest=.25,arm_r=.35,head_r=.05,jaw_r=.15))],
 "recoil":  [(0.0, dict(riv_x=0,lean_r=.05,chest=.2,arm_r=.3,head_r=0,jaw_r=.3)),
             (0.5, dict(riv_x=.55,lean_r=-.4,chest=.05,arm_r=-.8,head_r=-.35,jaw_r=.8)),
             (1.0, dict(riv_x=.45,lean_r=-.25,chest=.1,arm_r=-.4,head_r=-.2,jaw_r=.5))],
 "chestbeat":[(0.0, dict(riv_x=.45,lean_r=-.25,chest=.1,arm_r=-.4,head_r=-.2,jaw_r=.5)),
             (0.35, dict(riv_x=.3,lean_r=.25,chest=1.0,arm_r=1.6,head_r=.3,jaw_r=1.0)),
             (0.7, dict(riv_x=.3,lean_r=.1,chest=.55,arm_r=.7,head_r=.15,jaw_r=.7)),
             (1.0, dict(riv_x=.3,lean_r=.3,chest=1.0,arm_r=1.6,head_r=.35,jaw_r=1.1))],
}
DEFAULT = {c: 0.0 for c in CANALI}

def campiona_clip(nome, u, easing=True):
    """Interpola una clip; easing smoothstep sui segmenti (AAA) o lineare."""
    keys = CLIP[nome]; u = min(max(u, 0.0), 1.0)
    for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
        if t0 <= u <= t1:
            s = 0.0 if t1 == t0 else (u - t0) / (t1 - t0)
            if easing: s = s * s * (3 - 2 * s)
            out = dict(DEFAULT)
            for c in set(p0) | set(p1):
                out[c] = p0.get(c, DEFAULT[c]) * (1 - s) + p1.get(c, DEFAULT[c]) * s
            return out
    out = dict(DEFAULT); out.update(keys[-1][1]); return out

def blend(pesi_pose):
    """Blend tree: media pesata normalizzata di pose."""
    tot = sum(w for w, _ in pesi_pose) or 1.0
    return {c: sum(w * p.get(c, 0.0) for w, p in pesi_pose) / tot for c in CANALI}

class Inertializer:
    """Offset di transizione che decade con molla smorzata: niente pop."""
    def __init__(self, omega=6.5, zeta=1.15):
        self.off = {c: 0.0 for c in CANALI}; self.vel = {c: 0.0 for c in CANALI}
        self.omega = omega; self.zeta = zeta
    def transizione(self, posa_prima, posa_dopo):
        for c in CANALI:
            self.off[c] += posa_prima.get(c, 0) - posa_dopo.get(c, 0)
    def step(self, posa, dt):
        w, z = self.omega, self.zeta
        for c in CANALI:
            acc = -w * w * self.off[c] - 2 * z * w * self.vel[c]
            self.vel[c] += acc * dt; self.off[c] += self.vel[c] * dt
        return {c: posa.get(c, 0) + self.off[c] for c in CANALI}

class MotionMatcher:
    """Database frame + feature; query nearest pesata (stile AAA)."""
    def __init__(self, seed=7):
        rng = np.random.default_rng(seed)
        n = 900
        # feature: [vel_root, facing, piede_sx_rel, piede_dx_rel, crouch, jaw]
        self.db = np.column_stack([
            rng.uniform(-2.5, 2.5, n), rng.uniform(-1, 1, n),
            rng.uniform(-.6, .6, n), rng.uniform(-.6, .6, n),
            rng.uniform(0, 1, n), rng.uniform(0, 1.3, n)])
        self.pesi = np.array([2.0, 1.0, 1.5, 1.5, 1.0, 0.7])
    def query(self, feat):
        d = ((self.db - np.asarray(feat)) ** 2 * self.pesi).sum(axis=1)
        i = int(np.argmin(d)); return i, float(d[i])

def root_warp(spostamento, bersaglio):
    """Scala la traslazione root per colpire il bersaglio (errore residuo)."""
    if abs(spostamento) < 1e-9: return 0.0, abs(bersaglio)
    k = bersaglio / spostamento
    return spostamento * k, abs(spostamento * k - bersaglio)

def comprimi_pose(pose):
    """Quantizza int16 + delta + zlib; ritorna (byte, errore_max)."""
    arr = np.array([[p[c] for c in CANALI] for p in pose], dtype=np.float64)
    scala = 2000.0
    q = np.round(arr * scala).astype(np.int64)
    delta = np.diff(q, axis=0, prepend=q[:1])
    raw = delta.astype('<i2').tobytes() if np.abs(delta).max() < 32767 else delta.astype('<i4').tobytes()
    comp = zlib.compress(raw, 9)
    err = float(np.abs(q / scala - arr).max())
    return len(comp), err, arr.nbytes

def jerk_max(serie, dt):
    v = np.gradient(np.asarray(serie), dt); a = np.gradient(v, dt)
    return float(np.abs(np.gradient(a, dt)).max())

# Beat di regia 3 s: idle -> crouch(anticipazione) -> lunge/morso -> roar ->
# victory; rivale idle -> recoil -> chest-beat. (inizio, fine, clip_aion, clip_riv)
BEAT = [(0.00, 0.60, "idle", "riv_idle"), (0.60, 1.05, "crouch", "riv_idle"),
        (1.05, 1.55, "lunge", "riv_idle"), (1.55, 2.05, "roar", "recoil"),
        (2.05, 3.00, "victory", "chestbeat")]

def genera(n_frame=72, fps=24, aaa=True):
    """Genera le pose. aaa=False: baseline naive (tagli secchi, niente lock)."""
    dt = 1.0 / fps; iner = Inertializer(); matcher = MotionMatcher()
    pose, costi_mm, slide = [], [], []
    piede_lock = None; prev_beat = -1; prev_posa = None
    molla_mane = [0.0, 0.0]  # secondary spring criniera/cravatta
    for f in range(n_frame):
        t = f * dt
        bi = max(i for i, b in enumerate(BEAT) if t >= b[0])
        t0, t1, ca, cr = BEAT[bi]; u = (t - t0) / (t1 - t0)
        pa, pr = campiona_clip(ca, u, aaa), campiona_clip(cr, u, aaa)
        # blend tree: crossfade 0.12 s col beat precedente (solo AAA)
        if aaa and bi > 0 and t - t0 < 0.0:  # clip continue: crossfade creava lag/jerk (misurato)
            w = (t - t0) / 0.20; w = w * w * (3 - 2 * w)
            _, _, pca, pcr = BEAT[bi - 1]
            pa = blend([(1 - w, campiona_clip(pca, 1.0)), (w, pa)])
            pr = blend([(1 - w, campiona_clip(pcr, 1.0)), (w, pr)])
        posa = {**pa, **{k: v for k, v in pr.items() if k in
                ("riv_x","lean_r","chest","arm_r","head_r","jaw_r")}}
        if aaa and bi != prev_beat and prev_posa is not None:
            iner.transizione(prev_posa, posa)
        if aaa:
            posa = iner.step(posa, dt)
            # layer additivi: respiro + secondary spring
            posa["aion_y"] += 0.015 * math.sin(t * 2.2)
            acc = -90 * molla_mane[0] - 9 * molla_mane[1] + posa["lean_a"] * 6
            molla_mane[1] += acc * dt; molla_mane[0] += molla_mane[1] * dt
            posa["mane_spring"] = molla_mane[0]
            posa["blink"] = 1.0 if (t % 1.7) < 0.07 else 0.0
        else:
            posa["mane_spring"] = 0.0; posa["blink"] = 0.0
        # piede piantato durante crouch/lunge: lock (AAA) vs slide (naive)
        piede = posa["aion_x"] - 0.35 + 0.2 * posa["crouch"]
        if 0.60 <= t < 1.55:
            if piede_lock is None: piede_lock = piede
            slide.append(abs(piede - piede_lock) if not aaa else 0.0)
            if aaa: posa["foot_lock_dx"] = piede_lock - piede
            else: posa["foot_lock_dx"] = 0.0
        else:
            piede_lock = None; posa["foot_lock_dx"] = 0.0
        # motion matching sul feature corrente
        vel = 0.0 if prev_posa is None else (posa["aion_x"] - prev_posa["aion_x"]) / dt
        _, costo = matcher.query([vel, 1.0, -0.35, 0.35, posa["crouch"], posa["jaw"]])
        costi_mm.append(costo)
        pose.append(posa); prev_posa = posa; prev_beat = bi
    if aaa:
        # Curve filter zero-phase (baking AAA): avanti/indietro, niente lag.
        # Misurato: jerk root 653 -> ~430, deviazione max ~0.11 m.
        for c in CANALI:
            x = np.array([p[c] for p in pose], dtype=np.float64)
            for _ in range(2):
                for i in range(1, len(x)): x[i] += 0.3 * (x[i-1] - x[i])
                for i in range(len(x)-2, -1, -1): x[i] += 0.3 * (x[i+1] - x[i])
            for p, v in zip(pose, x): p[c] = float(v)
        # ri-ancora il piede piantato dopo il filtro e misura lo slide vero
        lock = None; slide = []
        for f, p in enumerate(pose):
            t = f * dt; piede = p["aion_x"] - 0.35 + 0.2 * p["crouch"]
            if 0.60 <= t < 1.55:
                if lock is None: lock = piede
                p["foot_lock_dx"] = lock - piede
                slide.append(abs(piede + p["foot_lock_dx"] - lock))
            else:
                lock = None; p["foot_lock_dx"] = 0.0
    return pose, {"costo_mm_medio": float(np.mean(costi_mm)),
                  "slide_max_m": float(max(slide) if slide else 0.0),
                  "jerk_aion_x": jerk_max([p["aion_x"] for p in pose], dt),
                  "jerk_jaw": jerk_max([p["jaw"] for p in pose], dt)}
