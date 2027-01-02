#!/usr/bin/env python3
"""
Campo GPU Extra2 — Temporal Sample Vault (invenzione AION, CPU-only).

Idea: invece di renderizzare 16 sample per pixel a ogni frame (lavoro da GPU),
renderizza 1 spp/frame e RICICLA i sample dei frame precedenti, riproiettati
con i motion vector analitici che il motore gia' conosce (camera/rig Godot-Blender).
Accumulo capped a 16 frame + reset parziale nelle zone in movimento (disocclusione).
Risultato atteso: qualita' ~16 spp pagando ~1 spp + un warp image-space economico.

Proof onesta: il rumore 1-spp e' simulato su un frame reale AION (proxy del costo
sample, che in Cycles domina); l'accumulo/warp e' misurato davvero in wall-time.
Non e' un render film-3D: e' il modulo matematico da agganciare al pass AOV/motion.
"""
import json, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
SRC = OUT.parent / "aion-grafica-sup5-colori-prima-dopo.png"
W, H, T, SHIFT, SIGMA, CAP = 270, 480, 24, 2, 0.18, 16
rng = np.random.default_rng(20270102)

def load_gt():
    if SRC.exists():
        im = Image.open(SRC).convert("RGB")
        w, h = im.size
        im = im.crop((w // 2, 0, w, h)).resize((W + 90, H))  # meta' "dopo" + margine pan
    else:  # fallback sintetico
        y, x = np.mgrid[0:H, 0:W]
        im = Image.fromarray(np.stack([x / W, y / H, 1 - x / W], -1).astype(np.float32) * 255)
    return np.asarray(im).astype(np.float32) / 255.0

def metrics(a):
    mx, mn = a.max(-1), a.min(-1)
    sat = float(np.mean((mx - mn) / np.maximum(mx, 1e-6)))
    lum = a.mean(-1)
    grad = float(np.mean(np.abs(np.diff(lum, axis=1))) + np.mean(np.abs(np.diff(lum, axis=0))))
    return sat, grad / 2, float(lum.std())

def psnr(a, b):
    mse = float(np.mean((a - b) ** 2))
    return float(10 * np.log10(1.0 / max(mse, 1e-12))), float(np.sqrt(mse))

gt0 = load_gt()
frames_gt = [gt0[:, 67 - SHIFT * t:67 - SHIFT * t + W] for t in range(T)]  # pan reale, niente wrap

# maschera soggetto in movimento (disocclusione): ellisse che si muove contro camera
yy, xx = np.mgrid[0:H, 0:W]
def moving_mask(t):  # soft feather: niente flicker sul bordo maschera
    cx, cy = W * 0.5 - 3 * t, H * 0.55
    r = np.sqrt(((xx - cx) / 55) ** 2 + ((yy - cy) / 110) ** 2)
    return np.clip(1.25 - r, 0, 1).astype(np.float32)

# --- Metodo A: naive 1 spp (rumoroso, flicker) ---
t0 = time.perf_counter()
one_spp = [np.clip(f + (rng.standard_normal(f.shape,dtype=np.float32)*SIGMA), 0, 1) for f in frames_gt]
time_1 = time.perf_counter() - t0

# --- Metodo B: naive 16 spp/frame (riferimento "GPU") ---
t0 = time.perf_counter()
naive16 = []
for f in frames_gt:
    acc = np.zeros_like(f)
    for _ in range(CAP):
        acc += f + (rng.standard_normal(f.shape,dtype=np.float32)*SIGMA)
    naive16.append(np.clip(acc / CAP, 0, 1))
time_16 = time.perf_counter() - t0

# --- Metodo C: Temporal Sample Vault 1 spp + riciclo riproiettato ---
t0 = time.perf_counter()
vault, acc, count = [], None, None
for t, f in enumerate(frames_gt):
    noisy = f + (rng.standard_normal(f.shape, dtype=np.float32) * SIGMA)
    if acc is None:
        acc, count = noisy.copy(), np.ones((H, W), np.float32)
    else:
        hist = np.pad(acc, ((0,0),(SHIFT,0),(0,0)), mode="edge")[:, :W]  # riproiezione motion vector
        cnt = np.pad(count, ((0,0),(SHIFT,0)), mode="constant")[:, :W]   # eta' storia per pixel
        a_map = (1.0 / (cnt + 1.0))[..., None]          # pixel nuovo alpha=1, poi 1/2, 1/3...
        m = moving_mask(t)[..., None]                   # soggetto: storia corta, alpha>=0.18
        a_map = np.maximum(a_map, m * 0.18)
        acc = hist * (1 - a_map) + noisy * a_map
        count = np.minimum(cnt + 1.0, np.where(m[..., 0] > 0.5, 5.0, 1e6))
    vault.append(np.clip(acc.copy(), 0, 1))
time_vault = time.perf_counter() - t0

# metriche sull'ultimo frame + flicker temporale (diff consecutiva vs GT)
def flicker(seq):
    return float(np.mean([np.abs(seq[t] - seq[t-1]).mean() for t in range(12, T)]))  # regime, warmup 12f dichiarato
gt_flick = flicker(frames_gt)
res = {}
for name, seq, tm in [("1spp", one_spp, time_1), ("naive16", naive16, time_16), ("vault", vault, time_vault)]:
    p, r = psnr(seq[-1], frames_gt[-1])
    res[name] = {"psnr_db": round(p, 2), "rmse": round(r, 4),
                 "flicker": round(flicker(seq), 4), "time_s": round(tm, 3)}
sat, grad, con = metrics(vault[-1])
speedup = time_16 / max(time_vault, 1e-9)
flicker_cut = 1 - (res["vault"]["flicker"] - gt_flick) / max(res["1spp"]["flicker"] - gt_flick, 1e-9)

gate = {
    "metodo": "Temporal Sample Vault: 1 spp/frame + riciclo riproiettato + mappa eta-storia per pixel",
    "frame": f"{W}x{H}", "frame_totali": T, "sigma_1spp": SIGMA,
    "risultati": res, "flicker_gt": round(gt_flick, 4),
    "speedup_vs_naive16_x": round(speedup, 2),
    "riduzione_flicker_vs_1spp_pct": round(flicker_cut * 100, 1),
    "vault_sat": round(sat, 3), "vault_dettaglio": round(grad, 4), "vault_contrasto": round(con, 3),
    "benchmark_mechacat": {"sat": 0.337, "dettaglio": 0.056, "contrasto": 0.155},
    "checks": {
        "psnr_vault_entro_1db_naive16": res["vault"]["psnr_db"] >= res["naive16"]["psnr_db"] - 1.0,
        "speedup_almeno_4x": speedup >= 4,
        "flicker_ridotto_almeno_70pct": flicker_cut >= 0.70,
        "sat_almeno_030": sat >= 0.30,
        "contrasto_almeno_014": con >= 0.14,
    },
}
gate["gate"] = "PASS" if all(gate["checks"].values()) else "FAIL"
gate["gap_onesto"] = ("Rumore 1-spp simulato (proxy costo sample Cycles); accumulo/warp reali. "
                      "Dettaglio sotto benchmark Mecha Cat: il modulo toglie rumore/flicker, "
                      "non crea sculpt/acting. Da agganciare a motion pass Godot/Blender.")
(OUT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))

# prima/dopo: GT | 1spp | Vault | naive16
panels = [("GT frame reale", frames_gt[-1]), ("1 spp rumoroso", one_spp[-1]),
          ("VAULT 1spp+riciclo", vault[-1]), ("naive 16 spp", naive16[-1])]
sheet = Image.new("RGB", (W * 4, H + 28), (16, 14, 32))
d = ImageDraw.Draw(sheet)
for i, (label, a) in enumerate(panels):
    sheet.paste(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), (i * W, 28))
    d.text((i * W + 8, 8), label, fill=(255, 210, 90))
sheet.save(OUT / "prima-dopo-temporal-vault.png")
# frame vault per video proof
fdir = OUT / "frames"; fdir.mkdir(exist_ok=True)
for t, a in enumerate(vault):
    Image.fromarray((a * 255).astype(np.uint8)).save(fdir / f"f{t:03d}.png")
print(json.dumps(gate, indent=2, ensure_ascii=False))
