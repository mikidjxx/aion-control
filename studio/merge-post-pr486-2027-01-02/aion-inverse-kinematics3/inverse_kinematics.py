"""AION Inverse Kinematics — modulo originale, sola stdlib.

Meccanismi generici ricostruiti originalmente per il motore AION:
- IK analitica a due ossa in 3D con pole vector (braccia/gambe, gomito/ginocchio);
- FABRIK per catene lunghe (colonna, coda, criniera, dita) con limiti angolari;
- CCD come rifinitura locale;
- foot-plant: piede ancorato a terra senza penetrazione né scivolamento;
- look-at testa/occhi verso un bersaglio;
- grip: mano che raggiunge e segue un punto di presa.
Nessun codice/asset proprietario. Unita': metri, y verso l'alto.
"""
from __future__ import annotations
import math
from dataclasses import dataclass

Vec = tuple[float, float, float]

def vadd(a: Vec, b: Vec) -> Vec: return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
def vsub(a: Vec, b: Vec) -> Vec: return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def vmul(a: Vec, s: float) -> Vec: return (a[0]*s, a[1]*s, a[2]*s)
def vdot(a: Vec, b: Vec) -> float: return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def vcross(a: Vec, b: Vec) -> Vec:
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def vlen(a: Vec) -> float: return math.sqrt(vdot(a, a))
def vnorm(a: Vec) -> Vec:
    n = vlen(a)
    return (0.0, 0.0, 0.0) if n < 1e-12 else vmul(a, 1.0/n)
def vdist(a: Vec, b: Vec) -> float: return vlen(vsub(a, b))
def vlerp(a: Vec, b: Vec, t: float) -> Vec: return vadd(a, vmul(vsub(b, a), t))

@dataclass
class TwoBoneResult:
    root: Vec; mid: Vec; end: Vec
    bend_deg: float; reached: bool; error_m: float

def two_bone_ik(root: Vec, target: Vec, len_a: float, len_b: float,
                pole: Vec) -> TwoBoneResult:
    """IK analitica: mid (gomito/ginocchio) sul piano root-target-pole.

    Se il bersaglio e' fuori portata la catena si stende verso di lui
    (reached=False, error_m = distanza residua) invece di rompersi.
    """
    to_t = vsub(target, root)
    dist = vlen(to_t)
    max_reach = len_a + len_b
    min_reach = abs(len_a - len_b) + 1e-9
    clamped = min(max(dist, min_reach), max_reach - 1e-9)
    direction = vnorm(to_t) if dist > 1e-12 else (1.0, 0.0, 0.0)
    end = vadd(root, vmul(direction, clamped))
    # Legge dei coseni: distanza root->proiezione del mid sull'asse.
    x = (len_a**2 - len_b**2 + clamped**2) / (2.0 * clamped)
    h = math.sqrt(max(len_a**2 - x**2, 0.0))
    # Direzione di piega: componente del pole perpendicolare all'asse.
    pole_dir = vsub(vsub(pole, root), vmul(direction, vdot(vsub(pole, root), direction)))
    if vlen(pole_dir) < 1e-9:  # pole allineato: fallback stabile
        pole_dir = vcross(direction, (0.0, 1.0, 0.0))
        if vlen(pole_dir) < 1e-9:
            pole_dir = vcross(direction, (1.0, 0.0, 0.0))
    bend_dir = vnorm(pole_dir)
    mid = vadd(vadd(root, vmul(direction, x)), vmul(bend_dir, h))
    # Angolo interno al giunto medio (180 = arto dritto).
    cosang = max(-1.0, min(1.0, (len_a**2 + len_b**2 - clamped**2) / (2*len_a*len_b)))
    return TwoBoneResult(root, mid, end, math.degrees(math.acos(cosang)),
                         dist <= max_reach, max(0.0, dist - max_reach))

def _clamp_angle(prev_dir: Vec, new_dir: Vec, max_deg: float) -> Vec:
    """Limita la deviazione di new_dir da prev_dir a max_deg (limite giunto)."""
    cosang = max(-1.0, min(1.0, vdot(vnorm(prev_dir), vnorm(new_dir))))
    ang = math.degrees(math.acos(cosang))
    if ang <= max_deg or ang < 1e-9:
        return vnorm(new_dir)
    axis = vnorm(vcross(prev_dir, new_dir))
    if vlen(axis) < 1e-9:
        return vnorm(new_dir)
    theta = math.radians(max_deg)
    # Rotazione di Rodrigues di prev_dir attorno ad axis.
    p = vnorm(prev_dir)
    return vnorm(vadd(vadd(vmul(p, math.cos(theta)),
                           vmul(vcross(axis, p), math.sin(theta))),
                      vmul(axis, vdot(axis, p) * (1 - math.cos(theta)))))

@dataclass
class ChainResult:
    joints: list[Vec]; error_m: float; iterations: int; reached: bool

def fabrik(joints: list[Vec], target: Vec, max_bend_deg: float = 60.0,
           tolerance_m: float = 1e-4, max_iter: int = 32) -> ChainResult:
    """FABRIK con limiti angolari per giunto. Lunghezze ossa preservate."""
    pts = list(joints)
    lengths = [vdist(pts[i], pts[i+1]) for i in range(len(pts)-1)]
    total = sum(lengths)
    root = pts[0]
    if vdist(root, target) > total:  # fuori portata: stendi verso il bersaglio
        direction = vnorm(vsub(target, root))
        for i in range(1, len(pts)):
            pts[i] = vadd(pts[i-1], vmul(direction, lengths[i-1]))
        return ChainResult(pts, vdist(pts[-1], target), 0, False)
    for it in range(1, max_iter + 1):
        pts[-1] = target
        for i in range(len(pts) - 2, -1, -1):  # backward
            pts[i] = vadd(pts[i+1], vmul(vnorm(vsub(pts[i], pts[i+1])), lengths[i]))
        pts[0] = root
        for i in range(len(pts) - 1):  # forward con limite angolare
            direction = vnorm(vsub(pts[i+1], pts[i]))
            if i > 0:
                prev_dir = vnorm(vsub(pts[i], pts[i-1]))
                direction = _clamp_angle(prev_dir, direction, max_bend_deg)
            pts[i+1] = vadd(pts[i], vmul(direction, lengths[i]))
        err = vdist(pts[-1], target)
        if err <= tolerance_m:
            return ChainResult(pts, err, it, True)
    return ChainResult(pts, vdist(pts[-1], target), max_iter,
                       vdist(pts[-1], target) <= tolerance_m)

def ccd(joints: list[Vec], target: Vec, max_bend_deg: float = 60.0,
        tolerance_m: float = 1e-4, max_iter: int = 64) -> ChainResult:
    """Cyclic Coordinate Descent: rifinitura locale, root fisso."""
    pts = list(joints)
    lengths = [vdist(pts[i], pts[i+1]) for i in range(len(pts)-1)]
    for it in range(1, max_iter + 1):
        for i in range(len(pts) - 2, -1, -1):
            to_end = vsub(pts[-1], pts[i]); to_tgt = vsub(target, pts[i])
            if vlen(to_end) < 1e-12 or vlen(to_tgt) < 1e-12:
                continue
            axis = vnorm(vcross(to_end, to_tgt))
            if vlen(axis) < 1e-9:
                continue
            ang = math.acos(max(-1.0, min(1.0,
                vdot(vnorm(to_end), vnorm(to_tgt)))))
            cos_a, sin_a = math.cos(ang), math.sin(ang)
            for j in range(i + 1, len(pts)):
                p = vsub(pts[j], pts[i])
                rotated = vadd(vadd(vmul(p, cos_a),
                                    vmul(vcross(axis, p), sin_a)),
                               vmul(axis, vdot(axis, p) * (1 - cos_a)))
                pts[j] = vadd(pts[i], rotated)
        # Ripristina lunghezze esatte e limiti angolari in avanti.
        for i in range(len(pts) - 1):
            direction = vnorm(vsub(pts[i+1], pts[i]))
            if i > 0:
                prev_dir = vnorm(vsub(pts[i], pts[i-1]))
                direction = _clamp_angle(prev_dir, direction, max_bend_deg)
            pts[i+1] = vadd(pts[i], vmul(direction, lengths[i]))
        err = vdist(pts[-1], target)
        if err <= tolerance_m:
            return ChainResult(pts, err, it, True)
    return ChainResult(pts, vdist(pts[-1], target), max_iter,
                       vdist(pts[-1], target) <= tolerance_m)

@dataclass
class FootPlant:
    ankle: Vec; knee: Vec; penetration_m: float; slip_m: float

def foot_plant(hip: Vec, planted_foot: Vec, len_thigh: float, len_shin: float,
               pole: Vec, ground_y: float = 0.0,
               previous_foot: Vec | None = None) -> FootPlant:
    """Piede ancorato: mai sotto terra, mai scivolamento durante l'appoggio."""
    foot = (planted_foot[0], max(planted_foot[1], ground_y), planted_foot[2])
    res = two_bone_ik(hip, foot, len_thigh, len_shin, pole)
    slip = vdist(foot, previous_foot) if previous_foot else 0.0
    return FootPlant(res.end, res.mid, max(0.0, ground_y - res.end[1]), slip)

def look_at(head: Vec, target: Vec, max_yaw_deg: float = 70.0,
            max_pitch_deg: float = 45.0) -> tuple[float, float]:
    """Yaw/pitch testa verso bersaglio, limitati (niente collo da gufo)."""
    d = vnorm(vsub(target, head))
    yaw = math.degrees(math.atan2(d[0], d[2])) if abs(d[2]) > 1e-9 else 90.0
    pitch = math.degrees(math.asin(max(-1.0, min(1.0, d[1]))))
    return (max(-max_yaw_deg, min(max_yaw_deg, yaw)),
            max(-max_pitch_deg, min(max_pitch_deg, pitch)))

def grip_target(shoulder: Vec, grip_point: Vec, len_upper: float,
                len_forearm: float, pole: Vec) -> TwoBoneResult:
    """Mano che raggiunge un punto di presa (spalla rivale, oggetto, bordo)."""
    return two_bone_ik(shoulder, grip_point, len_upper, len_forearm, pole)
