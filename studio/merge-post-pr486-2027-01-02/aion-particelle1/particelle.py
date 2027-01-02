"""AION Particelle1 — motore particellare originale CPU (numpy), zero GPU.
Tecnologie: pool SoA vettorizzato, emettitori multipli, curl-noise analitico,
gravita'/drag/vento, collisione piano con rimbalzo+attrito, profondita' z con
attenuazione dimensione/alpha (parallasse vera), trail per stretch velocita',
sprite glow additivi, fumo soft-alpha, budget adattivo (cap particelle).
Nessun codice/asset esterno: solo numpy + Pillow (licenze BSD/HPND).
"""
import numpy as np

class ParticlePool:
    """Structure-of-Arrays: niente oggetti per particella, tutto vettorizzato."""
    def __init__(self, cap=6000, seed=20270102):
        self.cap = cap; self.rng = np.random.default_rng(seed); self.n = 0
        self.pos = np.zeros((cap, 3), np.float32)   # x,y in px, z profondita' 0.6..2.2
        self.vel = np.zeros((cap, 3), np.float32)
        self.life = np.zeros(cap, np.float32); self.maxlife = np.ones(cap, np.float32)
        self.size = np.ones(cap, np.float32); self.kind = np.zeros(cap, np.int8)  #0 brace 1 scintilla 2 fumo 3 polvere
        self.hue = np.zeros(cap, np.float32)

    def emit(self, count, origin, spread, vel, vel_spread, life, size, kind, zrange=(0.7, 2.0)):
        count = min(count, self.cap - self.n)
        if count <= 0: return 0
        s = slice(self.n, self.n + count); r = self.rng
        self.pos[s, 0] = origin[0] + r.normal(0, spread[0], count)
        self.pos[s, 1] = origin[1] + r.normal(0, spread[1], count)
        self.pos[s, 2] = r.uniform(zrange[0], zrange[1], count)
        self.vel[s, 0] = vel[0] + r.normal(0, vel_spread[0], count)
        self.vel[s, 1] = vel[1] + r.normal(0, vel_spread[1], count)
        self.vel[s, 2] = r.normal(0, 0.05, count)
        self.maxlife[s] = life * r.uniform(0.55, 1.45, count); self.life[s] = self.maxlife[s]
        self.size[s] = size * r.uniform(0.6, 1.6, count); self.kind[s] = kind
        self.hue[s] = r.random(count); self.n += count; return count

    def step(self, dt, t, floor_y=900.0, wind=(-14.0, 0.0)):
        if self.n == 0: return
        p, v = self.pos[:self.n], self.vel[:self.n]; k = self.kind[:self.n]
        # curl-noise analitico (campo divergenza ~0): vortici senza texture
        a = 0.011
        cx = np.sin(p[:, 1] * a + t * 1.7) + np.sin((p[:, 0] + p[:, 1]) * a * 0.6 - t * 1.1)
        cy = np.cos(p[:, 0] * a - t * 1.4) + np.cos((p[:, 0] - p[:, 1]) * a * 0.6 + t * 0.9)
        curl_amp = np.where(k == 2, 46.0, np.where(k == 0, 26.0, 8.0)).astype(np.float32)
        grav = np.where(k == 1, 520.0, np.where(k == 3, 300.0, np.where(k == 0, -38.0, -22.0))).astype(np.float32)
        drag = np.where(k == 2, 1.6, np.where(k == 0, 0.55, 0.25)).astype(np.float32)
        v[:, 0] += (cx * curl_amp + wind[0]) * dt
        v[:, 1] += (cy * curl_amp * 0.7 + grav) * dt
        v *= np.exp(-drag * dt)[:, None]
        p += v * dt / p[:, 2:3]          # parallasse: lontano = piu' lento a schermo
        # collisione pavimento arena: rimbalzo smorzato + attrito (scintille/polvere)
        hit = (p[:, 1] > floor_y) & (v[:, 1] > 0)
        p[hit, 1] = floor_y; v[hit, 1] *= -0.42; v[hit, 0] *= 0.72
        self.life[:self.n] -= dt
        alive = self.life[:self.n] > 0
        m = alive.sum()
        for arr in (self.pos, self.vel):
            arr[:m] = arr[:self.n][alive]
        for arr in (self.life, self.maxlife, self.size, self.hue):
            arr[:m] = arr[:self.n][alive]
        self.kind[:m] = self.kind[:self.n][alive]; self.n = int(m)

# palette per tipo: (core RGB, glow RGB)
PALETTE = {0: ((255, 214, 120), (255, 96, 20)),    # brace lava
           1: ((255, 244, 190), (255, 170, 40)),   # scintilla oro
           2: ((150, 140, 175), (70, 60, 100)),    # fumo viola
           3: ((232, 205, 165), (150, 110, 70))}   # polvere

def render(pool, base_rgb):
    """Splatting additivo a meta' risoluzione (glow morbido) + bincount veloce;
    fumo in alpha-over soft. Upscale finale del solo strato particelle."""
    H, W = base_rgb.shape[:2]; h, w = H // 2, W // 2
    glow = np.zeros((h * w, 3), np.float32); smoke = np.zeros(h * w, np.float32)
    if pool.n == 0: return base_rgb
    p, v, k = pool.pos[:pool.n] * np.array([0.5, 0.5, 1.0], np.float32), pool.vel[:pool.n] * 0.5, pool.kind[:pool.n]
    frac = np.clip(pool.life[:pool.n] / pool.maxlife[:pool.n], 0, 1)
    fade = np.sin(np.pi * np.clip(1 - frac, 0, 1) ** 0.7)
    steps = np.where(k == 1, 5, np.where(k == 0, 3, 1))
    for s in range(5):
        m = steps > s
        if not m.any(): break
        q = p[m] - v[m] * (0.016 * s) / p[m, 2:3]
        xi = np.clip(q[:, 0].astype(int), 0, w - 1); yi = np.clip(q[:, 1].astype(int), 0, h - 1)
        idx = yi * w + xi
        amp = (fade[m] * (0.55 ** s) / p[m, 2]).astype(np.float32)
        kk = k[m]
        for kind in (0, 1, 3):
            mk = kk == kind
            if mk.any():
                col = np.array(PALETTE[kind][1], np.float32) / 255.0
                wgt = amp[mk] * (1.4 if kind == 3 else 3.4)
                for c in range(3):
                    glow[:, c] += np.bincount(idx[mk], weights=wgt * col[c], minlength=h * w)
        mk = kk == 2
        if mk.any(): smoke += np.bincount(idx[mk], weights=amp[mk] * 0.22, minlength=h * w)
    glow = glow.reshape(h, w, 3); smoke = smoke.reshape(h, w)
    # core luminoso + alone via blur box separabile (niente scipy)
    def blur(a, r=2):
        for ax in (0, 1):
            padw = [(0, 0)] * 3; padw[ax] = (r, r)
            pad = np.pad(a, padw, mode='edge')
            c = np.cumsum(pad, axis=ax, dtype=np.float32)
            c = np.pad(c, [(1, 0) if i == ax else (0, 0) for i in range(3)])
            hi = [slice(None)] * 3; lo = [slice(None)] * 3
            hi[ax] = slice(2*r+1, None); lo[ax] = slice(None, -(2*r+1))
            a = (c[tuple(hi)] - c[tuple(lo)]) / (2*r+1)
        return a
    out = base_rgb.astype(np.float32) / 255.0
    sm = blur(np.repeat(smoke[:, :, None], 3, 2), 3)[:, :, 0]
    gl = glow + blur(glow, 2) * 0.9
    sm = np.repeat(np.repeat(sm, 2, 0), 2, 1)[:H, :W]
    gl = np.repeat(np.repeat(gl, 2, 0), 2, 1)[:H, :W]
    out = out * (1 - np.clip(sm, 0, 0.55)[:, :, None]) + np.array([0.42, 0.38, 0.52], np.float32) * np.clip(sm, 0, 0.55)[:, :, None]
    out = 1 - (1 - out) * np.exp(-gl * 1.6)  # screen additivo, niente clipping duro
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)
