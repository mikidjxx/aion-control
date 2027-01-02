"""AION Volumetric Fog 3 - froxel volumetric fog originale (CPU, numpy).

Meccanismi generici ricostruiti originalmente (nessun codice copiato):
- griglia froxel (frustum voxel) stile motori moderni: densita' + luce
  in-scatter calcolate a bassa risoluzione 3D, integrazione front-to-back
  con transmittanza Beer-Lambert, upsample bilineare sul frame pieno.
- height fog esponenziale (densita' cresce verso il suolo/fossato),
- densita' fbm animata (value noise multi-ottava, deriva col vento),
- in-scattering da 3 sorgenti arena: luna (blu), lava fossato (arancio,
  dal basso), torce (calde laterali), fase Henyey-Greenstein approssimata,
- occlusione dalla mappa di profondita': la nebbia dietro i personaggi
  non li lava, quella davanti li avvolge parzialmente.

Riferimenti solo per ruolo/licenza: Godot volumetric fog (MIT),
Blender volumetrics (GPL, processo esterno), OpenVDB (MPL-2.0).
Zero GPU, zero asset esterni.
"""
import numpy as np

FROXEL_W, FROXEL_H, FROXEL_D = 45, 80, 24  # griglia froxel


def _value_noise(rng, h, w, cells):
    g = rng.random((cells + 1, cells + 1)).astype(np.float32)
    ys = np.linspace(0, cells, h, dtype=np.float32)
    xs = np.linspace(0, cells, w, dtype=np.float32)
    y0 = np.minimum(np.floor(ys).astype(int), cells - 1)
    x0 = np.minimum(np.floor(xs).astype(int), cells - 1)
    fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    a = g[np.ix_(y0, x0)]; b = g[np.ix_(y0, x0 + 1)]
    c = g[np.ix_(y0 + 1, x0)]; d = g[np.ix_(y0 + 1, x0 + 1)]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(rng, h, w, octaves=(3, 6, 12, 24)):
    out = np.zeros((h, w), np.float32); amp = 0.55; tot = 0.0
    for cells in octaves:
        out += amp * _value_noise(rng, h, w, cells); tot += amp; amp *= 0.55
    return out / tot


def depth_proxy(rgb):
    """Profondita' 0..1 (0 vicino, 1 lontano) da luminanza + verticale.

    Proxy dichiarato: cielo lontano, suolo vicino, soggetti scuri vicini.
    In produzione va sostituita dalla depth vera Godot/Blender.
    """
    lum = rgb.mean(axis=2)
    h = rgb.shape[0]
    vert = np.linspace(1.0, 0.15, h, dtype=np.float32)[:, None]
    depth = 0.55 * vert + 0.45 * np.clip(lum * 1.4, 0, 1)
    return np.clip(depth, 0.05, 1.0).astype(np.float32)


def _resize(a, h, w):
    """Resize bilineare numpy (a: HxW o HxWxC)."""
    ah, aw = a.shape[:2]
    ys = np.linspace(0, ah - 1, h).astype(np.float32)
    xs = np.linspace(0, aw - 1, w).astype(np.float32)
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    y1 = np.minimum(y0 + 1, ah - 1); x1 = np.minimum(x0 + 1, aw - 1)
    fy = (ys - y0); fx = (xs - x0)
    if a.ndim == 3:
        fy = fy[:, None, None]; fx = fx[None, :, None]
    else:
        fy = fy[:, None]; fx = fx[None, :]
    top = a[np.ix_(y0, x0)] * (1 - fx) + a[np.ix_(y0, x1)] * fx if a.ndim == 2 \
        else a[y0][:, x0] * (1 - fx) + a[y0][:, x1] * fx
    bot = a[np.ix_(y1, x0)] * (1 - fx) + a[np.ix_(y1, x1)] * fx if a.ndim == 2 \
        else a[y1][:, x0] * (1 - fx) + a[y1][:, x1] * fx
    return top * (1 - fy) + bot * fy


def froxel_fog(rgb, t=0.0, density_scale=1.0, seed=7):
    """Applica volumetric fog froxel a rgb float32 0..1 HxWx3.

    Ritorna (out, stats): stats con transmittanza media e copertura fog.
    """
    h, w = rgb.shape[:2]
    depth = depth_proxy(rgb)
    # --- griglia froxel: densita' per slice di profondita' ---
    rng = np.random.default_rng(seed)
    base_noise = fbm(rng, FROXEL_H, FROXEL_W)
    # deriva vento: shift orizzontale del rumore nel tempo
    shift = int(t * 3) % FROXEL_W
    noise = np.roll(base_noise, shift, axis=1)
    yy = np.linspace(0, 1, FROXEL_H, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, FROXEL_W, dtype=np.float32)[None, :]
    height_fog = np.exp(-(1.0 - yy) * 2.6)          # densa in basso
    # sorgenti in-scatter (posizioni normalizzate x,y)
    def glow(cx, cy, r):
        d2 = (xx - cx) ** 2 + (yy - cy) ** 2
        return np.exp(-d2 / (r * r)).astype(np.float32)
    moon = glow(0.78, 0.10, 0.55)[:, :, None] * np.array([0.45, 0.58, 0.95], np.float32)
    lava = glow(0.50, 1.05, 0.75)[:, :, None] * np.array([1.00, 0.42, 0.12], np.float32)
    torch = (glow(0.06, 0.55, 0.35) + glow(0.94, 0.55, 0.35))[:, :, None] \
        * np.array([1.00, 0.62, 0.25], np.float32)
    ambient = np.array([0.20, 0.17, 0.42], np.float32)  # viola arena
    pulse = 0.85 + 0.30 * np.sin(t * 2.4)               # respiro lava
    inscatter_src = ambient + moon * 0.9 + lava * pulse * 0.55 + torch * 0.7

    # integrazione front-to-back sulle slice froxel
    accum_rgb = np.zeros((FROXEL_H, FROXEL_W, 3), np.float32)
    transmittance = np.ones((FROXEL_H, FROXEL_W), np.float32)
    slice_depth = (np.arange(FROXEL_D, dtype=np.float32) + 0.5) / FROXEL_D
    for i, sd in enumerate(slice_depth):
        # densita': height fog + rumore che si muove con la profondita'
        n = np.roll(noise, i // 3, axis=1)
        dens = (0.25 + 0.75 * n) * height_fog * (0.35 + 0.65 * sd)
        dens = dens * density_scale * 0.085
        alpha = 1.0 - np.exp(-dens)                      # Beer-Lambert
        # fase HG semplificata: piu' luce guardando verso la luna (alto dx)
        phase = 0.75 + 0.45 * sd
        accum_rgb += (transmittance * alpha)[:, :, None] * inscatter_src * phase
        transmittance *= (1.0 - alpha)

    # upsample froxel -> frame pieno
    fog_rgb = _resize(accum_rgb, h, w)
    fog_t = _resize(transmittance, h, w)
    # occlusione depth: davanti ai soggetti vicini solo fog parziale
    occ = np.clip(depth * 1.7, 0.12, 1.0)
    eff_t = 1.0 - (1.0 - fog_t) * occ
    out = rgb * eff_t[:, :, None] + fog_rgb * occ[:, :, None]
    stats = {
        "transmittanza_media": float(fog_t.mean()),
        "copertura_fog": float((1.0 - fog_t).mean()),
        "froxels": FROXEL_W * FROXEL_H * FROXEL_D,
    }
    return np.clip(out, 0, 1), stats
