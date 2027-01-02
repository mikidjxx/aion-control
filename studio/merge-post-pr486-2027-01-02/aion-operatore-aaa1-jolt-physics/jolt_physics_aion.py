"""AION rigid-body layer inspired by Jolt Physics mechanisms.

Original implementation (no Jolt code copied): spatial-hash broadphase,
impulse narrowphase with friction/restitution, fixed substeps (CCD-lite),
sleeping, collision layers and a capsule character ground clamp.
Jolt Physics itself is MIT-licensed; this module only recreates generic
mechanisms for AION's cartoon pipeline.
"""
from __future__ import annotations
import hashlib, math
from dataclasses import dataclass, field

@dataclass
class Body:
    x: float; y: float; vx: float; vy: float; r: float
    mass: float = 1.0; restitution: float = 0.45; friction: float = 0.55
    angle: float = 0.0; omega: float = 0.0; layer: int = 1
    sleeping: bool = False; sleep_timer: float = 0.0
    @property
    def inv_mass(self): return 0.0 if self.sleeping else 1.0 / self.mass
    @property
    def speed(self): return math.hypot(self.vx, self.vy)

@dataclass
class World:
    gravity: float = -9.81
    ground_y: float = 0.0
    min_x: float = -6.2
    max_x: float = 6.2
    cell: float = 0.55
    bodies: list = field(default_factory=list)
    collisions: int = 0
    candidate_pairs: int = 0
    naive_pairs: int = 0
    max_penetration: float = 0.0

    def broadphase(self):
        grid = {}
        for i, b in enumerate(self.bodies):
            key = (int(math.floor(b.x / self.cell)), int(math.floor(b.y / self.cell)))
            grid.setdefault(key, []).append(i)
        pairs = set()
        for (cx, cy), idxs in grid.items():
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for i in idxs:
                        for j in grid.get((cx + dx, cy + dy), []):
                            if i < j and (self.bodies[i].layer & self.bodies[j].layer):
                                pairs.add((i, j))
        self.candidate_pairs += len(pairs)
        n = len(self.bodies)
        self.naive_pairs += n * (n - 1) // 2
        return pairs

    def _collide_pair(self, a: Body, b: Body):
        dx, dy = b.x - a.x, b.y - a.y
        dist = math.hypot(dx, dy)
        min_dist = a.r + b.r
        if dist >= min_dist or dist == 0:
            return
        nx, ny = dx / dist, dy / dist
        pen = min_dist - dist
        self.max_penetration = max(self.max_penetration, pen)
        ima, imb = a.inv_mass, b.inv_mass
        total = ima + imb
        if total == 0:
            return
        # positional correction (split by inverse mass)
        corr = pen / total * 0.85
        a.x -= nx * corr * ima; a.y -= ny * corr * ima
        b.x += nx * corr * imb; b.y += ny * corr * imb
        rvx, rvy = b.vx - a.vx, b.vy - a.vy
        vn = rvx * nx + rvy * ny
        if vn < 0:
            e = min(a.restitution, b.restitution)
            jimp = -(1 + e) * vn / total
            a.vx -= jimp * nx * ima; a.vy -= jimp * ny * ima
            b.vx += jimp * nx * imb; b.vy += jimp * ny * imb
            # Coulomb-ish friction along tangent
            tx, ty = -ny, nx
            vt = rvx * tx + rvy * ty
            mu = math.sqrt(a.friction * b.friction)
            jt = max(-mu * abs(jimp), min(mu * abs(jimp), -vt / total))
            a.vx -= jt * tx * ima; a.vy -= jt * ty * ima
            b.vx += jt * tx * imb; b.vy += jt * ty * imb
            a.omega += jt * 0.6; b.omega -= jt * 0.6
            a.sleeping = b.sleeping = False
            self.collisions += 1

    def step(self, dt: float, substeps: int = 8):
        h = dt / substeps
        for _ in range(substeps):
            for b in self.bodies:
                if b.sleeping:
                    continue
                b.vy += self.gravity * h
                b.vx *= (1 - 0.08 * h); b.vy *= (1 - 0.02 * h)
                b.x += b.vx * h; b.y += b.vy * h
                b.angle += b.omega * h
                # ground + walls (static arena)
                if b.y < self.ground_y + b.r:
                    pen = self.ground_y + b.r - b.y
                    self.max_penetration = max(self.max_penetration, pen)
                    b.y = self.ground_y + b.r
                    if b.vy < 0:
                        b.vy = -b.vy * b.restitution
                        if abs(b.vy) < 0.35: b.vy = 0.0
                        b.vx *= (1 - b.friction * 0.55)
                        b.omega = b.vx / max(b.r, 0.05) * 0.7
                        if pen > 0.004: self.collisions += 1
                if b.x < self.min_x + b.r:
                    b.x = self.min_x + b.r; b.vx = abs(b.vx) * b.restitution
                if b.x > self.max_x - b.r:
                    b.x = self.max_x - b.r; b.vx = -abs(b.vx) * b.restitution
            for i, j in self.broadphase():
                self._collide_pair(self.bodies[i], self.bodies[j])
            for b in self.bodies:  # pair correction must never push under floor
                if b.y < self.ground_y + b.r:
                    b.y = self.ground_y + b.r
                    if b.vy < 0: b.vy = 0.0
            for b in self.bodies:
                if b.speed < 0.06 and b.y <= self.ground_y + b.r + 0.01:
                    b.sleep_timer += h
                    if b.sleep_timer > 0.35:
                        b.sleeping = True; b.vx = b.vy = b.omega = 0.0
                else:
                    b.sleep_timer = 0.0

    def state_hash(self):
        raw = ";".join(f"{b.x:.5f},{b.y:.5f},{b.vx:.4f},{b.vy:.4f}" for b in self.bodies)
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

def capsule_ground_clamp(y: float, half_height: float, ground_y: float = 0.0):
    """Character controller: feet never penetrate the platform."""
    return max(y, ground_y + half_height)
