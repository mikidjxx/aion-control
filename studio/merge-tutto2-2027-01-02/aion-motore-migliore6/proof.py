"""Proof MotoreMigliore6: baseline ingenua vs governatore, stessi pixel finali.

Baseline (come lavorava il motore): shading procedurale costoso full-frame +
64 micro-strati per-pixel, ricalcolati a OGNI frame.
Governatore: plate statica calcolata 1 volta e cachata, dirty-tile solo sui
soggetti in movimento, 64 strati compilati in LUT. Misura tempo, PSNR/MAE,
dirty %, saturazione/dettaglio/contrasto, frozen, routing e guard OOM.
"""
import json, time
import numpy as np
from PIL import Image, ImageDraw
from motore_migliore6 import ShotGovernor, compile_lut_64, apply_lut, apply_64_layers_naive, dirty_tiles

W, H, FRAMES = 270, 480, 16
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
u, v = xx / W, yy / H

def shade_background():
    """Shading arena costoso: fbm multi-ottava per-pixel (cielo/vulcano/lava)."""
    n = np.zeros((H, W), np.float32)
    for octv, amp in [(3, .5), (6, .25), (12, .125), (24, .0625), (48, .03125)]:
        n += amp * np.sin((u * octv + np.sin(v * octv * 1.7)) * 6.2831) \
                 * np.cos((v * octv * 0.8 + np.cos(u * octv)) * 6.2831)
    sky = np.stack([0.16 + 0.25 * (1 - v), 0.10 + 0.12 * (1 - v), 0.38 + 0.3 * (1 - v)], -1)
    lava = np.clip(n * 2.2 - 0.55, 0, 1)[..., None] * np.array([1.0, 0.42, 0.08], np.float32)
    ground = np.stack([0.13 + 0.1 * n, 0.11 + 0.07 * n, 0.16 + 0.09 * n], -1)
    img = np.where((v > 0.62)[..., None], ground, sky)
    img = img + lava * (v > 0.62)[..., None]
    # fossato turchese prospettico
    moat = ((v > 0.58) & (v < 0.63))[..., None]
    img = np.where(moat, np.array([0.05, 0.75, 0.72], np.float32) * (0.8 + 0.3 * n[..., None]), img)
    return np.clip(img, 0, 1).astype(np.float32)

def draw_subjects(base, t):
    """Aion sx (2,6m) e rivale dx (4,2m, scala 1,615) in movimento; ritorna box."""
    img = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    bob_a = int(6 * np.sin(t * 6.28)); lunge = int(14 * max(0, np.sin(t * 3.14)))
    ax, ay, ah = 62 + lunge, 300 + bob_a, 118            # Aion
    rx, ry, rh = 196 - lunge // 2, 252 - bob_a // 2, 191  # rivale 118*1,615=191
    d.ellipse([ax - 34, ay - ah, ax + 34, ay], fill=(38, 92, 118))          # corpo squalo
    d.ellipse([ax - 44, ay - ah - 34, ax + 44, ay - ah + 30], fill=(245, 176, 32))  # criniera oro
    d.ellipse([ax - 24, ay - ah - 16, ax + 24, ay - ah + 26], fill=(52, 110, 138))
    d.rectangle([ax + 6, ay - ah + 12, ax + 13, ay - ah + 20], fill=(255, 210, 40))  # 1 dente oro
    d.ellipse([rx - 52, ry - rh, rx + 52, ry], fill=(92, 64, 48))           # rivale
    d.ellipse([rx - 34, ry - rh - 26, rx + 34, ry - rh + 34], fill=(70, 50, 38))
    d.ellipse([rx + 8, ry - rh - 6, rx + 18, ry - rh + 4], fill=(255, 30, 30))  # solo occhio dx rosso
    boxes = [(ax - 46, ay - ah - 36, ax + 46, ay + 2), (rx - 54, ry - rh - 28, rx + 54, ry + 2)]
    return np.asarray(img).astype(np.float32) / 255.0, boxes

def metrics(img):
    g = img.mean(-1)
    mx, mn = img.max(-1), img.min(-1)
    sat = float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)))
    grad = float(np.mean(np.abs(np.diff(g, axis=1))) + np.mean(np.abs(np.diff(g, axis=0)))) / 2
    return {"saturazione": round(sat, 4), "dettaglio_gradiente": round(grad, 4),
            "contrasto": round(float(g.std()), 4)}

# ---------- baseline ingenua ----------
t0 = time.perf_counter(); base_frames = []
for i in range(FRAMES):
    frame, _ = draw_subjects(shade_background(), i / FRAMES)
    base_frames.append(apply_64_layers_naive(frame))
t_base = time.perf_counter() - t0

# ---------- governatore ----------
gov = ShotGovernor()
lut = compile_lut_64()
t0 = time.perf_counter(); gov_frames = []; dirty_frac = []
plate, _ = gov.plate("arena-vulcano-shot2", shade_background)
plate_graded = apply_lut(plate, lut)
prev_boxes, prev_frame = None, None
for i in range(FRAMES):
    frame, boxes = draw_subjects(plate, i / FRAMES)
    graded = apply_lut(frame, lut)
    if prev_frame is None:
        out = graded; dirty_frac.append(1.0)
    else:
        tiles = dirty_tiles(prev_boxes, boxes, W, H, tile=30)
        out = prev_frame.copy()
        for (tx, ty) in tiles:
            out[ty*30:(ty+1)*30, tx*30:(tx+1)*30] = graded[ty*30:(ty+1)*30, tx*30:(tx+1)*30]
        dirty_frac.append(len(tiles) / ((W // 30) * (H // 30)))
    gov_frames.append(out); prev_boxes, prev_frame = boxes, out
t_gov = time.perf_counter() - t0

# ---------- misure ----------
diffs = [np.abs(a - b).mean() for a, b in zip(base_frames, gov_frames)]
mae = float(np.mean(diffs)) * 255
mse = float(np.mean([(a - b) ** 2 for a, b in zip(base_frames, gov_frames)]))
psnr = float(10 * np.log10(1.0 / max(mse, 1e-12)))
motion = [float(np.abs(gov_frames[i] - gov_frames[i-1]).mean() * 255) for i in range(1, FRAMES)]
frozen = sum(1 for m in motion if m < 0.01)
m = metrics(gov_frames[-1])

routing = {
    "shot_volume_arena": gov.route({"frames": 96, "static_background": True}),
    "shot_hero_closeup": gov.route({"frames": 12, "hero": True, "closeup_faces": True}),
    "shot_solo_post": gov.route({"only_post": True}),
    "shot_subdiv_mergiata": gov.route({"subdivision_on_merged_glb": True}),
    "shot_ram_eccessiva": gov.route({"w": 2160, "h": 3840, "tris": 3_000_000, "samples": 64, "shell_layers": 12}),
}
gate = {
    "speedup_x": round(t_base / t_gov, 2), "t_baseline_s": round(t_base, 2), "t_governatore_s": round(t_gov, 2),
    "psnr_db_vs_baseline": round(psnr, 2), "mae_255": round(mae, 3),
    "dirty_tile_medio": round(float(np.mean(dirty_frac[1:])), 4),
    "pixel_risparmiati": round(1 - float(np.mean(dirty_frac[1:])), 4),
    "motion_medio": round(float(np.mean(motion)), 3), "frozen": frozen, **m,
    "routing": routing,
    "pass": bool(t_base / t_gov >= 3 and psnr >= 35 and frozen == 0
                 and routing["shot_volume_arena"]["lane"] == "CACHE"
                 and routing["shot_hero_closeup"]["lane"] == "HERO"
                 and routing["shot_subdiv_mergiata"]["lane"] == "BLOCKED"
                 and routing["shot_ram_eccessiva"]["lane"] == "BLOCKED"),
}
print(json.dumps(gate, indent=1, ensure_ascii=False))
json.dump(gate, open("gate.json", "w"), indent=1, ensure_ascii=False)

# prima/dopo: baseline | governatore | diff amplificata + strip movimento
diff_img = np.clip(np.abs(base_frames[-1] - gov_frames[-1]) * 12, 0, 1)
strip = np.concatenate([gov_frames[i] for i in (0, 5, 10, 15)], axis=1)
top = np.concatenate([base_frames[-1], gov_frames[-1], diff_img], axis=1)
canvas = Image.new("RGB", (top.shape[1], top.shape[0] + strip.shape[0] // 2), (10, 10, 24))
canvas.paste(Image.fromarray((top * 255).astype(np.uint8)), (0, 0))
canvas.paste(Image.fromarray((strip * 255).astype(np.uint8)).resize((top.shape[1], strip.shape[0] // 2)), (0, top.shape[0]))
canvas.save("prima-dopo.png")
# video proof governatore (upscale dichiarato 540x960)
for i, f in enumerate(gov_frames):
    Image.fromarray((f * 255).astype(np.uint8)).resize((540, 960), Image.LANCZOS).save(f"/tmp/mm6_{i:03d}.png")
