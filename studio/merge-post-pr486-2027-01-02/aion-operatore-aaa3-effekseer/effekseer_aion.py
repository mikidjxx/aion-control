"""AION Effekseer-style effect authoring/runtime (originale, stdlib+numpy+Pillow).

Ricrea in AION i *meccanismi* di Effekseer (MIT, verificato 2027-01-02:
editor a nodi, runtime Godot/WebGL/WebGPU) senza copiare codice/asset:
- grafo di nodi emettitori con parent e trigger temporali (come l'editor)
- FCurve con keyframe per size/alpha/velocita' lungo la vita della particella
- gradienti colore a stop, blend additivo/alpha, shape sprite/ring/trail
- texture procedurali generate (flare/soft/spark) con UV-scroll dichiarato
- parametri dinamici (scala, velocita', tinta) regolabili a runtime
- definizione effetto serializzabile JSON `.aioneffect` (analogo concettuale
  del .efkefc, formato nostro) con validazione fail-closed
- runtime deterministico seedato, pool SoA, budget 64 strati (regola Mirko)
Prossimo aggancio reale: export verso EffekseerForGodot4 / WebGL sul PC Mirko.
"""
from __future__ import annotations
import json, math
from dataclasses import dataclass, field, asdict
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# ---------- FCurve ----------
@dataclass
class FCurve:
    keys: list  # [[t0..1, v], ...]
    ease: str = "smooth"  # linear|smooth
    def eval(self, t):
        t = np.clip(np.asarray(t, dtype=np.float64), 0.0, 1.0)
        ks = sorted(self.keys)
        xs = np.array([k[0] for k in ks]); ys = np.array([k[1] for k in ks], dtype=np.float64)
        if self.ease == "smooth" and len(ks) > 2:
            # smoothstep tra keyframe consecutivi
            idx = np.clip(np.searchsorted(xs, t) - 1, 0, len(xs) - 2)
            u = (t - xs[idx]) / np.maximum(xs[idx + 1] - xs[idx], 1e-9)
            u = u * u * (3 - 2 * u)
            return ys[idx] + (ys[idx + 1] - ys[idx]) * u
        return np.interp(t, xs, ys)

def gradient_eval(stops, t):
    """stops: [[t,[r,g,b]],...] -> array Nx3 0..1"""
    t = np.clip(np.asarray(t, dtype=np.float64), 0, 1)
    xs = np.array([s[0] for s in stops]); cols = np.array([s[1] for s in stops], dtype=np.float64)
    return np.stack([np.interp(t, xs, cols[:, c]) for c in range(3)], axis=1)

# ---------- Nodo emettitore (come nodo Effekseer) ----------
@dataclass
class Node:
    name: str
    parent: str = "root"
    shape: str = "sprite"          # sprite|ring|trail
    blend: str = "add"             # add|alpha
    texture: str = "flare"         # flare|soft|spark (procedurale)
    uv_scroll: float = 0.0         # giri/s dichiarati sul campione procedurale
    trigger: float = 0.0           # s di attivazione nel timeline effetto
    burst: int = 0                 # particelle istantanee al trigger
    rate: float = 0.0              # particelle/s continue
    duration: float = 1.0          # s di emissione continua
    lifespan: list = field(default_factory=lambda: [0.5, 1.0])
    origin: list = field(default_factory=lambda: [0.0, 0.0])   # px relativi ancora
    spread: list = field(default_factory=lambda: [0.0, 0.0])   # jitter origine px
    dir_deg: float = -90.0
    cone_deg: float = 40.0
    speed: list = field(default_factory=lambda: [60.0, 160.0]) # px/s
    gravity: float = 0.0           # px/s^2 (+y giu')
    drag: float = 0.0              # 1/s
    turbulence: float = 0.0        # px/s^2 curl-like sinusoidale
    vortex: float = 0.0            # rad/s attorno all'origine (teleport)
    size_curve: dict = field(default_factory=lambda: {"keys": [[0, 4], [1, 10]], "ease": "smooth"})
    alpha_curve: dict = field(default_factory=lambda: {"keys": [[0, 0], [0.15, 1], [1, 0]], "ease": "smooth"})
    color_stops: list = field(default_factory=lambda: [[0, [1, 0.85, 0.3]], [1, [1, 0.35, 0.05]]])
    ring_radius_curve: dict = field(default_factory=lambda: {"keys": [[0, 10], [1, 220]], "ease": "smooth"})
    trail_len: int = 8

@dataclass
class EffectDef:
    name: str
    nodes: list
    dynamic: dict = field(default_factory=lambda: {"scala": 1.0, "velocita": 1.0, "tinta": [1, 1, 1]})
    def validate(self):
        names = [n.name for n in self.nodes]
        assert len(names) == len(set(names)), "nomi nodo duplicati"
        for n in self.nodes:
            assert n.shape in ("sprite", "ring", "trail"), n.name
            assert n.blend in ("add", "alpha"), n.name
            assert n.parent == "root" or n.parent in names, f"parent ignoto {n.parent}"
            assert 0 < n.lifespan[0] <= n.lifespan[1], n.name
            assert n.burst >= 0 and n.rate >= 0 and (n.burst or n.rate or n.shape == "ring"), n.name
        return True
    def to_json(self):
        return json.dumps({"formato": "aioneffect/1", **asdict(self)}, indent=1, ensure_ascii=False)
    @staticmethod
    def from_json(s):
        d = json.loads(s); assert d.pop("formato") == "aioneffect/1"
        eff = EffectDef(d["name"], [Node(**n) for n in d["nodes"]], d.get("dynamic", {}))
        eff.validate(); return eff

# ---------- Preset AION (authoring a nodi) ----------
def preset_ruggito_oro():
    return EffectDef("ruggito_oro", [
        Node("anello_shockwave", shape="ring", trigger=0.20, duration=0.9,
             origin=[135, 538], lifespan=[0.9, 0.9],
             ring_radius_curve={"keys": [[0, 18], [0.6, 240], [1, 330]], "ease": "smooth"},
             alpha_curve={"keys": [[0, 0], [0.1, 1.0], [0.7, 0.85], [1, 0]], "ease": "smooth"},
             color_stops=[[0, [1, 0.92, 0.45]], [1, [1, 0.55, 0.08]]]),
        Node("scintille_cono", parent="anello_shockwave", shape="trail", trail_len=6, trigger=0.20, burst=260,
             origin=[150, 538], dir_deg=0, cone_deg=46, speed=[260, 640],
             gravity=260, drag=1.1, turbulence=90, lifespan=[0.35, 0.85], texture="spark",
             size_curve={"keys": [[0, 8], [1, 2]], "ease": "linear"},
             color_stops=[[0, [1, 0.95, 0.6]], [0.5, [1, 0.7, 0.15]], [1, [0.9, 0.3, 0.03]]]),
        Node("braci_salita", trigger=0.0, rate=150, duration=1.5,
             origin=[270, 880], spread=[250, 30], dir_deg=-90, cone_deg=24,
             speed=[45, 130], gravity=-30, turbulence=55, lifespan=[0.8, 1.6], texture="soft",
             size_curve={"keys": [[0, 10], [1, 4]], "ease": "smooth"},
             color_stops=[[0, [1, 0.62, 0.12]], [1, [0.85, 0.22, 0.02]]]),
        Node("impatto_petto", shape="trail", trail_len=5, trigger=0.62, burst=190, origin=[385, 405],
             dir_deg=0, cone_deg=360, speed=[90, 420], gravity=340, drag=1.6,
             lifespan=[0.3, 0.75], texture="spark",
             size_curve={"keys": [[0, 9], [1, 2]], "ease": "linear"},
             color_stops=[[0, [1, 1, 0.85]], [0.4, [1, 0.8, 0.25]], [1, [1, 0.4, 0.05]]]),
        Node("scie_artiglio", trigger=0.45, rate=90, duration=0.55, shape="trail",
             origin=[210, 640], spread=[26, 60], dir_deg=-18, cone_deg=30,
             speed=[300, 520], drag=0.7, lifespan=[0.28, 0.5], trail_len=9,
             size_curve={"keys": [[0, 3], [1, 1]], "ease": "linear"},
             color_stops=[[0, [0.65, 0.95, 1]], [1, [0.15, 0.45, 1]]]),
        Node("alone_bocca", trigger=0.20, rate=70, duration=0.8, origin=[140, 538],
             spread=[16, 14], dir_deg=0, cone_deg=60, speed=[30, 110], drag=2.0,
             lifespan=[0.3, 0.6], texture="flare", uv_scroll=0.5,
             size_curve={"keys": [[0, 16], [1, 30]], "ease": "smooth"},
             alpha_curve={"keys": [[0, 0], [0.2, 0.55], [1, 0]], "ease": "smooth"},
             color_stops=[[0, [1, 0.88, 0.4]], [1, [1, 0.5, 0.06]]]),
    ])

def preset_teletrasporto():
    return EffectDef("teletrasporto_orbit", [
        Node("vortice", trigger=0.0, rate=320, duration=1.2, origin=[270, 560],
             spread=[90, 190], dir_deg=-90, cone_deg=20, speed=[60, 170],
             vortex=5.2, lifespan=[0.5, 1.0], texture="flare",
             size_curve={"keys": [[0, 4], [0.6, 9], [1, 2]], "ease": "smooth"},
             color_stops=[[0, [0.45, 0.95, 1]], [0.6, [0.35, 0.5, 1]], [1, [0.75, 0.3, 1]]]),
        Node("anello_base", shape="ring", trigger=0.1, duration=1.1, origin=[270, 830],
             lifespan=[1.1, 1.1],
             ring_radius_curve={"keys": [[0, 30], [1, 210]], "ease": "smooth"},
             alpha_curve={"keys": [[0, 0], [0.15, 0.9], [1, 0]], "ease": "smooth"},
             color_stops=[[0, [0.5, 0.95, 1]], [1, [0.6, 0.3, 1]]]),
    ])

PRESETS = {"ruggito_oro": preset_ruggito_oro, "teletrasporto_orbit": preset_teletrasporto}

# ---------- Runtime deterministico ----------
_KERNELS = {}
def kernel(size, kind):
    size = int(max(3, min(41, round(size))))
    if size % 2 == 0: size += 1
    key = (size, kind)
    if key not in _KERNELS:
        r = size // 2
        yy, xx = np.mgrid[-r:r+1, -r:r+1].astype(np.float64)
        d = np.sqrt(xx**2 + yy**2) / max(r, 1)
        if kind == "spark": k = np.exp(-(d * 2.6) ** 2)
        elif kind == "soft": k = np.clip(1 - d, 0, 1) ** 1.6
        else: k = np.exp(-(d * 1.9) ** 2) + 0.35 * np.exp(-((np.abs(xx) / max(r,1)) * 3) ** 2) * np.exp(-(d * 1.2) ** 2)
        _KERNELS[key] = np.clip(k, 0, 1).astype(np.float32)
    return _KERNELS[key]

class Runtime:
    """Pool SoA per nodo; budget 64 strati: max 64*64 particelle vive."""
    MAX_ALIVE = 64 * 64
    def __init__(self, effect: EffectDef, seed=20270102):
        effect.validate()
        self.eff = effect; self.rng = np.random.default_rng(seed)
        self.state = {n.name: {"pos": np.zeros((0, 2)), "vel": np.zeros((0, 2)),
                               "age": np.zeros(0), "life": np.zeros(0),
                               "hist": [], "acc": 0.0, "fired": False, "t0": None}
                      for n in effect.nodes}
        self.emitted = 0; self.peak_alive = 0
    def _spawn(self, n: Node, count):
        if count <= 0: return
        st = self.state[n.name]; rng = self.rng
        ang = np.deg2rad(n.dir_deg + rng.uniform(-n.cone_deg/2, n.cone_deg/2, count))
        spd = rng.uniform(n.speed[0], n.speed[1], count) * self.eff.dynamic.get("velocita", 1.0)
        pos = np.array(n.origin, float) + rng.uniform(-1, 1, (count, 2)) * np.array(n.spread, float)
        vel = np.stack([np.cos(ang) * spd, np.sin(ang) * spd], axis=1)
        life = rng.uniform(n.lifespan[0], n.lifespan[1], count)
        st["pos"] = np.vstack([st["pos"], pos]); st["vel"] = np.vstack([st["vel"], vel])
        st["age"] = np.concatenate([st["age"], np.zeros(count)])
        st["life"] = np.concatenate([st["life"], life])
        self.emitted += count
    def step(self, t, dt):
        for n in self.eff.nodes:
            st = self.state[n.name]
            if t >= n.trigger:
                if not st["fired"]:
                    st["fired"] = True; st["t0"] = t; self._spawn(n, n.burst)
                if n.rate and t < n.trigger + n.duration:
                    st["acc"] += n.rate * dt
                    c = int(st["acc"]); st["acc"] -= c; self._spawn(n, c)
            if len(st["age"]) == 0: continue
            st["age"] += dt
            alive = st["age"] < st["life"]
            for k in ("pos", "vel"): st[k] = st[k][alive]
            st["age"] = st["age"][alive]; st["life"] = st["life"][alive]
            if len(st["age"]) == 0: continue
            v = st["vel"]
            v[:, 1] += n.gravity * dt
            if n.turbulence:
                ph = st["age"] * 7.0 + st["pos"][:, 0] * 0.02
                v[:, 0] += np.sin(ph) * n.turbulence * dt
                v[:, 1] += np.cos(ph * 1.3) * n.turbulence * 0.6 * dt
            if n.vortex:
                rel = st["pos"] - np.array(n.origin, float)
                tang = np.stack([-rel[:, 1], rel[:, 0]], axis=1)
                norm = np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-6)
                v += tang / norm * (n.vortex * 38.0 * dt)
            v *= math.exp(-n.drag * dt)
            st["pos"] = st["pos"] + v * dt
            if n.shape == "trail":
                st["hist"].append(st["pos"].copy())
                st["hist"] = st["hist"][-n.trail_len:]
        total = sum(len(s["age"]) for s in self.state.values())
        self.peak_alive = max(self.peak_alive, total)
        assert total <= self.MAX_ALIVE, "budget 64 strati superato"
        return total
    def render(self, base: np.ndarray, t: float, face_boxes=()):
        """base HxWx3 uint8 -> uint8 con effetto additivo/alpha, volti protetti."""
        H, W = base.shape[:2]
        S = 0.5  # layer effetti a meta' risoluzione, upscale morbido (tecnica giochi)
        H, W = int(H * S), int(W * S)
        add = np.zeros((H, W, 3), np.float32)
        scala = self.eff.dynamic.get("scala", 1.0)
        tinta = np.array(self.eff.dynamic.get("tinta", [1, 1, 1]), np.float32)
        draw_layer = Image.new("RGB", (W, H), (0, 0, 0)); dr = ImageDraw.Draw(draw_layer)
        sprite_layer = np.zeros((H, W, 3), np.float32)
        for n in self.eff.nodes:
            st = self.state[n.name]
            if n.shape == "ring":
                if st["t0"] is None: continue
                u = (t - st["t0"]) / max(n.lifespan[1], 1e-6)
                if u > 1: continue
                r = float(FCurve(**n.ring_radius_curve).eval(u)) * scala * S
                a = float(FCurve(**n.alpha_curve).eval(u))
                col = gradient_eval(n.color_stops, [u])[0] * tinta
                for wdt, mul in ((9, 0.55), (5, 0.85), (2, 1.0)):
                    c = tuple(int(255 * min(1, x) * a * mul) for x in col)
                    dr.ellipse([n.origin[0]*S-r, n.origin[1]*S-r*0.62, n.origin[0]*S+r, n.origin[1]*S+r*0.62],
                               outline=c, width=wdt)
                continue
            if len(st["age"]) == 0: continue
            u = st["age"] / np.maximum(st["life"], 1e-6)
            sizes = FCurve(**n.size_curve).eval(u) * scala
            alphas = FCurve(**n.alpha_curve).eval(u)
            cols = gradient_eval(n.color_stops, u) * tinta
            if n.shape == "trail" and len(st["hist"]) > 1:
                for h in range(len(st["hist"]) - 1):
                    fade = (h + 1) / len(st["hist"]) * 0.5
                    p0, p1 = st["hist"][h], st["hist"][h + 1]
                    m = min(len(p0), len(p1), len(cols))
                    for i in range(m):
                        c = tuple(int(255 * min(1, x) * alphas[i] * fade) for x in cols[i])
                        dr.line([tuple(p0[i]*S), tuple(p1[i]*S)], fill=c, width=1)
            # splat vettorizzato SoA (compute-style): peso ~ area sprite,
            # forma texture recuperata da blur differenziato sotto
            xs = np.clip((st["pos"][:, 0] * S).astype(int), 0, W - 1)
            ys = np.clip((st["pos"][:, 1] * S).astype(int), 0, H - 1)
            idx = ys * W + xs
            wgt = (alphas * np.clip(sizes, 1, 30) ** 1.35 * 2.8).astype(np.float64)
            layer = np.zeros((H * W, 3))
            for c in range(3):
                layer[:, c] = np.bincount(idx, weights=wgt * cols[:, c], minlength=H * W)
            sprite_layer += layer.reshape(H, W, 3).astype(np.float32)
        simg = Image.fromarray(np.clip(sprite_layer * 255, 0, 255).astype(np.uint8))
        add += np.asarray(simg.filter(ImageFilter.GaussianBlur(0.9)), np.float32) / 255.0
        add += np.asarray(simg.filter(ImageFilter.GaussianBlur(3.4)), np.float32) / 255.0 * 0.95
        add += np.asarray(draw_layer.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255.0
        # protezione volti: dimezza l'additivo sui box acting
        for (x0, y0, x1, y1) in face_boxes:
            add[int(y0*S):int(y1*S), int(x0*S):int(x1*S)] *= 0.35
        add = np.asarray(Image.fromarray(
            np.clip(add * 255, 0, 255).astype(np.uint8)).resize(
            (base.shape[1], base.shape[0]), Image.BILINEAR), np.float32) / 255.0
        out = base.astype(np.float32) / 255.0
        out = 1.0 - (1.0 - out) * np.exp(-add * 1.15)  # screen morbido anti-clipping
        return np.clip(out * 255, 0, 255).astype(np.uint8)
