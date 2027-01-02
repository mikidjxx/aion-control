import json, os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aion_comp_node import Graph, Read, Grade, Glow, Sharpen, Roto, Merge, Constant, write_png, lin_to_srgb

BASE="/home/hatch/workspace/your_files"
OUT=os.path.join(BASE,"aion-disney-replica5-nuke")
FRAMES=sorted(os.path.join(BASE,"aion-qualita1-acting-occhio-v008-frames",f)
              for f in os.listdir(os.path.join(BASE,"aion-qualita1-acting-occhio-v008-frames")) if f.endswith(".png"))

def build(path, glow_mix=0.75, gain_r=1.12):
    g=Graph()
    g.add(Read("Read1",path=path))
    g.add(Grade("Grade1",["Read1"],lift=[0.01,0.0,0.03],gain=[gain_r,1.02,0.94],gamma=1.05,saturation=1.25))
    g.add(Glow("Glow1",["Grade1"],lo=0.28,hi=0.72,radius=9,mix=glow_mix))
    g.add(Sharpen("Sharpen1",["Glow1"],radius=2,amount=0.55))
    # vignetta via Roto invertita + Constant scuro, Merge multiply
    g.add(Constant("Constant1",size=[640,360],color=[0.35,0.3,0.55,1.0]))
    g.add(Roto("Roto1",["Constant1"],ellipse=[180,320,190,340],feather=0.55,invert=True))
    g.add(Merge("Merge1",["Sharpen1","Roto1"],op="multiply",mix=0.55))
    g.add(Grade("Grade2",["Merge1"],gain=[1.03,1.0,1.0],saturation=1.08))
    return g

def metrics(arr_lin):
    a=lin_to_srgb(arr_lin[...,:3]); mx=a.max(2); mn=a.min(2)
    sat=float(np.mean((mx-mn)/np.maximum(mx,1e-6)))
    gray=a.mean(2); grad=float(np.mean(np.abs(np.diff(gray,axis=1)))+np.mean(np.abs(np.diff(gray,axis=0))))/2
    return {"saturazione":round(sat,4),"dettaglio_gradiente":round(grad,4),
            "contrasto_std":round(float(gray.std()),4)}

# --- render animato 12 frame veri v008, glow pulsante (parametro animato) ---
os.makedirs(os.path.join(OUT,"frames"),exist_ok=True)
diffs=[]; t0=time.time()
for i,p in enumerate(FRAMES[:12]):
    g=build(p, glow_mix=0.55+0.35*np.sin(i/11*np.pi))
    out=g.render("Grade2")
    write_png(out, os.path.join(OUT,"frames",f"f{i:03d}.png"))
    if i==0: first_out=out
    if i>0: diffs.append(float(np.mean(np.abs(out-prev))*255))
    prev=out
render_s=time.time()-t0
subprocess.run(["ffmpeg","-y","-framerate","12","-i",os.path.join(OUT,"frames","f%03d.png"),
  "-vf","scale=540:960:flags=lanczos,minterpolate=fps=24","-c:v","libx264","-pix_fmt","yuv420p",
  os.path.join(OUT,"proof-comp-node-1s.mp4")],check=True,capture_output=True)

# --- prima/dopo + metriche ---
g=build(FRAMES[5]); before=g.render("Read1"); after=g.render("Grade2")
mb,ma=metrics(before),metrics(after)
write_png(before,os.path.join(OUT,"prima.png")); write_png(after,os.path.join(OUT,"dopo.png"))
pr=Image.open(os.path.join(OUT,"prima.png")).resize((360,640)); do=Image.open(os.path.join(OUT,"dopo.png")).resize((360,640))
sheet=Image.new("RGB",(740,680),(18,16,38)); sheet.paste(pr,(10,30)); sheet.paste(do,(370,30))
d=ImageDraw.Draw(sheet); d.text((10,8),"PRIMA plate v008",fill=(255,220,120)); d.text((370,8),"DOPO grafo AION Comp Node",fill=(255,220,120))
sheet.save(os.path.join(OUT,"prima-dopo.png"))

# --- cache / dirty / proxy / serializzazione ---
g2=build(FRAMES[5]); g2.render("Grade2"); full=g2.stats["computed"]
g2.render("Grade2"); hits=g2.stats["cache_hits"]; recomputed_same=g2.stats["computed"]
g2.nodes["Grade2"].params["saturation"]=1.15   # tocco 1 parametro a valle
g2.render("Grade2"); dirty=g2.stats["computed"]
t0=time.time(); g2.render("Grade2",proxy=0.5); proxy_s=time.time()-t0
script=g2.to_json(); open(os.path.join(OUT,"arena.aioncomp"),"w").write(script)
g3=Graph.from_json(script); out3=g3.render("Grade2")
roundtrip_diff=float(np.mean(np.abs(out3-g2.render("Grade2"))))

# --- diagramma grafo ---
names=[("Read1",0),("Grade1",1),("Glow1",2),("Sharpen1",3),("Merge1",4),("Grade2/Write",5)]
img=Image.new("RGB",(760,300),(18,16,38)); d=ImageDraw.Draw(img)
for name,i in names:
    x=30+i*122; d.rounded_rectangle([x,110,x+105,160],8,fill=(52,44,110),outline=(255,200,80),width=2)
    d.text((x+8,130),name,fill=(255,255,255))
    if i<5: d.line([x+105,135,x+122,135],fill=(255,200,80),width=3)
d.rounded_rectangle([30,215,135,255],8,fill=(40,70,90),outline=(120,220,255),width=2); d.text((40,230),"Constant1",fill=(255,255,255))
d.rounded_rectangle([160,215,265,255],8,fill=(40,70,90),outline=(120,220,255),width=2); d.text((185,230),"Roto1",fill=(255,255,255))
d.line([135,235,160,235],fill=(120,220,255),width=3); d.line([212,215,212+3*122,160],fill=(120,220,255),width=3)
d.text((30,20),"AION Comp Node - grafo arena (replica meccanismi Nuke, originale)",fill=(255,220,120))
d.text((30,50),"cache hash - dirty solo a valle - proxy 0.5 - float32 lineare - script .aioncomp",fill=(200,200,230))
img.save(os.path.join(OUT,"grafo-nodi.png"))

gate={
 "nodi":len(g.nodes),"tipi_nodo":["Read","Grade","Glow","Sharpen","Constant","Roto","Merge"],
 "prima":mb,"dopo":ma,
 "benchmark_mechacat":{"saturazione":0.337,"dettaglio":0.0562,"contrasto":0.155},
 "cache":{"nodi_calcolati_primo_render":full,"cache_hits_secondo_render":hits,
          "ricalcolati_stesso_grafo":recomputed_same,"ricalcolati_dopo_1_parametro":dirty},
 "proxy_0.5_secondi":round(proxy_s,3),
 "roundtrip_script_diff_medio":round(roundtrip_diff,6),
 "video":{"frame_nativi":12,"fps_nativi":12,"output":"540x960 24fps minterpolate dichiarato",
          "motion_medio":round(float(np.mean(diffs)),3),"frozen":int(sum(1 for x in diffs if x<0.05)),
          "secondi_render_12_frame":round(render_s,2)},
}
gate["PASS"]=bool(ma["saturazione"]>mb["saturazione"] and ma["dettaglio_gradiente"]>=mb["dettaglio_gradiente"]
  and recomputed_same==0 and dirty==1 and roundtrip_diff<1e-6 and gate["video"]["frozen"]==0)
json.dump(gate,open(os.path.join(OUT,"gate.json"),"w"),indent=1)
print(json.dumps(gate,indent=1))
