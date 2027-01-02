#!/usr/bin/env python3
"""
AION GPUReplace5 — Semantic Adaptive Foveated Rendering (SAFR), CPU only.

Idea: una GPU raster campiona quasi tutto allo stesso modo. Un cartoon non ne
ha bisogno: cielo e superfici piatte sono gia' esatti con 1 sample, mentre
bordi, occhi, denti, mani, criniera e VFX decidono la qualita' percepita.
SAFR misura l'incertezza dal primo sample, la pesa semanticamente e spende
lo stesso budget medio di 4 spp concentrandolo in 64 strati (0..63 sample
extra) solo dove l'errore sarebbe visibile. Risultato atteso: bordi piu'
puliti di un uniforme 4 spp e vicini a 16 spp, pagando 1/4 dei sample.
Nessuna GPU, nessuna carta, nessun asset esterno: scena SDF originale.
"""
import json, math, os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw

W, H = 180, 320  # proof CPU leggera; metodo scala a 540x960/720x1280
OUT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser("~/workspace/aion-tool-extra1/vendor"))

# ---------- scena SDF originale (coordinate x:0..1, y:0..1 dall'alto) ----------
def _ell(x, y, cx, cy, rx, ry, rot=0.0):
    dx, dy = x - cx, y - cy
    if rot:
        c, s = math.cos(rot), math.sin(rot)
        dx, dy = dx * c + dy * s, -dx * s + dy * c
    return (dx / rx) ** 2 + (dy / ry) ** 2 <= 1.0

def _paint(img, mask, color):
    img[mask] = color

def scene(x, y, t):
    """Valuta la scena su array di punti. Ritorna RGB float 0..1."""
    img = np.empty(x.shape + (3,), dtype=np.float64)
    # cielo tramonto viola/navy
    g = y[..., None]
    img[:] = (1 - g) * np.array([0.10, 0.06, 0.28]) + g * np.array([0.36, 0.13, 0.34])
    # stelle (hash a celle)
    cx, cy = np.floor(x * 90), np.floor(y * 160)
    h = np.sin(cx * 127.1 + cy * 311.7) * 43758.5453
    star = (h - np.floor(h) > 0.992) & (y < 0.34)
    _paint(img, star, [0.95, 0.93, 0.80])
    # luna
    _paint(img, _ell(x, y, 0.82, 0.10, 0.055, 0.031), [0.98, 0.90, 0.68])
    # vulcano + canale lava
    volc = (y > 0.16) & (y < 0.46) & (np.abs(x - 0.50) < 0.06 + (y - 0.16) * 0.85)
    _paint(img, volc, [0.23, 0.16, 0.24])
    lava_ch = volc & (np.abs(x - 0.50 + 0.02 * np.sin(y * 40 + t * 3)) < 0.012)
    _paint(img, lava_ch, [1.00, 0.45, 0.08])
    # tribune + pubblico a punti colorati
    trib = _ell(x, y, 0.50, 0.52, 0.52, 0.20) & ~_ell(x, y, 0.50, 0.55, 0.40, 0.145)
    _paint(img, trib, [0.16, 0.12, 0.30])
    gx, gy = np.floor(x * 46), np.floor(y * 82)
    hh = np.sin(gx * 74.7 + gy * 191.3) * 24634.63
    frac = hh - np.floor(hh)
    bob = 0.004 * np.sin(t * 6 + frac * 12)
    crowd = trib & (((x * 46) % 1 - 0.5) ** 2 + (((y + bob) * 82) % 1 - 0.5) ** 2 < 0.10)
    palette = np.array([[0.95,0.45,0.55],[0.35,0.85,0.75],[0.98,0.80,0.30],
                        [0.55,0.65,0.98],[0.75,0.95,0.45],[0.95,0.60,0.30]])
    idx = np.minimum((frac * 6).astype(int), 5)
    img[crowd] = palette[idx[crowd]]
    # fossato turchese + riflessi
    moat = _ell(x, y, 0.50, 0.63, 0.47, 0.155) & ~_ell(x, y, 0.50, 0.65, 0.38, 0.115)
    _paint(img, moat, [0.05, 0.55, 0.62])
    refl = moat & (np.sin(x * 220 + np.sin(y * 160 + t * 4) * 3) > 0.86)
    _paint(img, refl, [0.45, 0.95, 0.95])
    # pinna megalodonte (esattamente 1)
    fin = (x > 0.10) & (x < 0.20) & (y > 0.585 - (x - 0.10) * 0.55) & (y < 0.615)
    _paint(img, fin, [0.25, 0.38, 0.48])
    # piattaforma basalto + crepe lava prospettiche
    floor = _ell(x, y, 0.50, 0.70, 0.42, 0.30)
    _paint(img, floor, [0.20, 0.17, 0.24])
    ang = np.arctan2((y - 0.70) * 1.8, x - 0.50)
    rad = np.sqrt((x - 0.50) ** 2 + ((y - 0.70) * 1.8) ** 2)
    cracks = floor & (np.abs(np.sin(ang * 9 + rad * 22)) > 0.985) & (rad > 0.10)
    _paint(img, cracks, [1.00, 0.50, 0.10])
    ring = floor & (np.abs(rad - 0.30) < 0.006)
    _paint(img, ring, [0.98, 0.76, 0.22])

    bounce = 0.012 * abs(np.sin(t * 3.2))
    # ---------- RIVALE destra 4.2m (disegnato prima: sta dietro a destra) ----------
    rx_, ry_ = 0.71, 0.60 - 0.006 * np.sin(t * 2.4)
    _paint(img, _ell(x, y, rx_ - 0.16, ry_ + 0.02, 0.055, 0.16, 0.5), [0.16, 0.11, 0.09])   # braccio sx
    _paint(img, _ell(x, y, rx_ + 0.17, ry_ - 0.03, 0.055, 0.16, -0.6), [0.16, 0.11, 0.09])  # braccio dx
    _paint(img, _ell(x, y, rx_ - 0.24, ry_ + 0.13, 0.050, 0.038), [0.20, 0.14, 0.11])        # mano
    _paint(img, _ell(x, y, rx_ + 0.25, ry_ - 0.16, 0.050, 0.038), [0.20, 0.14, 0.11])
    _paint(img, _ell(x, y, rx_, ry_ + 0.10, 0.155, 0.20), [0.19, 0.13, 0.10])                # corpo pelo
    fur = _ell(x, y, rx_, ry_ + 0.10, 0.155, 0.20) & (np.sin(np.arctan2(y - ry_ - 0.10, x - rx_) * 60) > 0.55)
    _paint(img, fur, [0.27, 0.19, 0.13])
    _paint(img, _ell(x, y, rx_, ry_ + 0.12, 0.095, 0.13), [0.72, 0.55, 0.40])                # petto tan
    _paint(img, _ell(x, y, rx_, ry_ - 0.16, 0.105, 0.085), [0.22, 0.16, 0.12])               # testa
    _paint(img, _ell(x, y, rx_, ry_ - 0.115, 0.075, 0.045), [0.45, 0.33, 0.25])              # muso
    _paint(img, _ell(x, y, rx_, ry_ - 0.205, 0.085, 0.028), [0.13, 0.09, 0.07])              # brow ridge
    _paint(img, _ell(x, y, rx_ - 0.038, ry_ - 0.175, 0.016, 0.010), [1.00, 0.10, 0.08])       # occhio destro anatomico rosso
    scar = (np.abs((x - (rx_ + 0.038)) + (y - (ry_ - 0.175)) * 0.6) < 0.004) & \
           (np.abs(y - (ry_ - 0.175)) < 0.022)
    _paint(img, scar, [0.55, 0.42, 0.34])                                                      # sinistro cicatrice
    mouth = _ell(x, y, rx_, ry_ - 0.095, 0.045, 0.016)
    _paint(img, mouth, [0.35, 0.10, 0.12])
    fang = (np.abs(x - (rx_ - 0.025)) < 0.007) & (y > ry_ - 0.108) & (y < ry_ - 0.082)
    _paint(img, fang, [0.96, 0.94, 0.88])

    # ---------- AION sinistra 2.6m ----------
    ax, ay = 0.30, 0.66 - bounce
    _paint(img, _ell(x, y, ax - 0.085, ay + 0.03, 0.034, 0.105, 0.45), [0.07, 0.09, 0.20])   # braccia smoking
    _paint(img, _ell(x, y, ax + 0.090, ay - 0.02, 0.034, 0.105, -0.55), [0.07, 0.09, 0.20])
    _paint(img, _ell(x, y, ax - 0.13, ay + 0.11, 0.034, 0.027), [0.36, 0.48, 0.58])          # mani
    _paint(img, _ell(x, y, ax + 0.14, ay - 0.10, 0.034, 0.027), [0.36, 0.48, 0.58])
    _paint(img, _ell(x, y, ax, ay + 0.07, 0.095, 0.135), [0.08, 0.10, 0.24])                  # smoking navy
    shirt = (np.abs(x - ax) < 0.030 - (y - ay) * 0.05) & (y > ay - 0.03) & (y < ay + 0.12)
    _paint(img, shirt, [0.94, 0.92, 0.86])
    tie = (np.abs(x - ax) < 0.013) & (y > ay - 0.02) & (y < ay + 0.10)
    _paint(img, tie, [0.98, 0.72, 0.16])                                                       # cravatta oro
    # criniera a ciocche (bordo seghettato: il caso peggiore per aliasing)
    dx, dy = x - ax, (y - (ay - 0.13)) * 1.55
    rr = np.sqrt(dx ** 2 + dy ** 2)
    aa = np.arctan2(dy, dx)
    mane = rr < 0.105 + 0.022 * np.sin(aa * 18 + 1.3)
    _paint(img, mane, [0.96, 0.66, 0.14])
    mane_dark = mane & (np.sin(aa * 54) > 0.45)
    _paint(img, mane_dark, [0.82, 0.48, 0.08])
    _paint(img, _ell(x, y, ax, ay - 0.13, 0.068, 0.058), [0.34, 0.47, 0.58])                  # testa squalo grigio-blu
    _paint(img, _ell(x, y, ax + 0.035, ay - 0.105, 0.045, 0.030), [0.42, 0.56, 0.66])         # muso
    roar = 0.5 + 0.5 * np.sin(t * 3.2)
    _paint(img, _ell(x, y, ax + 0.045, ay - 0.092, 0.034, 0.010 + 0.012 * roar), [0.40, 0.12, 0.16])  # bocca
    tooth = (np.abs(x - (ax + 0.055)) < 0.006) & (y > ay - 0.104) & (y < ay - 0.082)
    _paint(img, tooth, [1.00, 0.80, 0.18])                                                     # 1 dente oro
    _paint(img, _ell(x, y, ax + 0.018, ay - 0.148, 0.011, 0.008), [0.98, 0.72, 0.20])         # occhio ambra
    brow = (np.abs((y - (ay - 0.162)) + (x - ax) * 0.35) < 0.005) & (np.abs(x - ax) < 0.045)
    _paint(img, brow, [0.16, 0.22, 0.30])
    # anelli ruggito oro
    for k in range(3):
        ph = (t * 0.55 + k / 3) % 1.0
        ring_r = 0.05 + ph * 0.16
        d = np.sqrt(((x - (ax + 0.09)) * 1.0) ** 2 + ((y - (ay - 0.10)) * 1.8) ** 2)
        _paint(img, np.abs(d - ring_r) < 0.004, [1.00, 0.78, 0.25])
    # braci
    ex, ey = np.floor(x * 70), np.floor((y + t * 0.05) * 124)
    eh = np.sin(ex * 91.7 + ey * 157.3) * 31827.1
    ember = (eh - np.floor(eh) > 0.996) & (y > 0.45)
    _paint(img, ember, [1.00, 0.62, 0.20])
    # micro-texture materiali (dettaglio fine)
    tex = 0.975 + 0.025 * np.sin(x * 320 + np.sin(y * 260) * 2)
    return np.clip(img * tex[..., None], 0, 1)

# ---------- campionamento ----------
def render_points(xs, ys, t):
    out = np.empty((len(xs), 3))
    for i in range(0, len(xs), 200_000):
        out[i:i+200_000] = scene(xs[i:i+200_000], ys[i:i+200_000], t)
    return out

def uniform(t, grid):
    offs = (np.arange(grid) + 0.5) / grid
    acc = np.zeros((H, W, 3))
    yy, xx = np.mgrid[0:H, 0:W]
    for oy in offs:
        for ox in offs:
            acc += scene((xx + ox) / W, (yy + oy) / H, t)
    return acc / (grid * grid)

def halton(i, base):
    f, r = 1.0, 0.0
    while i > 0:
        f /= base; r += f * (i % base); i //= base
    return r

# sequenza Halton 2/3: i primi k punti coprono gia' bene il pixel
HALTON = np.array([[halton(i + 1, 2), halton(i + 1, 3)] for i in range(63)])

def semantic_map():
    yy, xx = np.mgrid[0:H, 0:W]
    x, y = (xx + 0.5) / W, (yy + 0.5) / H
    s = np.zeros((H, W))
    for cx, cy, sig, wgt in [(0.30, 0.53, 0.10, 1.0), (0.71, 0.44, 0.12, 1.0),   # facce
                             (0.44, 0.56, 0.07, 0.8), (0.46, 0.73, 0.08, 0.7),   # mani/morso
                             (0.96, 0.44, 0.07, 0.7), (0.50, 0.70, 0.30, 0.35)]: # mano rivale/pavimento
        s += wgt * np.exp(-(((x - cx) ** 2 + ((y - cy) * 1.6) ** 2) / (2 * sig ** 2)))
    return s

SEM = semantic_map()

def adaptive(t, budget_spp=4.0):
    """2 sample stratificati ovunque (catturano feature sub-pixel: stelle,
    pubblico, braci) + extra in 64 strati dove l'errore stimato e' alto.
    Allocazione ottimale: sample proporzionali a sqrt(varianza locale)."""
    yy, xx = np.mgrid[0:H, 0:W]
    s1 = scene((xx + 0.25) / W, (yy + 0.25) / H, t)
    s2 = scene((xx + 0.75) / W, (yy + 0.75) / H, t)
    base = s1 + s2
    grad = np.abs(s1 - s2).max(2)
    mid = base / 2
    grad[:, :-1] = np.maximum(grad[:, :-1], np.abs(mid[:, 1:] - mid[:, :-1]).max(2))
    grad[:-1, :] = np.maximum(grad[:-1, :], np.abs(mid[1:, :] - mid[:-1, :]).max(2))
    # dilatazione 3x3: un bordo a meta' pixel sporca anche i vicini
    dil = grad.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            dil = np.maximum(dil, np.roll(np.roll(grad, dy, 0), dx, 1))
    unc = dil * (0.55 + 0.9 * SEM) + 0.004 * SEM
    extra_total = int(round((budget_spp - 2) * W * H))
    w = unc ** 1.25 + 1e-7
    # allocazione a resto maggiore con cap 62 extra (64 totali): budget esatto
    alloc = np.zeros((H, W), dtype=int)
    remaining = extra_total
    for _ in range(10):
        if remaining <= 0:
            break
        room = 62 - alloc
        prop = w * (room > 0)
        ideal = prop / prop.sum() * remaining
        give = np.minimum(np.floor(ideal).astype(int), room)
        alloc += give
        remaining -= int(give.sum())
        if remaining > 0:  # resto ai pixel con frazione ideale piu' alta
            frac = np.where(room - give > 0, ideal - np.floor(ideal), -1)
            flat = np.argsort(-frac.ravel())[:remaining]
            alloc.ravel()[flat] += 1
            remaining = 0
    acc = base.copy()
    ys, xs = np.nonzero(alloc > 0)
    a = alloc[ys, xs]
    for j in range(62):
        sel = a > j
        if not sel.any():
            break
        px = (xs[sel] + HALTON[j, 0]) / W
        py = (ys[sel] + HALTON[j, 1]) / H
        acc[ys[sel], xs[sel]] += render_points(px, py, t)
    img = acc / (2 + alloc)[..., None]
    return img, alloc

def psnr(a, b):
    mse = float(np.mean((a - b) ** 2))
    return 99.0 if mse == 0 else 10 * math.log10(1.0 / mse)

def metrics(img):
    gray = img.mean(2)
    sat = float(np.mean((img.max(2) - img.min(2)) / np.maximum(img.max(2), 1e-6)))
    grad = float(np.mean(np.abs(np.diff(gray, axis=1))) + np.mean(np.abs(np.diff(gray, axis=0))))
    return {"saturazione": round(sat, 4), "dettaglio_gradiente": round(grad, 4),
            "contrasto_std": round(float(gray.std()), 4)}

def to_img(arr):
    return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))

def main():
    t0 = 0.85
    cache = os.path.join(OUT, "_gt_cache.npy")
    if os.path.exists(cache):
        gt = np.load(cache); t_gt = None
        print("ground truth 64 spp da cache")
    else:
        print("ground truth 64 spp...")
        s = time.time(); gt = uniform(t0, 8); t_gt = time.time() - s
        np.save(cache, gt)
    print("uniforme 4 spp (stile GPU ingenuo)...")
    s = time.time(); uni4 = uniform(t0, 2); t_u4 = time.time() - s
    print("uniforme 16 spp...")
    s = time.time(); uni16 = uniform(t0, 4); t_u16 = time.time() - s
    print("SAFR adattivo media 4 spp, 64 strati...")
    s = time.time(); ada, alloc = adaptive(t0, 4.0); t_ada = time.time() - s

    gt_grad = np.zeros((H, W))
    g = gt.mean(2)
    gt_grad[:, :-1] = np.maximum(gt_grad[:, :-1], np.abs(np.diff(g, axis=1)))
    gt_grad[:-1, :] = np.maximum(gt_grad[:-1, :], np.abs(np.diff(g, axis=0)))
    edge = gt_grad > np.quantile(gt_grad, 0.90)

    def rep(img):
        return {"psnr_db": round(psnr(img, gt), 2),
                "mae": round(float(np.mean(np.abs(img - gt))), 5),
                "mae_bordi": round(float(np.mean(np.abs(img - gt)[edge])), 5)}
    r_u4, r_u16, r_ada = rep(uni4), rep(uni16), rep(ada)
    hist = np.bincount(alloc.ravel(), minlength=64)
    gate = {
        "metodo": "SAFR Semantic Adaptive Foveated Rendering CPU, 64 strati",
        "risoluzione": f"{W}x{H}", "budget_medio_spp": round(float(2 + alloc.mean()), 3),
        "uniforme_4spp": {**r_u4, "tempo_s": round(t_u4, 2)},
        "uniforme_16spp": {**r_u16, "tempo_s": round(t_u16, 2)},
        "safr_media_4spp": {**r_ada, "tempo_s": round(t_ada, 2)},
        "ground_truth_64spp_tempo_s": None if t_gt is None else round(t_gt, 2),
        "guadagno_psnr_vs_uniforme_stesso_budget_db": round(r_ada["psnr_db"] - r_u4["psnr_db"], 2),
        "distanza_psnr_da_16spp_db": round(r_u16["psnr_db"] - r_ada["psnr_db"], 2),
        "sample_risparmiati_vs_16spp": "75%",
        "pixel_2_sample_pct": round(float((alloc == 0).mean() * 100), 1),
        "pixel_strato_max_64": int(hist[62]),
        "strati_usati": int((hist > 0).sum()),
        "metriche_safr": metrics(ada),
        "benchmark_mechacat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
    }
    gate["gate_pass"] = bool(r_ada["psnr_db"] > r_u4["psnr_db"] + 1.0
                             and r_ada["mae_bordi"] < r_u4["mae_bordi"]
                             and abs(gate["budget_medio_spp"] - 4.0) < 0.01)
    with open(os.path.join(OUT, "gate.json"), "w") as f:
        json.dump(gate, f, indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

    # pannello prima/dopo: uniforme4 | SAFR | ground truth | mappa strati
    alloc_vis = np.zeros((H, W, 3))
    a01 = np.sqrt(alloc / 62.0)
    alloc_vis[..., 0] = a01; alloc_vis[..., 1] = a01 * 0.55; alloc_vis[..., 2] = 1 - a01
    panels = [uni4, ada, gt, alloc_vis]
    labels = [f"Uniforme 4 spp  PSNR {r_u4['psnr_db']}",
              f"SAFR media 4 spp  PSNR {r_ada['psnr_db']}",
              "Ground truth 64 spp",
              "Mappa 64 strati sample"]
    sheet = Image.new("RGB", (W * 4, H + 28), (12, 10, 26))
    d = ImageDraw.Draw(sheet)
    for i, (p, lab) in enumerate(zip(panels, labels)):
        sheet.paste(to_img(p), (i * W, 28))
        d.text((i * W + 8, 8), lab, fill=(255, 220, 120))
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.LANCZOS).save(
        os.path.join(OUT, "prima-dopo-adaptive-fovea.png"))

    if os.environ.get("SKIP_VIDEO"):
        print("video saltato (SKIP_VIDEO). gate_pass =", gate["gate_pass"])
        return
    # proof video 18 frame nativi 12fps -> 24fps duplicazione dichiarata, audio sync
    print("proof video...")
    frames = []
    for i in range(18):
        fr, _ = adaptive(i / 12.0, 4.0)
        frames.append(to_img(fr).resize((540, 960), Image.LANCZOS))
    sr = 48000; dur = 1.5; tt = np.arange(int(sr * dur)) / sr
    rng = np.random.default_rng(7)
    roar = np.sin(2 * np.pi * (90 + 140 * tt) * tt) * np.exp(-((tt - 0.55) ** 2) / 0.08)
    roar += 0.5 * rng.standard_normal(len(tt)) * np.exp(-((tt - 0.55) ** 2) / 0.05)
    chomp = np.sin(2 * np.pi * 160 * tt) * np.exp(-((tt - 1.05) ** 2) / 0.004)
    audio = (roar * 0.8 + chomp * 0.9).astype(np.float64)
    try:
        import pyloudnorm as pyln
        meter = pyln.Meter(sr)
        loud = meter.integrated_loudness(audio)
        audio = pyln.normalize.loudness(audio, loud, -14.0)
        loud_after = meter.integrated_loudness(audio)
    except Exception as e:
        loud_after = None
        audio = audio / max(np.abs(audio).max(), 1e-9) * 0.7
        print("pyloudnorm non disponibile:", e)
    gate["audio_lufs"] = None if loud_after is None else round(float(loud_after), 2)
    with open(os.path.join(OUT, "gate.json"), "w") as f:
        json.dump(gate, f, indent=2, ensure_ascii=False)
    wav = os.path.join(OUT, "_audio.wav")
    import wave, struct
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v)) * 32767)) for v in audio))
    raw = b"".join(np.asarray(fr).tobytes() for fr in frames)
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "540x960",
           "-r", "12", "-i", "-", "-i", wav, "-vf", "fps=24", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
           os.path.join(OUT, "proof-adaptive-fovea-1s.mp4")]
    subprocess.run(cmd, input=raw, check=True, capture_output=True)
    os.remove(wav)
    print("fatto. gate_pass =", gate["gate_pass"])

if __name__ == "__main__":
    main()
