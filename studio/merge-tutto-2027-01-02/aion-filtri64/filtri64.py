#!/usr/bin/env python3
"""AION Filtri64 — stack correzione colore a 64 micro-strati (non 7 grossolani).

Idea Mirko: tanti strati piccoli = piu' precisione. Ogni strato muove
l'immagine di pochissimo (delta medio misurato per strato), con guard
anti-clipping e protezione alte luci interleaved, invece di 7 operazioni
forti che clippano e spostano la tinta.

8 gruppi x 8 strati = 64:
  1-8   white balance adattivo micro (ricalcola le medie a ogni strato)
  9-16  curva tonale S micro + lift neri graduale
 17-24  vibrance selettiva per 8 bande di tinta (protezione saturi)
 25-32  split-tone per 8 zone di luminanza (ombre viola-blu, alte oro)
 33-40  dettaglio multi-scala (unsharp 8 raggi, maschera bordi)
 41-48  denoise/bloom/vignetta micro
 49-56  highlight rolloff soft-knee + recupero ombre
 57-64  polish finale: gamma fine, cap saturazione, dither anti-banding,
        guard clipping

Solo numpy/OpenCV/Pillow gia' presenti. Zero spend, CPU leggera.
Licenze: OpenCV Apache-2.0, Pillow HPND, codice originale AION.
"""
import sys
sys.path.insert(0, "/home/hatch/workspace/aion-tool-install/vendor")
import numpy as np
import cv2

LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)


def _lum(img):
    return img @ LUM


def _soft_clip(img, knee=0.96):
    """Soft-knee: comprime dolcemente sopra knee, niente clipping duro."""
    over = np.maximum(img - knee, 0.0)
    return np.where(img > knee, knee + over / (1.0 + over / max(1e-6, (1.0 - knee))), img)


def _soft_clip_lum(img, knee=0.96):
    lum = _lum(img)
    target = _soft_clip(lum, knee)
    scale = np.where(lum > 1e-6, target / np.maximum(lum, 1e-6), 1.0)
    return img * scale[..., None]


def _guard(img):
    return np.clip(_soft_clip_lum(img), 0.0, 1.0)


# ---------- singoli micro-strati (img float32 0..1) ----------
def _wb_micro(img, step):
    means = img.reshape(-1, 3).mean(axis=0)
    gray = means.mean()
    # totale ~24% gray-world diviso in 8 passi adattivi
    gains = 1.0 + 0.018 * (gray / np.maximum(means, 1e-6) - 1.0)
    return img * gains


def _scurve_micro(img, step):
    # S-curve totale ampiezza 0.10 divisa in 8, lift neri totale 0.024
    return img + (0.10 / 8.0) * np.sin((img - 0.5) * np.pi) * 0.5 + (0.024 / 8.0) * (1.0 - img) ** 2


def _vibrance_band(img, band):
    hsv = cv2.cvtColor((np.clip(img, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    h, s = hsv[..., 0], hsv[..., 1] / 255.0
    center = band * 22.5  # 8 bande su 0..180
    dist = np.minimum(np.abs(h - center), 180 - np.abs(h - center))
    mask = np.exp(-(dist / 16.0) ** 2) * (1.0 - s) ** 1.5  # protegge gia' saturi
    lum = _lum(img)[..., None]
    return lum + (img - lum) * (1.0 + 0.34 * mask[..., None])


def _split_zone(img, zone):
    lum = _lum(img)
    lo, hi = zone / 8.0, (zone + 1) / 8.0
    mask = np.clip(1.0 - np.abs(lum - (lo + hi) / 2) / (1.0 / 8.0), 0, 1)
    t = zone / 7.0  # 0 ombre -> 1 alte luci
    tint = np.array([-0.010 + 0.022 * t, -0.002 + 0.006 * t, 0.016 - 0.026 * t], np.float32)
    return img + mask[..., None] * tint * 0.28


def _detail_scale(img, step):
    sigma = 0.6 + step * 0.55
    lum = _lum(img)
    detail = lum - cv2.GaussianBlur(lum, (0, 0), sigma)
    detail = 0.10 * np.tanh(detail / 0.10)  # cap morbido anti-overshoot
    edge = np.clip(np.abs(detail) * 6.0, 0, 1)  # solo bordi veri
    forza = 0.88 / (1.0 + step * 0.38)  # scale grandi = passi piu' fini
    fattore = 1.0 + forza * (detail / (lum + 0.08)) * (0.55 + 0.45 * edge)
    return img * np.clip(fattore, 0.80, 1.25)[..., None]  # moltiplicativo: tinta intatta


def _denoise_bloom_vignette(img, step, shape):
    if step % 3 == 0:  # denoise micro blend a mezza risoluzione (CPU leggera)
        small = cv2.resize((np.clip(img, 0, 1) * 255).astype(np.uint8), None, fx=0.5, fy=0.5)
        smooth = cv2.bilateralFilter(small, 5, 22, 22).astype(np.float32) / 255.0
        smooth = cv2.resize(smooth, (img.shape[1], img.shape[0]))
        return img * 0.92 + smooth * 0.08
    if step % 3 == 1:  # bloom alte luci micro
        lum = _lum(img)
        hi = np.clip(lum - 0.72, 0, None)[..., None] * img
        return img + cv2.GaussianBlur(hi, (0, 0), 6.0) * 0.22
    # vignetta graduale (maschera cachata per forma)
    return img * _vignette_mask(shape)[..., None]


_VIGNETTE_CACHE = {}


def _vignette_mask(shape):
    key = shape[:2]
    if key not in _VIGNETTE_CACHE:
        h, w = key
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r2 = ((xx / w - 0.5) * 2) ** 2 + ((yy / h - 0.5) * 2) ** 2
        _VIGNETTE_CACHE[key] = 1.0 - 0.018 * np.clip(r2 - 0.55, 0, None)
    return _VIGNETTE_CACHE[key]


def _rolloff_shadow(img, step):
    if step % 2 == 0:  # highlight rolloff soft-knee progressivo
        return _soft_clip_lum(img, knee=0.975 - step * 0.006)
    lum = _lum(img)[..., None]  # recupero ombre in scala, tinta intatta
    return img * (1.0 + np.clip(0.28 - lum, 0, None) * 0.16)


def _polish(img, step, rng):
    if step == 0:
        return np.power(np.clip(img, 0, 1), 0.995)
    if step == 1:  # color balance fine via ciano Aion
        return img * np.array([1.006, 1.0, 0.994], np.float32)
    if step == 2:  # cap saturazione per-pixel (niente esplosioni)
        lum = _lum(img)[..., None]
        sat = np.abs(img - lum).max(axis=2, keepdims=True)
        excess = np.clip(sat - 0.58, 0, None)
        factor = 1.0 - np.clip(excess / np.maximum(sat, 1e-6), 0, 1) * 0.20
        return lum + (img - lum) * factor
    if step == 3:  # contrasto locale finissimo
        lum = _lum(img)
        return img * (1.0 + np.clip((lum - cv2.GaussianBlur(lum, (0, 0), 3.0)) / (lum + 0.08), -0.2, 0.2) * 0.08)[..., None]
    if step == 4:  # dither anti-banding +-0.5 LSB
        return img + (rng.random(img.shape[:2])[..., None].astype(np.float32) - 0.5) / 255.0
    if step == 5:  # lift mezzitoni
        lum = _lum(img)[..., None]
        return img * (1.0 + np.exp(-((lum - 0.45) / 0.22) ** 2) * 0.014)
    if step == 6:  # guard clipping alte
        return _soft_clip_lum(img, knee=0.955)
    return np.clip(img, 0.0, 1.0)  # clamp finale


GRUPPI = [
    ("wb_adattivo", lambda img, i, rng: _wb_micro(img, i)),
    ("curva_tonale", lambda img, i, rng: _scurve_micro(img, i)),
    ("vibrance_bande_tinta", lambda img, i, rng: _vibrance_band(img, i)),
    ("split_tone_zone", lambda img, i, rng: _split_zone(img, i)),
    ("dettaglio_multiscala", lambda img, i, rng: _detail_scale(img, i)),
    ("denoise_bloom_vignetta", lambda img, i, rng: _denoise_bloom_vignette(img, i, img.shape)),
    ("rolloff_ombre", lambda img, i, rng: _rolloff_shadow(img, i)),
    ("polish_finale", lambda img, i, rng: _polish(img, i, rng)),
]


def applica_64(rgb_uint8, seed=20270102):
    """Ritorna (uint8 corretto, registro 64 strati con delta medio)."""
    img = rgb_uint8.astype(np.float32) / 255.0
    rng = np.random.default_rng(seed)
    registro = []
    n = 0
    for nome_gruppo, fn in GRUPPI:
        for i in range(8):
            n += 1
            prima = img
            img = fn(img, i, rng)
            if i == 7:
                img = _guard(img)  # guard anti-clipping a fine gruppo
            delta = float(np.abs(img - prima).mean() * 255.0)
            registro.append({"strato": n, "gruppo": nome_gruppo, "passo": i + 1,
                             "delta_medio_lsb": round(delta, 3)})
    out = np.clip(np.round(img * 255.0), 0, 255).astype(np.uint8)
    return out, registro


def applica_7(rgb_uint8):
    """Baseline vecchia: 7 operazioni forti (WB, CLAHE, gamma, S-curve,
    saturazione, unsharp, vignetta). Ritorna (uint8, delta per operazione)."""
    img = rgb_uint8.astype(np.float32) / 255.0
    deltas = []

    def step(fn):
        nonlocal img
        prima = img
        img = np.clip(fn(img), 0, 1)
        deltas.append(round(float(np.abs(img - prima).mean() * 255.0), 3))

    def wb(x):
        means = x.reshape(-1, 3).mean(axis=0)
        gains = 1.0 + 0.30 * (means.mean() / np.maximum(means, 1e-6) - 1.0)
        return x * gains
    step(wb)
    def clahe(x):
        lab = cv2.cvtColor((x * 255).astype(np.uint8), cv2.COLOR_RGB2LAB)
        l, a, b = cv2.split(lab)
        l = cv2.createCLAHE(clipLimit=1.4, tileGridSize=(8, 8)).apply(l)
        return cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2RGB).astype(np.float32) / 255.0
    step(clahe)
    step(lambda x: np.power(x, 0.97))
    step(lambda x: x + 0.07 * np.sin((x - 0.5) * np.pi) * 0.5 + 0.03 * (1 - x) ** 2)
    def sat(x):
        lum = _lum(x)[..., None]
        return lum + (x - lum) * 1.18
    step(sat)
    def unsharp(x):
        return x + (x - cv2.GaussianBlur(x, (0, 0), 2.0)) * 0.55
    step(unsharp)
    def vignette(x):
        h, w = x.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r2 = ((xx / w - 0.5) * 2) ** 2 + ((yy / h - 0.5) * 2) ** 2
        return x * (1.0 - 0.20 * np.clip(r2 - 0.55, 0, None))[..., None]
    step(vignette)
    return np.clip(np.round(img * 255.0), 0, 255).astype(np.uint8), deltas


def metriche(rgb):
    f = rgb.astype(np.float32) / 255.0
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    gx = np.abs(np.diff(gray, axis=1)).mean(); gy = np.abs(np.diff(gray, axis=0)).mean()
    return {
        "saturazione": round(float(hsv[..., 1].mean() / 255.0), 4),
        "contrasto_std": round(float(gray.std()), 4),
        "luminanza_media": round(float(gray.mean()), 4),
        "dettaglio_gradiente": round(float((gx + gy) / 2), 4),
        "clipping_pct": round(float(((f <= 0.004) | (f >= 0.996)).mean() * 100), 2),
        "clipping_alte_pct": round(float((f >= 0.996).mean() * 100), 2),
        "livelli_unici": int(len(np.unique(rgb))),
    }


def hue_shift_medio(prima, dopo):
    """Shift tinta medio in gradi sui pixel abbastanza saturi (identita')."""
    def hue_sat(x):
        hsv = cv2.cvtColor(x, cv2.COLOR_RGB2HSV).astype(np.float32)
        return hsv[..., 0] * 2.0, hsv[..., 1]
    h1, s1 = hue_sat(prima); h2, _ = hue_sat(dopo)
    d = np.abs(h1 - h2); d = np.minimum(d, 360 - d)
    mask = s1 > 60
    return round(float(d[mask].mean()), 3) if mask.any() else 0.0
