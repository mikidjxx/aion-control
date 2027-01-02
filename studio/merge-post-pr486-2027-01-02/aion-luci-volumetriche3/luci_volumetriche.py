"""AION Luci Volumetriche 3 - modulo originale, solo numpy/Pillow.

Replica originale dei meccanismi generici delle app di luci volumetriche
(nessun codice/asset proprietario copiato):
- Blender Eevee/Cycles Principled Volume  -> densita' + estinzione + anisotropia
- Godot FogVolume / volumetric fog       -> nebbia in quota con densita' FBM
- Unreal Volumetric Fog (froxel grid)    -> integrazione half-res su griglia
- Houdini Pyro / Arnold volume           -> fase Henyey-Greenstein, coni luce

Regola Mirko: 64 micro-strati di integrazione lungo il raggio.
Il volume e' morbido per natura: si integra su griglia froxel a meta'
risoluzione (come nei videogiochi moderni) e si ricompone a pieno frame.
"""
import numpy as np

STRATI = 64  # micro-strati Mirko


def _hash_noise(x, y, seed=0):
    s = np.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453
    return s - np.floor(s)


def _vnoise(x, y, seed=0):
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a = _hash_noise(xi, yi, seed)
    b = _hash_noise(xi + 1, yi, seed)
    c = _hash_noise(xi, yi + 1, seed)
    d = _hash_noise(xi + 1, yi + 1, seed)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def fbm(x, y, ottave=4, seed=0):
    out, amp, freq = 0.0, 0.5, 1.0
    for i in range(ottave):
        out = out + amp * _vnoise(x * freq, y * freq, seed + i * 13)
        amp *= 0.5
        freq *= 2.03
    return out  # ~0..1


def fase_hg(cos_theta, g=0.55):
    """Henyey-Greenstein: scattering in avanti (alone intorno alla sorgente)."""
    return (1 - g * g) / np.power(np.maximum(1 + g * g - 2 * g * cos_theta, 1e-4), 1.5) / (4 * np.pi)


# Sorgenti arena: (x, y, colore RGB, intensita', apertura cono, direzione cono)
SORGENTI = [
    (0.50, -0.12, (0.62, 0.58, 1.00), 1.15, 0.85, (0.0, 1.0)),    # luna viola dall'alto
    (0.06, 1.04, (1.00, 0.42, 0.10), 1.50, 0.70, (0.45, -1.0)),  # lava sinistra
    (0.94, 1.04, (1.00, 0.38, 0.08), 1.50, 0.70, (-0.45, -1.0)), # lava destra
    (0.50, 0.60, (1.00, 0.78, 0.30), 0.85, 1.00, (0.0, -0.35)),  # alone oro ruggito
]


def _campo_luce(x, y, t):
    """Inscattering per sorgente: cono + decadimento + fase HG + flicker lava."""
    luce = np.zeros(x.shape + (3,), np.float32)
    for i, (sx, sy, col, inten, apertura, (dx, dy)) in enumerate(SORGENTI):
        vx, vy = x - sx, y - sy
        dist = np.sqrt(vx * vx + vy * vy) + 1e-4
        dl = np.hypot(dx, dy)
        cosang = (vx * dx / dl + vy * dy / dl) / dist
        cono = np.clip((cosang - (1 - apertura)) / apertura, 0, 1) ** 1.6
        flicker = 1.0
        if i in (1, 2):  # lava: respiro irregolare, mai flash >3/s
            flicker = 0.88 + 0.12 * np.sin(t * 2.1 + i * 2.4) * np.sin(t * 0.9 + i)
        if i == 3:  # alone oro pulsa sul beat del ruggito
            flicker = 0.75 + 0.45 * np.exp(-((t % 1.5) - 0.55) ** 2 / 0.06)
        fase = fase_hg(np.clip(cosang, -1, 1)) * 4 * np.pi  # normalizzata ~1
        atten = inten * flicker * cono * fase / (1.0 + 2.6 * dist * dist)
        luce += atten[..., None] * np.array(col, np.float32)
    return luce


_CACHE = {}


def _campi_cache(h, w):
    """Campi statici una volta sola: quota, FBM densita', strie, luce per sorgente.

    Come le froxel cache dei motori veri: il costo per frame resta solo
    l'integrazione dei 64 micro-strati, non il rumore rigenerato.
    """
    key = (h, w)
    if key not in _CACHE:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        x, y = xx / w, yy / h
        _CACHE[key] = {
            "quota": np.exp(-np.maximum(1.0 - y, 0) * 2.2).astype(np.float32),
            "fbm": fbm(x * 3.2, y * 3.2, 3, seed=7).astype(np.float32),
            "strie": fbm(x * 14.0, y * 1.6, 2, seed=21).astype(np.float32),
            "luce": _campo_luce(x, y, 0.55),  # flicker al beat, scalato per frame
        }
    return _CACHE[key]


def integra_volume(h, w, t, densita_base=0.55, sigma=1.15):
    """Raymarch 64 micro-strati su griglia froxel (h,w) -> inscatter + trasmittanza."""
    c = _campi_cache(h, w)
    # respiro globale lava/alone sul beat, mai flash >3/s
    respiro = 0.92 + 0.18 * np.exp(-((t % 1.5) - 0.55) ** 2 / 0.08) + 0.04 * np.sin(t * 2.1)
    luce = c["luce"] * respiro
    inscatter = np.zeros((h, w, 3), np.float32)
    trasmittanza = np.ones((h, w), np.float32)
    dz = 1.0 / STRATI
    base = densita_base * c["quota"] * (0.75 + 0.55 * c["strie"])
    for s in range(STRATI):
        z = (s + 0.5) * dz
        # FBM scorrevole: roll intero per strato/tempo = densita' 3D animata
        n = np.roll(c["fbm"], (int(z * 40 - t * 6), int(z * 55)), axis=(0, 1))
        dens = base * (0.35 + 1.15 * n) * (1.0 - z * 0.25)
        step_t = np.exp(-sigma * dens * dz)
        inscatter += (trasmittanza * (1 - step_t))[..., None] * luce
        trasmittanza *= step_t
    return inscatter, trasmittanza


def braci(h, w, t, n=140, seed=2027):
    """Braci nel volume: salgono, ondeggiano, brillano di lava."""
    rng = np.random.default_rng(seed)
    bx, by, vel, fase = rng.random(n), rng.random(n), rng.uniform(0.05, 0.16, n), rng.uniform(0, 6.28, n)
    yy = (by - t * vel) % 1.0
    xx = (bx + 0.02 * np.sin(t * 1.7 + fase)) % 1.0
    layer = np.zeros((h, w, 3), np.float32)
    px = np.clip((xx * w).astype(int), 0, w - 1)
    py = np.clip((yy * h).astype(int), 0, h - 1)
    glow = 0.55 + 0.45 * np.sin(t * 3.0 + fase * 3.0)
    layer[py, px] += (glow[:, None] * np.array([1.0, 0.5, 0.16], np.float32))
    # alone morbido 3x3
    from PIL import Image, ImageFilter
    im = Image.fromarray(np.clip(layer * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2))
    return np.asarray(im, np.float32) / 255.0


def applica(frame_rgb, t):
    """frame float32 HxWx3 0..1 -> frame con luci volumetriche."""
    from PIL import Image
    h, w = frame_rgb.shape[:2]
    fh, fw = h // 3, w // 3  # griglia froxel 1/3 res, volume morbido
    inscatter, trasm = integra_volume(fh, fw, t)
    ins_up = np.asarray(Image.fromarray(np.clip(inscatter * 255, 0, 255).astype(np.uint8))
                        .resize((w, h), Image.BILINEAR), np.float32) / 255.0
    tr_up = np.asarray(Image.fromarray(np.clip(trasm * 255, 0, 255).astype(np.uint8))
                       .resize((w, h), Image.BILINEAR), np.float32) / 255.0
    # occlusione approssimata: le silhouette scure in primo piano velano meno
    lum = frame_rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    occ = np.clip(0.55 + lum * 0.9, 0.55, 1.0)
    out = frame_rgb * (0.88 + 0.12 * tr_up[..., None]) + ins_up * occ[..., None] * 0.38
    br = braci(fh, fw, t)
    br_up = np.asarray(Image.fromarray(np.clip(br * 255, 0, 255).astype(np.uint8))
                       .resize((w, h), Image.BILINEAR), np.float32) / 255.0
    out = out + br_up * 0.5
    # rolloff alte luci: il volume non deve sbiancare i personaggi
    out = np.where(out > 0.85, 0.85 + 0.15 * (1 - np.exp(-(out - 0.85) / 0.15)), out)
    return np.clip(out, 0, 1)


def metriche(frame_rgb):
    f = frame_rgb.astype(np.float32)
    mx, mn = f.max(2), f.min(2)
    sat = float(np.mean(np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)))
    lum = f @ np.array([0.299, 0.587, 0.114], np.float32)
    det = float((np.abs(np.diff(lum, axis=1)).mean() + np.abs(np.diff(lum, axis=0)).mean()) / 2)
    return {"saturazione": round(sat, 4), "dettaglio": round(det, 4),
            "contrasto": round(float(lum.std()), 4)}
