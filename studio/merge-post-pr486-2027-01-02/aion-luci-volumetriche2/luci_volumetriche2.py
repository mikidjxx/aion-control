#!/usr/bin/env python3
"""AION LuciVolumetriche2 — luci volumetriche originali dentro AION (CPU, zero GPU).

Meccanismi generici ricostruiti originalmente (nessun codice/asset esterno):
- Ray marching nel volume di nebbia/fumo con estinzione Beer-Lambert
- Fase di Henyey-Greenstein (forward scattering dei raggi di luna)
- Luci volumetriche: lava dal basso, shaft lunare diagonale, alone dorato ruggito
- Occlusione approssimata dalla mappa di profondita' della scena (i personaggi
  tagliano i raggi: god rays veri dietro le silhouette)
- Densita' procedurale: nebbia bassa sul fossato + pennacchi di fumo vulcanico
  animati nel tempo (noise sinusoidale multi-ottava, deterministico)
Software di riferimento solo per ruolo/licenza (non copiati): Blender volumetrics
GPL (processo esterno), Godot fog/volumetric fog MIT, three.js esempi MIT.
Qui: implementazione numpy originale integrabile nel motore AION.
"""
import numpy as np

# Invarianti arena AION
AION_H, RIVAL_H = 2.6, 4.2
SCALE = RIVAL_H / AION_H  # 1.615


def hg_phase(cos_theta, g=0.55):
    """Fase di Henyey-Greenstein normalizzata."""
    return (1 - g * g) / (4 * np.pi * (1 + g * g - 2 * g * cos_theta) ** 1.5)


def _noise(x, y, t):
    """Noise deterministico multi-ottava (seni incommensurabili)."""
    n = (np.sin(x * 6.1 + t * 0.7) * np.cos(y * 5.3 - t * 0.5)
         + 0.6 * np.sin(x * 13.7 - t * 1.1 + y * 9.2)
         + 0.35 * np.sin(x * 27.3 + y * 21.7 + t * 1.7))
    return 0.5 + 0.5 * n / 1.95


def scene_base(w, h, t):
    """Scena arena stilizzata + mappa profondita' (0 vicino, 1 lontano).
    Aion sinistra, rivale destra scala 1.615, 1 pinna megalodonte, niente testo."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = xx / w, yy / h
    # cielo notturno viola + aurora
    img = np.zeros((h, w, 3), np.float32)
    img[..., 0] = 0.10 + 0.10 * (1 - y)
    img[..., 1] = 0.05 + 0.16 * np.exp(-((y - 0.18) ** 2) / 0.01) * (0.6 + 0.4 * np.sin(x * 9 + t))
    img[..., 2] = 0.28 - 0.12 * y
    depth = np.full((h, w), 0.95, np.float32)
    # luna
    moon = (x - 0.78) ** 2 + (y - 0.14) ** 2 < 0.045 ** 2
    img[moon] = (0.95, 0.93, 0.82); depth[moon] = 0.98
    # vulcani lontani
    for cx, hh, col in [(0.16, 0.34, (0.16, 0.10, 0.22)), (0.86, 0.28, (0.13, 0.08, 0.19))]:
        cone = (y > 0.62 - hh + np.abs(x - cx) * 1.5) & (y < 0.62)
        img[cone] = col; depth[cone] = 0.85
        lava_top = cone & (y < 0.66 - hh + np.abs(x - cx) * 1.5)
        img[lava_top] = (1.0, 0.42, 0.08)
    # piattaforma arena + fossato turchese
    plat = y > 0.66
    img[plat] = (0.23, 0.16, 0.20); depth[plat] = 0.55 - 0.25 * (y[plat] - 0.66)
    moat = (y > 0.60) & (y <= 0.66)
    img[moat] = (0.05, 0.55, 0.58); depth[moat] = 0.62
    # esattamente 1 pinna megalodonte nel fossato
    fin = (np.abs(x - 0.52 - 0.05 * np.sin(t * 0.8)) < (0.635 - y) * 0.55) & (y > 0.585) & (y < 0.635)
    img[fin] = (0.20, 0.28, 0.34); depth[fin] = 0.58
    # crepe lava piattaforma
    crack = plat & (np.abs(np.sin(x * 34 + np.sin(y * 22) * 2)) > 0.996)
    img[crack] = (0.85, 0.38, 0.08)
    # personaggi: ellissoidi composti, acting ruggito/chest-beat
    roar = max(0.0, np.sin(t * 2.2)) ** 2
    beat = max(0.0, np.sin(t * 2.2 + 1.4)) ** 2

    def ell(cx, cy, rx, ry):
        return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1.0

    def shade(mask, col, cx):
        g = np.clip(1.15 - np.abs(x - cx) * 2.2, 0.45, 1.1)
        for c in range(3):
            img[..., c] = np.where(mask, col[c] * g, img[..., c])
        depth[mask] = 0.35

    # Aion sx 2.6m: corpo smoking, testa squalo grigio-blu, criniera oro
    ax, ay = 0.30, 0.66
    shade(ell(ax, ay - 0.13, 0.085, 0.15), (0.07, 0.07, 0.13), ax)          # smoking
    shade(ell(ax, ay - 0.335, 0.105, 0.095), (0.85, 0.58, 0.12), ax)        # criniera oro
    shade(ell(ax + 0.01, ay - 0.335, 0.072, 0.068), (0.32, 0.42, 0.52), ax) # testa squalo
    jaw = ell(ax + 0.035, ay - 0.285 - 0.012 * roar, 0.045, 0.026)
    shade(jaw, (0.25, 0.33, 0.42), ax)
    tooth = ell(ax + 0.062, ay - 0.298 - 0.012 * roar, 0.008, 0.014)         # 1 dente oro
    img[tooth] = (1.0, 0.78, 0.15); depth[tooth] = 0.34
    tie = ell(ax + 0.01, ay - 0.20, 0.016, 0.055)
    img[tie] = (0.95, 0.70, 0.12); depth[tie] = 0.34                          # cravatta oro
    arm = ell(ax + 0.10, ay - 0.24 - 0.05 * roar, 0.035, 0.09)
    shade(arm, (0.07, 0.07, 0.13), ax)
    # Rivale dx 4.2m (scala 1.615): gorilla carbone, petto tan
    rx_, ry_ = 0.70, 0.66
    rh = 0.28 * SCALE / 1.615 * 1.615  # altezza proporzionale
    shade(ell(rx_, ry_ - 0.20, 0.135, 0.235), (0.13, 0.11, 0.13), rx_)
    shade(ell(rx_ - 0.01, ry_ - 0.24, 0.085, 0.13), (0.62, 0.47, 0.34), rx_)  # petto tan
    shade(ell(rx_ - 0.02, ry_ - 0.475, 0.085, 0.078), (0.16, 0.13, 0.15), rx_)  # testa
    shade(ell(rx_ - 0.045, ry_ - 0.445, 0.05, 0.04), (0.55, 0.42, 0.32), rx_)   # muso
    eye = ell(rx_ - 0.055, ry_ - 0.495, 0.009, 0.009)  # solo occhio destro anatomico rosso
    img[eye] = (1.0, 0.12, 0.08); depth[eye] = 0.34
    scar = ell(rx_ + 0.005, ry_ - 0.495, 0.010, 0.004)  # sinistro cicatrice chiusa
    img[scar] = (0.35, 0.25, 0.22); depth[scar] = 0.34
    fist = ell(rx_ - 0.15, ry_ - 0.30 - 0.04 * beat, 0.05, 0.055)
    shade(fist, (0.13, 0.11, 0.13), rx_)
    return np.clip(img, 0, 1), depth, roar


def volumetric(img, depth, t, steps=26, roar=0.0):
    """Ray marching volumetrico: integra in-scattering lungo il raggio camera.
    Ritorna immagine con luci volumetriche (float, puo' superare 1 prima del tonemap)."""
    h, w = depth.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = xx / w, yy / h
    # direzione shaft lunare (dalla luna in alto a destra, diagonale)
    moon_dir = np.array([-0.55, 0.83], np.float32)
    cos_t = float(np.dot(moon_dir, [0.0, 1.0]))  # vista ~ +y schermo
    phase_moon = hg_phase(cos_t, 0.55) * 4 * np.pi
    acc = np.zeros((h, w, 3), np.float32)
    trans = np.ones((h, w), np.float32)
    dz = 1.0 / steps
    for i in range(steps):
        z = (i + 0.5) * dz
        # campione visibile solo se davanti alla superficie
        vis = z < depth
        if not vis.any():
            continue
        # densita': nebbia bassa + pennacchi fumo + strato alto sottile
        fog_low = np.exp(-((y - 0.64) ** 2) / 0.004) * 1.5
        plume = np.exp(-(((x - 0.16 - 0.05 * z) ** 2) / 0.006 + ((y - 0.30 - 0.15 * z) ** 2) / 0.03))
        plume2 = np.exp(-(((x - 0.86 + 0.04 * z) ** 2) / 0.005 + ((y - 0.36 - 0.12 * z) ** 2) / 0.025))
        dens = (0.16 + fog_low + 1.1 * plume + 0.9 * plume2) * (0.45 + 0.85 * _noise(x + z * 0.35, y - z * 0.2, t))
        dens = np.where(vis, dens, 0.0)
        # --- sorgenti ---
        # 1) shaft lunare: banda diagonale dalla luna, occlusa dalla profondita'
        shaft_coord = (x - 0.78) * moon_dir[1] - (y - 0.14) * moon_dir[0]
        shaft = np.exp(-(shaft_coord ** 2) / 0.012) * np.clip(1 - z, 0, 1)
        # ombra volumetrica: se la superficie e' vicina (personaggio) il raggio si taglia
        shadow = np.clip((depth - z) * 6.0, 0.15, 1.0)
        moon_light = shaft * shadow * phase_moon * 1.15
        # 2) lava dal basso: glow arancio che sale dal fossato/crepe
        lava = np.exp(-((y - 0.68) ** 2) / 0.02) * (0.75 + 0.25 * np.sin(t * 3 + x * 20)) * 0.55
        # 3) alone dorato ruggito tra i personaggi (pulsante sul picco)
        d2 = (x - 0.44) ** 2 + ((y - 0.36) * 1.6) ** 2 + (z - 0.35) ** 2 * 0.4
        gold = roar * 0.38 * np.exp(-d2 / 0.012)
        # 4) rim rosso-viola dietro il rivale
        d3 = (x - 0.74) ** 2 + ((y - 0.34) * 1.5) ** 2 + (z - 0.45) ** 2 * 0.4
        rim = 0.55 * np.exp(-d3 / 0.02)
        inscatter = np.empty((h, w, 3), np.float32)
        inscatter[..., 0] = moon_light * 0.75 + lava * 1.00 + gold * 1.00 + rim * 0.85
        inscatter[..., 1] = moon_light * 0.80 + lava * 0.42 + gold * 0.72 + rim * 0.25
        inscatter[..., 2] = moon_light * 1.00 + lava * 0.10 + gold * 0.20 + rim * 0.70
        sigma = dens * 1.35
        step_trans = np.exp(-sigma * dz)
        acc += (trans * (1 - step_trans))[..., None] * inscatter
        trans *= step_trans
    out = img * trans[..., None] + acc
    return out, trans


def tonemap(img):
    """Tonemap filmico semplice + gamma."""
    x = np.clip(img, 0, None)
    y = x / (x + 0.55) * 1.55
    return np.clip(y, 0, 1) ** (1 / 1.12)


def render_frame(w, h, t, with_volume=True):
    base, depth, roar = scene_base(w, h, t)
    if not with_volume:
        return tonemap(base * 1.15), base, depth
    vol, _ = volumetric(base, depth, t, roar=roar)
    return tonemap(vol), base, depth
