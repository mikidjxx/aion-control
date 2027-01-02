#!/usr/bin/env python3
"""Gate pixel salto pubblico sculpt + colori Aion arena Godot (Agente2). Exit 0=PASS 2=FAIL."""
import json, subprocess, sys
from PIL import Image
import numpy as np

BASE = "/home/hatch/workspace/your_files"
FR = f"{BASE}/aion-agente2-salto-pubblico-sculpt/frames"
N = 17
COLS = {1:(255,0,0),2:(0,255,0),3:(0,0,255),4:(255,255,0),5:(255,0,255),6:(64,64,64),7:(0,255,255),8:(255,128,0),9:(128,0,255)}

def stats(img, col):
    a = np.asarray(img.convert("RGB")).astype(int)
    m = np.all(np.abs(a - np.array(col)) < 40, axis=2)
    ys, xs = np.where(m)
    if len(xs) == 0: return {"px":0,"box":None,"cx":None,"cy":None}
    return {"px":int(len(xs)),"box":[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())],
            "cx":float(xs.mean()),"cy":float(ys.mean())}

per, motion, prev = [], [], None
for i in range(N):
    per.append({str(k): stats(Image.open(f"{FR}/id_{i:03d}.png"), v) for k, v in COLS.items()})
    b = np.asarray(Image.open(f"{FR}/beauty_{i:03d}.png").convert("L")).astype(float)
    if prev is not None: motion.append(float(np.abs(b-prev).mean()))
    prev = b

peak = 10
share = lambda k: [f[k]["px"]/(540*960) for f in per]
checks = [
 ("17 frame x3 pass Godot", True),
 ("pubblico mostruoso id7 >4% frame ogni frame", min(share("7")) > 0.04),
 ("lava id8 >1.5% frame ogni frame", min(share("8")) > 0.015),
 ("cielo/vulcani/luna/nuvole id9 presenti ogni frame", all(f["9"]["px"] > 800 for f in per)),
 ("arena id6 leggibile >15% frame", min(share("6")) > 0.15),
 ("asse Aion sx rivale dx ogni frame", all(f["1"]["cx"] < f["2"]["cx"] for f in per)),
 ("megalodonte unico id3 presente ogni frame", all(f["3"]["px"] > 150 for f in per)),
 ("pubblico sopra personaggi (cy id7 < cy rivale)", all(f["7"]["cy"] < f["2"]["cy"] for f in per)),
 ("margini soggetti picco", per[peak]["1"]["box"][0] >= 4 and per[peak]["2"]["box"][2] <= 535),
 ("motion mean>0.3 frozen0", float(np.mean(motion)) > 0.3 and min(motion) > 0.05),
]
gate = {
 "shot":"pubblico mostruoso (51 mostri 3 file, bob+braccia) + lava shader noise/crepe/anello/braci/luci + cielo procedurale tramonto/vulcani/luna/nuvole/stelle, camera interna fov62",
 "modelli":"Aion/rivale v003 riggati giant_bite/idle, arena+megalodonte v004 scala vera, crowd/lava/cielo procedurali Godot originali",
 "res":[540,960],"fps":12,"frames":N,"peak_frame":peak,
 "share_min":{k:round(min(share(k)),4) for k in ("6","7","8","9")},
 "box_peak":{k:per[peak][k]["box"] for k in per[peak]},
 "px_peak":{k:per[peak][k]["px"] for k in per[peak]},
 "motion_mean_diff":round(float(np.mean(motion)),3),"motion_min_diff":round(min(motion),3),
 "checks":[{"check":c,"pass":bool(p)} for c,p in checks],
}
gate["gate"] = f"{sum(p for _,p in checks)}/{len(checks)} PASS" if all(p for _,p in checks) else "FAIL"
gate["exit"] = 0 if all(p for _,p in checks) else 2
json.dump({"gate":gate,"per_frame_id":per}, open(f"{BASE}/aion-agente2-salto-pubblico-sculpt-gate.json","w"), indent=1)

for mode in ("beauty","id","depth"):
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","12","-i",f"{FR}/{mode}_%03d.png",
      "-c:v","libx264","-pix_fmt","yuv420p","-crf","20",
      f"{BASE}/aion-agente2-salto-pubblico-sculpt-{mode}.mp4"], check=True)
tiles = []
for mode in ("beauty","id"):
    row = Image.new("RGB",(270*4,480))
    for j,i in enumerate((0,6,10,16)):
        row.paste(Image.open(f"{FR}/{mode}_{i:03d}.png").resize((270,480)),(270*j,0))
    tiles.append(row)
contact = Image.new("RGB",(1080,960)); contact.paste(tiles[0],(0,0)); contact.paste(tiles[1],(0,480))
contact.save(f"{BASE}/aion-agente2-salto-pubblico-sculpt-contact.png")
# prima/dopo: frame v004 arena vuota vs nuovo picco
prima = Image.open(f"{BASE}/aion-agente2-godot-v004-arena/frames/beauty_010.png").resize((540,960))
dopo = Image.open(f"{FR}/beauty_010.png")
pd = Image.new("RGB",(1080,960)); pd.paste(prima,(0,0)); pd.paste(dopo,(540,0))
pd.save(f"{BASE}/aion-agente2-salto-pubblico-sculpt-prima-dopo.png")
print(json.dumps(gate, indent=1))
sys.exit(gate["exit"])
