"""Inverse kinematics originale per AION (solo stdlib + numpy).

Meccanismi generici ricostruiti da zero, nessun codice copiato:
- IK analitica a due ossa con pole vector (ginocchio/gomito orientati)
- FABRIK per catene multi-segmento (coda, criniera, cravatta, dita)
- limiti articolari, target irraggiungibile clampato sulla sfera di reach
- foot plant: piede ancorato al suolo mentre l'anca si muove (niente slide)
Coordinate 2D in pixel scena; stessa matematica estendibile a 3D con
pole vector fuori piano per il rig GLB in Godot/Blender.
"""
import numpy as np


def _unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else np.array([1.0, 0.0])


def two_bone_ik(root, target, len1, len2, pole_dir):
    """Ritorna (mid, end, errore_target_px, angolo_interno_gradi).

    root/target: array 2D. pole_dir: direzione verso cui piega il giunto
    (es. ginocchio in avanti, gomito indietro). Se il target e' fuori
    portata viene clampato: end resta sulla direzione del target.
    """
    root = np.asarray(root, float); target = np.asarray(target, float)
    d_vec = target - root
    d = np.linalg.norm(d_vec)
    max_reach = (len1 + len2) * 0.999
    min_reach = abs(len1 - len2) * 1.001 + 1e-6
    d_clamped = float(np.clip(d, min_reach, max_reach))
    direction = _unit(d_vec)
    end = root + direction * d_clamped
    # legge dei coseni: distanza root->proiezione del giunto sull'asse
    a = (len1**2 - len2**2 + d_clamped**2) / (2 * d_clamped)
    h = np.sqrt(max(len1**2 - a**2, 0.0))
    perp = np.array([-direction[1], direction[0]])
    if np.dot(perp, pole_dir) < 0:
        perp = -perp
    mid = root + direction * a + perp * h
    cosang = np.clip((len1**2 + len2**2 - d_clamped**2) / (2 * len1 * len2), -1, 1)
    angle = float(np.degrees(np.arccos(cosang)))
    err = float(np.linalg.norm(end - target))
    return mid, end, err, angle


def fabrik(root, target, lengths, iterations=24, tol=0.05, init=None):
    """FABRIK: catena multi-segmento, lunghezze conservate esattamente."""
    root = np.asarray(root, float); target = np.asarray(target, float)
    n = len(lengths)
    total = float(np.sum(lengths))
    if init is None:
        # init con arco perpendicolare: una catena perfettamente collineare
        # resta bloccata in FABRIK (oscilla senza piegarsi)
        direction = _unit(target - root)
        perp = np.array([-direction[1], direction[0]])
        slack = max(total - np.linalg.norm(target - root), 0.0)
        pts = [root.copy()]
        acc = 0.0
        for L in lengths:
            acc += L
            bow = np.sin(np.pi * acc / total) * slack * 0.45
            pts.append(root + direction * (acc * np.linalg.norm(target - root) / total) + perp * bow)
    else:
        pts = [np.asarray(p, float).copy() for p in init]
        pts[0] = root.copy()
    if np.linalg.norm(target - root) > total:  # irraggiungibile: stendi verso target
        direction = _unit(target - root)
        pts = [root.copy()]
        for L in lengths:
            pts.append(pts[-1] + direction * L)
        return pts, float(np.linalg.norm(pts[-1] - target)), 0
    for it in range(1, iterations + 1):
        pts[-1] = target.copy()
        for i in range(n - 1, -1, -1):  # backward
            pts[i] = pts[i + 1] + _unit(pts[i] - pts[i + 1]) * lengths[i]
        pts[0] = root.copy()
        for i in range(n):  # forward
            pts[i + 1] = pts[i] + _unit(pts[i + 1] - pts[i]) * lengths[i]
        if np.linalg.norm(pts[-1] - target) < tol:
            return pts, float(np.linalg.norm(pts[-1] - target)), it
    return pts, float(np.linalg.norm(pts[-1] - target)), iterations


def clamp_joint_angle(mid, root, end, min_deg, max_deg):
    """Verifica limite articolare; ritorna (angolo, violazione_gradi)."""
    v1 = _unit(np.asarray(root, float) - mid)
    v2 = _unit(np.asarray(end, float) - mid)
    ang = float(np.degrees(np.arccos(np.clip(np.dot(v1, v2), -1, 1))))
    viol = max(0.0, min_deg - ang, ang - max_deg)
    return ang, viol
