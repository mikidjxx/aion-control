"""Proof AnimeTech4: X-sheet limited animation + cel/ink/screentone/
speedlines/smear/impact su frame arena v009 veri. 3s 24fps, cache disegni."""
import json, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
from anime_tech4 import TECH_REGISTRY, compile_xsheet, xsheet_stats, apply_anime_stack

HERE = Path(__file__).parent
SRC = HERE.parent / "aion-qualita1-shapekey-dettaglio-v009-frames"
W, H, FPS = 540, 960, 24

BEATS = [
    {"name": "anticipazione", "seconds": 0.75, "exposure": 3, "effect": "screentone"},
    {"name": "azione",       "seconds": 0.75, "exposure": 2, "effect": "smear"},
    {"name": "impatto",      "seconds": 0.25, "exposure": 6, "effect": "impact"},
    {"name": "ruggito",      "seconds": 0.75, "exposure": 2, "effect": "speedlines"},
    {"name": "settle",       "seconds": 0.50, "exposure": 3, "effect": "screentone"},
]

def metrics(img):
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = float(np.mean((mx - mn) / np.maximum(mx, 1e-6)))
    g = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    grad = float(np.mean(np.abs(np.diff(g, axis=1))) + np.mean(np.abs(np.diff(g, axis=0))))  # stessa scala monitor
    return {"saturation": round(sat, 4), "detail_gradient": round(grad, 4),
            "contrast": round(float(g.std()), 4)}

def main():
    src_files = sorted(SRC.glob("f*.png"))
    assert len(src_files) >= 12, src_files
    # pingpong drawing substitution dai 12 disegni sorgente
    pool = [Image.open(p).convert("RGB").resize((W, H)) for p in src_files[:12]]
    pool = pool + pool[-2:0:-1]

    frames = compile_xsheet(BEATS, FPS)
    stats = xsheet_stats(frames)

    t0 = time.time()
    cache, ink_covs, out_frames = {}, [], []
    for f in frames:
        d = f["drawing"]
        if d not in cache:
            src = pool[d % len(pool)]
            cache[d], ink = apply_anime_stack(src, effect=f["effect"], boil_seed=d)
            ink_covs.append(ink)
        out_frames.append(cache[d])
    render_s = time.time() - t0

    # motion / frozen: hold intenzionali separati dai nuovi disegni
    diffs, frozen_new = [], 0
    prev = None
    for f, img in zip(frames, out_frames):
        cur = np.asarray(img.resize((135, 240))).astype(np.float32)
        if prev is not None:
            d = float(np.abs(cur - prev).mean())
            diffs.append(d)
            if f["is_new"] and d < 0.05:
                frozen_new += 1
        prev = cur
    impact_frames = sum(1 for f in frames if f["effect"] == "impact" and f["is_new"])

    # prima/dopo: sorgente vs stack anime (beat ruggito, speedlines)
    before = pool[6]
    after, _ = apply_anime_stack(before, effect="speedlines", boil_seed=6)
    sheet = Image.new("RGB", (W * 2 + 12, H + 44), (18, 14, 32))
    sheet.paste(before, (0, 44)); sheet.paste(after, (W + 12, 44))
    dr = ImageDraw.Draw(sheet)
    dr.text((14, 14), "PRIMA frame v009", fill=(255, 255, 255))
    dr.text((W + 26, 14), "DOPO cel+ink+speedlines (AnimeTech4)", fill=(255, 220, 120))
    sheet.save(HERE / "prima-dopo.png")

    # contact: 1 frame per beat
    picks, seen = [], set()
    for f, img in zip(frames, out_frames):
        if f["beat"] not in seen and f["is_new"]:
            seen.add(f["beat"]); picks.append((f["beat"], img))
    contact = Image.new("RGB", (270 * len(picks), 480 + 30), (18, 14, 32))
    dr = ImageDraw.Draw(contact)
    for i, (name, img) in enumerate(picks):
        contact.paste(img.resize((270, 480)), (i * 270, 30))
        dr.text((i * 270 + 8, 9), name, fill=(255, 220, 120))
    contact.save(HERE / "contact.png")

    # video via ffmpeg pipe
    proc = subprocess.run(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "20", str(HERE / "proof-3s.mp4")],
        input=b"".join(np.asarray(i).tobytes() for i in out_frames),
        capture_output=True)
    assert proc.returncode == 0, proc.stderr.decode()[-800:]

    mb, ma = metrics(before), metrics(after)
    gate = {
        "xsheet": stats, "beats": BEATS,
        "before": mb, "after": ma,
        "benchmark_mechacat": {"saturation": 0.337, "detail_gradient": 0.0562, "contrast": 0.155},
        "ink_coverage_mean": round(float(np.mean(ink_covs)), 4),
        "motion_mean_diff": round(float(np.mean(diffs)), 3),
        "frozen_new_drawings": frozen_new,
        "intentional_hold_frames": stats["hold_frames"],
        "impact_flash_frames": impact_frames,
        "render_unique_drawings_s": round(render_s, 2),
        "video": {"w": W, "h": H, "fps": FPS, "frames": len(out_frames),
                  "seconds": len(out_frames) / FPS},
    }
    checks = {
        "saturation>=0.30": ma["saturation"] >= 0.30,
        "detail>=0.025": ma["detail_gradient"] >= 0.025,
        "contrast>=0.14": ma["contrast"] >= 0.14,
        "ink_coverage_1_15pct": 0.01 <= gate["ink_coverage_mean"] <= 0.15,
        "drawing_savings>=50pct": stats["drawing_savings_pct"] >= 50,
        "frozen_new=0": frozen_new == 0,
        "flash<=3_per_s": impact_frames <= 3 * gate["video"]["seconds"],
        "motion>0": gate["motion_mean_diff"] > 0,
    }
    gate["checks"] = checks
    gate["PASS"] = all(checks.values())
    (HERE / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    (HERE / "registro.json").write_text(json.dumps(
        [{"nome": n, "licenza": l, "uso_aion": u, "integrazione": m}
         for n, l, u, m in TECH_REGISTRY], indent=2, ensure_ascii=False))
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
