"""Completamento25-30 AION: ottimizzatore di completamento a 64 micro-strati.

Fonde in una passata unica le logiche gia' provate in AION (post 64 strati,
qualifier colori, dettaglio locale multi-scala, bloom selettivo, grade filmico)
e le ottimizza con ricerca su griglia contro il benchmark Mecha Cat.
Codice originale, solo numpy/Pillow, zero GPU, zero spend.
Regole Mirko: 64 micro-strati (8 famiglie x 8 passi), invarianti arena
(Aion sx 2,6m 1 dente oro, rivale dx 4,2m scala 1,615 solo occhio destro
anatomico rosso, 1 megalodonte, niente testo in scena), niente carta,
YouTube diretto in pausa, EverX evitato, Kaggle mai pubblicabile.
"""
import numpy as np
from PIL import Image, ImageFilter

BENCH = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
SOGLIE_MONITOR = {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14}
FAMIGLIE = ["esposizione", "bilanciamento", "lift_gamma_gain", "qualifier",
            "vibrance", "dettaglio_locale", "bloom", "finish"]
PASSI = 8  # 8 famiglie x 8 passi = 64 micro-strati


def metriche(img):
    a = np.asarray(img, dtype=np.float32) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0).mean())
    g = a.mean(2)
    dettaglio = float((np.abs(np.diff(g, axis=1)).mean() +
                       np.abs(np.diff(g, axis=0)).mean()) / 2)
    contrasto = float(g.std())
    clip = float(((a >= 0.996) | (a <= 0.004)).mean())
    return {"saturazione": sat, "dettaglio": dettaglio,
            "contrasto": contrasto, "clipping": clip}


def punteggio_qualita(m):
    """Score 0-100 trasparente vs benchmark; obiettivo completamento >=64."""
    det = min(m["dettaglio"] / BENCH["dettaglio"], 1.0) * 40
    # saturazione: piena al benchmark, penalita' dolce sopra (over-grade)
    r = m["saturazione"] / BENCH["saturazione"]
    sat = (r if r <= 1 else max(0.0, 1 - 0.35 * (r - 1))) * 25
    con = min(m["contrasto"] / BENCH["contrasto"], 1.15) / 1.15 * 25
    clip = max(0.0, 10 - m["clipping"] * 100)
    return round(det + sat + con + clip, 2)


def _maschere(a):
    """Maschere qualifier precalcolate una volta: ciano, oro, rosso, tinta."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    ciano = (np.clip((b - r) * 2.2, 0, 1) *
             np.clip((g - r) * 1.6, 0, 1))[..., None].astype(np.float32)
    grigio = 0.299 * r + 0.587 * g + 0.114 * b
    tinta = np.stack([grigio * 0.92, grigio * 0.98, grigio * 1.12],
                     -1).astype(np.float32)
    oro = np.clip((r - b) * 2.0, 0, 1) * np.clip(g - b, 0, 1)
    rosso = np.clip((r - g) * 2.4, 0, 1) * np.clip((r - b) * 2.0, 0, 1)
    boost = np.stack([oro * 0.05 + rosso * 0.08, oro * 0.03,
                      np.zeros_like(oro)], -1).astype(np.float32)
    return ciano, tinta, boost


def applica_64(img, p, rng):
    """64 micro-strati: ogni famiglia applicata in 8 passi interpolati."""
    a = np.asarray(img, dtype=np.float32) / 255.0
    base = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    blur1 = np.asarray(base.filter(ImageFilter.GaussianBlur(1.2)),
                       dtype=np.float32) / 255.0
    blur4 = np.asarray(base.filter(ImageFilter.GaussianBlur(4)),
                       dtype=np.float32) / 255.0
    blur12 = np.asarray(base.filter(ImageFilter.GaussianBlur(12)),
                        dtype=np.float32) / 255.0
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    vig = 1 - p["vignetta"] * (((xx / w - .5) ** 2 + (yy / h - .5) ** 2) * 2)
    # campi precalcolati una volta (cache): maschere, dettaglio, bloom, sat
    ciano, tinta, boost = _maschere(a)
    det = (a - blur1) * 0.9 + (blur1 - blur4) * 0.55 + (blur4 - blur12) * 0.3
    det = (np.tanh(det * 3) / 3).astype(np.float32)
    alte = (np.clip(a - 0.72, 0, 1) ** 2).astype(np.float32)
    mx, mn = a.max(2, keepdims=True), a.min(2, keepdims=True)
    sat0 = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0).astype(np.float32)
    wb = np.array([1.0, 0.995, 1.01], dtype=np.float32) ** (1 / PASSI)
    for passo in range(PASSI):
        # 1 esposizione + 2 bilanciamento
        a = a * (1 + (p["esposizione"] - 1) / PASSI) * wb
        # 3 lift/gamma/gain
        a = np.clip(a, 0, 1.2)
        a = (a ** (1 - 0.06 * p["gamma"] / PASSI)) * (1 + 0.02 * p["gamma"] / PASSI)
        # 4 qualifier colori AION (maschere cache)
        f = p["qualifier"] / PASSI
        a = a * (1 - ciano * f) + tinta * (ciano * f) + boost * f
        # 5 vibrance selettiva (protegge i gia' saturi)
        media = a.mean(2, keepdims=True)
        a = media + (a - media) * (1 + p["vibrance"] / PASSI * (1 - sat0))
        # 6 dettaglio locale multi-scala anti-alone (campo cache)
        a = a + det * (p["dettaglio"] / PASSI)
        # 7 bloom selettivo alte luci
        a = a + alte * (p["bloom"] / PASSI)
        # 8 finish: vignetta progressiva
        a = a * (1 - (1 - vig[..., None]) / PASSI)
    # grana deterministica nei mezzitoni + dither anti-banding
    g = np.clip(a.mean(2, keepdims=True), 0, 1)
    grana = rng.normal(0, p["grana"], a.shape[:2])[..., None].astype(np.float32)
    a = a + grana * (1 - np.abs(g - 0.5) * 2)
    a = np.clip(a, 0, 1)
    # limiter morbido anti-clipping
    a = np.where(a > 0.92, 0.92 + (a - 0.92) * 0.45, a)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


GRIGLIA = [
    {"esposizione": e, "gamma": 0.8, "qualifier": q, "vibrance": v,
     "dettaglio": d, "bloom": 0.16, "vignetta": 0.16, "grana": 0.006}
    for e in (1.0, 1.06) for q in (0.35, 0.6)
    for v in (0.25, 0.5) for d in (0.8, 1.3, 1.9)
]


def ottimizza(img):
    """Ricerca griglia su campione ridotto: massimizza lo score >=64."""
    piccolo = img.resize((180, 320))
    migliore, best = None, -1
    for p in GRIGLIA:
        out = applica_64(piccolo, p, np.random.default_rng(20270102))
        s = punteggio_qualita(metriche(out))
        if s > best:
            best, migliore = s, p
    return migliore, best
