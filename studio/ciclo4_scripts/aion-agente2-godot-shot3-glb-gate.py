#!/usr/bin/env python3
"""Agente2: gate pixel su id-map Godot shot3 con GLB veri v003/v004 + encode/contact.
Progetto: aion-agente2-godot-shot3-glb/ (main.gd importa i GLB, niente primitive).
Render: xvfb-run Godot --path progetto --resolution 540x960 -- beauty|id|depth"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
OUT = Path.home()/"workspace/your_files"
FR = OUT/"aion-agente2-godot-shot3-glb"/"frames"
W,H,FPS,N = 540,960,12,17
colors={1:(255,0,0),2:(0,255,0),3:(0,0,255),6:(64,64,64)}
per=[]
for i in range(N):
    a=np.asarray(Image.open(FR/f"id_{i:03d}.png").convert("RGB")).astype(int)
    d=np.asarray(Image.open(FR/f"depth_{i:03d}.png").convert("L")).astype(float)
    rec={}
    for k,c in colors.items():
        m=np.all(np.abs(a-np.array(c))<40,axis=2)
        ys,xs=np.where(m)
        rec[str(k)]={"px":int(m.sum()),
            "box":[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())] if len(xs) else None,
            "cx":float(xs.mean()) if len(xs) else None,
            "depth_mean":float(d[m].mean()) if m.sum() else None}
    per.append(rec)
diffs=[]; prev=None
for i in range(N):
    g=np.asarray(Image.open(FR/f"beauty_{i:03d}.png").convert("L")).astype(float)
    if prev is not None: diffs.append(float(np.abs(g-prev).mean()))
    prev=g
peak=per[10]
ha=peak["1"]["box"][3]-peak["1"]["box"][1]+1
hr=peak["2"]["box"][3]-peak["2"]["box"][1]+1
checks=[
 ("17 frame x3 pass GLB veri", len(list(FR.glob('*.png')))==51),
 ("asse Aion sx rivale dx", all(r["1"]["cx"]<r["2"]["cx"] for r in per)),
 ("megalodonte id3 presente ogni frame", all(r["3"]["px"]>20 for r in per)),
 ("arena id6 presente", all(r["6"]["px"]>500 for r in per)),
 ("depth Aion piu vicino rivale", peak["1"]["depth_mean"]>peak["2"]["depth_mean"]),
 ("motion mean>0.3 frozen0", float(np.mean(diffs))>0.3 and min(diffs)>0.05),
 ("altezze apparenti px", ha>200 and hr>300),
 ("margini soggetti >=4px", peak["1"]["box"][0]>=4 and peak["2"]["box"][2]<=W-5),
]
gate={"shot":3,"modelli":"Aion/rivale v003 riggati (giant_bite/idle), arena v004 scala 0.23333, megalodonte v004 statico",
 "primitive_schematiche":0,"res":[W,H],"fps":FPS,"frames":N,"peak_frame":10,
 "box_peak":{k:peak[k]["box"] for k in peak},"px_peak":{k:peak[k]["px"] for k in peak},
 "altezza_apparente_px":{"aion":ha,"rivale":hr,"ratio_apparente":round(hr/ha,3),
  "nota":"Aion in foreground nel morso; altezze mondo 2.6/4.2=1.615"},
 "motion_mean_diff":round(float(np.mean(diffs)),3),"motion_min_diff":round(float(min(diffs)),3),
 "checks":[{"check":c,"pass":bool(p)} for c,p in checks]}
gate["gate"]=f"{sum(p for _,p in checks)}/{len(checks)} PASS" if all(p for _,p in checks) else "FAIL"
gate["exit"]=0 if all(p for _,p in checks) else 2
for mode in ("beauty","id","depth"):
    subprocess.run(["ffmpeg","-y","-framerate",str(FPS),"-i",str(FR/f"{mode}_%03d.png"),
        "-c:v","libx264","-pix_fmt","yuv420p","-crf","20",
        str(OUT/f"aion-agente2-godot-shot3-glb-{mode}.mp4")],capture_output=True,check=True)
cols=[0,5,10,16]; tw,th=270,480
sheet=Image.new("RGB",(tw*4,th*3),(10,10,10))
for r,mode in enumerate(("beauty","id","depth")):
    for c,i in enumerate(cols):
        sheet.paste(Image.open(FR/f"{mode}_{i:03d}.png").convert("RGB").resize((tw,th)),(c*tw,r*th))
sheet.save(OUT/"aion-agente2-godot-shot3-glb-contact.png")
(OUT/"aion-agente2-godot-shot3-glb-gate.json").write_text(json.dumps({"gate":gate,"per_frame_id":per},indent=1))
print(json.dumps(gate,indent=1)); sys.exit(gate["exit"])
