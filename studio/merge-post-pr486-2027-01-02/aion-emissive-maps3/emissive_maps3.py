"""AION EmissiveMaps3 - mappe emissive procedurali + estrazione da albedo + bloom.
Codice originale, solo numpy/Pillow. Nessun asset esterno.
Meccanismi (generici, ricostruiti): emissive map per materiale con intensita'
HDR (stile KHR_materials_emissive_strength), pulse animato per canale,
bloom multi-scala, spill luminoso sui vicini, soft-clip anti-bruciatura.
"""
import numpy as np
from PIL import Image, ImageFilter

# Registro materiali emissivi AION: colore, intensita' HDR, pulse Hz, mappa
REGISTRO = {
    "lava_crepe":   dict(colore=(1.00, 0.38, 0.06), intensita=2.6, pulse_hz=0.7, mappa="lava_cracks"),
    "occhio_rosso": dict(colore=(1.00, 0.08, 0.05), intensita=3.2, pulse_hz=1.4, mappa="iris_radial"),
    "oro_glint":    dict(colore=(1.00, 0.72, 0.18), intensita=1.8, pulse_hz=0.0, mappa="gold_sparkle"),
    "acqua_caustica": dict(colore=(0.15, 0.85, 0.80), intensita=0.55, pulse_hz=0.9, mappa="water_caustic"),
    "torce":        dict(colore=(1.00, 0.55, 0.15), intensita=2.2, pulse_hz=2.3, mappa="lava_cracks"),
}


def _noise_periodico(rng, size, celle):
    """Value noise tileable: griglia random con wrap, interpolazione bilineare."""
    g = rng.random((celle, celle)).astype(np.float32)
    ys = np.linspace(0, celle, size, endpoint=False)
    xs = np.linspace(0, celle, size, endpoint=False)
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    y0 %= celle; x0 %= celle
    y1 = (y0 + 1) % celle; x1 = (x0 + 1) % celle
    top = g[np.ix_(y0, x0)] * (1 - fx) + g[np.ix_(y0, x1)] * fx
    bot = g[np.ix_(y1, x0)] * (1 - fx) + g[np.ix_(y1, x1)] * fx
    return (top * (1 - fy) + bot * fy).astype(np.float32)


def genera_mappe(size=256, seed=20270102):
    """4 mappe emissive tileable 256x256 in [0,1]."""
    rng = np.random.default_rng(seed)
    n1 = _noise_periodico(rng, size, 8)
    n2 = _noise_periodico(rng, size, 16)
    n3 = _noise_periodico(rng, size, 32)
    fbm = 0.55 * n1 + 0.30 * n2 + 0.15 * n3
    # Crepe lava: creste del noise (ridged) affilate
    ridged = 1.0 - np.abs(2 * fbm - 1)
    lava = np.clip((ridged - 0.72) / 0.28, 0, 1) ** 1.6
    lava = np.clip(lava * (0.55 + 0.75 * n2), 0, 1)
    # Glint oro: scintille sparse ad alta frequenza
    spark = _noise_periodico(rng, size, 64)
    gold = np.clip((spark - 0.86) / 0.14, 0, 1) ** 2
    # Caustica acqua: due ridged incrociati
    ca = (1 - np.abs(2 * n2 - 1)) * (1 - np.abs(2 * n3 - 1))
    water = np.clip((ca - 0.45) / 0.55, 0, 1) ** 1.5
    # Iride occhio: anelli radiali + raggiera (non tileable, uso puntuale)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    cx = cy = size / 2
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (size / 2)
    ang = np.arctan2(yy - cy, xx - cx)
    iris = np.clip(1 - r, 0, 1) * (0.65 + 0.35 * np.sin(ang * 18 + r * 9))
    iris = np.clip(iris, 0, 1)
    return {"lava_cracks": lava, "gold_sparkle": gold,
            "water_caustic": water, "iris_radial": iris}


def _tile(mappa, h, w, scala=1.0):
    """Ripete la mappa a copertura frame (screen-space, dichiarata)."""
    mh, mw = mappa.shape
    th, tw = max(8, int(mh * scala)), max(8, int(mw * scala))
    small = np.asarray(Image.fromarray((mappa * 255).astype(np.uint8))
                       .resize((tw, th), Image.BILINEAR), np.float32) / 255
    reps_y = int(np.ceil(h / th)); reps_x = int(np.ceil(w / tw))
    return np.tile(small, (reps_y, reps_x))[:h, :w]


def maschere_da_albedo(img):
    """Estrae maschere emissive per materiale dai colori dell'albedo.
    img float HxWx3 in [0,1]. Ritorna dict nome->maschera [0,1]."""
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    mx = img.max(2); mn = img.min(2)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
    lava = np.clip((r - 0.45) * 3, 0, 1) * np.clip((r - g * 1.35) * 4, 0, 1) \
        * np.clip((0.42 - b) * 4, 0, 1) * np.clip((g - 0.08) * 5, 0, 1)
    occhio = np.clip((r - 0.40) * 3.5, 0, 1) * np.clip((0.30 - g) * 5, 0, 1) \
        * np.clip((0.32 - b) * 5, 0, 1)
    oro = np.clip((r - 0.55) * 3, 0, 1) * np.clip((g - 0.30) * 3.5, 0, 1) \
        * np.clip((0.50 - b) * 3, 0, 1) * np.clip((sat - 0.30) * 4, 0, 1)
    oro = np.clip(oro - lava * 0.7, 0, 1)          # lava non e' oro
    acqua = np.clip((g - 0.35) * 3, 0, 1) * np.clip((b - 0.30) * 3, 0, 1) \
        * np.clip((0.40 - r) * 4, 0, 1)
    return {"lava_crepe": lava, "occhio_rosso": occhio,
            "oro_glint": oro, "acqua_caustica": acqua}


def _blur(arr, raggio):
    """Blur gaussiano su array float HxWx3 via PIL (scala 0..4 HDR)."""
    u8 = np.clip(arr / 4.0 * 255, 0, 255).astype(np.uint8)
    im = Image.fromarray(u8).filter(ImageFilter.GaussianBlur(raggio))
    return np.asarray(im, np.float32) / 255 * 4.0


def applica_emissive(img, mappe, t=0.0, picco=0.0):
    """img float [0,1]; t secondi; picco 0..1 (beat ruggito/morso).
    Ritorna (out float [0,1], emissive HDR, maschere)."""
    h, w = img.shape[:2]
    maschere = maschere_da_albedo(img)
    emissive = np.zeros_like(img)
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    for nome, reg in REGISTRO.items():
        if nome not in maschere:
            continue
        m = maschere[nome]
        mappa = _tile(mappe[reg["mappa"]], h, w, scala=0.45 if nome=="lava_crepe" else 0.9)
        if nome == "lava_crepe":
            mod = 0.22 + 1.35 * mappa                      # crepe dentro la lava
            pulse = 0.88 + 0.22 * np.sin(2 * np.pi * reg["pulse_hz"] * t) + 0.55 * picco
        elif nome == "occhio_rosso":
            mod = 0.75 + 0.45 * mappa
            pulse = 0.85 + 0.30 * np.sin(2 * np.pi * reg["pulse_hz"] * t) + 0.9 * picco
        elif nome == "oro_glint":
            sweep = np.clip(1 - np.abs(xx - (t * 0.35 % 1.4 - 0.2)) * 3.2, 0, 1)
            mod = 0.18 + 1.5 * mappa * (0.35 + 0.65 * sweep)  # scintille + sweep
            pulse = 1.0 + 0.5 * picco
        else:  # acqua
            mod = 0.25 + 0.9 * mappa
            pulse = 0.9 + 0.18 * np.sin(2 * np.pi * reg["pulse_hz"] * t + 1.3)
        col = np.array(reg["colore"], np.float32)
        emissive += (m * mod * pulse * reg["intensita"])[..., None] * col

    # Rim emissivo oro: proxy fresnel dai bordi (criniera/profili), mappa glint fine
    gray = img.mean(2)
    edge = np.abs(np.gradient(gray, axis=1)) + np.abs(np.gradient(gray, axis=0))
    edge = np.clip((edge - 0.03) * 6, 0, 1)
    warm_dark = np.clip((0.55 - gray) * 2.2, 0, 1) * np.clip((img[...,0] - img[...,2] + 0.25) * 2.5, 0, 1)
    glint = _tile(mappe["gold_sparkle"], h, w, scala=0.5)
    rim_m = edge * warm_dark * (0.45 + 0.9 * glint)
    maschere["rim_oro"] = rim_m
    emissive += (rim_m * (0.85 + 0.6 * picco))[..., None] * np.array((1.0, 0.62, 0.16), np.float32)
    # Bloom multi-scala + spill luminoso sui vicini
    bloom = (_blur(emissive, 2) * 0.34 + _blur(emissive, 6) * 0.22
             + _blur(emissive, 16) * 0.16)
    spill = _blur(emissive, 10) * 0.13
    out = img + emissive * 0.42 + bloom + spill
    # Soft-clip: sopra 1 comprime, niente bruciature piatte
    over = out > 1.0
    out = np.where(over, 1.0 + (out - 1.0) * 0.25, out)
    return np.clip(out, 0, 1), emissive, maschere
