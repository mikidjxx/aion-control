#!/usr/bin/env python3
"""SaltoQualita1 post: micro-dettaglio multi-scala mascherato, bloom emissivi,
vibrance selettiva (freno ciano), split-tone viola/oro, vignetta. Gate vs Mecha Cat."""
import json, pathlib
import numpy as np
from PIL import Image, ImageFilter

ROOT = pathlib.Path(__file__).parent
SRC = ROOT / "frames_v2"
OUT = ROOT / "frames_post"; OUT.mkdir(exist_ok=True)
W, H = 540, 960

def metrics(a):
    a = a.astype(np.float32) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = float(((mx - mn) / np.maximum(mx, 1e-6)).mean())
    g = a.mean(2)
    grad = float((np.abs(np.diff(g, axis=1)).mean() + np.abs(np.diff(g, axis=0)).mean()) / 2)
    return {"saturazione": round(sat, 4), "dettaglio_gradiente": round(grad, 4),
            "contrasto": round(float(g.std()), 4)}

def post(im):
    im = im.resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255.0
    # micro-dettaglio 3 scale su luminanza, tinta preservata
    lum = a.mean(2)
    det = np.zeros_like(lum)
    for r, w in [(1, 0.55), (3, 0.35), (8, 0.22)]:
        blur = np.asarray(Image.fromarray((lum * 255).astype(np.uint8))
                          .filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255.0
        det += w * (lum - blur)
    a *= np.clip(1 + det[..., None] * 4.4, 0.62, 1.65)
    # vibrance selettiva + freno ciano Aion
    mx, mn = a.max(2, keepdims=True), a.min(2, keepdims=True)
    mean = a.mean(2, keepdims=True)
    sat_amt = 1.42 - 0.55 * ((mx - mn) / np.maximum(mx, 1e-6))
    a = mean + (a - mean) * sat_amt
    cyan = np.clip(a[..., 2] - a[..., 0], 0, 1) * np.clip(a[..., 1] - a[..., 0], 0, 1)
    a[..., 1] -= cyan * 0.10; a[..., 2] -= cyan * 0.04
    # split-tone: ombre viola, alte luci oro; S-curve filmica
    l = np.clip(a.mean(2, keepdims=True), 0, 1)
    a += (1 - l) * np.array([-0.01, -0.02, 0.05]) + l * l * np.array([0.045, 0.02, -0.03])
    a = np.clip(a, 0, 1); a = a * a * (3 - 2 * a) * 0.35 + a * 0.65
    out = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    # bloom emissivi (occhio rosso, oro, lava)
    b = np.asarray(out).astype(np.float32) / 255.0
    glow = np.clip(b - 0.72, 0, 1) ** 2
    glow_im = Image.fromarray((glow * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9))
    b = np.clip(b + np.asarray(glow_im).astype(np.float32) / 255.0 * 0.85, 0, 1)
    # vignetta profondita
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.30 * (((xx / W - .5) * 2) ** 2 + ((yy / H - .5) * 2) ** 2) / 2
    b *= vig[..., None]
    return Image.fromarray((np.clip(b, 0, 1) * 255).astype(np.uint8))

files = sorted(SRC.glob("f*.ppm"))
assert files, "nessun frame"
raw_m, post_frames = [], []
for i, f in enumerate(files):
    im = Image.open(f).convert("RGB")
    raw_m.append(metrics(np.asarray(im.resize((W, H), Image.LANCZOS))))
    p = post(im); p.save(OUT / f"f{i:03d}.png"); post_frames.append(np.asarray(p))
post_m = [metrics(f) for f in post_frames]
diffs = [float(np.abs(post_frames[i].astype(float) - post_frames[i-1].astype(float)).mean())
         for i in range(1, len(post_frames))]
def avg(ms, k): return round(float(np.mean([m[k] for m in ms])), 4)
gate = {
  "agente": "SaltoQualita1",
  "tecnica": "SDF v2: criniera ciocche cadenti 2 strati, acting testa thrust/recoil/jaw-thrust, bump fine 24x, camera bassa soggetti grandi, post micro-dettaglio 3 scale+bloom+vibrance",
  "frame_nativi": len(files), "output": "540x960 24fps minterpolate dichiarato",
  "prima_grafica3d1": {"saturazione": 0.3781, "dettaglio_gradiente": 0.0108, "contrasto": 0.1124},
  "raw_v2": {k: avg(raw_m, k) for k in raw_m[0]},
  "dopo_post": {k: avg(post_m, k) for k in post_m[0]},
  "benchmark_mechacat": {"saturazione": 0.337, "dettaglio_gradiente": 0.0562, "contrasto": 0.155},
  "soglia_monitor_dettaglio": 0.025,
  "motion_medio": round(float(np.mean(diffs)), 3),
  "frame_congelati": int(sum(1 for d in diffs if d < 0.05)),
  "invarianti": "Aion sinistra 2.6m 1 dente oro cravatta oro, rivale destra 4.2m scala 1.615 solo occhio destro anatomico rosso sinistro cicatrice, 1 megalodonte, niente testo",
}
gate["gate_pixel"] = {
  "saturazione": gate["dopo_post"]["saturazione"] >= 0.30,
  "dettaglio_soglia_monitor": gate["dopo_post"]["dettaglio_gradiente"] >= 0.025,
  "contrasto": gate["dopo_post"]["contrasto"] >= 0.14,
  "frozen_zero": gate["frame_congelati"] == 0,
}
(ROOT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
# prima/dopo: vecchio grafica3d1 frame vs nuovo picco (frame centrale)
old = Image.open(ROOT.parent / "aion-grafica3d1" / "frames_full" / "f006.ppm").convert("RGB").resize((W, H), Image.LANCZOS)
new = Image.open(OUT / f"f{4:03d}.png")
sheet = Image.new("RGB", (W * 2, H)); sheet.paste(old, (0, 0)); sheet.paste(new, (W, 0))
sheet.save(ROOT / "prima-dopo.png")
# contact 6 beat
idx = np.linspace(0, len(files) - 1, 6).astype(int)
contact = Image.new("RGB", (W // 2 * 3, H // 2 * 2))
for j, i in enumerate(idx):
    contact.paste(Image.open(OUT / f"f{i:03d}.png").resize((W // 2, H // 2)),
                  ((j % 3) * W // 2, (j // 3) * H // 2))
contact.save(ROOT / "contact.png")
print(json.dumps(gate, indent=2, ensure_ascii=False))
