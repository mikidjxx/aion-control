"""AION Cloth Simulation 2 — XPBD/PBD cloth originale, numpy vettorizzato.

Meccanismi generici ricostruiti originalmente (nessun codice copiato):
- griglia particelle con vincoli strutturali, shear e bending (logica cloth
  di Blender/Houdini Vellum/Marvelous Designer, solo ruolo di riferimento)
- integrazione Verlet + substep + proiezione vincoli Jacobi vettorizzata
- vento per-faccia (normale x direzione), gravita', damping, turbolenza
- pin animati (cravatta/coat-tail seguono il corpo), collisione sfere
- metriche: stretch max/medio strutturale, penetrazione, area, tip

Uso motore: cravatta oro e code dello smoking di Aion, gonnellino pelo
del rivale, stendardi arena. Stesso solver agganciabile ai bone secondari
dei GLB v004 in Godot/Blender (pin = bone, sfere = capsule corpo).
"""
import numpy as np


class ClothGrid:
    def __init__(self, cols, rows, origin, spacing, pin_row=True,
                 stiffness=1.0, shear=0.9, bend=0.35, damping=0.985):
        self.cols, self.rows = cols, rows
        ox, oy = origin
        sx, sy = spacing
        pos = np.zeros((rows, cols, 3))
        for r in range(rows):
            for c in range(cols):
                pos[r, c] = (ox + c * sx, oy + r * sy, 0.0)
        self.pos = pos
        self.prev = pos.copy()
        self.rest = pos.copy()
        self.inv_mass = np.ones((rows, cols))
        if pin_row:
            self.inv_mass[0, :] = 0.0
        self.pins = {}
        self.damping = damping
        cons = []
        def idx(r, c): return r * cols + c
        def add(a, b, k):
            d = np.linalg.norm(self.rest.flat[a*3:a*3+3] - self.rest.flat[b*3:b*3+3])
            cons.append((a, b, float(d), k))
        for r in range(rows):
            for c in range(cols):
                if c + 1 < cols: add(idx(r, c), idx(r, c + 1), stiffness)
                if r + 1 < rows: add(idx(r, c), idx(r + 1, c), stiffness)
                if r + 1 < rows and c + 1 < cols:
                    add(idx(r, c), idx(r + 1, c + 1), shear)
                    add(idx(r, c + 1), idx(r + 1, c), shear)
                if c + 2 < cols: add(idx(r, c), idx(r, c + 2), bend)
                if r + 2 < rows: add(idx(r, c), idx(r + 2, c), bend)
        self.ca = np.array([c[0] for c in cons])
        self.cb = np.array([c[1] for c in cons])
        self.crest = np.array([c[2] for c in cons])
        self.ck = np.array([c[3] for c in cons])
        self.structural = self.ck >= 0.99
        self.max_stretch = 0.0
        self.mean_stretch = 0.0
        self.max_penetration = 0.0

    def set_pin(self, r, c, xyz):
        self.pins[(r, c)] = np.array(xyz, dtype=float)
        self.inv_mass[r, c] = 0.0

    def _apply_pins(self):
        for (r, c), target in self.pins.items():
            self.pos[r, c] = target

    def step(self, dt, wind=(0.0, 0.0, 0.0), gravity=900.0,
             colliders=(), substeps=6, iterations=30, turbulence=0.0, t=0.0):
        wind = np.array(wind, dtype=float)
        wnorm = np.linalg.norm(wind)
        sdt = dt / substeps
        flat_w = self.inv_mass.ravel()
        wa, wb = flat_w[self.ca], flat_w[self.cb]
        wsum = wa + wb
        active = wsum > 0
        for _ in range(substeps):
            force = np.zeros_like(self.pos)
            force[..., 1] += gravity
            if wnorm > 0 and self.rows > 1 and self.cols > 1:
                p00 = self.pos[:-1, :-1]; p10 = self.pos[:-1, 1:]; p01 = self.pos[1:, :-1]
                n = np.cross(p10 - p00, p01 - p00)
                ln = np.linalg.norm(n, axis=2, keepdims=True)
                n = n / np.maximum(ln, 1e-9)
                f = (wind * (0.38 + np.abs(n @ wind) / wnorm * 0.55)[..., None]) * 0.25  # drag tangenziale + pressione normale
                force[:-1, :-1] += f; force[:-1, 1:] += f
                force[1:, :-1] += f; force[1:, 1:] += f
            if turbulence:
                yy, xx = np.mgrid[0:self.rows, 0:self.cols]
                force[..., 0] += turbulence * np.sin(t * 9.0 + yy * 0.9 + xx * 0.6)
                force[..., 2] += turbulence * 0.7 * np.cos(t * 7.0 + yy * 0.7)
            vel = (self.pos - self.prev) * self.damping
            self.prev = self.pos.copy()
            free = self.inv_mass > 0
            self.pos[free] += vel[free] + force[free] * (sdt * sdt)
            self._apply_pins()
            for (r, c), target in self.pins.items():
                self.prev[r, c] = target
            posf = self.pos.reshape(-1, 3)
            for _ in range(iterations):
                delta = posf[self.cb] - posf[self.ca]
                dist = np.maximum(np.linalg.norm(delta, axis=1), 1e-9)
                corr = delta * (((dist - self.crest) / dist) * self.ck)[:, None]
                corr[~active] = 0.0
                move = np.zeros_like(posf)
                np.add.at(move, self.ca, corr * (wa / np.maximum(wsum, 1e-9))[:, None])
                np.add.at(move, self.cb, -corr * (wb / np.maximum(wsum, 1e-9))[:, None])
                # Jacobi: media sulle connessioni per stabilita'
                counts = np.zeros(len(posf))
                np.add.at(counts, self.ca[active], 1)
                np.add.at(counts, self.cb[active], 1)
                posf += move / np.maximum(counts, 1)[:, None] * 2.2
                self._apply_pins()
            pen = 0.0
            for center, radius in colliders:
                center = np.array(center, dtype=float)
                if center.shape == (2,):
                    center = np.array([center[0], center[1], 0.0])
                d = self.pos - center
                dist = np.linalg.norm(d, axis=2)
                inside = (dist < radius) & (self.inv_mass > 0)
                if inside.any():
                    pen = max(pen, float((radius - dist[inside]).max()))
                    safe = np.maximum(dist, 1e-6)
                    self.pos[inside] = center + (d / safe[..., None] * radius)[inside]
            self.max_penetration = pen
        self._metrics()

    def _metrics(self):
        posf = self.pos.reshape(-1, 3)
        dist = np.linalg.norm(posf[self.cb] - posf[self.ca], axis=1)
        s = np.abs(dist - self.crest) / self.crest
        ss = s[self.structural]
        self.max_stretch = float(ss.max()) if len(ss) else 0.0
        self.mean_stretch = float(ss.mean()) if len(ss) else 0.0

    def tip(self):
        return self.pos[-1].mean(axis=0)

    def area(self):
        p00 = self.pos[:-1, :-1]; p10 = self.pos[:-1, 1:]
        p01 = self.pos[1:, :-1]; p11 = self.pos[1:, 1:]
        a1 = 0.5 * np.linalg.norm(np.cross(p10 - p00, p01 - p00), axis=2)
        a2 = 0.5 * np.linalg.norm(np.cross(p11 - p10, p11 - p01), axis=2)
        return float(a1.sum() + a2.sum())
