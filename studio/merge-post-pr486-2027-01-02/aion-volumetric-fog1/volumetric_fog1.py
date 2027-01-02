"""AION Volumetric Fog — modulo originale (numpy/PIL, CPU, zero GPU).

Meccanismi generici ricostruiti originalmente, nessun codice copiato:
- ray-marching a passi fissi lungo il raggio camera->superficie (depth proxy)
- densita' height-fog: rho(y) = rho0 * exp(-(y-y0)/H), modulata da rumore
  value-noise fbm animato (drift vento)
- estinzione Beer-Lambert: T = exp(-integrale sigma ds)
- scattering in-scatter con fase Henyey-Greenstein verso luna/torce/lava
- coni volumetrici (shaft) con falloff angolare morbido e flicker torce
- occlusione: la depth proxy dei personaggi taglia il volume davanti a loro

Riferimenti solo per ruolo/licenza: Godot fog/volumetric (MIT),
Blender volumetrics (GPL, solo processo esterno), OpenVDB (MPL-2.0),
three.js (MIT). Nessun asset esterno, nessun peso IA.
"""
import numpy as np

# ---------------------------------------------------------------- rumore
def _hash2(ix, iy, seed=0):
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0

def value_noise(x, y, seed=0):
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - ix, y - iy
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = _hash2(ix, iy, seed); b = _hash2(ix + 1, iy, seed)
    c = _hash2(ix, iy + 1, seed); d = _hash2(ix + 1, iy + 1, seed)
    return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy

def fbm(x, y, octaves=4, seed=0):
    v, amp, tot = 0.0, 0.5, 0.0
    for o in range(octaves):
        v = v + amp * value_noise(x, y, seed + o * 17)
        tot += amp; x, y, amp = x * 2.03 + 11.3, y * 2.03 + 7.7, amp * 0.5
    return v / tot

# ---------------------------------------------------------------- fase HG
def henyey_greenstein(cos_theta, g=0.55):
    """Fase di scattering: g>0 = forward scattering (alone verso la luce)."""
    return (1 - g * g) / (4 * np.pi * np.power(1 + g * g - 2 * g * cos_theta, 1.5))

# ---------------------------------------------------------------- volume
def _resize(a, h, w):
    """Resize bilineare numpy (HxW o HxWx3)."""
    sh, sw = a.shape[:2]
    ys = np.linspace(0, sh - 1, h); xs = np.linspace(0, sw - 1, w)
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    y1 = np.minimum(y0 + 1, sh - 1); x1 = np.minimum(x0 + 1, sw - 1)
    fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    if a.ndim == 3:
        fy, fx = fy[:, :, None], fx[:, :, None]
    return (a[y0][:, x0] * (1 - fy) * (1 - fx) + a[y0][:, x1] * (1 - fy) * fx
            + a[y1][:, x0] * fy * (1 - fx) + a[y1][:, x1] * fy * fx)

def volumetric_fog(rgb, depth, t=0.0, steps=14, rho0=0.42, height_scale=0.34,
                   fog_color=(0.36, 0.30, 0.55), wind=0.35, downscale=3):
    """rgb float HxWx3 [0,1], depth HxW metri proxy camera->superficie.

    Volume integrato a bassa risoluzione (tecnica standard nei giochi:
    fog a 1/3 res + upsample bilineare) e ricomposto a piena risoluzione.
    Ritorna (rgb_out, transmittanza_media, copertura_fog).
    """
    H, W = depth.shape
    h, w = max(H // downscale, 8), max(W // downscale, 8)
    dep = _resize(depth, h, w)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h
    world_y = (0.78 - v) * 14.0
    flicker = 0.85 + 0.15 * np.sin(t * 23.0) * np.sin(t * 7.3 + 1.7)
    lights = [(0.80, 0.10, np.array([0.62, 0.70, 1.00]), 0.34, 0.50),
              (0.08, 0.54, np.array([1.00, 0.52, 0.16]), 0.30 * flicker, 0.30),
              (0.92, 0.54, np.array([1.00, 0.52, 0.16]), 0.30 / flicker, 0.30),
              (0.50, 0.98, np.array([1.00, 0.36, 0.08]), 0.26, 0.55)]
    shafts = [((0.80, 0.10), (0.44, 0.76), 0.13, np.array([0.62, 0.70, 1.0]), 0.20),
              ((0.08, 0.54), (0.36, 0.74), 0.09, np.array([1.0, 0.58, 0.24]), 0.16 * flicker),
              ((0.92, 0.54), (0.64, 0.74), 0.09, np.array([1.0, 0.58, 0.24]), 0.16 / flicker)]
    drift = t * wind
    noise = fbm(u * 5.0 + drift, v * 7.0 - drift * 0.3, 3, seed=3)
    noise2 = fbm(u * 11.0 - drift * 1.7, v * 15.0 + 4.0, 3, seed=9)
    # in-scatter statico per frame (ambiente + luci HG + coni), modulato dal rumore
    insc = np.broadcast_to(np.array(fog_color, np.float32) * 0.34, (h, w, 3)).copy()
    for lu, lv, col, inten, rad in lights:
        d2 = ((u - lu) * 0.5625) ** 2 + (v - lv) ** 2
        cos_t = np.clip(1.0 - np.sqrt(d2) / max(rad, 1e-3), -1, 1)
        phase = henyey_greenstein(cos_t) * 4 * np.pi
        att = inten * np.exp(-d2 / (2 * rad * rad)) * (0.35 + 0.65 * phase)
        insc += col[None, None, :] * att[:, :, None]
    for (ax, ay), (bx, by), width, col, inten in shafts:
        px, py = u * 0.5625, v
        axx, bxx = ax * 0.5625, bx * 0.5625
        vx, vy = bxx - axx, by - ay
        tt = np.clip(((px - axx) * vx + (py - ay) * vy) / (vx * vx + vy * vy), 0, 1)
        dx, dy = px - (axx + tt * vx), py - (ay + tt * vy)
        cone = np.exp(-(dx * dx + dy * dy) / (2 * (width * (0.35 + tt)) ** 2))
        cone *= (1 - tt * 0.45) * (0.55 + 0.45 * noise)
        insc += col[None, None, :] * (inten * cone)[:, :, None]
    height_dens = np.exp(-np.maximum(world_y, 0.0) / (height_scale * 14.0))
    moat_layer = np.exp(-((v - 0.86) ** 2) / (2 * 0.05 ** 2)) * 0.85
    dens_shape = (0.22 + 0.85 * noise + 0.35 * noise2) * (height_dens + moat_layer)
    T = np.ones((h, w), np.float32)
    scatter = np.zeros((h, w, 3), np.float32)
    dmax = float(np.percentile(dep, 99))
    for i in range(steps):
        f0, f1 = i / steps, (i + 1) / steps
        s_mid = (f0 + f1) * 0.5 * dmax
        ds = np.maximum(np.minimum(f1 * dmax, dep) - np.minimum(f0 * dmax, dep), 0.0)
        # parallax del rumore con la distanza: campiona noise traslato
        sh = int(round(s_mid * 0.35))
        dens = np.roll(dens_shape, sh, axis=1) if sh else dens_shape
        rho = rho0 * dens * (s_mid < dep)
        sigma_ds = rho * ds * 0.085
        alpha = 1.0 - np.exp(-sigma_ds)
        scatter += (T * alpha)[:, :, None] * insc
        T *= np.exp(-sigma_ds)
    T_full = _resize(T, H, W)
    S_full = _resize(scatter, H, W)
    out = rgb * T_full[:, :, None] + S_full
    return np.clip(out, 0, 1), float(T.mean()), float((1 - T).mean())
