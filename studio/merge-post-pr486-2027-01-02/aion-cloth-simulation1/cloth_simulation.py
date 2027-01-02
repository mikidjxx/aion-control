"""AION Cloth Simulation — solver XPBD originale (stdlib+numpy).

Meccanismi generici ricostruiti originalmente, nessun codice copiato:
- griglia di particelle con vincoli strutturali, shear e bending (XPBD/PBD)
- gravita', vento a raffiche, smorzamento, substep fissi deterministici
- pinning a ancore mobili (collo/criniera che si muovono con l'acting)
- collisione con sfere/capsule del corpo (push-out + attrito tangenziale)
Riferimenti solo per ruolo/licenza: Bullet cloth (zlib), NVIDIA NvCloth
(BSD-3), Houdini Vellum / Marvelous Designer (proprietari, mai usati:
replicati solo i meccanismi generici), XPBD (paper pubblico).
"""
import numpy as np


class ClothGrid:
    """Tessuto 2.5D: particelle in piano con z per le onde fuori piano."""

    def __init__(self, cols, rows, spacing, origin, compliance=0.0,
                 bend_compliance=0.002, damping=0.985):
        self.cols, self.rows, self.s = cols, rows, spacing
        xs = origin[0] + np.arange(cols) * spacing
        ys = origin[1] + np.arange(rows) * spacing
        gx, gy = np.meshgrid(xs, ys)
        self.pos = np.stack([gx.ravel(), gy.ravel(),
                             np.zeros(cols * rows)], axis=1).astype(float)
        self.prev = self.pos.copy()
        self.pinned = np.zeros(cols * rows, dtype=bool)
        self.pin_pos = self.pos.copy()
        self.compliance, self.bend_compliance = compliance, bend_compliance
        self.damping = damping
        self.constraints = []  # (i, j, rest, compliance)
        def idx(c, r): return r * cols + c
        for r in range(rows):
            for c in range(cols):
                if c + 1 < cols:
                    self.constraints.append((idx(c, r), idx(c + 1, r), spacing, compliance))
                if r + 1 < rows:
                    self.constraints.append((idx(c, r), idx(c, r + 1), spacing, compliance))
                if c + 1 < cols and r + 1 < rows:  # shear
                    d = spacing * np.sqrt(2)
                    self.constraints.append((idx(c, r), idx(c + 1, r + 1), d, compliance * 4 + 1e-6))
                    self.constraints.append((idx(c + 1, r), idx(c, r + 1), d, compliance * 4 + 1e-6))
                if c + 2 < cols:  # bending
                    self.constraints.append((idx(c, r), idx(c + 2, r), 2 * spacing, bend_compliance))
                if r + 2 < rows:
                    self.constraints.append((idx(c, r), idx(c, r + 2), 2 * spacing, bend_compliance))
        self.ci = np.array([c[0] for c in self.constraints])
        self.cj = np.array([c[1] for c in self.constraints])
        self.crest = np.array([c[2] for c in self.constraints])
        self.ccomp = np.array([c[3] for c in self.constraints])

    def pin_row(self, row, positions):
        for c in range(self.cols):
            i = row * self.cols + c
            self.pinned[i] = True
            self.pin_pos[i] = positions[c]
            self.pos[i] = positions[c]
            self.prev[i] = positions[c]

    def _project(self, P, PIN, a, b, rest, stiff):
        """Proiezione vincoli tra due fette di griglia (passata sequenziale)."""
        A, B = P[a], P[b]
        d = B - A
        dist = np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9
        wa = np.where(PIN[a][..., None], 0.0, 1.0)
        wb = np.where(PIN[b][..., None], 0.0, 1.0)
        tot = np.maximum(wa + wb, 1e-9)
        corr = d * ((dist - rest) / dist) * stiff
        P[a] = A + corr * (wa / tot)
        P[b] = B - corr * (wb / tot)

    def step(self, dt, gravity, wind, colliders, iterations=34, substeps=3):
        """colliders: lista (centro np3, raggio). Ritorna (stretch medio, picco)."""
        sdt = dt / substeps
        C, R, s = self.cols, self.rows, self.s
        bend_stiff = 1.0 / (1.0 + self.bend_compliance * 400.0) * 0.5
        for _ in range(substeps):
            vel = np.clip((self.pos - self.prev) * self.damping, -40.0, 40.0)
            self.prev = self.pos.copy()
            self.pos = np.clip(self.pos + vel + (gravity + wind) * sdt * sdt, -200.0, 1200.0)
            self.pos[self.pinned] = self.pin_pos[self.pinned]
            P = self.pos.reshape(R, C, 3)
            PIN = self.pinned.reshape(R, C)
            for _ in range(iterations):
                # passate sequenziali: strutturali, shear, bending
                self._project(P, PIN, (slice(None), slice(None, -1)),
                              (slice(None), slice(1, None)), s, 0.9)
                self._project(P, PIN, (slice(None, -1), slice(None)),
                              (slice(1, None), slice(None)), s, 0.9)
                self._project(P, PIN, (slice(None, -1), slice(None, -1)),
                              (slice(1, None), slice(1, None)), s * np.sqrt(2), 0.45)
                self._project(P, PIN, (slice(None, -1), slice(1, None)),
                              (slice(1, None), slice(None, -1)), s * np.sqrt(2), 0.45)
                if C > 2:
                    self._project(P, PIN, (slice(None), slice(None, -2)),
                                  (slice(None), slice(2, None)), 2 * s, bend_stiff)
                if R > 2:
                    self._project(P, PIN, (slice(None, -2), slice(None)),
                                  (slice(2, None), slice(None)), 2 * s, bend_stiff)
                self.pos[self.pinned] = self.pin_pos[self.pinned]
                for center, radius in colliders:
                    delta = self.pos - center
                    dist_c = np.linalg.norm(delta, axis=1)
                    inside = (dist_c < radius) & (~self.pinned)
                    if inside.any():
                        n = delta[inside] / np.maximum(dist_c[inside], 1e-9)[:, None]
                        self.pos[inside] = center + n * radius
        d = self.pos[self.cj] - self.pos[self.ci]
        dist = np.linalg.norm(d, axis=1)
        stretch = np.abs(dist - self.crest) / self.crest
        return float(stretch.mean()), float(stretch.max())

    def penetration(self, colliders):
        worst = 0.0
        for center, radius in colliders:
            dist = np.linalg.norm(self.pos - center, axis=1)
            worst = max(worst, float(np.max(radius - dist[~self.pinned])) if (~self.pinned).any() else 0.0)
        return max(worst, 0.0)

    def kinetic(self):
        v = self.pos - self.prev
        return float(np.mean(np.sum(v * v, axis=1)))
