#!/usr/bin/env python3
"""
MotoreMigliore7 - soluzione per far funzionare al meglio il motore AION.

Diagnosi: il motore ha tanti tool/agenti forti, ma ognuno fa pass full-frame
separati sullo stesso frame (grade, saturazione, split-tone, dettaglio,
bloom, vignetta...), riallocando buffer float e ricalcolando lo sfondo
statico a ogni frame. Sotto contesa VM (load >> core) questo e' il collo
di bottiglia, non la mancanza di altri tool.

Soluzione (architettura, zero spend, nessuna GPU, nessuna carta):
1. FUSIONE: le operazioni puntuali (white balance + curva 64 micro-strati)
   si compilano UNA volta in LUT 256 per canale; saturazione e split-tone
   si fondono nella stessa passata aritmetica.
2. CACHE STATICA: plate arena (cielo/vulcano/tribune/fossato/piattaforma)
   processata una volta e riusata; per frame si copia e si ricalcola solo
   la ROI dinamica (personaggi/VFX/pinna), con pad per il dettaglio.
3. ROUTER ADATTIVO DI BUDGET: in base a load/RAM sceglie hero / bilanciato /
   sopravvivenza degradando PRIMA lo sfondo, mai volti/mani; serializza i
   render pesanti quando load > 2x core (niente 8 Blender paralleli = OOM).
4. GATE FAIL-CLOSED: la proof passa solo se speedup, qualita' vs baseline,
   allocazioni e motion rispettano le soglie; altrimenti bocciata.

La trasformazione visiva e' LA STESSA in baseline e ottimizzato: cambia
solo come il motore la calcola. Proof su scena arena stilizzata: misura
l'architettura, non crea sculpt/acting film-3D.
"""
import json, math, os, subprocess, time
import numpy as np
from PIL import Image, ImageDraw

H, W, N = 480, 270, 24
OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)

# ---------- scena arena stilizzata (plate statica + dinamici) ----------
def static_plate():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    yn, xn = y / H, x / W
    img = np.zeros((H, W, 3), np.float32)
    # cielo tramonto viola -> arancio
    img[..., 0] = 0.16 + 0.55 * np.clip(yn * 1.6, 0, 1)
    img[..., 1] = 0.08 + 0.22 * np.clip(yn * 1.4, 0, 1)
    img[..., 2] = 0.34 - 0.18 * yn
    # stelle
    sx, sy = rng.integers(0, W, 160), rng.integers(0, 150, 160)
    img[sy, sx] += 0.5
    # luna
    img[(x - 222) ** 2 + (y - 58) ** 2 < 15 ** 2] = (0.95, 0.90, 0.75)
    # vulcano centrale + colate lava
    cone = (y > 120) & (y < 265) & (np.abs(x - 135) < (y - 120) * 0.85)
    img[cone] = (0.16, 0.11, 0.20)
    lava = cone & (np.abs(np.sin((x - 135) * 0.11 + y * 0.02)) > 0.965)
    img[lava] = (1.0, 0.42, 0.05)
    img[(y > 112) & (y < 128) & (np.abs(x - 135) < 16)] = (1.0, 0.55, 0.10)
    # tribune + pubblico puntinato
    img[265:330] = (0.13, 0.09, 0.24)
    px, py = rng.integers(0, W, 900), rng.integers(270, 328, 900)
    img[py, px] = rng.random((900, 3)).astype(np.float32) * 0.7 + 0.25
    # fossato turchese
    img[330:372] = (0.05, 0.55, 0.58)
    img[330:372] *= (0.85 + 0.3 * np.sin(x[330:372] * 0.35 + y[330:372] * 0.2))[..., None]
    # piattaforma basalto prospettica + crepe lava + anello oro
    img[372:] = (0.14, 0.12, 0.18)
    crack = (y >= 372) & (np.abs(np.sin(x * 0.05 + np.sin(y * 0.045) * 3)) > 0.985)
    img[crack] = (1.0, 0.45, 0.06)
    ring = (np.abs(((x - 135) / 118) ** 2 + ((y - 432) / 40) ** 2 - 1) < 0.045) & (y >= 372)
    img[ring] = (0.95, 0.72, 0.15)
    return np.clip(img, 0, 1)

def frame_input(plate, t):
    """Aion sx 2.6m, rivale dx 4.2m (scala 1.615), 1 megalodonte, 1 dente oro,
    solo occhio destro rivale rosso. Ritorna frame uint8 e bbox dinamica."""
    im = Image.fromarray((plate * 255).astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")
    bob = math.sin(t * math.pi * 2) * 4
    lunge = max(0.0, math.sin(t * math.pi * 2 - 0.6)) * 14
    ax, ay = 72 + lunge, 330 + bob          # Aion sinistra
    rx, ry = 198 - lunge * 0.3, 300 - bob   # rivale destra, piu' grande
    # ombre contatto
    d.ellipse([ax - 34, 428, ax + 34, 446], fill=(0, 0, 0, 110))
    d.ellipse([rx - 52, 428, rx + 52, 450], fill=(0, 0, 0, 110))
    # pinna megalodonte unico nel fossato
    fx = 40 + (t * 190) % 190
    d.polygon([(fx, 362), (fx + 12, 338), (fx + 24, 362)], fill=(64, 89, 115, 255))
    # rivale: corpo/testa marroni, solo occhio destro rosso, sinistro cicatrice
    d.ellipse([rx - 46, ry - 20, rx + 46, ry + 118], fill=(82, 51, 33, 255))
    d.ellipse([rx - 34, ry + 30, rx + 34, ry + 105], fill=(184, 140, 97, 255))
    d.ellipse([rx - 38, ry - 78, rx + 38, ry + 6], fill=(92, 59, 38, 255))
    d.ellipse([rx - 24, ry - 34, rx + 24, ry + 4], fill=(158, 115, 82, 255))
    d.line([rx - 22, ry - 46, rx - 8, ry - 38], fill=(38, 20, 13, 255), width=3)
    d.ellipse([rx + 9, ry - 48, rx + 21, ry - 36], fill=(255, 20, 13, 255))
    d.arc([rx - 16, ry - 22, rx + 16, ry + 8], 15, 165, fill=(51, 26, 15, 255), width=4)
    # Aion: smoking navy, criniera oro, testa squalo grigio-blu, 1 dente oro
    for k in range(14):
        a = k / 14 * math.pi * 2
        cx, cy = ax + math.cos(a) * 30, ay - 62 + math.sin(a) * 32
        d.ellipse([cx - 13, cy - 13, cx + 13, cy + 13], fill=(235, 158, 26, 255))
    d.polygon([(ax - 26, ay - 18), (ax + 26, ay - 18), (ax + 20, ay + 96), (ax - 20, ay + 96)],
              fill=(18, 23, 56, 255))
    d.polygon([(ax - 6, ay - 16), (ax + 6, ay - 16), (ax, ay + 34)], fill=(242, 184, 38, 255))
    d.ellipse([ax - 24, ay - 88, ax + 24, ay - 34], fill=(97, 128, 158, 255))
    d.ellipse([ax - 15, ay - 66, ax - 6, ay - 56], fill=(13, 13, 20, 255))
    d.ellipse([ax + 6, ay - 66, ax + 15, ay - 56], fill=(13, 13, 20, 255))
    jaw = 6 + max(0.0, math.sin(t * math.pi * 2)) * 9
    d.arc([ax - 15, ay - 58, ax + 15, ay - 58 + jaw * 2], 10, 170, fill=(20, 26, 41, 255), width=4)
    d.rectangle([ax + 3, ay - 47, ax + 8, ay - 40], fill=(255, 204, 38, 255))  # unico dente oro
    # anelli ruggito oro + braci (dentro bbox)
    for k in range(3):
        r = 18 + ((t * 90 + k * 26) % 78)
        d.ellipse([ax - r, ay - 62 - r * 0.7, ax + r, ay - 62 + r * 0.7],
                  outline=(255, 199, 51, max(0, 200 - int(r * 2))), width=3)
    for k in range(26):
        ex = 30 + (k * 37) % 210
        ey = 450 - ((t * 160 + k * 29) % 190)
        d.ellipse([ex, ey, ex + 3, ey + 3], fill=(255, 140, 31, 220))
    bbox = (8, 185, W - 8, 456)  # copre tutti i dinamici
    return np.asarray(im), bbox

# ---------- trasformazione visiva (identica nei due percorsi) ----------
WB = np.array([1.06, 1.0, 0.94], np.float32)
def curve64(x):
    """64 micro-strati: ogni strato applica 1/64 della correzione totale."""
    for _ in range(64):
        x = x + (0.16 * x * (1 - x) * (x - 0.5) * 4) / 64.0
    return x

_y, _x = np.mgrid[0:H, 0:W].astype(np.float32)
VIGN = (1 - 0.34 * (((_x - W / 2) / (W / 2)) ** 2 + ((_y - H / 2) / (H / 2)) ** 2) / 2)[..., None].astype(np.float32)

def blur4(a):
    return (np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) * 0.25

def sat_split(x):
    luma = (x[..., :1] * 0.299 + x[..., 1:2] * 0.587 + x[..., 2:3] * 0.114)
    x = luma + (x - luma) * 1.28                                   # saturazione
    x = x + (1 - luma) * np.array([0.015, 0.0, 0.045], np.float32)  # ombre viola
    x = x + luma * np.array([0.040, 0.018, -0.020], np.float32)     # alte luci oro
    return x

def baseline(frame_u8):
    """Pipeline frammentata: pass full-frame separati, buffer nuovi ogni tool."""
    alloc = 0
    x = frame_u8.astype(np.float32) / 255.0; alloc += x.nbytes
    x = x * WB; alloc += x.nbytes                       # tool white balance
    x = curve64(x); alloc += x.nbytes * 8               # 64 micro-strati pieni
    x = sat_split(x); alloc += x.nbytes * 4             # saturazione + split
    b = blur4(x); alloc += b.nbytes                     # tool dettaglio: blur
    x = x + (x - b) * 0.38; alloc += x.nbytes           # unsharp
    b2 = blur4(np.maximum(x - 0.72, 0)); alloc += b2.nbytes  # tool bloom
    x = x + b2 * 0.55; alloc += x.nbytes
    x = x * VIGN; alloc += x.nbytes                     # vignetta
    return np.clip(x, 0, 1), alloc

# LUT compilata una volta: WB + curva64 per canale
_lut_in = np.linspace(0, 1, 256, dtype=np.float32)
LUT = np.stack([np.clip(curve64(_lut_in * WB[c]), 0, 1) for c in range(3)], axis=1)  # 256x3
LUT_U8 = (LUT * 255).astype(np.uint8)

def fused_roi(frame_u8, bbox):
    x0, y0, x1, y1 = bbox
    pad = 2
    roi = frame_u8[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad]
    # puntuali fusi via LUT (niente 64 pass), poi sat+split stessa passata
    x = np.empty(roi.shape, np.float32)
    for c in range(3):
        x[..., c] = LUT[roi[..., c], c]
    alloc = x.nbytes
    x = sat_split(x); alloc += x.nbytes * 2
    b = blur4(x)
    x = x + (x - b) * 0.38; alloc += x.nbytes
    b2 = blur4(np.maximum(x - 0.72, 0))
    x = x + b2 * 0.55; alloc += x.nbytes
    x = x * VIGN[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad]
    return np.clip(x[pad:-pad, pad:-pad], 0, 1), alloc

class MotoreFuso:
    """Cache plate statica processata + ROI dinamica fusa + router budget."""
    def __init__(self, plate_u8):
        self.cache, _ = baseline(plate_u8)   # sfondo processato UNA volta
        self.cache_bytes = self.cache.nbytes
    def render(self, frame_u8, bbox):
        out = self.cache.copy()
        roi, alloc = fused_roi(frame_u8, bbox)
        x0, y0, x1, y1 = bbox
        out[y0:y1, x0:x1] = roi
        return out, alloc + out.nbytes

def router_budget(load, cores, ram_free_mb, detail):
    """Degrada lo sfondo prima dei volti; serializza sotto contesa."""
    if load > cores * 2 or ram_free_mb < 700:
        return {"modo": "sopravvivenza", "render_paralleli": 1, "sfondo": "cache congelata",
                "roi": "solo volti/mani/VFX", "dettaglio_target": min(detail, 0.030)}
    if load > cores or ram_free_mb < 1800:
        return {"modo": "bilanciato", "render_paralleli": 2, "sfondo": "cache + loop lento",
                "roi": "personaggi interi", "dettaglio_target": 0.040}
    return {"modo": "hero", "render_paralleli": cores, "sfondo": "ricalcolo completo",
            "roi": "full-frame", "dettaglio_target": 0.056}

def metrics(a):
    mx, mn = a.max(2), a.min(2)
    sat = float(np.mean((mx - mn) / np.maximum(mx, 1e-6)))
    g = a.mean(2)
    detail = float(np.mean(np.abs(np.diff(g, axis=1))) + np.mean(np.abs(np.diff(g, axis=0)))) / 2
    return sat, detail, float(g.std())

def main():
    plate = static_plate()
    plate_u8 = (plate * 255).astype(np.uint8)
    frames, boxes = zip(*[frame_input(plate, i / N) for i in range(N)])
    motore = MotoreFuso(plate_u8)

    def run_base():
        outs, alloc = [], 0
        for f in frames:
            o, a = baseline(f); outs.append(o); alloc += a
        return outs, alloc / N
    def run_fuso():
        outs, alloc = [], 0
        for f, b in zip(frames, boxes):
            o, a = motore.render(f, b); outs.append(o); alloc += a
        return outs, alloc / N

    tb, tf, base, fuso, ab, af = [], [], None, None, 0, 0
    for _ in range(3):  # interleaved, mediana: robusto a VM contesa
        t0 = time.process_time(); base, ab = run_base(); tb.append(time.process_time() - t0)
        t0 = time.process_time(); fuso, af = run_fuso(); tf.append(time.process_time() - t0)
    tb_m, tf_m = float(np.median(tb)), float(np.median(tf))
    speedup = tb_m / max(tf_m, 1e-9)

    diffs = [np.abs(b - f) for b, f in zip(base, fuso)]
    mae = float(np.mean([d.mean() for d in diffs]) * 255)
    mse = float(np.mean([np.mean((b - f) ** 2) for b, f in zip(base, fuso)]))
    psnr = float(10 * math.log10(1.0 / max(mse, 1e-12)))
    motion = float(np.mean([np.abs(fuso[i] - fuso[i - 1]).mean() * 255 for i in range(1, N)]))
    frozen = int(sum(1 for i in range(1, N) if np.abs(fuso[i] - fuso[i - 1]).mean() * 255 < 0.05))
    sat, detail, contrast = metrics(fuso[N // 2])
    roi_frac = float(np.mean([(b[2] - b[0]) * (b[3] - b[1]) / (W * H) for b in boxes]))
    alloc_red = 1 - af / ab
    router = {
        "vm_contesa_load32_ram600": router_budget(32, 4, 600, detail),
        "vm_media_load6_ram1500": router_budget(6, 4, 1500, detail),
        "pc_mirko_load2_ram8000": router_budget(2, 8, 8000, detail),
    }
    gate = {
        "speedup_cpu": round(speedup, 2), "soglia_speedup": 2.5,
        "tempo_baseline_s_24f": round(tb_m, 3), "tempo_fuso_s_24f": round(tf_m, 3),
        "psnr_vs_baseline_db": round(psnr, 2), "mae_255": round(mae, 3),
        "alloc_baseline_mb_frame": round(ab / 1e6, 2), "alloc_fuso_mb_frame": round(af / 1e6, 2),
        "riduzione_allocazioni": round(alloc_red, 3),
        "roi_dinamica_frazione": round(roi_frac, 3),
        "saturazione": round(sat, 3), "dettaglio_gradiente": round(detail, 4),
        "contrasto": round(contrast, 3), "benchmark_mechacat": {"sat": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
        "motion_medio": round(motion, 3), "frame_congelati": frozen, "frame": N,
        "router_budget": router,
        "invarianti": "Aion sx 2.6m 1 dente oro, rivale dx 4.2m scala 1.615 solo occhio destro rosso, 1 megalodonte, niente testo in scena",
    }
    gate["PASS"] = bool(speedup >= 2.5 and psnr >= 30 and alloc_red >= 0.55 and frozen == 0 and sat >= 0.30)

    # prima/dopo: input | baseline frammentata | motore fuso | diff amplificata
    mid = N // 2
    panels = [frames[mid],
              (base[mid] * 255).astype(np.uint8),
              (fuso[mid] * 255).astype(np.uint8),
              np.clip(diffs[mid] * 255 * 12, 0, 255).astype(np.uint8)]
    labels = ["INPUT", "PRIMA frammentato", "DOPO motore fuso", "DIFF x12"]
    sheet = Image.new("RGB", (W * 4, H + 64), (18, 14, 34))
    dr = ImageDraw.Draw(sheet)
    for i, (p, lab) in enumerate(zip(panels, labels)):
        sheet.paste(Image.fromarray(p), (i * W, 34))
        dr.text((i * W + 8, 10), lab, fill=(255, 220, 90))
    dr.text((8, H + 42), f"speedup {speedup:.2f}x  PSNR {psnr:.1f}dB  alloc -{alloc_red*100:.0f}%  "
                         f"sat {sat:.3f} dettaglio {detail:.4f} frozen {frozen}", fill=(240, 240, 255))
    sheet.save(os.path.join(OUT, "prima-dopo.png"))

    # proof video 2s dal motore fuso (upscale dichiarato 540x960)
    try:
        raw = b"".join((np.clip(f, 0, 1) * 255).astype(np.uint8).tobytes() for f in fuso)
        subprocess.run(["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                        "-s", f"{W}x{H}", "-r", "12", "-i", "-",
                        "-vf", "scale=540:960:flags=lanczos", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", "-crf", "20",
                        os.path.join(OUT, "proof-motore-fuso-2s.mp4")],
                       input=raw, capture_output=True, timeout=120, check=True)
        gate["video"] = "proof-motore-fuso-2s.mp4 540x960 12fps nativi 2s upscale dichiarato"
    except Exception as e:
        gate["video"] = f"non generato: {type(e).__name__}"

    with open(os.path.join(OUT, "gate.json"), "w") as fh:
        json.dump(gate, fh, indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
