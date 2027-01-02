#!/usr/bin/env python3
import glob, json, os, subprocess, time
import numpy as np
from PIL import Image, ImageDraw
from post_processing import PostStack, metrics, BENCH, SOGLIE

BASE = os.path.dirname(os.path.abspath(__file__))
frames = sorted(glob.glob(os.path.join(BASE,"frames_in","*.png")))[:12]  # 1s nativo, VM contesa
assert frames, "nessun frame input"
stack = PostStack(micro_steps=64)
t0=time.time(); before_m=[]; after_m=[]; motion=[]; prev=None; frozen=0
for i,fp in enumerate(frames):
    im = np.asarray(Image.open(fp).convert("RGB"))
    out = stack.apply(im, frame=i)
    Image.fromarray(out).save(os.path.join(BASE,"frames_out",f"f{i:03d}.png"))
    before_m.append(metrics(im)); after_m.append(metrics(out))
    if prev is not None:
        d=float(np.abs(out.astype(np.float32)-prev.astype(np.float32)).mean())
        motion.append(d)
        if d < 0.05: frozen+=1
    prev=out
elapsed=time.time()-t0
def avg(ms,k): return round(float(np.mean([m[k] for m in ms])),4)
before={k:avg(before_m,k) for k in before_m[0]}
after={k:avg(after_m,k) for k in after_m[0]}
# video proof 12fps nativi dichiarati, audio originale dal proof salto
subprocess.run(["ffmpeg","-y","-v","error","-framerate","12","-i",os.path.join(BASE,"frames_out","f%03d.png"),
 "-i",os.path.expanduser("~/workspace/your_files/aion-salto-qualita1/proof-1s.mp4"),
 "-map","0:v","-map","1:a?","-c:v","libx264","-pix_fmt","yuv420p","-r","24",
 "-c:a","aac","-shortest",os.path.join(BASE,"proof-post-1s.mp4")],check=True)
# prima/dopo sul frame picco (meta')
mid=len(frames)//2
a=Image.open(frames[mid]).convert("RGB"); b=Image.open(os.path.join(BASE,"frames_out",f"f{mid:03d}.png"))
W,H=360,640
sheet=Image.new("RGB",(W*2+12,H+44),(18,14,38)); d=ImageDraw.Draw(sheet)
sheet.paste(a.resize((W,H)),(0,44)); sheet.paste(b.resize((W,H)),(W+12,44))
d.text((10,12),f"PRIMA  sat {before['saturazione']} det {before['dettaglio']} con {before['contrasto']}",fill=(255,220,120))
d.text((W+22,12),f"DOPO POST 64 strati  sat {after['saturazione']} det {after['dettaglio']} con {after['contrasto']}",fill=(140,255,190))
sheet.save(os.path.join(BASE,"prima-dopo.png"))
# contact 4 beat dopo
idx=[0,len(frames)//3,2*len(frames)//3,len(frames)-1]
contact=Image.new("RGB",(270*4+18,480),(18,14,38))
for j,i in enumerate(idx):
    contact.paste(Image.open(os.path.join(BASE,"frames_out",f"f{i:03d}.png")).resize((270,480)),(j*276,0))
contact.save(os.path.join(BASE,"contact.png"))
gate_pixel = all(after[k]>=SOGLIE[k] for k in SOGLIE)
gate={
 "agente":"PostProcessing1","frame_nativi":len(frames),"fps_nativi":12,
 "output":"540x960 24fps duplicazione dichiarata","frozen":frozen,
 "motion_media":round(float(np.mean(motion)),3) if motion else 0,
 "tempo_totale_s":round(elapsed,2),"ms_per_frame":round(elapsed/len(frames)*1000,1),
 "prima":before,"dopo":after,"benchmark_mecha_cat":BENCH,"soglie_monitor":SOGLIE,
 "gate_pixel_monitor":"PASS" if gate_pixel else "FAIL",
 "clip_ok": after["clip_alte_pct"]<=8.0,
 "monitor_film3d":"FAIL (post su base SDF, niente sculpt/strand nuovi)",
 "stack_fingerprint":stack.fingerprint(),"micro_strati":64,
 "nodi":[s["node"] for s in stack.stack],
}
with open(os.path.join(BASE,"gate.json"),"w") as f: json.dump(gate,f,indent=2,ensure_ascii=False)
with open(os.path.join(BASE,"preset-aion-post.json"),"w") as f: f.write(stack.to_json())
print(json.dumps(gate,indent=2,ensure_ascii=False))
