"""AION - Angolazioni / riprese / inquadrature / scenari / prospettive.
Modulo originale stdlib+numpy. Nessun codice copiato.
Sistema camera: proiezione prospettica vera (1/Z), FOV, roll (dutch),
angoli low/high/top, tracking corsa, crane, regole di inquadratura
(soggetto %, margini >=24px, un movimento camera per shot).
"""
import math
from dataclasses import dataclass

@dataclass
class Camera:
    pos: tuple = (0.0, 3.0, -18.0)      # x, y(altezza), z
    target: tuple = (0.0, 2.0, 0.0)
    fov_deg: float = 50.0
    roll_deg: float = 0.0               # dutch angle

    def basis(self):
        if getattr(self, "_basis", None) is not None:
            return self._basis
        import numpy as np
        p = np.array(self.pos, float); t = np.array(self.target, float)
        fwd = t - p; fwd /= (np.linalg.norm(fwd) + 1e-9)
        up0 = np.array([0.0, 1.0, 0.0])
        right = np.cross(up0, fwd); right /= (np.linalg.norm(right) + 1e-9)
        up = np.cross(fwd, right)
        r = math.radians(self.roll_deg)
        right2 = right * math.cos(r) + up * math.sin(r)
        up2 = -right * math.sin(r) + up * math.cos(r)
        self._basis = (p, right2, up2, fwd)
        return self._basis

    def project(self, point, W, H):
        """Prospettiva vera: ritorna (x_px, y_px, scala_px_per_metro, depth)."""
        import numpy as np
        p, right, up, fwd = self.basis()
        d = np.array(point, float) - p
        z = float(np.dot(d, fwd))
        if z <= 0.1:
            return None
        focal = (H / 2.0) / math.tan(math.radians(self.fov_deg) / 2.0)
        x = W / 2.0 + focal * float(np.dot(d, right)) / z
        y = H / 2.0 - focal * float(np.dot(d, up)) / z
        return x, y, focal / z, z

@dataclass
class Shot:
    nome: str
    cam_a: Camera
    cam_b: Camera          # un solo movimento: a -> b
    soggetto: str
    scopo: str

def lerp_cam(a: Camera, b: Camera, t: float) -> Camera:
    lp = lambda u, v: tuple(u[i] + (v[i] - u[i]) * t for i in range(3))
    return Camera(lp(a.pos, b.pos), lp(a.target, b.target),
                  a.fov_deg + (b.fov_deg - a.fov_deg) * t,
                  a.roll_deg + (b.roll_deg - a.roll_deg) * t)

# Aion sx (-3.2, alto 2.6m), rivale dx (+3.4, alto 4.2m, scala 1.615)
SHOTS = [
    Shot("1-wide-establishing", Camera((0, 9, -24), (0, 1.5, 0), 55),
         Camera((0, 7, -20), (0, 1.8, 0), 55), "arena",
         "scenario intero: arena, fossato, vulcani, pubblico"),
    Shot("2-low-hero-aion", Camera((-5.5, 0.7, -8), (-3.2, 2.2, 0), 46),
         Camera((-4.6, 0.9, -6.5), (-3.2, 2.3, 0), 46), "aion",
         "angolazione bassa: Aion eroico, criniera contro cielo"),
    Shot("3-closeup-rivale", Camera((6.8, 3.6, -7), (3.4, 3.4, 0), 42),
         Camera((6.0, 3.4, -5.8), (3.4, 3.5, 0), 42), "rivale",
         "primo piano rivale: occhio rosso leggibile"),
    Shot("4-dutch-tracking-corsa", Camera((-7, 2.2, -15.5), (0, 1.8, 0), 58, -9),
         Camera((7, 2.6, -15.5), (0, 1.8, 0), 58, 7), "entrambi",
         "tracking laterale corsa + dutch: dinamismo, parallasse 1/Z"),
    Shot("5-high-top-prospettiva", Camera((0, 20, -13), (0, 0, 1), 50),
         Camera((0, 16, -16), (0, 0.5, 0), 50), "arena",
         "dall'alto: geometria arena, fossato, 1 megalodonte"),
    Shot("6-crane-pullback-finale", Camera((-2, 2.0, -9), (0, 2.2, 0), 48),
         Camera((3, 10, -25), (0, 1.6, 0), 54), "entrambi",
         "crane in salita + pullback: chiusura epica scenario"),
]

def framing(cam: Camera, W, H):
    """Metriche inquadratura: altezza soggetto % frame, margini px."""
    out = {}
    for nome, x, h in (("aion", -3.2, 2.6), ("rivale", 3.4, 4.2)):
        base = cam.project((x, 0, 0), W, H)
        top = cam.project((x, h, 0), W, H)
        if base and top:
            out[nome] = {
                "altezza_pct": round(abs(base[1] - top[1]) / H * 100, 1),
                "centro_x_pct": round(base[0] / W * 100, 1),
                "margine_sx_px": round(base[0] - 0.16 * abs(base[1] - top[1]), 1),
                "margine_dx_px": round(W - base[0] - 0.16 * abs(base[1] - top[1]), 1),
                "depth_m": round(base[3], 2),
            }
    return out
