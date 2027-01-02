import json, subprocess, os
import numpy as np
from PIL import Image, ImageDraw
from ssr_reflection import ssr

BASE = os.path.expanduser("~/workspace/your_files")
OUT = os.path.join(BASE, "aion-ssr-reflection1")
plate = np.asarray(Image.open(os.path.join(BASE, "aion-qualita1-shapekey-dettaglio-v009-dopo.png")).convert("RGB"))

def metrics(a):
    f = a.astype(np.float32) / 255.0
    sat = float((f.max(2) - f.min(2)).mean())
    gray = f.mean(2)
    det = float((np.abs(np.diff(gray, axis=0)).mean() + np.abs(np.diff(gray, axis=1)).mean()) / 2)
    con = float(gray.std())
    return {"saturazione": round(sat, 4), "dettaglio": round(det, 4), "contrasto": round(con, 4)}

after, stats = ssr(plate, phase=0.25)
m0, m1 = metrics(plate), metrics(after)
bench = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
soglia = {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14}
gate_pixel = all(m1[k] >= soglia[k] for k in soglia)

# prima/dopo
h, w = plate.shape[:2]
pd = Image.new("RGB", (w * 2 + 12, h + 34), (18, 14, 36))
pd.paste(Image.fromarray(plate), (0, 34)); pd.paste(Image.fromarray(after), (w + 12, 34))
d = ImageDraw.Draw(pd)
d.text((8, 10), "PRIMA  plate v009", fill=(255, 220, 120))
d.text((w + 20, 10), "DOPO  + SSR acqua/basalto", fill=(140, 255, 220))
pd.save(os.path.join(OUT, "prima-dopo.png"))

# video: onde animate, 24 frame nativi 12fps = 2s, upscale 540x960 dichiarato
frames = []
for i in range(24):
    fr, _ = ssr(plate, phase=i / 24.0)
    frames.append(fr)
motion = float(np.mean([np.abs(frames[i].astype(int) - frames[i-1].astype(int)).mean() for i in range(1, 24)]))
frozen = int(sum(1 for i in range(1, 24) if np.abs(frames[i].astype(int) - frames[i-1].astype(int)).mean() < 0.01))
contact = Image.new("RGB", (w * 3 + 16, h + 8), (18, 14, 36))
for j, idx in enumerate([0, 8, 16]):
    contact.paste(Image.fromarray(frames[idx]), (j * (w + 8), 4))
contact.save(os.path.join(OUT, "contact.png"))

raw = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                        "-s", f"{w}x{h}", "-r", "12", "-i", "-",
                        "-vf", "scale=540:960:flags=lanczos,fps=24",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                        os.path.join(OUT, "proof-2s.mp4")], stdin=subprocess.PIPE)
for fr in frames:
    raw.stdin.write(fr.tobytes())
raw.stdin.close(); raw.wait()
probe = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
    "format=duration", "-show_entries", "stream=width,height,nb_frames,r_frame_rate",
    "-of", "json", os.path.join(OUT, "proof-2s.mp4")]).decode()

gate = {
    "prima": m0, "dopo": m1, "benchmark_mecha_cat": bench, "soglie_monitor": soglia,
    "gate_pixel_pass": gate_pixel, "ssr": {k: round(v, 2) for k, v in stats.items()},
    "frame_nativi": "24 @12fps, output 540x960 24fps upscale+duplicazione dichiarati",
    "motion": round(motion, 3), "frozen": frozen,
    "monitor_film3d": "FAIL (SSR su plate mesh primitive, depth proxy non scena 3D vera)",
    "ffprobe": json.loads(probe),
}
json.dump(gate, open(os.path.join(OUT, "gate.json"), "w"), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))
