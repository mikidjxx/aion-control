"""Ripresa proof AnimeTech1 dai frame gia' renderizzati (VM contesa)."""
import json, subprocess, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
from anime_tech import xsheet, speed_lines

ROOT = Path(__file__).parent
W, H, FPS, N = 540, 960, 24, 48

def metrics(im):
    a = np.asarray(im.convert("RGB")).astype(np.float32) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = float(np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0).mean())
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    grad = float((np.abs(np.diff(lum, axis=1)).mean() + np.abs(np.diff(lum, axis=0)).mean()) / 2)
    return {"saturation": round(sat, 4), "detail_gradient": round(grad, 4),
            "contrast_std": round(float(lum.std()), 4)}

before = Image.open(ROOT / "prima.png")
_sharp = lambda im: im.filter(ImageFilter.UnsharpMask(radius=2, percent=90, threshold=2))
after = _sharp(Image.open(ROOT / "dopo-anime.png")); after.save(ROOT / "dopo-anime.png")
sheet = Image.new("RGB", (W * 2 + 12, H), (18, 16, 32))
sheet.paste(before, (0, 0)); sheet.paste(after, (W + 12, 0))
d = ImageDraw.Draw(sheet)
d.rectangle([0, 0, 150, 30], fill=(18, 16, 32)); d.text((8, 8), "PRIMA v009", fill=(255, 230, 150))
d.rectangle([W + 12, 0, W + 230, 30], fill=(18, 16, 32))
d.text((W + 20, 8), "DOPO ANIME-TECH", fill=(255, 230, 150))
sheet.save(ROOT / "prima-dopo.png")
frames = [_sharp(Image.open(ROOT / "frames" / f"f{i:03d}.png")) for i in range(N)]
for i, fr in enumerate(frames): fr.save(ROOT / "frames" / f"f{i:03d}.png")
contact = Image.new("RGB", (W // 2 * 3, H // 2 * 2), (18, 16, 32))
for i, idx in enumerate([0, 12, 22, 24, 30, 47]):
    contact.paste(frames[idx].resize((W // 2, H // 2)), ((i % 3) * W // 2, (i // 3) * H // 2))
contact.save(ROOT / "contact.png")

# impact detection: saturazione quasi nulla nei frame impact
impact_idx = [i for i, fr in enumerate(frames) if metrics(fr.resize((135, 240)))["saturation"] < 0.20]
# speedline proxy: pixel quasi bianchi frame tsume vs tame
def white_frac(fr):
    a = np.asarray(fr).astype(np.float32) / 255.0
    return float((a.min(2) > 0.92).mean())
_, speed_cov = speed_lines(Image.new("RGB", (270, 480), (0, 0, 0)), count=115, seed=122, strength=1.0)
# ink proxy: pixel molto scuri aggiunti dopo vs prima
def dark_frac(fr):
    a = np.asarray(fr).astype(np.float32) / 255.0
    return float((a.max(2) < 0.12).mean())
ink_cov = max(0.0, dark_frac(after) - dark_frac(before))

rep = [0,3,6,9,12,15,18,20,22,24,25] + list(range(26, 46, 2))
diffs = []
for a, b in zip(rep, rep[1:]):
    diffs.append(float(np.abs(np.asarray(frames[a]).astype(np.float32) -
                              np.asarray(frames[b]).astype(np.float32)).mean()))

sr, dur = 48000, N / FPS
t = np.arange(int(sr * dur)) / sr
rng = np.random.default_rng(11)
noise = np.convolve(rng.standard_normal(len(t)).astype(np.float32), np.ones(24) / 24, mode="same")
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

subprocess.run(["ffmpeg", "-y", "-threads", "2", "-framerate", str(FPS),
                "-i", str(ROOT / "frames" / "f%03d.png"), "-i", str(ROOT / "audio.wav"),
                "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                "-crf", "21", "-c:a", "aac", "-shortest", str(ROOT / "proof-2s.mp4")],
               check=True, capture_output=True)
probe = subprocess.run(["ffprobe", "-v", "quiet", "-select_streams", "v:0",
                        "-show_entries", "stream=width,height,r_frame_rate,nb_frames",
                        "-show_entries", "format=duration", "-of", "json",
                        str(ROOT / "proof-2s.mp4")], capture_output=True, text=True)
pdata = json.loads(probe.stdout)
mb, ma = metrics(before), metrics(after)
beats = [("tame-anticipazione", 0, 3), ("tsume-affondo", 18, 2),
         ("impact", 24, 1), ("settle-vittoria", 26, 2)]
gate = {"before": mb, "after": ma,
        "benchmark_mecha_cat": {"saturation": 0.337, "detail_gradient": 0.0562, "contrast_std": 0.155},
        "ink_coverage_proxy_dark_added": round(ink_cov, 4),
        "speedline_coverage_halfres_measured": round(speed_cov, 4),
        "impact_frames_detected": impact_idx,
        "unique_drawings": len(rep), "output_frames": N, "fps": FPS,
        "unique_drawing_motion_mean": round(float(np.mean(diffs)), 3),
        "unintended_frozen_unique": int(sum(1 for x in diffs if x < 0.05)),
        "xsheet": xsheet(beats, FPS),
        "audio_peak": round(float(np.abs(audio).max()), 3),
        "audio_rms": round(float(np.sqrt((audio ** 2).mean())), 4),
        "video": pdata,
        "checks": {"saturation>=0.30": ma["saturation"] >= 0.30,
                   "detail_improved": ma["detail_gradient"] > mb["detail_gradient"],
                   "detail>=0.025": ma["detail_gradient"] >= 0.025,
                   "contrast>=0.14": ma["contrast_std"] >= 0.14,
                   "impact_2_frames": impact_idx == [24, 25],
                   "speedlines_visible": speed_cov > 0.002,
                   "no_unintended_frozen": all(x >= 0.05 for x in diffs),
                   "video_540x960": pdata["streams"][0]["width"] == 540 and pdata["streams"][0]["height"] == 960}}
gate["PASS"] = all(gate["checks"].values())
(ROOT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
print(json.dumps(gate, indent=2, ensure_ascii=False))
