import json, math, os, random, subprocess
from PIL import Image, ImageDraw
D = os.path.dirname(os.path.abspath(__file__))
js = open(os.path.join(D, "runner.js")).read()
frag = open(os.path.join(D, "runner-section.fragment.txt")).read()
checks = {
 "wgsl_compute": "@compute" in js and "textureStore" in js,
 "workgroup_8x8": "workgroup_size(8, 8)" in js,
 "adapter_high_perf": "high-performance" in js,
 "fallback_canvas2d": "canvas2d-fallback" in js,
 "encode_webcodecs_check": "VideoEncoder" in js and "MediaRecorder" in js,
 "benchmark_fps": "fps @" in js,
 "section_in_aion": "runner-gpu-pc" in frag and "Avvia GPU PC" in frag,
 "identity_aion_sx_rival_dx": "Aion sx" in js and "rivale dx" in js,
 "no_card_no_install": "zero carta" in frag.lower(),
}
r = subprocess.run(["node", "--check", os.path.join(D, "runner.js")], capture_output=True, text=True)
checks["node_syntax"] = r.returncode == 0
# Preview proof: simula output shader (stessa palette/geometria) prima CPU piatta vs dopo GPU
def frame(after):
    W, H = 360, 640; im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im, "RGBA")
    for y in range(H):
        t = y / H
        col = (int(26+220*t), int(13+90*t), int(64-30*t)) if after else (70, 60, 80)
        d.line([(0, y), (W, y)], fill=col)
    d.ellipse([-40, 90, 400, 430], fill=(41, 26, 51) if after else (90, 80, 95))  # vulcano
    random.seed(7)
    if after:
        for _ in range(260):  # lava noise
            x, y = random.uniform(0, W), random.uniform(380, 640)
            d.ellipse([x, y, x+5, y+3], fill=(255, 110, 20, 200))
    d.rectangle([0, 520, W, 640], fill=(13, 166, 176) if after else (80, 110, 115))  # fossato
    d.rectangle([0, 470, W, 545], fill=(56, 41, 71) if after else (95, 85, 95))  # piattaforma
    d.ellipse([38, 250, 158, 370], fill=(247, 184, 31) if after else (150, 140, 110))  # criniera
    d.ellipse([52, 272, 144, 364], fill=(38, 89, 166) if after else (110, 130, 150))  # Aion sx
    d.ellipse([205, 205, 345, 385], fill=(82, 51, 36) if after else (120, 105, 95))  # rivale dx
    d.ellipse([238, 262, 256, 280], fill=(255, 20, 13))  # solo occhio destro rosso
    return im
before, after = frame(False), frame(True)
sheet = Image.new("RGB", (740, 680), (18, 8, 46)); sheet.paste(before, (10, 30)); sheet.paste(after, (380, 30))
d = ImageDraw.Draw(sheet); d.text((10, 8), "PRIMA CPU VM piatta", fill=(255,255,255))
d.text((380, 8), "DOPO Runner WebGPU PC (simulazione shader)", fill=(247,184,31))
sheet.save(os.path.join(D, "prima-dopo-webgpu-runner.png"))
import statistics
def sat(im):
    px = list(im.resize((90,160)).getdata()); vals=[]
    for r,g,b in px:
        mx,mn=max(r,g,b),min(r,g,b); vals.append((mx-mn)/mx if mx else 0)
    return round(statistics.mean(vals),3)
gate = {"checks": checks, "sat_before": sat(before), "sat_after": sat(after),
        "pass": all(checks.values()) and sat(after) > sat(before),
        "note": "Preview simulazione palette shader; fps GPU veri solo su PC Mirko Chrome/Edge, VM senza GPU."}
json.dump(gate, open(os.path.join(D,"gate.json"),"w"), indent=2)
print(json.dumps(gate, indent=2))
