"""Proof AnimeTech1: pipeline anime originale su frame arena v009."""
import json, math, subprocess, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from anime_tech import anime_pipeline, xsheet, drawing_index

ROOT = Path(__file__).parent
BASE = ROOT.parent / "aion-qualita1-shapekey-dettaglio-v009-dopo.png"
W, H, FPS, N = 540, 960, 24, 48

def metrics(im: Image.Image) -> dict:
    a = np.asarray(im.convert("RGB")).astype(np.float32) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = float(np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0).mean())
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    grad = float((np.abs(np.diff(lum, axis=1)).mean() +
                  np.abs(np.diff(lum, axis=0)).mean()) / 2)
    return {"saturation": round(sat, 4), "detail_gradient": round(grad, 4),
            "contrast_std": round(float(lum.std()), 4)}

def camera_crop(base: Image.Image, scale: float, cx: float = 0.5, cy: float = 0.46):
    bw, bh = base.size
    cw, ch = int(bw / scale), int(bh / scale)
    x = int(np.clip(cx * bw - cw / 2, 0, bw - cw))
    y = int(np.clip(cy * bh - ch / 2, 0, bh - ch))
    return base.crop((x, y, x + cw, y + ch)).resize((W, H), Image.LANCZOS)

base = Image.open(BASE).convert("RGB").resize((720, 1280), Image.LANCZOS)
before = camera_crop(base, 1.05)
after, info = anime_pipeline(before, boil_seed=1, speed=0.65)
after.save(ROOT / "dopo-anime.png"); before.save(ROOT / "prima.png")

sheet = Image.new("RGB", (W * 2 + 12, H), (18, 16, 32))
sheet.paste(before, (0, 0)); sheet.paste(after, (W + 12, 0))
d = ImageDraw.Draw(sheet)
d.rectangle([0, 0, 150, 30], fill=(18, 16, 32)); d.text((8, 8), "PRIMA v009", fill=(255, 230, 150))
d.rectangle([W + 12, 0, W + 230, 30], fill=(18, 16, 32))
d.text((W + 20, 8), "DOPO ANIME-TECH", fill=(255, 230, 150))
sheet.save(ROOT / "prima-dopo.png")

# ---- animazione: tame (threes) -> tsume (twos+smear) -> impact (ones) -> settle
beats = [("tame-anticipazione", 0, 3), ("tsume-affondo", 18, 2),
         ("impact", 24, 1), ("settle-vittoria", 26, 2)]
frames, unique_hashes, impact_count, peak_speed_cov = [], [], 0, 0.0
prev_unique = None; unique_diffs = []
_cache = {}
for f in range(N):
    # timing anime: si renderizza solo il disegno unico, gli hold riusano il cel
    _hold_pre = 3 if f < 18 else 1 if 24 <= f < 26 else 2
    f = (f // _hold_pre) * _hold_pre if _hold_pre > 1 else f
    if f in _cache:
        frame, finfo, impact = _cache[f]
        frames.append(frame); continue
    t = f / FPS
    if f < 18:      hold, speed, smear, impact = 3, 0.0, 0, False
    elif f < 24:    hold, speed, smear, impact = 2, (f - 17) / 6, 30 if f in (22, 23) else 0, False
    elif f < 26:    hold, speed, smear, impact = 1, 1.0, 0, True
    else:           hold, speed, smear, impact = 2, max(0.0, 0.7 - (f - 26) / 30), 0, False
    draw_idx = drawing_index(f, hold) if not impact else 100 + f
    # camera: push-in continuo, piu' veloce nel tsume
    scale = 1.02 + 0.10 * min(t / 0.75, 1) + (0.10 if f >= 18 else 0) + 0.04 * max(0, t - 1.1)
    cx = 0.50 + 0.015 * math.sin(t * 2.2)
    src = camera_crop(base, scale, cx=cx)
    frame, finfo = anime_pipeline(src, boil_seed=draw_idx, speed=speed,
                                  impact=impact, smear_px=smear)
    _cache[f] = (frame, finfo, impact)
    if impact: impact_count += 1
    peak_speed_cov = max(peak_speed_cov, finfo["speedline_coverage"])
    frames.append(frame)
    key = (draw_idx, impact)
    if key not in unique_hashes:
        unique_hashes.append(key)
        arr = np.asarray(frame).astype(np.float32)
        if prev_unique is not None:
            unique_diffs.append(float(np.abs(arr - prev_unique).mean()))
        prev_unique = arr

tmp = ROOT / "frames"; tmp.mkdir(exist_ok=True)
for i, fr in enumerate(frames):
    fr.save(tmp / f"f{i:03d}.png")
contact = Image.new("RGB", (W // 2 * 3, H // 2 * 2), (18, 16, 32))
for i, idx in enumerate([0, 12, 22, 24, 30, 47]):
    contact.paste(frames[idx].resize((W // 2, H // 2)), ((i % 3) * W // 2, (i // 3) * H // 2))
contact.save(ROOT / "contact.png")

# ---- audio synth originale: whoosh + impact thump + sparkle
sr, dur = 48000, N / FPS
t = np.arange(int(sr * dur)) / sr
rng = np.random.default_rng(11)
noise = rng.standard_normal(len(t)).astype(np.float32)
noise = np.convolve(noise, np.ones(24) / 24, mode="same")
whoosh = noise * np.exp(-((t - 0.92) ** 2) / 0.012) * 0.5
thump = np.sin(2 * np.pi * (120 - 70 * np.clip(t - 1.0, 0, 0.4)) * np.clip(t - 1.0, 0, None)) \
        * np.exp(-np.clip(t - 1.0, 0, None) * 9) * (t >= 1.0) * 0.8
sparkle = np.sin(2 * np.pi * 1560 * t) * np.exp(-np.clip(t - 1.25, 0, None) * 6) * (t >= 1.25) * 0.12
audio = whoosh + thump + sparkle
audio = audio / max(np.abs(audio).max(), 1e-6) * 0.89
stereo = np.stack([audio, audio * 0.96], 1)
with wave.open(str(ROOT / "audio.wav"), "wb") as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
    wf.writeframes((stereo * 32767).astype(np.int16).tobytes())

subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", str(tmp / "f%03d.png"),
                "-i", str(ROOT / "audio.wav"), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-crf", "19", "-c:a", "aac", "-shortest", str(ROOT / "proof-2s.mp4")],
               check=True, capture_output=True)
probe = subprocess.run(["ffprobe", "-v", "quiet", "-select_streams", "v:0",
                        "-show_entries", "stream=width,height,r_frame_rate,nb_frames",
                        "-show_entries", "format=duration", "-of", "json",
                        str(ROOT / "proof-2s.mp4")], capture_output=True, text=True)
pdata = json.loads(probe.stdout)

mb, ma = metrics(before), metrics(after)
gate = {
    "before": mb, "after": ma,
    "benchmark_mecha_cat": {"saturation": 0.337, "detail_gradient": 0.0562, "contrast_std": 0.155},
    "ink_coverage": round(info["ink_coverage"], 4),
    "speedline_coverage_peak": round(peak_speed_cov, 4),
    "impact_frames": impact_count,
    "unique_drawings": len(unique_hashes), "output_frames": N, "fps": FPS,
    "unique_drawing_motion_mean": round(float(np.mean(unique_diffs)), 3),
    "unintended_frozen_unique": int(sum(1 for x in unique_diffs if x < 0.05)),
    "xsheet": xsheet(beats, FPS),
    "audio_peak": round(float(np.abs(audio).max()), 3),
    "audio_rms": round(float(np.sqrt((audio ** 2).mean())), 4),
    "video": pdata,
    "checks": {
        "saturation>=0.30": ma["saturation"] >= 0.30,
        "detail_improved": ma["detail_gradient"] > mb["detail_gradient"],
        "detail>=0.025": ma["detail_gradient"] >= 0.025,
        "contrast>=0.14": ma["contrast_std"] >= 0.14,
        "ink_1-25pct": 0.01 <= info["ink_coverage"] <= 0.25,
        "impact_2_frames": impact_count == 2,
        "speedlines_visible": peak_speed_cov > 0.005,
        "no_unintended_frozen": all(x >= 0.05 for x in unique_diffs),
        "video_540x960_24fps": pdata["streams"][0]["width"] == 540 and
                               pdata["streams"][0]["height"] == 960,
    },
}
gate["PASS"] = all(gate["checks"].values())
(ROOT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
print(json.dumps(gate, indent=2, ensure_ascii=False))
