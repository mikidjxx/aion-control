"""AION VolumetricFog2 — nebbia volumetrica originale CPU (numpy).
Meccanismi generici reimplementati: integrazione densita' lungo il raggio
(16 step), estinzione Beer-Lambert, fase Henyey-Greenstein approssimata,
height fog, densita' fbm animata, sorgenti colorate (luna/torce/lava)
occluse dalla profondita' di scena. Nessun codice/asset proprietario.
Riferimenti solo per ruolo/licenza: Godot fog MIT, Blender volumetrics
GPL (esterno), OpenVDB MPL-2.0, three.js MIT.
"""
import numpy as np

def _hash(x, y):
    s = np.sin(x * 127.1 + y * 311.7) * 43758.5453
    return s - np.floor(s)

def _noise(x, y):
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a, b = _hash(xi, yi), _hash(xi + 1, yi)
    c, d = _hash(xi, yi + 1), _hash(xi + 1, yi + 1)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v

def fbm(x, y, octaves=4):
    tot, amp, f = 0.0, 0.5, 1.0
    for _ in range(octaves):
        tot = tot + amp * _noise(x * f, y * f)
        amp *= 0.5; f *= 2.03
    return tot

def volumetric_fog(img, depth, t, steps=16, density=0.55):
    """img float HxWx3 0..1, depth HxW 0 vicino..1 lontano, t secondi.
    Ritorna (immagine con fog, transmittanza media)."""
    h, w = depth.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h
    # sorgenti: luna alto-destra (blu), torce laterali (arancio), lava basso (rosso)
    lights = [
        (0.82, 0.08, np.array([0.45, 0.60, 1.00], np.float32), 1.15),
        (0.06, 0.55, np.array([1.00, 0.45, 0.12], np.float32), 0.85),
        (0.94, 0.55, np.array([1.00, 0.45, 0.12], np.float32), 0.85),
        (0.50, 1.05, np.array([1.00, 0.25, 0.05], np.float32), 0.95),
    ]
    g = 0.55  # Henyey-Greenstein: scattering in avanti
    inscatter = np.zeros((h, w, 3), np.float32)
    trans = np.ones((h, w), np.float32)
    dz = depth / steps
    for i in range(steps):
        z = (i + 0.5) * dz                      # profondita' del campione
        # densita': height fog (densa in basso) * fbm che deriva nel tempo
        n = fbm(u * 5 + t * 0.35 + z * 2.0, v * 5 - t * 0.12 + z * 1.5)
        dens = density * (0.25 + 0.75 * np.clip((v - 0.25) / 0.75, 0, 1) ** 1.5) * (0.45 + n)
        alpha = 1.0 - np.exp(-dens * dz * 2.2)  # Beer-Lambert
        # luce al campione: falloff + fase HG verso la camera
        col = np.zeros((h, w, 3), np.float32)
        for lx, ly, lc, inten in lights:
            d2 = (u - lx) ** 2 + (v - ly) ** 2 + (z * 0.6) ** 2
            cos_t = np.clip(1.0 - np.sqrt((u - lx) ** 2 + (v - ly) ** 2), -1, 1)
            phase = (1 - g * g) / np.maximum(1 + g * g - 2 * g * cos_t, 1e-3) ** 1.5
            col += lc * (inten * phase * 0.16 / (0.25 + d2 * 3.0))[..., None]
        col += np.array([0.16, 0.10, 0.30], np.float32)  # ambiente viola
        inscatter += (trans * alpha)[..., None] * col
        trans *= (1.0 - alpha)
    out = img * trans[..., None] + inscatter
    return np.clip(out, 0, 1), float(trans.mean())
