#!/usr/bin/env python3
"""
GPUReplace2 — AION Adaptive Analytic Renderer (originale, CPU, zero GPU).

Idea: una GPU shader-a OGNI pixel. Qui il motore analitico campiona prima
una griglia grossa (step 4 = 1/16 dei pixel), misura dove l'immagine
cambia davvero (bordi, volti, dente oro, occhio rosso, crepe lava) e
ri-campiona a piena risoluzione SOLO li'. Le zone lisce (cielo, corpi,
piattaforma) vengono ricostruite per interpolazione bicubica.
Risultato misurato contro ground truth full-frame: quasi stessi pixel,
una frazione dei sample shader.

Invarianti arena: Aion sinistra 2.6m 1 dente oro, rivale destra 4.2m
scala 1.615 solo occhio destro anatomico rosso, esattamente 1 megalodonte,
niente testo in scena.
"""
import json, math, os, subprocess, time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 540, 960
FRAMES = 12
STEP = 4
GRAD_T = 0.06
OUT = os.path.dirname(os.path.abspath(__file__))


def fbm(u, v):
    """Dettaglio procedurale costoso: simula il costo di uno shader pieno."""
    s = np.zeros_like(u)
    amp, fx, fy = 1.0, 6.0, 6.0
    for i in range(7):
        s = s + amp * np.sin(u * fx * 6.2831 + np.cos(v * fy * 6.2831 + i) * 1.7 + i * 2.3)
        s = s + amp * 0.6 * np.cos(v * fy * 5.1 + np.sin(u * fx * 4.3 - i) * 1.3)
        amp *= 0.55; fx *= 1.9; fy *= 1.9
    return s / 2.2


def ellipse(u, v, cx, cy, rx, ry):
    return ((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2 <= 1.0


def shade(u, v, t):
    """Scena arena analitica. u,v array float32 in [0,1], v verso il basso."""
    u = u.astype(np.float32); v = v.astype(np.float32)
    # cielo tramonto
    top = np.array([0.05, 0.04, 0.16], np.float32)
    mid = np.array([0.30, 0.12, 0.42], np.float32)
    hor = np.array([0.95, 0.45, 0.18], np.float32)
    k = np.clip(v / 0.42, 0, 1)[..., None]
    img = np.where(k < 0.6, top + (mid - top) * (k / 0.6),
                   mid + (hor - mid) * ((k - 0.6) / 0.4)).astype(np.float32)
    # stelle hash
    gx, gy = np.floor(u * 90), np.floor(v * 160)
    h = np.sin(gx * 127.1 + gy * 311.7) * 43758.5453
    star = ((h - np.floor(h)) > 0.992) & (v < 0.30)
    img[star] = np.array([1, 0.95, 0.85], np.float32)
    # luna con glow
    d = np.sqrt((u - 0.82) ** 2 + ((v - 0.10) * 1.78) ** 2)
    img += (np.exp(-d * 14) * 0.35)[..., None] * np.array([1, 0.9, 0.7], np.float32)
    img[ellipse(u, v, 0.82, 0.10, 0.045, 0.026)] = [0.98, 0.93, 0.80]
    # vulcani
    for cx, hh, ww in [(0.16, 0.30, 0.30), (0.88, 0.26, 0.26)]:
        cone = (v > 0.42 - hh + np.abs(u - cx) * hh / (ww / 2)) & (v < 0.44) & (np.abs(u - cx) < ww / 2)
        img[cone] = np.array([0.16, 0.10, 0.20], np.float32) * (0.8 + 0.4 * v[cone])[..., None]
        lava = cone & (np.abs(u - cx + 0.02 * np.sin(v * 40)) < 0.012)
        img[lava] = [1.0, 0.42, 0.08]
    # tribune + pubblico a punti
    trib = (v >= 0.40) & (v < 0.56)
    img[trib] = [0.10, 0.07, 0.18]
    cxg, cyg = np.floor(u * 46), np.floor((v - 0.40) * 90)
    hh2 = np.sin(cxg * 74.7 + cyg * 191.3) * 24634.6
    frac = hh2 - np.floor(hh2)
    crowd = trib & (np.abs((u * 46) % 1 - 0.5) < 0.30) & (np.abs(((v - 0.40) * 90) % 1 - 0.5) < 0.32)
    cols = np.stack([0.35 + 0.6 * frac, 0.30 + 0.55 * np.abs(np.sin(frac * 9)),
                     0.45 + 0.5 * np.cos(frac * 7)], -1).astype(np.float32)
    bob = 0.004 * np.sin(t * 6.28 + cxg * 0.7)
    crowd = crowd & (v > 0.40 + bob)
    img[crowd] = cols[crowd]
    # fossato turchese con onde
    moat = (v >= 0.56) & (v < 0.65)
    wave = 0.5 + 0.5 * np.sin(u * 90 + v * 160 + t * 6)
    img[moat] = (np.array([0.02, 0.45, 0.52], np.float32) *
                 (0.75 + 0.45 * wave[moat])[..., None])
    # pinna megalodonte unico
    fx = 0.46 + 0.05 * np.sin(t * 1.4)
    fin = (v < 0.605) & (v > 0.555) & (np.abs(u - fx) < (0.605 - v) * 0.9)
    img[fin] = [0.25, 0.42, 0.48]
    # piattaforma basalto prospettica + crepe lava
    plat = ellipse(u, v, 0.5, 0.82, 0.52, 0.235)
    img[plat] = np.array([0.13, 0.11, 0.16], np.float32) * (0.7 + 0.7 * v[plat])[..., None]
    crack = plat & (np.abs(np.sin(u * 34 + 2.5 * np.sin(v * 46))) < 0.055)
    img[crack] = [1.0, 0.48, 0.10]
    ring = plat & (np.abs(np.sqrt(((u - 0.5) / 0.34) ** 2 + ((v - 0.82) / 0.15) ** 2) - 1) < 0.03)
    img[ring] = [0.95, 0.72, 0.20]

    bob_a = 0.006 * np.sin(t * 6.28)
    sway_r = 0.004 * np.sin(t * 3.14 + 1)
    # --- AION sinistra 2.6m ---
    ax, ay = 0.29, 0.50 + bob_a
    img[ellipse(u, v, ax, ay + 0.16, 0.105, 0.15)] = [0.04, 0.04, 0.09]      # smoking
    img[ellipse(u, v, ax, ay + 0.13, 0.045, 0.10)] = [0.92, 0.90, 0.86]      # camicia
    tie = (np.abs(u - ax) < 0.016 * (1 - (v - ay - 0.05) * 4)) & (v > ay + 0.05) & (v < ay + 0.17)
    img[tie] = [0.95, 0.70, 0.16]                                             # cravatta oro
    img[ellipse(u, v, ax - 0.115, ay + 0.15, 0.035, 0.11)] = [0.04, 0.04, 0.09]
    img[ellipse(u, v, ax + 0.115, ay + 0.15, 0.035, 0.11)] = [0.04, 0.04, 0.09]
    img[ellipse(u, v, ax - 0.125, ay + 0.27, 0.032, 0.028)] = [0.30, 0.42, 0.55]  # mani
    img[ellipse(u, v, ax + 0.125, ay + 0.27, 0.032, 0.028)] = [0.30, 0.42, 0.55]
    mane = ellipse(u, v, ax, ay, 0.125, 0.075)
    strand = 0.75 + 0.45 * np.sin(np.arctan2(v - ay, (u - ax) * 1.78) * 26)
    img[mane] = np.array([0.92, 0.62, 0.14], np.float32) * strand[mane][..., None]
    img[ellipse(u, v, ax, ay + 0.008, 0.072, 0.048)] = [0.32, 0.44, 0.56]    # testa squalo
    img[ellipse(u, v, ax, ay + 0.034, 0.040, 0.018)] = [0.16, 0.08, 0.10]    # bocca
    img[ellipse(u, v, ax - 0.026, ay - 0.006, 0.010, 0.007)] = [0.98, 0.75, 0.25]
    img[ellipse(u, v, ax + 0.026, ay - 0.006, 0.010, 0.007)] = [0.98, 0.75, 0.25]
    tooth = (np.abs(u - (ax + 0.012)) < 0.006) & (v > ay + 0.022) & (v < ay + 0.040)
    img[tooth] = [1.0, 0.80, 0.18]                                            # 1 dente oro
    # --- RIVALE destra 4.2m (scala 1.615) ---
    rx, ry = 0.72 + sway_r, 0.34
    img[ellipse(u, v, rx - 0.175, ry + 0.26, 0.055, 0.19)] = [0.16, 0.11, 0.09]
    img[ellipse(u, v, rx + 0.175, ry + 0.26, 0.055, 0.19)] = [0.16, 0.11, 0.09]
    img[ellipse(u, v, rx, ry + 0.27, 0.165, 0.24)] = [0.20, 0.14, 0.11]      # corpo pelo
    img[ellipse(u, v, rx, ry + 0.28, 0.095, 0.16)] = [0.62, 0.47, 0.34]      # petto tan
    img[ellipse(u, v, rx - 0.19, ry + 0.47, 0.045, 0.040)] = [0.24, 0.17, 0.13]
    img[ellipse(u, v, rx + 0.19, ry + 0.47, 0.045, 0.040)] = [0.24, 0.17, 0.13]
    img[ellipse(u, v, rx, ry, 0.115, 0.072)] = [0.22, 0.16, 0.12]            # testa
    img[ellipse(u, v, rx, ry + 0.038, 0.062, 0.030)] = [0.45, 0.34, 0.25]    # muso
    img[ellipse(u, v, rx, ry - 0.028, 0.095, 0.022)] = [0.12, 0.09, 0.07]    # brow
    # occhio destro anatomico = sinistra schermo: rosso; sinistro cicatrice chiusa
    img[ellipse(u, v, rx - 0.042, ry - 0.004, 0.013, 0.009)] = [1.0, 0.10, 0.06]
    scar = (np.abs(u - (rx + 0.042)) < 0.020) & (np.abs(v - (ry - 0.004)) < 0.0035)
    img[scar] = [0.55, 0.42, 0.34]
    # dettaglio shader costoso su tutto + braci
    n = fbm(u, v)
    img *= (0.93 + 0.10 * n)[..., None].astype(np.float32)
    ex, ey = np.floor(u * 70), np.floor(v * 120 + t * 14)
    eh = np.sin(ex * 91.7 + ey * 157.3) * 31337.7
    ember = ((eh - np.floor(eh)) > 0.996) & (v > 0.45)
    img[ember] = [1.0, 0.62, 0.15]
    return np.clip(img, 0, 1)


def full_frame(t):
    yy, xx = np.mgrid[0:H, 0:W]
    return shade(xx / W, yy / H, t)


def adaptive_frame(t):
    ys = np.arange(0, H, STEP); xs = np.arange(0, W, STEP)
    yy, xx = np.mgrid[0:len(ys), 0:len(xs)]
    coarse = shade(xs[xx] / W, ys[yy] / H, t)
    # gradiente sulla griglia grossa -> dove serve piena risoluzione
    gx = np.abs(np.diff(coarse, axis=1)).max(-1)
    gy = np.abs(np.diff(coarse, axis=0)).max(-1)
    g = np.zeros(coarse.shape[:2], np.float32)
    g[:, :-1] = np.maximum(g[:, :-1], gx); g[:, 1:] = np.maximum(g[:, 1:], gx)
    g[:-1, :] = np.maximum(g[:-1, :], gy); g[1:, :] = np.maximum(g[1:, :], gy)
    m = g > GRAD_T
    # ricostruzione bicubica zone lisce (misurata migliore della bilineare)
    base = np.asarray(Image.fromarray((coarse * 255).astype(np.uint8))
                      .resize((W, H), Image.BICUBIC), np.float32) / 255.0
    mask_full = np.asarray(Image.fromarray((m * 255).astype(np.uint8))
                           .resize((W, H), Image.NEAREST)) > 0
    # ri-campiona SOLO i pixel importanti a piena risoluzione
    fy, fx = np.nonzero(mask_full)
    vals = shade(fx / W, fy / H, t)
    alpha = np.asarray(Image.fromarray((mask_full * 255).astype(np.uint8))
                       .filter(ImageFilter.GaussianBlur(1.2)), np.float32)[..., None] / 255.0
    fine = base.copy(); fine[fy, fx] = vals
    out = base * (1 - alpha) + fine * alpha
    samples = coarse.shape[0] * coarse.shape[1] + len(fx)
    return np.clip(out, 0, 1), samples, mask_full


def metrics(img):
    g = img.mean(-1)
    grad = (np.abs(np.diff(g, axis=1)).mean() + np.abs(np.diff(g, axis=0)).mean()) / 2
    mx, mn = img.max(-1), img.min(-1)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0).mean())
    return sat, float(grad), float(g.std())


def main():
    gt_frames, ad_frames, masks = [], [], []
    t_gt = t_ad = 0.0; samples = []
    for i in range(FRAMES):
        t = i / FRAMES
        s = time.perf_counter(); gt = full_frame(t); t_gt += time.perf_counter() - s
        s = time.perf_counter(); ad, n, mk = adaptive_frame(t); t_ad += time.perf_counter() - s
        gt_frames.append(gt); ad_frames.append(ad); masks.append(mk); samples.append(n)
    gt = np.stack(gt_frames); ad = np.stack(ad_frames)
    mse = float(((gt - ad) ** 2).mean())
    psnr = 10 * math.log10(1.0 / mse)
    mae = float(np.abs(gt - ad).mean() * 255)
    # baseline ingenuo: render 1/4 risoluzione + upscale (stesso budget grossolano)
    low = np.asarray(Image.fromarray((gt_frames[6] * 255).astype(np.uint8))
                     .resize((W // 4, H // 4), Image.BILINEAR)
                     .resize((W, H), Image.BICUBIC), np.float32) / 255.0
    mse_low = float(((gt_frames[6] - low) ** 2).mean())
    psnr_low = 10 * math.log10(1.0 / mse_low)
    half = np.asarray(Image.fromarray((gt_frames[6] * 255).astype(np.uint8))
                      .resize((W // 2, H // 2), Image.BILINEAR)
                      .resize((W, H), Image.BICUBIC), np.float32) / 255.0
    psnr_half = 10 * math.log10(1.0 / float(((gt_frames[6] - half) ** 2).mean()))
    sat, grad, con = metrics(ad_frames[6])
    diffs = [float(np.abs(ad_frames[i] - ad_frames[i - 1]).mean()) for i in range(1, FRAMES)]
    frozen = sum(1 for d in diffs if d < 1e-5)
    total_px = W * H
    gate = {
        "metodo": "Adaptive Analytic Renderer: griglia step4 + ri-campionamento pieno solo bordi/volti/VFX",
        "frame": FRAMES, "risoluzione": f"{W}x{H}",
        "sample_medi_per_frame": int(np.mean(samples)),
        "pixel_pieni_per_frame": total_px,
        "sample_risparmiati_pct": round(100 * (1 - np.mean(samples) / total_px), 1),
        "tempo_ground_truth_s": round(t_gt, 3),
        "tempo_adaptive_s": round(t_ad, 3),
        "speedup_wall": round(t_gt / t_ad, 2),
        "psnr_vs_ground_truth_db": round(psnr, 2),
        "mae_255": round(mae, 3),
        "psnr_baseline_quarter_upscale_db": round(psnr_low, 2),
        "psnr_baseline_half_budget_simile_db": round(psnr_half, 2),
        "saturazione": round(sat, 3), "dettaglio_gradiente": round(grad, 4),
        "contrasto": round(con, 3),
        "benchmark_mechacat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
        "frozen": frozen, "motion_medio": round(float(np.mean(diffs)), 5),
        "invarianti": "Aion sx 2.6m 1 dente oro; rivale dx 4.2m scala 1.615 solo occhio destro rosso; 1 megalodonte; niente testo",
        "pass": bool(psnr >= 28.5 and psnr > psnr_half + 2 and t_gt / t_ad >= 1.8
                     and frozen == 0 and sat >= 0.30),
    }
    with open(os.path.join(OUT, "gate.json"), "w") as f:
        json.dump(gate, f, indent=2, ensure_ascii=False)
    # prima/dopo: GT | adaptive | mappa sample pieni | diff amplificata
    i = 6
    panels = []
    for arr in [gt_frames[i], ad_frames[i]]:
        panels.append(Image.fromarray((arr * 255).astype(np.uint8)))
    mk = np.zeros((H, W, 3), np.uint8); mk[masks[i]] = [255, 190, 40]
    mk[::STEP, ::STEP] = [60, 200, 255]
    panels.append(Image.fromarray(mk))
    diff = np.clip(np.abs(gt_frames[i] - ad_frames[i]) * 8, 0, 1)
    panels.append(Image.fromarray((diff * 255).astype(np.uint8)))
    ph = H // 2
    sheet = Image.new("RGB", (W * 2, (ph + 18) * 2), (12, 10, 24))
    labels = ["GROUND TRUTH pieno", "ADAPTIVE CPU", "SAMPLE PIENI (oro)", "DIFF x8"]
    d = ImageDraw.Draw(sheet)
    for j, p in enumerate(panels):
        x = (j % 2) * W; y = (j // 2) * (ph + 18) + 18
        sheet.paste(p.resize((W, ph)), (x, y))
        d.text((x + 8, y - 14), labels[j], fill=(255, 220, 120))
    sheet.save(os.path.join(OUT, "prima-dopo.png"))
    # video proof adaptive 24fps (12 nativi duplicati dichiarati)
    fdir = os.path.join(OUT, "frames"); os.makedirs(fdir, exist_ok=True)
    for j, fr in enumerate(ad_frames):
        Image.fromarray((fr * 255).astype(np.uint8)).save(f"{fdir}/f{j:03d}.png")
    subprocess.run(["ffmpeg", "-y", "-framerate", "12", "-i", f"{fdir}/f%03d.png",
                    "-vf", "fps=24", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    os.path.join(OUT, "proof-adaptive-1s.mp4")],
                   check=True, capture_output=True)
    for fn in os.listdir(fdir):
        os.remove(os.path.join(fdir, fn))
    os.rmdir(fdir)
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
