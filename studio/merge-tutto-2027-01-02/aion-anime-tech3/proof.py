import json, glob
import numpy as np
from PIL import Image, ImageDraw
import anime_tech as at

SRC=sorted(glob.glob("/home/hatch/workspace/your_files/aion-qualita1-shapekey-dettaglio-v009-frames/f*.png"))
frames=[Image.open(p).convert("RGB").resize((540,960),Image.LANCZOS) for p in SRC]
assert len(frames)==12, len(frames)

def metrics(im):
    a=np.asarray(im).astype(np.float32)/255
    mx,mn=a.max(-1),a.min(-1)
    sat=float(np.mean(np.where(mx>0,(mx-mn)/np.maximum(mx,1e-6),0)))
    g=a.mean(-1)
    grad=float(np.mean(np.abs(np.diff(g,axis=1)))+np.mean(np.abs(np.diff(g,axis=0))))/2
    con=float(g.std())
    clip=float(np.mean(mx>0.99))
    return {"saturazione":round(sat,4),"dettaglio_gradiente":round(grad,4),"contrasto":round(con,4),"clipping_alte":round(clip,4)}

before=[metrics(f) for f in frames]
# pipeline anime: cel + ink + boil; picco (frame 8) smear+speed; impact frame inserito dopo picco
after=[]
for i,f in enumerate(frames):
    g=at.cel_shade(f,bands=4,strength=0.55)
    g=at.ink_lines(g,threshold=0.10,strength=0.65)
    if i==7:
        g=at.smear(g,pixels=16,strength=0.4)
        g=at.speed_lines(g,center=(0.42,0.42),count=110,strength=0.45,seed=11)
    g=at.line_boil(g,i,amp=1)
    after.append(g)
impact=at.impact_frame(after[7])
seq=after[:8]+[impact]+after[8:]          # 13 disegni, impact 1 disegno al picco
timed=at.on_twos(seq,hold=2)              # 26 frame @24fps timing anime
timed=timed+timed[::-1]                   # pingpong dichiarato -> 52 frame ~2.17s

def avg(ms,k): return round(float(np.mean([m[k] for m in ms])),4)
bm={k:avg(before,k) for k in before[0]}
am={k:avg([metrics(f) for f in after],k) for k in before[0]}
# motion tra disegni (non tra hold on-twos, che sono timing voluto)
diffs=[float(np.mean(np.abs(np.asarray(seq[i+1],dtype=np.float32)-np.asarray(seq[i],dtype=np.float32)))) for i in range(len(seq)-1)]
gate={
 "benchmark_mechacat":{"saturazione":0.337,"dettaglio":0.0562,"contrasto":0.155},
 "prima":bm,"dopo_anime":am,
 "disegni":len(seq),"frame_output":len(timed),"fps":24,"timing":"on-twos hold2 + pingpong dichiarato",
 "motion_media_disegni":round(float(np.mean(diffs)),3),
 "disegni_congelati":int(sum(1 for d in diffs if d<0.05)),
 "impact_frame":True,"mouth_flap_pose":[at.mouth_flap(t/6) for t in range(6)],
 "tecniche":at.REGISTRY,"software_gratis":at.SOFTWARE_GRATIS,"da_evitare":at.DA_EVITARE,
}
gate["pass_pixel"]=bool(am["saturazione"]>=0.30 and am["dettaglio_gradiente"]>=0.025 and am["contrasto"]>=0.14 and gate["disegni_congelati"]==0)
json.dump(gate,open("gate.json","w"),indent=1,ensure_ascii=False)
print(json.dumps(gate,indent=1,ensure_ascii=False))

# prima/dopo + impact
sheet=Image.new("RGB",(540*3,960+40),(10,8,24))
for j,im in enumerate([frames[7],after[7],impact]): sheet.paste(im,(j*540,40))
d=ImageDraw.Draw(sheet)
for j,t in enumerate(["PRIMA v009","DOPO anime cel+ink+speed+smear","IMPACT frame"]): d.text((j*540+14,12),t,fill=(255,220,90))
sheet.save("prima-dopo.png")
# contact disegni
ct=Image.new("RGB",(270*5,480*3),(10,8,24))
for i,f in enumerate(seq): ct.paste(f.resize((270,480)),((i%5)*270,(i//5)*480))
ct.save("contact.png")
for i,f in enumerate(timed): f.save(f"/tmp/anime3_{i:03d}.png")
print("frames salvati",len(timed))
