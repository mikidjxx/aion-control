#!/usr/bin/env python3
"""PostProcessing3 — logiche/app/software di post-processing integrate in AION.

Meccanismi generici ricostruiti originalmente (nessun codice/asset copiato):
- Blender Compositor / Natron (GPL, solo processo esterno): grafo di pass
  ordinati, ognuno abilitabile, con parametri e tempi misurati.
- OpenColorIO (BSD-3): gestione colore — lavoro in luce lineare float32,
  encode sRGB solo alla fine.
- DaVinci Resolve / darktable (logiche generiche): lift/gamma/gain,
  qualifier HSL, vibrance protetta.
- UnrealBloom / three.js (MIT): bloom multi-scala con soglia morbida.
- AMD FidelityFX CAS (MIT): sharpening adattivo al contrasto.
- ACES filmic (approssimazione pubblica): tonemap cinematografico.
- Halation / grana pellicola / aberrazione cromatica radiale / vignetta.
- LUT 3D compilata (regola Mirko 64 micro-strati -> precisione compilata):
  la parte puntuale della catena viene cotta in LUT 33^3 e verificata.

Solo numpy + Pillow. Zero spend, niente carta, nessun asset esterno.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageFilter

# ---------------------------------------------------------------- registro
REGISTRO_SOFTWARE = [
    {"software": "Blender Compositor", "licenza": "GPL-3", "uso": "processo esterno separato",
     "logica_replicata": "grafo pass ordinati abilitabili con parametri"},
    {"software": "Natron", "licenza": "GPL-2", "uso": "processo esterno separato",
     "logica_replicata": "nodi comp float, cache per pass"},
    {"software": "OpenColorIO", "licenza": "BSD-3", "uso": "incorporabile con notice",
     "logica_replicata": "luce lineare float32, encode sRGB finale"},
    {"software": "OpenImageIO", "licenza": "Apache-2.0/BSD-3", "uso": "incorporabile con notice",
     "logica_replicata": "buffer float, operazioni per canale"},
    {"software": "FFmpeg filtri", "licenza": "LGPL-2.1+", "uso": "processo esterno",
     "logica_replicata": "catena filtri dichiarativa, loudnorm audio"},
    {"software": "darktable / RawTherapee", "licenza": "GPL-3", "uso": "processo esterno separato",
     "logica_replicata": "lift/gamma/gain, qualifier HSL, vibrance"},
    {"software": "three.js postprocessing", "licenza": "MIT", "uso": "incorporabile con notice",
     "logica_replicata": "bloom multi-scala soglia morbida, vignetta, grana"},
    {"software": "AMD FidelityFX CAS", "licenza": "MIT", "uso": "incorporabile con notice",
     "logica_replicata": "sharpening adattivo al contrasto locale"},
    {"software": "G'MIC", "licenza": "CeCILL", "uso": "processo esterno separato",
     "logica_replicata": "dettaglio multi-scala mascherato anti-alone"},
]

# ---------------------------------------------------------------- utilita'
def srgb_to_linear(a: np.ndarray) -> np.ndarray:
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(a: np.ndarray) -> np.ndarray:
    a = np.clip(a, 0.0, None)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def _box_blur_axis(a: np.ndarray, r: int, axis: int) -> np.ndarray:
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r, r)
    ap = np.pad(a, pad, mode="edge")
    c = np.cumsum(ap, axis=axis, dtype=np.float64)
    c = np.pad(c, [(1, 0) if i == axis else (0, 0) for i in range(a.ndim)])
    hi = [slice(None)] * a.ndim
    lo = [slice(None)] * a.ndim
    hi[axis] = slice(2 * r + 1, None)
    lo[axis] = slice(None, -(2 * r + 1))
    return ((c[tuple(hi)] - c[tuple(lo)]) / (2 * r + 1)).astype(np.float32)


def blur(a: np.ndarray, radius: float) -> np.ndarray:
    """Gaussiana approssimata float32: 3 box blur separabili (integrale),
    veloce su CPU e senza quantizzazione uint8 intermedia."""
    if radius <= 0:
        return a.copy()
    r = max(1, int(round(radius)))
    out = a.astype(np.float32)
    for _ in range(3):
        out = _box_blur_axis(out, r, axis=1)
        out = _box_blur_axis(out, r, axis=0)
    return out


def luminance(a: np.ndarray) -> np.ndarray:
    return a @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def aces_filmic(x: np.ndarray) -> np.ndarray:
    """Approssimazione ACES (Narkowicz): monotona, spalle morbide."""
    return np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)


# ---------------------------------------------------------------- pass puntuali
def esposizione_bilanciamento(a, ev=0.25, wb=(1.04, 1.0, 0.96)):
    return a * (2.0 ** ev) * np.array(wb, dtype=np.float32)


def lift_gamma_gain(a, lift=(0.012, 0.004, 0.030), gamma=(1.06, 1.03, 0.98),
                    gain=(1.10, 1.04, 0.94)):
    """Ombre viola / alte luci oro (split-tone AION) in luce lineare."""
    lift = np.array(lift, dtype=np.float32)
    gamma = np.array(gamma, dtype=np.float32)
    gain = np.array(gain, dtype=np.float32)
    a = a * gain + lift * (1.0 - np.clip(a, 0, 1))
    return np.clip(a, 0, None) ** (1.0 / gamma)


def vibrance_qualifier(a, forza=0.25, freno_ciano=0.35):
    """Vibrance protetta: spinge i poco saturi, frena i gia' saturi e il
    ciano eccessivo su Aion (qualifier per tinta, logica darktable)."""
    mx, mn = a.max(2, keepdims=True), a.min(2, keepdims=True)
    sat = (mx - mn) / np.maximum(mx, 1e-6)
    mean = a.mean(2, keepdims=True)
    amt = 1.0 + forza * (1.0 - sat) ** 1.5
    out = mean + (a - mean) * amt
    # qualifier ciano: verde+blu alti, rosso basso -> desatura quel settore
    ciano = np.clip(np.minimum(a[..., 1], a[..., 2]) - a[..., 0], 0, 1)
    out[..., 1] -= ciano * freno_ciano * 0.35
    out[..., 2] -= ciano * freno_ciano * 0.18
    return np.clip(out, 0, None)


def grade_puntuale(a):
    """Parte puntuale compilabile in LUT (input/output display sRGB 0..1)."""
    lin = srgb_to_linear(np.clip(a, 0, 1))
    lin = esposizione_bilanciamento(lin)
    lin = lift_gamma_gain(lin)
    lin = vibrance_qualifier(lin)
    # ACES e' display-referred: niente encode sRGB dopo (prima iterazione
    # sovraesposta con clipping 46%, corretta e riverificata)
    out = aces_filmic(lin * 1.05)
    s_curve = out * out * (3 - 2 * out)
    out = out * 0.65 + s_curve * 0.35
    lum = luminance(out)[..., None]
    return np.clip(lum + (out - lum) * 0.78, 0, 1)


# ---------------------------------------------------------------- LUT 3D
def compila_lut(n=33):
    ax = np.linspace(0, 1, n, dtype=np.float32)
    r, g, b = np.meshgrid(ax, ax, ax, indexing="ij")
    grid = np.stack([r, g, b], axis=-1).reshape(-1, 3)
    return grade_puntuale(grid.reshape(-1, 1, 3)).reshape(n, n, n, 3).astype(np.float32)


def applica_lut(a, lut):
    n = lut.shape[0]
    x = np.clip(a, 0, 1) * (n - 1)
    i0 = np.floor(x).astype(np.int32)
    i1 = np.minimum(i0 + 1, n - 1)
    f = x - i0
    out = np.zeros_like(a)
    for dr in (0, 1):
        for dg in (0, 1):
            for db in (0, 1):
                w = ((f[..., 0] if dr else 1 - f[..., 0])
                     * (f[..., 1] if dg else 1 - f[..., 1])
                     * (f[..., 2] if db else 1 - f[..., 2]))[..., None]
                idx = (i1 if dr else i0, i1 if dg else i0, i1 if db else i0)
                out += w * lut[idx[0][..., 0], idx[1][..., 1], idx[2][..., 2]]
    return out


# ---------------------------------------------------------------- pass spaziali
def dettaglio_multiscala(a, scale=((1.0, 0.8), (2.5, 0.5), (6.0, 0.3)),
                         tetto=0.10):
    """Dettaglio multi-scala su luminanza con maschera anti-alone:
    dove il gradiente e' gia' forte il boost si riduce (logica G'MIC)."""
    lum = luminance(a)
    det = np.zeros_like(lum)
    for r, w in scale:
        det += w * (lum - blur(lum, r))
    gx = np.abs(np.gradient(lum, axis=1))
    gy = np.abs(np.gradient(lum, axis=0))
    grad = gx + gy
    maschera = 1.0 / (1.0 + grad * 26.0)          # anti-alone sui bordi duri
    det = np.clip(det * maschera, -tetto, tetto)
    ratio = np.clip(1.0 + det / np.maximum(lum, 0.10), 0.68, 1.45)
    return np.clip(a * ratio[..., None], 0, 1.25)


def cas_sharpen(a, forza=0.5):
    """Contrast Adaptive Sharpening: sharpen solo dove il contrasto locale
    lo consente, niente overshoot su bordi gia' netti."""
    lum = luminance(a)
    b = blur(lum, 1.0)
    locale_max = np.maximum(lum, b)
    locale_min = np.minimum(lum, b)
    amp = np.clip(np.minimum(locale_min, 1 - locale_max)
                  / np.maximum(locale_max, 1e-4), 0, 1)
    peso = -forza * np.sqrt(amp)
    sharp_lum = (lum + peso * b) / np.maximum(1.0 + peso, 1e-4)
    ratio = np.clip(sharp_lum / np.maximum(lum, 0.05), 0.6, 1.7)
    return np.clip(a * ratio[..., None], 0, 1.25)


def bloom_multiscala(a, soglia=0.62, ginocchio=0.28, forza=0.3):
    """Bloom Unreal/three.js: estrazione alte luci a ginocchio morbido,
    piramide di blur, somma pesata. In luce display per controllo clipping."""
    lum = luminance(a)
    soft = np.clip((lum - soglia + ginocchio) / (2 * ginocchio), 0, 1)
    maschera = (soft * soft * (3 - 2 * soft))[..., None]
    alte = a * maschera
    out = a.copy()
    for r, w in [(2, 0.30), (5, 0.28), (11, 0.24), (23, 0.18)]:
        out += blur(alte, r) * (forza * w)
    return out


def halation(a, forza=0.15):
    """Alone caldo rosso/arancio attorno alle alte luci (pellicola)."""
    lum = luminance(a)
    alte = np.clip(lum - 0.68, 0, 1) ** 2
    alone = blur(alte, 7.0)
    tinta = np.array([1.0, 0.38, 0.14], dtype=np.float32)
    return a + alone[..., None] * tinta * forza


def aberrazione_cromatica(a, forza_px=0.8):
    """Shift radiale R/B opposti, crescente verso i bordi (lente)."""
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = (w - 1) / 2, (h - 1) / 2
    dx, dy = (xx - cx) / cx, (yy - cy) / cy
    r2 = dx * dx + dy * dy
    out = a.copy()
    for canale, segno in [(0, 1.0), (2, -1.0)]:
        sx = xx + dx * r2 * forza_px * segno
        sy = yy + dy * r2 * forza_px * segno
        x0 = np.clip(np.floor(sx).astype(np.int32), 0, w - 2)
        y0 = np.clip(np.floor(sy).astype(np.int32), 0, h - 2)
        fx, fy = sx - x0, sy - y0
        ch = a[..., canale]
        out[..., canale] = (
            ch[y0, x0] * (1 - fx) * (1 - fy) + ch[y0, x0 + 1] * fx * (1 - fy)
            + ch[y0 + 1, x0] * (1 - fx) * fy + ch[y0 + 1, x0 + 1] * fx * fy)
    return out


def vignetta(a, forza=0.25):
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = (xx / w - 0.5) * 2, (yy / h - 0.5) * 2
    v = 1.0 - forza * np.clip((dx * dx + dy * dy) / 2, 0, 1) ** 1.4
    return a * v[..., None]


def grana_temporale(a, frame_idx=0, sigma=0.016, seed=20270102):
    """Grana pellicola: seed diverso per frame (mai congelata), piu'
    visibile nei mezzitoni, quasi assente in nero/bianco pieni."""
    rng = np.random.default_rng(seed + frame_idx * 7919)
    lum = luminance(a)
    peso = 4.0 * np.clip(lum, 0, 1) * (1 - np.clip(lum, 0, 1))
    rumore = rng.standard_normal(lum.shape).astype(np.float32)
    return a + (rumore * sigma * peso)[..., None]


def dof_radiale(a, forza=0.5):
    """DOF proxy radiale (nodo disponibile, spento di default nella proof:
    senza depth vera rischia di sfocare i personaggi ai bordi)."""
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = (xx / w - 0.5) * 2, (yy / h - 0.5) * 2
    maschera = np.clip((dx * dx + dy * dy) - 0.55, 0, 1)[..., None] * forza
    return a * (1 - maschera) + blur(a, 4.0) * maschera


# ---------------------------------------------------------------- pipeline
@dataclass
class Pass:
    nome: str
    fn: object
    abilitato: bool = True
    kwargs: dict = field(default_factory=dict)


class PipelinePost:
    """Grafo pass ordinati stile compositor: tempi per pass, toggle,
    LUT compilata per la parte puntuale (precisione 64 strati compilata)."""

    def __init__(self, usa_lut=True):
        self.lut = compila_lut(33) if usa_lut else None
        self.pass_list = [
            Pass("grade_puntuale_lut", None),               # speciale: LUT/diretto
            Pass("dettaglio_multiscala", dettaglio_multiscala),
            Pass("cas_sharpen", cas_sharpen),
            Pass("bloom_multiscala", bloom_multiscala),
            Pass("halation", halation),
            Pass("aberrazione_cromatica", aberrazione_cromatica),
            Pass("vignetta", vignetta),
            Pass("dof_radiale", dof_radiale, abilitato=False),
            Pass("grana_temporale", grana_temporale),
        ]
        self.tempi_ms = {}

    def run(self, a_uint8: np.ndarray, frame_idx=0) -> np.ndarray:
        a = a_uint8.astype(np.float32) / 255.0
        for p in self.pass_list:
            if not p.abilitato:
                continue
            t0 = time.perf_counter()
            if p.nome == "grade_puntuale_lut":
                a = applica_lut(a, self.lut) if self.lut is not None else grade_puntuale(a)
            elif p.nome == "grana_temporale":
                a = p.fn(a, frame_idx=frame_idx, **p.kwargs)
            else:
                a = p.fn(a, **p.kwargs)
            self.tempi_ms[p.nome] = round((time.perf_counter() - t0) * 1000, 2)
        return (np.clip(a, 0, 1) * 255).round().astype(np.uint8)


# ---------------------------------------------------------------- metriche gate
def metrics(a_uint8: np.ndarray) -> dict:
    """Stesse definizioni del Monitor Qualita' AION."""
    a = a_uint8.astype(np.float32) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = float(((mx - mn) / np.maximum(mx, 1e-6)).mean())
    g = a.mean(2)
    grad = float((np.abs(np.diff(g, axis=1)).mean()
                  + np.abs(np.diff(g, axis=0)).mean()) / 2)
    clipping = float(((a >= 0.996) | (a <= 0.004)).mean())
    return {"saturazione": round(sat, 4),
            "dettaglio_gradiente": round(grad, 4),
            "contrasto": round(float(g.std()), 4),
            "clipping": round(clipping, 4)}
