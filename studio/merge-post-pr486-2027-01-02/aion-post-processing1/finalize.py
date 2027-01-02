#!/usr/bin/env python3
"""Resume: renderizza solo frame mancanti, poi video/sheet/gate dai frame salvati."""
import glob, json, os, subprocess
import numpy as np
from PIL import Image, ImageDraw
from post_processing import PostStack, metrics, BENCH, SOGLIE
BASE=os.path.dirname(os.path.abspath(__file__))
frames=sorted(glob.glob(os.path.join(BASE,"frames_in","*.png")))[:12]
stack=PostStack(micro_steps=64)
for i,fp in enumerate(frames):
    outp=os.path.join(BASE,"frames_out",f"f{i:03d}.png")
    if os.path.exists(outp): continue
    im=np.asarray(Image.open(fp).convert("RGB"))
    Image.fromarray(stack.apply(im,frame=i)).save(outp)
    print("render",i,flush=True)
outs=sorted(glob.glob(os.path.join(BASE,"frames_out","*.png")))
assert len(outs)==12, outs
subprocess.run(["ffmpeg","-y","-v","error","-framerate","12","-i",os.path.join(BASE,"frames_out","f%03d.png"),
 "-i",os.path.expanduser("~/workspace/your_files/aion-salto-qualita1/proof-1s.mp4"),
 "-map","0:v","-map","1:a?","-c:v","libx264","-pix_fmt","yuv420p","-r","24",
 "-c:a","aac","-shortest",os.path.join(BASE,"proof-post-1s.mp4")],check=True)
bm=[metrics(np.asarray(Image.open(f).convert("RGB"))) for f in frames]
am=[metrics(np.asarray(Image.open(f).convert("RGB"))) for f in outs]
avg=lambda ms:{k:round(float(np.mean([m[k] for m in ms])),4) for k in ms[0]}
before,after=avg(bm),avg(am)
prev=None; motion=[]; frozen=0
for f in outs:
    a=np.asarray(Image.open(f).convert("RGB"))
    if prev is not None:
        d=float(np.abs(a.astype(np.float32)-prev.astype(np.float32)).mean())
        motion.append(d); frozen+=int(d<0.05)
    prev=a
mid=6; W,H=360,640
sheet=Image.new("RGB",(W*2+12,H+44),(18,14,38)); d=ImageDraw.Draw(sheet)
sheet.paste(Image.open(frames[mid]).convert("RGB").resize((W,H)),(0,44))
sheet.paste(Image.open(outs[mid]).resize((W,H)),(W+12,44))
d.text((10,12),f"PRIMA sat {before['saturazione']} det {before['dettaglio']} con {before['contrasto']}",fill=(255,220,120))
d.text((W+22,12),f"DOPO POST 64 sat {after['saturazione']} det {after['dettaglio']} con {after['contrasto']}",fill=(140,255,190))
sheet.save(os.path.join(BASE,"prima-dopo.png"))
contact=Image.new("RGB",(270*4+18,480),(18,14,38))
for j,i in enumerate([0,4,8,11]):
    contact.paste(Image.open(outs[i]).resize((270,480)),(j*276,0))
contact.save(os.path.join(BASE,"contact.png"))
gate={"agente":"PostProcessing1","frame_nativi":12,"fps_nativi":12,
 "output":"540x960 24fps duplicazione dichiarata, audio originale conservato",
 "frozen":frozen,"motion_media":round(float(np.mean(motion)),3),
 "nota":"preset v1 bocciato (sat 0,743, luma 0,27, clip basse 7,35%) -> v2 dosato ACES mix; VM contesa load 14-20, render con resume frame mancanti",
 "prima":before,"dopo":after,"benchmark_mecha_cat":BENCH,"soglie_monitor":SOGLIE,
 "gate_pixel_monitor":"PASS" if all(after[k]>=SOGLIE[k] for k in SOGLIE) else "FAIL",
 "clip_ok":bool(after["clip_alte_pct"]<=8 and after["clip_basse_pct"]<=8),
 "monitor_film3d":"FAIL (post su base SDF SaltoQualita1, niente sculpt/strand nuovi; dettaglio sotto benchmark pieno)",
 "stack_fingerprint":stack.fingerprint(),"micro_strati":64,
 "nodi":[s["node"] for s in stack.stack]}
json.dump(gate,open(os.path.join(BASE,"gate.json"),"w"),indent=2,ensure_ascii=False)
open(os.path.join(BASE,"preset-aion-post.json"),"w").write(stack.to_json())
print(json.dumps(gate,indent=2,ensure_ascii=False))
