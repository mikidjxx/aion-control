import json, subprocess, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from volumetric_fog3 import froxel_fog

HERE = Path(__file__).parent
PLATE = HERE.parent / "aion-qualita1-shapekey-dettaglio-v009-dopo.png"
W, H, N, FPS = 360, 640, 24, 12

plate = np.asarray(Image.open(PLATE).convert("RGB").resize((W, H)), np.float32) / 255.0

def metrics(a):
    mx, mn = a.max(2), a.min(2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0).mean())
    g = a.mean(2)
    detail = float((np.abs(np.diff(g, axis=0)).mean() + np.abs(np.diff(g, axis=1)).mean()) / 2)
    contrast = float(g.std())
    return {"saturazione": round(sat, 4), "dettaglio": round(detail, 4), "contrasto": round(contrast, 4)}

frames, stats = [], None
for i in range(N):
    t = i / FPS
    # push-in lento dichiarato sul plate
    z = 1.0 + 0.05 * i / (N - 1)
    cw, ch = int(W / z), int(H / z)
    x0, y0 = (W - cw) // 2, (H - ch) // 2
    crop = plate[y0:y0 + ch, x0:x0 + cw]
    img = np.asarray(Image.fromarray((crop * 255).astype(np.uint8)).resize((W, H)), np.float32) / 255.0
    out, stats = froxel_fog(img, t=t)
    frames.append(out)

prima, dopo = plate, frames[N // 2]
m_prima, m_dopo = metrics(prima), metrics(dopo)
bench = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
soglia = {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14}
diffs = [float(np.abs(frames[i + 1] - frames[i]).mean() * 255) for i in range(N - 1)]
frozen = sum(1 for d in diffs if d < 0.05)

# prima/dopo
pd = Image.new("RGB", (W * 2 + 12, H + 34), (18, 14, 38))
pd.paste(Image.fromarray((prima * 255).astype(np.uint8)), (0, 34))
pd.paste(Image.fromarray((dopo * 255).astype(np.uint8)), (W + 12, 34))
d = ImageDraw.Draw(pd)
d.text((8, 10), "PRIMA plate v009", fill=(255, 220, 120))
d.text((W + 20, 10), "DOPO froxel volumetric fog", fill=(255, 220, 120))
pd.save(HERE / "prima-dopo.png")

# contact 6 beat
ct = Image.new("RGB", (W // 2 * 3 + 16, H // 2 * 2 + 12), (18, 14, 38))
for k, idx in enumerate([0, 5, 10, 14, 19, 23]):
    th = Image.fromarray((frames[idx] * 255).astype(np.uint8)).resize((W // 2, H // 2))
    ct.paste(th, (4 + (k % 3) * (W // 2 + 4), 4 + (k // 3) * (H // 2 + 4)))
ct.save(HERE / "contact.png")

# audio synth: vento filtrato + thump lava, loudnorm dopo
sr, dur = 44100, N / FPS
tt = np.arange(int(sr * dur)) / sr
rng = np.random.default_rng(3)
wind = np.convolve(rng.standard_normal(len(tt)), np.ones(400) / 400, mode="same") * 0.5
wind *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * tt)
thump = np.sin(2 * np.pi * 55 * tt) * np.exp(-3 * ((tt % 1.0))) * 0.4
audio = np.clip(wind + thump, -0.9, 0.9)
with wave.open(str(HERE / "audio.wav"), "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
    wf.writeframes((audio * 32767).astype(np.int16).tobytes())

raw = b"".join((f * 255).astype(np.uint8).tobytes() for f in frames)
subprocess.run(["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                "-r", str(FPS), "-i", "-", "-i", str(HERE / "audio.wav"),
                "-vf", "scale=540:960:flags=lanczos,fps=24",
                "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                str(HERE / "proof-2s.mp4")], input=raw, check=True, capture_output=True)
probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(HERE / "proof-2s.mp4")],
                       capture_output=True, text=True).stdout.strip()

gate = {
    "agente": "VolumetricFog3", "zero_spend": True, "merge": False,
    "tecnica": "froxel volumetric fog 45x80x24, height fog, fbm animata, in-scatter luna/lava/torce, Beer-Lambert, occlusione depth proxy",
    "prima": m_prima, "dopo": m_dopo, "benchmark_mecha_cat": bench, "soglia_monitor": soglia,
    "pass_pixel": {k: m_dopo[k] >= soglia[k] for k in soglia},
    "frame_nativi": N, "fps_nativi": FPS, "output": "540x960 24fps upscale+duplicazione dichiarati",
    "durata_s": float(probe), "motion_media": round(float(np.mean(diffs)), 3), "frozen": frozen,
    "fog_stats": {k: round(v, 4) if isinstance(v, float) else v for k, v in stats.items()},
    "monitor_film3d": "FAIL (fog su plate mesh primitive, depth proxy)",
}
(HERE / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
print(json.dumps(gate, indent=2, ensure_ascii=False))
