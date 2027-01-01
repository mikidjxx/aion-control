"""Simulazione spring/verlet AION: capelli, sciarpa, cravatta, mantello,
antenna, foglie carota, criniera. Catene di punti con vincoli di distanza,
gravita', vento, inerzia dal movimento del personaggio: follow-through vero
(principio animazione) invece di oscillazione sinusoidale finta.
Subsurface approssimato: alone caldo sfumato dentro il bordo alpha.
"""
from __future__ import annotations
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


class SpringChain:
    """Catena verlet ancorata: punti con inerzia, vincoli, smorzamento."""

    def __init__(self, anchor, n=7, seg=16.0, stiffness=0.82, damping=0.86,
                 gravity=900.0, wind=0.0):
        self.anchor = np.array(anchor, float)
        self.pts = np.array([self.anchor + [0, seg * i] for i in range(n)],
                            float)
        self.prev = self.pts.copy()
        self.seg, self.stiffness = seg, stiffness
        self.damping, self.gravity, self.wind = damping, gravity, wind
        self._last_anchor = self.anchor.copy()

    def step(self, anchor, dt=1 / 60, wind=None):
        anchor = np.array(anchor, float)
        vel_anchor = (anchor - self._last_anchor) / max(dt, 1e-6)
        self._last_anchor = anchor.copy()
        w = self.wind if wind is None else wind
        for i in range(1, len(self.pts)):
            p, pr = self.pts[i], self.prev[i]
            vel = (p - pr) * self.damping
            # inerzia: la catena resta indietro rispetto all'ancora
            acc = np.array([w - vel_anchor[0] * 2.2,
                            self.gravity - vel_anchor[1] * 1.2])
            self.prev[i] = p
            self.pts[i] = p + vel + acc * dt * dt
        self.pts[0] = anchor
        for _ in range(3):  # vincoli distanza
            self.pts[0] = anchor
            for i in range(1, len(self.pts)):
                d = self.pts[i] - self.pts[i - 1]
                dist = max(np.hypot(*d), 1e-6)
                diff = (dist - self.seg) / dist
                if i == 1:
                    self.pts[i] -= d * diff * self.stiffness
                else:
                    self.pts[i - 1] += d * diff * 0.5 * self.stiffness
                    self.pts[i] -= d * diff * 0.5 * self.stiffness
        return self.pts

    def energy(self):
        return float(np.sum(np.abs(self.pts - self.prev)))


def draw_strand(img, pts, width=13, color=(91, 52, 24), taper=0.55,
                ink=(28, 22, 48)):
    """Ciocca capelli/criniera: tratto affusolato con contorno e luce."""
    d = ImageDraw.Draw(img, "RGBA")
    n = len(pts)
    for i in range(n - 1):
        w = max(2, int(width * (1 - taper * i / max(n - 1, 1))))
        d.line([tuple(pts[i]), tuple(pts[i + 1])], fill=ink + (255,),
               width=w + 5)
    for i in range(n - 1):
        w = max(2, int(width * (1 - taper * i / max(n - 1, 1))))
        d.line([tuple(pts[i]), tuple(pts[i + 1])], fill=color + (255,),
               width=w)
        d.line([(pts[i][0] - w * 0.22, pts[i][1]),
                (pts[i + 1][0] - w * 0.22, pts[i + 1][1])],
               fill=tuple(min(255, c + 70) for c in color) + (200,),
               width=max(2, w // 3))
    r = max(3, width * (1 - taper) / 2)
    d.ellipse([pts[-1][0] - r, pts[-1][1] - r, pts[-1][0] + r,
               pts[-1][1] + r], fill=color + (255,))


def draw_ribbon(img, pts, width=34, color=(240, 80, 110), pattern="dots",
                ink=(28, 22, 48)):
    """Sciarpa/cravatta/mantello: nastro tessuto lungo la catena spring."""
    pts = np.asarray(pts, float)
    left, right = [], []
    for i in range(len(pts)):
        j = min(i + 1, len(pts) - 1)
        k = max(i - 1, 0)
        tang = pts[j] - pts[k]
        tang = tang / max(np.hypot(*tang), 1e-6)
        norm = np.array([-tang[1], tang[0]])
        w = width * (1 - 0.35 * i / max(len(pts) - 1, 1)) / 2
        left.append(tuple(pts[i] + norm * w))
        right.append(tuple(pts[i] - norm * w))
    poly = left + right[::-1]
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon(poly, fill=color + (255,))
    d.line(poly + [poly[0]], fill=ink + (255,), width=5, joint="curve")
    # trama tessuto: strisce/pois lungo il nastro
    for i in range(1, len(pts)):
        if pattern == "stripes":
            d.line([left[i], right[i]],
                   fill=tuple(min(255, c + 80) for c in color) + (220,),
                   width=6)
        else:
            cx, cy = pts[i]
            r = width * 0.13
            d.ellipse([cx - r, cy - r, cx + r, cy + r],
                      fill=(255, 240, 200, 230))
    # frange in punta
    for f in (-0.4, 0.0, 0.4):
        tip = pts[-1]
        d.line([tuple(tip), (tip[0] + f * width, tip[1] + width * 0.55)],
               fill=color + (255,), width=6)


def subsurface_glow(sprite, color=(255, 140, 110), strength=0.35, blur=9):
    """Subsurface approssimato 2.5D: luce calda che traspare dai bordi
    sottili (orecchie, guance, dita) come nel benchmark film."""
    alpha = sprite.split()[3]
    edge = alpha.filter(ImageFilter.GaussianBlur(blur))
    edge = np.asarray(edge, float) / 255.0
    inner = np.asarray(alpha, float) / 255.0
    band = np.clip(edge - inner * 0.55, 0, 1) * inner * strength
    arr = np.asarray(sprite).astype(float)
    for c in range(3):
        arr[..., c] = arr[..., c] * (1 - band) + color[c] * band
    out = Image.fromarray(np.clip(arr, 0, 255).astype("uint8"), "RGBA")
    out.putalpha(alpha)
    return out


def qa():
    chain = SpringChain((100, 50), n=7, seg=18)
    energies = []
    for i in range(90):  # ancora che corre e si ferma: follow-through
        x = 100 + min(i, 40) * 7
        chain.step((x, 50 + math.sin(i / 5) * 8), wind=160)
        energies.append(chain.energy())
    img = Image.new("RGBA", (420, 300), (0, 0, 0, 0))
    draw_strand(img, chain.pts + [40, 0], width=16)
    draw_ribbon(img, chain.pts + [150, 30], width=38)
    spr = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    ImageDraw.Draw(spr).ellipse([30, 30, 170, 170], fill=(255, 205, 160, 255))
    glow = subsurface_glow(spr)
    return dict(ok=bool(max(energies) > 1 and img.split()[3].getbbox()
                        and glow.tobytes() != spr.tobytes()),
                max_energy=round(max(energies), 2),
                settled=round(energies[-1], 3))
