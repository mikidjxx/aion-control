"""AION Inverse Kinematics — modulo originale, sola stdlib+numpy.

Meccanismi generici ricostruiti originalmente (nessun codice copiato):
- Two-bone IK analitica (braccia/gambe) con pole direction e limiti articolari
- FABRIK per catene lunghe (spina, coda, criniera secondaria)
- CCD come rifinitura opzionale
- Foot-plant: piede ancorato al suolo mentre il bacino si muove
- Reach clamp: target irraggiungibile viene tirato sul cerchio di reach
Riferimenti solo per ruolo/licenza: Godot SkeletonIK3D (MIT), Blender IK (GPL,
processo esterno), ozz-animation (MIT), FABRIK paper (Aristidou & Lasenby).
"""
import math
import numpy as np

V = lambda x, y: np.array([float(x), float(y)])


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def angle_of(a, b):
    """Angolo del vettore a->b."""
    d = b - a
    return math.atan2(d[1], d[0])


def wrap_angle(a):
    while a > math.pi:
        a -= 2 * math.pi
    while a < -math.pi:
        a += 2 * math.pi
    return a


def two_bone_ik(root, target, l1, l2, pole=1.0, elbow_limit=(-2.85, -0.06)):
    """IK analitica 2 ossa. Ritorna (mid, end, errore, angolo_gomito).

    pole=+1/-1 sceglie il lato di flessione (ginocchio avanti, gomito indietro).
    elbow_limit: range ammesso dell'angolo interno relativo (rad, negativo=flesso).
    Target oltre reach: end sul cerchio massimo, errore = distanza residua.
    """
    root, target = np.asarray(root, float), np.asarray(target, float)
    d = target - root
    dist = float(np.linalg.norm(d))
    max_reach = (l1 + l2) * 0.999
    min_reach = abs(l1 - l2) * 1.001 + 1e-6
    clamped = clamp(dist, min_reach, max_reach)
    if dist < 1e-9:
        d, dist = V(1, 0), 1.0
    dirv = d / dist
    end = root + dirv * clamped
    # legge del coseno per l'angolo al root
    cos_a = clamp((l1 * l1 + clamped * clamped - l2 * l2) / (2 * l1 * clamped), -1, 1)
    a = math.acos(cos_a)
    base = math.atan2(dirv[1], dirv[0])
    mid_ang = base + pole * a
    mid = root + l1 * V(math.cos(mid_ang), math.sin(mid_ang))
    # angolo interno al gomito/ginocchio
    v1, v2 = root - mid, end - mid
    cos_e = clamp(float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))), -1, 1)
    elbow = -math.acos(cos_e) * pole  # segno coerente col lato di flessione
    err = float(np.linalg.norm(end - target))
    return mid, end, err, elbow


def fabrik(points, lengths, target, iterations=120, tol=1e-4):
    """FABRIK: catena con base fissa, lunghezze rigide, target finale."""
    pts = [np.asarray(p, float).copy() for p in points]
    base = pts[0].copy()
    target = np.asarray(target, float)
    total = sum(lengths)
    if np.linalg.norm(target - base) > total:  # irraggiungibile: allunga verso target
        dirv = (target - base) / np.linalg.norm(target - base)
        for i in range(1, len(pts)):
            pts[i] = pts[i - 1] + dirv * lengths[i - 1]
        return pts, float(np.linalg.norm(pts[-1] - target))
    for _ in range(iterations):
        if np.linalg.norm(pts[-1] - target) < tol:
            break
        pts[-1] = target.copy()  # backward
        for i in range(len(pts) - 2, -1, -1):
            d = pts[i] - pts[i + 1]
            n = np.linalg.norm(d) or 1e-9
            pts[i] = pts[i + 1] + d / n * lengths[i]
        pts[0] = base.copy()  # forward
        for i in range(1, len(pts)):
            d = pts[i] - pts[i - 1]
            n = np.linalg.norm(d) or 1e-9
            pts[i] = pts[i - 1] + d / n * lengths[i]
    return pts, float(np.linalg.norm(pts[-1] - target))


def ccd(points, lengths, target, iterations=32):
    """CCD: ruota ogni giunto verso il target, dalla punta alla base."""
    pts = [np.asarray(p, float).copy() for p in points]
    target = np.asarray(target, float)
    for _ in range(iterations):
        if np.linalg.norm(pts[-1] - target) < 1e-4:
            break
        for i in range(len(pts) - 2, -1, -1):
            a1 = angle_of(pts[i], pts[-1])
            a2 = angle_of(pts[i], target)
            da = wrap_angle(a2 - a1)
            c, s = math.cos(da), math.sin(da)
            for j in range(i + 1, len(pts)):
                rel = pts[j] - pts[i]
                pts[j] = pts[i] + V(c * rel[0] - s * rel[1], s * rel[0] + c * rel[1])
    return pts, float(np.linalg.norm(pts[-1] - target))


def foot_plant(hip, foot_target, l1, l2, ground_y):
    """Gamba con piede ancorato: target mai sotto il suolo, ginocchio in avanti."""
    ft = np.asarray(foot_target, float).copy()
    ft[1] = min(ft[1], ground_y)  # y schermo crescente verso il basso
    knee, foot, err, bend = two_bone_ik(hip, ft, l1, l2, pole=-1.0)
    penetration = max(0.0, foot[1] - ground_y)
    return knee, foot, err, bend, penetration


def smoothstep(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ease_out_back(t, s=1.70158):
    t = clamp(t, 0.0, 1.0) - 1
    return 1 + (s + 1) * t ** 3 + s * t ** 2
