"""AION Particelle2 - motore particellare originale CPU (numpy), zero GPU.

Meccanismi generici da VFX moderno (Niagara / Houdini POP / VFX Graph)
ricostruiti da zero per AION, nessun codice o asset proprietario:
- pool SoA a capacita fissa con compattazione, niente allocazioni per frame
- emettitori continui (rate con accumulatore frazionario) e burst
- forze per tipo: gravita, buoyancy (braci salgono), drag esponenziale,
  vento, turbolenza curl-like analitica, vortice aura, impulso shockwave
- collisione pavimento arena con rimbalzo + attrito
- curve vita: dimensione, alpha, rampa colore blackbody (bianco->rosso->fumo)
- profondita z: scala/alpha per strato (parallasse), sprite morbidi
  precalcolati, streak di moto per le scintille, blending additivo / normale
- zone di esclusione volti: le particelle non coprono l'acting
Deterministico con seed. Licenze: numpy BSD, Pillow HPND, FFmpeg LGPL/GPL.
"""
import numpy as np

BRACE, SCINTILLA, LAVA, FUMO, AURA, ANELLO = range(6)
NOMI = ["brace", "scintilla", "lava", "fumo", "aura", "anello"]

# fisica per tipo: gravita px/s^2 (negativa = buoyancy), drag 1/s, turbolenza
GRAV = np.array([-55.0, 620.0, 780.0, -38.0, 0.0, 60.0])
DRAG = np.array([0.55, 0.85, 0.25, 0.9, 0.35, 1.6])
TURB = np.array([46.0, 12.0, 6.0, 30.0, 20.0, 8.0])

# rampe colore per tipo: stop (frazione vita, RGB 0..255)
RAMPE = {
    BRACE: [(0, (255, 214, 130)), (0.45, (255, 122, 26)), (1, (120, 22, 8))],
    SCINTILLA: [(0, (255, 250, 220)), (0.35, (255, 190, 60)), (1, (255, 70, 10))],
    LAVA: [(0, (255, 236, 170)), (0.5, (255, 110, 18)), (1, (150, 26, 6))],
    FUMO: [(0, (96, 84, 110)), (1, (52, 46, 68))],
    AURA: [(0, (255, 232, 150)), (0.6, (255, 196, 40)), (1, (200, 120, 10))],
    ANELLO: [(0, (255, 244, 190)), (1, (255, 170, 30))],
}


def _rampa(tipo, frac):
    stops = RAMPE[tipo]
    for i in range(len(stops) - 1):
        f0, c0 = stops[i]
        f1, c1 = stops[i + 1]
        if frac <= f1 or i == len(stops) - 2:
            k = 0.0 if f1 == f0 else np.clip((frac - f0) / (f1 - f0), 0, 1)
            return tuple(c0[j] + (c1[j] - c0[j]) * k for j in range(3))
    return stops[-1][1]


class ParticleSystem:
    def __init__(self, capacity=9000, seed=20270102, floor_y=845.0,
                 vortex_center=(140.0, 620.0)):
        self.cap = capacity
        self.rng = np.random.default_rng(seed)
        self.floor_y = floor_y
        self.vortex = np.array(vortex_center, dtype=np.float64)
        self.pos = np.zeros((capacity, 2))
        self.prev = np.zeros((capacity, 2))
        self.vel = np.zeros((capacity, 2))
        self.age = np.zeros(capacity)
        self.ttl = np.ones(capacity)
        self.size = np.ones(capacity)
        self.z = np.zeros(capacity)          # -1 fondo .. +1 primo piano
        self.tipo = np.zeros(capacity, dtype=np.int64)
        self.phase = np.zeros(capacity)
        self.n = 0
        self.spawned_total = 0
        self._acc = {}
        self._kernels = {}

    # ---------- emissione ----------
    def spawn(self, tipo, pos, vel, ttl, size, z=None):
        pos = np.atleast_2d(np.asarray(pos, dtype=np.float64))
        vel = np.atleast_2d(np.asarray(vel, dtype=np.float64))
        m = min(len(pos), self.cap - self.n)
        if m <= 0:
            return 0
        s = slice(self.n, self.n + m)
        self.pos[s] = pos[:m]
        self.prev[s] = pos[:m]
        self.vel[s] = vel[:m]
        self.age[s] = 0.0
        self.ttl[s] = np.broadcast_to(ttl, (len(pos),))[:m] * \
            self.rng.uniform(0.75, 1.25, m)
        self.size[s] = np.broadcast_to(size, (len(pos),))[:m] * \
            self.rng.uniform(0.7, 1.4, m)
        self.z[s] = self.rng.uniform(-1, 1, m) if z is None else \
            np.broadcast_to(z, (len(pos),))[:m]
        self.tipo[s] = tipo
        self.phase[s] = self.rng.uniform(0, 6.283, m)
        self.n += m
        self.spawned_total += m
        return m

    def emit_rate(self, key, rate, dt, factory):
        """Emettitore continuo: accumulatore frazionario, rate in particelle/s."""
        acc = self._acc.get(key, 0.0) + rate * dt
        m = int(acc)
        self._acc[key] = acc - m
        if m:
            factory(m)
        return m

    def burst_ring(self, tipo, center, count, speed, ttl, size, squash=0.62):
        ang = self.rng.uniform(0, 6.283, count)
        sp = speed * self.rng.uniform(0.8, 1.15, count)
        pos = np.tile(np.asarray(center, float), (count, 1))
        vel = np.stack([np.cos(ang) * sp, np.sin(ang) * sp * squash], 1)
        return self.spawn(tipo, pos, vel, ttl, size)

    def burst_cone(self, tipo, origin, count, dir_deg, spread_deg, speed,
                   ttl, size):
        ang = np.deg2rad(dir_deg + self.rng.uniform(-spread_deg, spread_deg, count))
        sp = speed * self.rng.uniform(0.45, 1.15, count)
        pos = np.tile(np.asarray(origin, float), (count, 1)) + \
            self.rng.normal(0, 4, (count, 2))
        vel = np.stack([np.cos(ang) * sp, np.sin(ang) * sp], 1)
        return self.spawn(tipo, pos, vel, ttl, size)

    # ---------- simulazione ----------
    def step(self, dt, t, wind=(-14.0, 0.0), substeps=2):
        if self.n == 0:
            return
        h = dt / substeps
        for _ in range(substeps):
            n = self.n
            tipo = self.tipo[:n]
            p, v = self.pos[:n], self.vel[:n]
            self.prev[:n] = p
            acc = np.empty_like(v)
            acc[:, 0] = wind[0]
            acc[:, 1] = GRAV[tipo]
            # turbolenza curl-like: campo a divergenza quasi nulla, economico
            amp = TURB[tipo]
            acc[:, 0] += np.sin(p[:, 1] * 0.021 + t * 2.3 + self.phase[:n]) * amp
            acc[:, 1] += np.cos(p[:, 0] * 0.019 - t * 1.9 + self.phase[:n]) * amp * 0.7
            # vortice aura attorno ad Aion: tangenziale + richiamo radiale dolce
            aura = tipo == AURA
            if aura.any():
                d = p[aura] - self.vortex
                r = np.maximum(np.hypot(d[:, 0], d[:, 1]), 20.0)
                tang = np.stack([-d[:, 1] / r, d[:, 0] / r], 1)
                acc[aura] += tang * 260.0 - d / r[:, None] * 40.0
            v += acc * h
            v *= np.exp(-DRAG[tipo] * h)[:, None]
            p += v * h
            # collisione pavimento arena: rimbalzo + attrito (scintille/lava)
            hit = (p[:, 1] > self.floor_y) & (v[:, 1] > 0) & \
                  ((tipo == SCINTILLA) | (tipo == LAVA))
            if hit.any():
                p[hit, 1] = self.floor_y
                v[hit, 1] *= -0.45
                v[hit, 0] *= 0.72
            self.age[:n] += h
        # morte + compattazione (swap con maschera, ordine non importante)
        alive = self.age[:self.n] < self.ttl[:self.n]
        alive &= (self.pos[:self.n, 0] > -60) & (self.pos[:self.n, 0] < 600)
        alive &= (self.pos[:self.n, 1] > -80) & (self.pos[:self.n, 1] < 1020)
        if not alive.all():
            idx = np.flatnonzero(alive)
            for arr in (self.pos, self.prev, self.vel):
                arr[:len(idx)] = arr[idx]
            for arr in (self.age, self.ttl, self.size, self.z, self.tipo,
                        self.phase):
                arr[:len(idx)] = arr[idx]
            self.n = len(idx)

    # ---------- rendering ----------
    def _kernel(self, radius):
        if radius not in self._kernels:
            r = max(radius, 1)
            y, x = np.mgrid[-r:r + 1, -r:r + 1]
            d2 = (x * x + y * y) / float(r * r)
            self._kernels[radius] = np.clip(1.0 - d2, 0, 1) ** 1.6
        return self._kernels[radius]

    def render_layers(self, shape, face_zones=()):
        """Ritorna (additivo RGB float, fumo RGB, fumo alpha) a piena risoluzione."""
        H, W = shape
        add = np.zeros((H, W, 3), dtype=np.float32)
        smoke = np.zeros((H, W, 3), dtype=np.float32)
        smoke_a = np.zeros((H, W), dtype=np.float32)
        if self.n == 0:
            return add, smoke, smoke_a
        order = np.argsort(self.z[:self.n])  # fondo -> primo piano
        frac = self.age[:self.n] / self.ttl[:self.n]
        for i in order:
            tipo = int(self.tipo[i])
            f = float(frac[i])
            # curve vita: alpha entra/esce dolce, fumo cresce, scintilla cala
            alpha = min(f / 0.12, 1.0) * (1.0 - max(0.0, (f - 0.55) / 0.45)) ** 1.3
            grow = 1.0 + (2.6 * f if tipo == FUMO else -0.45 * f)
            depth_scale = 0.72 + 0.38 * (self.z[i] + 1) / 2
            radius = int(np.clip(round(self.size[i] * grow * depth_scale), 1, 26))
            x, y = self.pos[i]
            # protezione acting: alpha ridotta sui volti
            for cx, cy, rx, ry in face_zones:
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1.0:
                    alpha *= 0.18
                    break
            if alpha <= 0.01:
                continue
            col = np.array(_rampa(tipo, f), dtype=np.float32)
            kern = self._kernel(radius)
            # streak di moto per scintille veloci: campioni prev->pos
            stamps = [(x, y, 1.0)]
            if tipo in (SCINTILLA, LAVA):
                sp = np.hypot(*(self.pos[i] - self.prev[i]))
                steps = int(np.clip(sp / 3.0, 0, 7))
                for s in range(1, steps + 1):
                    q = self.pos[i] - (self.pos[i] - self.prev[i]) * (s / (steps + 1)) * 2.2
                    stamps.append((q[0], q[1], 0.55 * (1 - s / (steps + 1))))
            for sx, sy, wgt in stamps:
                cx, cy = int(round(sx)), int(round(sy))
                x0, x1 = max(cx - radius, 0), min(cx + radius + 1, W)
                y0, y1 = max(cy - radius, 0), min(cy + radius + 1, H)
                if x0 >= x1 or y0 >= y1:
                    continue
                k = kern[y0 - cy + radius:y1 - cy + radius,
                         x0 - cx + radius:x1 - cx + radius]
                a = (k * (alpha * wgt)).astype(np.float32)
                if tipo == FUMO:
                    aa = a * 0.16
                    smoke_a[y0:y1, x0:x1] = 1 - (1 - smoke_a[y0:y1, x0:x1]) * (1 - aa)
                    smoke[y0:y1, x0:x1] += col[None, None, :] * aa[:, :, None]
                else:
                    gain = 0.85 if tipo != ANELLO else 0.6
                    add[y0:y1, x0:x1] += col[None, None, :] * (a * gain)[:, :, None]
        # normalizza fumo accumulato a colore medio
        nz = smoke_a > 1e-4
        smoke[nz] /= np.maximum(smoke_a[nz], 1e-4)[:, None]
        return add, smoke, smoke_a
