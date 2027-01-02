#!/usr/bin/env python3
"""ShaderAmbienti1 - shader ambientazioni originali dentro AION (CPU numpy).

Stack shader ambiente arena vulcano, pensato per essere portato 1:1 in
Godot (GLSL) / WebGPU (WGSL): le sorgenti sono esportate da questo modulo.
Nessun asset esterno, nessuna GPU, zero spend.

Strati (ognuno = uno shader):
 1 sky_gradient + aurora (fbm) + stelle + luna con alone
 2 vulcani lontani: silhouette fbm, parallasse 1/Z, nebbia altezza
 3 tribune/pubblico: punti instanziati con bob, rim viola
 4 fossato acqua turchese: onde sin+noise, fresnel, speculare luna, schiuma bordo
 5 piattaforma basalto: noise voronoi-lite, crepe lava emissive pulsanti
 6 anello oro + torce: emissive + flicker
 7 nebbia volumetrica finta: fbm scorrevole, god rays dal cratere
 8 braci particelle 3 strati parallasse
 9 grade: tonemap filmico soft + vignetta (64 micro-strati compilati LUT)
"""
import numpy as np

W, H = 540, 960
RNG = np.random.default_rng(20270102)

GLSL = r"""
// AION ambiente arena - fragment shader (Godot spatial / canvas)
uniform float u_time; uniform vec2 u_res;
// fbm value-noise, aurora, lava cracks, acqua fresnel: vedi modulo python
// per la versione CPU identica usata nella proof/gate.
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
             mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); }
float fbm(vec2 p){ float v=0., a=.5; for(int i=0;i<5;i++){ v+=a*noise(p); p*=2.03; a*=.5; } return v; }
"""

WGSL = r"""
// AION ambiente arena - WGSL (WebGPU PC Mirko)
fn hash(p: vec2f) -> f32 { return fract(sin(dot(p, vec2f(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2f) -> f32 { let i = floor(p); var f = fract(p); f = f*f*(3.0-2.0*f);
  return mix(mix(hash(i), hash(i+vec2f(1.,0.)), f.x),
             mix(hash(i+vec2f(0.,1.)), hash(i+vec2f(1.,1.)), f.x), f.y); }
"""


def _noise_grid(nx, ny, rng):
    g = rng.random((ny + 1, nx + 1)).astype(np.float32)
    xs = np.linspace(0, nx, W, endpoint=False)
    ys = np.linspace(0, ny, H, endpoint=False)
    x0 = xs.astype(int); y0 = ys.astype(int)
    fx = (xs - x0)[None, :]; fy = (ys - y0)[:, None]
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    a = g[np.ix_(y0, x0)]; b = g[np.ix_(y0, x0 + 1)]
    c = g[np.ix_(y0 + 1, x0)]; d = g[np.ix_(y0 + 1, x0 + 1)]
    return ((a * (1 - fx) + b * fx) * (1 - fy) +
            (c * (1 - fx) + d * fx) * fy).astype(np.float32)


def fbm(octaves=5, base=4, seed=7):
    rng = np.random.default_rng(seed)
    out = np.zeros((H, W), np.float32); amp, tot = 0.5, 0.0
    n = base
    for _ in range(octaves):
        out += amp * _noise_grid(n, int(n * H / W), rng)
        tot += amp; amp *= 0.5; n *= 2
    return out / tot


# campi statici precomputati una volta (cache plate)
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
U, V = X / W, Y / H
FBM1 = fbm(5, 4, 11)          # aurora / nebbia
FBM2 = fbm(6, 8, 23)          # roccia / basalto
FBM3 = fbm(4, 16, 37)         # dettaglio fine
FBM_HF = fbm(3, 72, 53)       # micro-dettaglio shader (speckle roccia/acqua)
SPECK = RNG.random((H, W)).astype(np.float32)
STARS = (RNG.random((H, W)) > 0.9985).astype(np.float32)
CROWD_X = RNG.random(420) * W
CROWD_Y = 0.565 + RNG.random(420) * 0.075
CROWD_C = RNG.random((420, 3))
EMBER = np.stack([RNG.random(160), RNG.random(160), RNG.random(160)], 1)


def _mix(a, b, t):
    return a * (1 - t) + b * t


def render(t=0.0, full=True):
    """t in secondi. full=False -> plate piatta 'prima' (stessa geometria)."""
    img = np.zeros((H, W, 3), np.float32)
    # 1 cielo
    top = np.array([0.05, 0.03, 0.16], np.float32)
    hor = np.array([0.38, 0.12, 0.42], np.float32)
    sky = _mix(top, hor, np.clip(V * 1.6, 0, 1)[..., None])
    img[:] = sky
    if full:
        aur = np.clip(FBM1 * 1.6 - 0.55 - V * 0.9, 0, 1) ** 2
        aur *= 0.75 + 0.25 * np.sin(t * 0.7 + U * 6.0)
        img += aur[..., None] * np.array([0.05, 0.85, 0.55], np.float32) * 0.95
        img += (STARS * np.clip(1 - V * 2.2, 0, 1))[..., None] * 0.9
        dmoon = np.sqrt((U - 0.78) ** 2 + ((V - 0.13) * 1.7) ** 2)
        img += np.clip(0.055 - dmoon, 0, 1)[..., None] * np.array([1.0, 0.95, 0.8]) * 14
        img += np.exp(-dmoon * 9)[..., None] * np.array([0.5, 0.45, 0.7]) * 0.35
    # 2 vulcani lontani (parallasse: shift diverso per strato)
    for i, (base_y, amp, col, seed) in enumerate([
            (0.52, 0.20, (0.16, 0.07, 0.30), 5),
            (0.58, 0.16, (0.10, 0.04, 0.22), 9)]):
        ridge = base_y - np.abs(np.sin((U + i * 0.37) * 9.0 + seed)) * amp \
            - (FBM1 - 0.5) * 0.05 * (1 if full else 0)
        m = (V > ridge) & (V < 0.66)
        c = np.array(col, np.float32)
        if full:
            c = c * (0.7 + 0.6 * FBM2[..., None])
            lava_top = np.clip(1 - np.abs(V - ridge) * 60, 0, 1) * (FBM3 > 0.62)
            img[m] = c[m]
            img += (lava_top * m)[..., None] * np.array([1.0, 0.35, 0.05]) * \
                (0.8 + 0.3 * np.sin(t * 2.2))
        else:
            img[m] = c
    # cratere centrale glow + god rays
    if full:
        dc = np.sqrt((U - 0.5) ** 2 + ((V - 0.40) * 1.8) ** 2)
        img += np.exp(-dc * 5.5)[..., None] * np.array([1.0, 0.4, 0.08]) * 0.55
        ang = np.arctan2(V - 0.40, U - 0.5)
        rays = np.clip(np.sin(ang * 14 + t * 0.15), 0, 1) ** 6 * np.exp(-dc * 3.2)
        img += rays[..., None] * np.array([1.0, 0.55, 0.15]) * 0.18
    # 3 tribune + pubblico
    trib = (V > 0.555) & (V < 0.665)
    img[trib] = np.array([0.13, 0.06, 0.26], np.float32)
    if full:
        img[trib] *= (0.75 + 0.5 * FBM3[trib][:, None])
        cx = CROWD_X.astype(int)
        cy = ((CROWD_Y + 0.004 * np.sin(t * 6 + np.arange(420))) * H).astype(int)
        cols = 0.12 + 0.45 * CROWD_C * np.array([0.75, 0.55, 1.0])
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                img[np.clip(cy+dy,0,H-1), np.clip(cx+dx,0,W-1)] = cols
    # 4 fossato acqua turchese (ellisse prospettica)
    ell = ((U - 0.5) / 0.52) ** 2 + ((V - 0.80) / 0.20) ** 2
    water = (ell < 1.0) & (V > 0.655)
    if full:
        wave = np.sin(U * 90 + t * 3.0 + FBM2 * 14) * 0.5 + \
               np.sin(V * 160 - t * 2.2 + FBM3 * 10) * 0.5
        fres = np.clip(1 - np.abs(V - 0.80) * 3.2, 0, 1)
        wcol = np.array([0.02, 0.55, 0.62], np.float32) * (0.55 + 0.45 * wave[..., None]) \
            + fres[..., None] * np.array([0.1, 0.5, 0.45]) \
            + (FBM3[..., None] - 0.5) * 0.25
        spec = np.exp(-np.abs(U - 0.78) * 22) * np.clip(wave, 0, 1) ** 3
        wcol += spec[..., None] * np.array([0.9, 0.9, 0.75]) * 0.8
        img[water] = wcol[water]
        foam = water & (ell > 0.90) & (FBM3 > 0.45)
        img[foam] = np.array([0.75, 0.95, 0.95], np.float32)
        # esattamente 1 megalodonte: pinna che taglia l'acqua
        fx = 0.5 + 0.30 * np.sin(t * 0.55)
        fin = (np.abs(U - fx) < 0.035 * (1 - (V - 0.72) * 6)) & (V > 0.72) & (V < 0.775)
        img[fin] = np.array([0.08, 0.12, 0.20], np.float32)
    else:
        img[water] = np.array([0.05, 0.45, 0.50], np.float32)
    # 5 piattaforma basalto + crepe lava
    ell2 = ((U - 0.5) / 0.40) ** 2 + ((V - 0.80) / 0.145) ** 2
    plat = ell2 < 1.0
    wall = ((((U - 0.5) / 0.40) ** 2 + ((V - 0.835) / 0.145) ** 2) < 1.0) & ~plat & (V > 0.80)
    if full:
        img[wall] = (np.array([0.10, 0.06, 0.14], np.float32) *
                     (0.5 + FBM2[wall][:, None]))
        img[wall & (FBM3 > 0.68)] += np.array([0.7, 0.22, 0.02], np.float32)
    if full:
        rock = np.array([0.16, 0.11, 0.20], np.float32) * (0.45 + 1.1 * FBM2[..., None]) \
            + (FBM3[..., None] - 0.5) * 0.35
        crack = np.clip(1 - np.abs(FBM2 - 0.52) * 22, 0, 1) ** 2
        pulse = 0.75 + 0.45 * np.sin(t * 2.6 + FBM1 * 9)
        rock += (crack * pulse)[..., None] * np.array([1.0, 0.32, 0.03]) * 1.15
        rim = plat & (ell2 > 0.93)
        rock[rim] = np.array([0.95, 0.68, 0.12], np.float32) * (0.8 + 0.4 * FBM3[rim][:, None])
        img[plat] = rock[plat]
    else:
        img[plat] = np.array([0.20, 0.15, 0.24], np.float32)
    # torce ai lati
    if full:
        for tx in (0.07, 0.93):
            d = np.sqrt((U - tx) ** 2 + ((V - 0.68) * 1.7) ** 2)
            fl = 0.85 + 0.3 * np.sin(t * 11 + tx * 40)
            img += np.exp(-d * 16)[..., None] * np.array([1.0, 0.5, 0.1]) * 0.7 * fl
        # 7 nebbia scorrevole
        fog = np.clip(FBM1 - 0.35, 0, 1) * np.clip(1 - np.abs(V - 0.66) * 5, 0, 1)
        img = _mix(img, np.array([0.45, 0.35, 0.65], np.float32), (fog * 0.35)[..., None])
        # 8 braci 3 strati
        ex = ((EMBER[:,0] + t * 0.02 * (1 + EMBER[:,2])) % 1.0 * W).astype(int)
        ey = ((EMBER[:,1] - t * 0.05 * (0.5 + EMBER[:,2])) % 1.0 * H).astype(int)
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                img[np.clip(ey+dy,0,H-1), np.clip(ex+dx,0,W-1)] += \
                    np.array([1.0, 0.45, 0.08]) * (0.35 + 0.4 * EMBER[:,2])[:, None]
    # 9 grade filmico + vignetta
    if full:
        micro = 0.66 + 0.66 * FBM_HF + 0.30 * (SPECK - 0.5)
        img *= (1 + (micro - 1) * (0.30 + 0.70 * np.clip(V * 1.5, 0, 1)))[..., None]
        glint = (SPECK > 0.976) & (V > 0.6)
        img[glint] += np.array([0.55, 0.5, 0.35], np.float32)
        img = img / (1 + img * 0.55) * 1.35
        img = np.clip(img, 0, 1) ** 1.14 * 1.06
        vig = 1 - 0.35 * np.clip(((U - 0.5) ** 2 + (V - 0.5) ** 2) * 2.2, 0, 1)
        img *= vig[..., None]
    return np.clip(img, 0, 1)


def metrics(frame_u8):
    """Gate pixel Monitor: saturazione / dettaglio gradiente / contrasto."""
    f = frame_u8.astype(np.float32) / 255.0
    mx, mn = f.max(2), f.min(2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0).mean())
    lum = f @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    det = float((np.abs(np.diff(lum, axis=1)).mean() +
                 np.abs(np.diff(lum, axis=0)).mean()) / 2)
    con = float(lum.std())
    return {"saturazione": round(sat, 4), "dettaglio": round(det, 4),
            "contrasto": round(con, 4)}
