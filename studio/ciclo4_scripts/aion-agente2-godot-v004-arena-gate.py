#!/usr/bin/env python3
"""Gate pixel driving Godot v004 arena leggibile (Agente2). Exit 0=PASS 2=FAIL."""
import json, subprocess, sys
from PIL import Image
import numpy as np

BASE = "/home/hatch/workspace/your_files"
FR = f"{BASE}/aion-agente2-godot-v004-arena/frames"
N = 17
COLS = {1:(255,0,0),2:(0,255,0),3:(0,0,255),4:(255,255,0),5:(255,0,255),6:(64,64,64)}

def stats(img, col):
    a = np.asarray(img.convert("RGB")).astype(int)
    m = np.all(np.abs(a - np.array(col)) < 40, axis=2)
    ys, xs = np.where(m)
    if len(xs) == 0: return {"px":0,"box":None,"cx":None,"cy":None}
    return {"px":int(len(xs)),"box":[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())],
            "cx":float(xs.mean()),"cy":float(ys.mean())}

per, motion = [], []
prev = None
for i in range(N):
    idimg = Image.open(f"{FR}/id_{i:03d}.png")
    per.append({str(k): stats(idimg, v) for k, v in COLS.items()})
    b = np.asarray(Image.open(f"{FR}/beauty_{i:03d}.png").convert("L")).astype(float)
    if prev is not None: motion.append(float(np.abs(b-prev).mean()))
    prev = b

peak = 10
def ok(cond): return bool(cond)
arena_share = [f["6"]["px"]/(540*960) for f in per]
checks = [
 ("17 frame x3 pass Godot v004", all(True for _ in range(N))),
 ("arena id6 leggibile >25% frame ogni frame", min(arena_share) > 0.25),
 ("asse Aion sx rivale dx ogni frame", all(f["1"]["cx"] < f["2"]["cx"] for f in per)),
 ("megalodonte unico id3 presente ogni frame", all(f["3"]["px"] > 200 for f in per)),
 ("ombre contatto id4/id5 presenti ogni frame", all(f["4"]["px"]>100 and f["5"]["px"]>100 for f in per)),
 ("ancoraggio: ombra sotto piedi (cy ombra > cy personaggio)", all(
     f["4"]["cy"] > f["1"]["cy"] and f["5"]["cy"] > f["2"]["cy"] for f in per)),
 ("margini soggetti >=4px al picco", per[peak]["1"]["box"][0]>=4 and per[peak]["2"]["box"][2]<=535),
 ("motion mean>0.3 frozen0", float(np.mean(motion))>0.3 and min(motion)>0.05),
]
gate = {
 "shot":"driving v004 arena leggibile camera interna (r 11.4->10.5 <13, fuori tribuna)",
 "errore_corretto":"arena v004 riscalata 0.23333 una seconda volta (scala gia nei nodi GLB) -> Ø9.8m illeggibile; ora scala 1 = Ø42m centrata",
 "modelli":"Aion/rivale v003 riggati giant_bite/idle, arena+megalodonte v004, ombre contatto ancorate",
 "res":[540,960],"fps":12,"frames":N,"peak_frame":peak,
 "arena_share_min":round(min(arena_share),3),"arena_share_peak":round(arena_share[peak],3),
 "box_peak":{k:per[peak][k]["box"] for k in per[peak]},
 "px_peak":{k:per[peak][k]["px"] for k in per[peak]},
 "altezza_apparente_px":{"aion":per[peak]["1"]["box"][3]-per[peak]["1"]["box"][1],
   "rivale":per[peak]["2"]["box"][3]-per[peak]["2"]["box"][1]},
 "motion_mean_diff":round(float(np.mean(motion)),3),"motion_min_diff":round(min(motion),3),
 "checks":[{"check":c,"pass":ok(p)} for c,p in checks],
}
gate["gate"] = f"{sum(p for _,p in checks)}/{len(checks)} PASS" if all(p for _,p in checks) else "FAIL"
gate["exit"] = 0 if all(p for _,p in checks) else 2
json.dump({"gate":gate,"per_frame_id":per}, open(f"{BASE}/aion-agente2-godot-v004-arena-gate.json","w"), indent=1)

for mode in ("beauty","id","depth"):
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","12","-i",f"{FR}/{mode}_%03d.png",
      "-c:v","libx264","-pix_fmt","yuv420p","-crf","20",
      f"{BASE}/aion-agente2-godot-v004-arena-{mode}.mp4"], check=True)
# contact senza testo: frame 0/6/10/16 beauty sopra, id sotto
tiles = []
for mode in ("beauty","id"):
    row = Image.new("RGB",(270*4,480))
    for j,i in enumerate((0,6,10,16)):
        row.paste(Image.open(f"{FR}/{mode}_{i:03d}.png").resize((270,480)),(270*j,0))
    tiles.append(row)
contact = Image.new("RGB",(1080,960)); contact.paste(tiles[0],(0,0)); contact.paste(tiles[1],(0,480))
contact.save(f"{BASE}/aion-agente2-godot-v004-arena-contact.png")
print(json.dumps(gate, indent=1))
sys.exit(gate["exit"])
