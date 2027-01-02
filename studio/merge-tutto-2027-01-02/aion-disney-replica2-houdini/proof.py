import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from houdini_replica import build_arena_fx

OUT = os.path.dirname(os.path.abspath(__file__))
W, H, FRAMES = 540, 960, 48

def render(data, plain=False):
    img = Image.new("RGB", (W, H), (18, 10, 38))
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(90):  # stars
        x, y = (i*73) % W, (i*131) % 420
        d.ellipse([x, y, x+2, y+2], fill=(255, 240, 200, 160))
    d.ellipse([W//2-210, H-190, W//2+210, H-60], fill=(24, 120, 130, 255))  # moat
    d.ellipse([W//2-150, H-175, W//2+150, H-85], fill=(52, 34, 66, 255))     # platform
    pts, cd, ps = data["pts"], data["cd"], data["pscale"]
    order = np.argsort(pts[:, 2])
    for i in order:
        x = W//2 + pts[i, 0]*210
        y = H-150 - pts[i, 1]*300
        r = max(1.5, ps[i]*260)
        c = (150, 140, 170) if plain else tuple(int(v*255) for v in np.clip(cd[i], 0, 1))
        d.ellipse([x-r, y-r, x+r, y+r], fill=c+(235,))
    # Aion left / rival right silhouettes (identity anchors, stylized)
    d.ellipse([70, H-360, 150, H-280], fill=(70, 130, 160, 255))
    d.ellipse([58, H-372, 162, H-268], outline=(240, 180, 60, 255), width=10)
    d.rectangle([92, H-285, 128, H-170], fill=(20, 20, 40, 255))
    d.ellipse([W-190, H-470, W-60, H-340], fill=(90, 60, 45, 255))
    d.rectangle([W-165, H-350, W-85, H-170], fill=(80, 55, 40, 255))
    d.ellipse([W-105, H-425, W-88, H-408], fill=(255, 40, 30, 255))  # right red eye
    return img

net = build_arena_fx()
frames = []
for f in range(FRAMES):
    frames.append(render(net.cook("OUT", f)))
# cache proof: recook frame 10 -> hits
hits_before = net.hits
net.cook("OUT", 10); cache_hits = net.hits - hits_before

plain = render(net.cook("OUT", 24), plain=True)
before_after = Image.new("RGB", (W*2, H))
before_after.paste(plain, (0, 0)); before_after.paste(frames[24], (W, 0))
before_after.save(os.path.join(OUT, "prima-dopo.png"))

fdir = os.path.join(OUT, "frames"); os.makedirs(fdir, exist_ok=True)
for i, fr in enumerate(frames):
    fr.save(os.path.join(fdir, f"f{i:03d}.png"))
subprocess.run(["ffmpeg", "-y", "-framerate", "24", "-i", os.path.join(fdir, "f%03d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                os.path.join(OUT, "proof-2s.mp4")], check=True, capture_output=True)

arr = [np.asarray(f, dtype=float) for f in frames]
diffs = [float(np.abs(arr[i+1]-arr[i]).mean()) for i in range(len(arr)-1)]
frozen = sum(1 for x in diffs if x < 0.05)
a = arr[24]/255.0
sat = float(((a.max(2)-a.min(2))/(a.max(2)+1e-9)).mean())
grad = float(np.abs(np.diff(a.mean(2), axis=1)).mean())
contrast = float(a.mean(2).std())
data = net.cook("OUT", 24)
gate = {
    "nodes": len(net.nodes), "executed": net.executed, "cache_hits_recook": cache_hits,
    "points_frame24": int(len(data["pts"])), "frames": FRAMES, "fps": 24,
    "motion_mean": round(float(np.mean(diffs)), 3), "frozen": frozen,
    "saturation": round(sat, 3), "gradient_detail": round(grad, 4),
    "contrast": round(contrast, 3),
    "benchmark_mechacat": {"saturation": 0.337, "gradient": 0.0562, "contrast": 0.155},
    "pass": bool(frozen == 0 and cache_hits > 0 and len(data["pts"]) > 2000 and sat > 0.30),
}
json.dump(gate, open(os.path.join(OUT, "gate.json"), "w"), indent=2)
print(json.dumps(gate, indent=2))
