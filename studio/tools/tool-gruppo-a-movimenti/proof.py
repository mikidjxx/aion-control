#!/usr/bin/env python3
"""Proof Gruppo A movimenti: MediaPipe adapter + foot IK + easing.
Prima: piedi lineari che penetrano/slittano, ginocchia rigide.
Dopo: foot plant IK, easing, squash-stretch volume conservato, spring criniera.
Output 540x960 24fps 5s, CPU leggera, zero spend."""
import json, math, os, subprocess, sys
sys.path.insert(0, os.path.expanduser("~/workspace/aion-tool-gruppo-a-movimenti"))
from movimenti import (MediaPipePose, gait_foot, ease_in_out_cubic, ease_out_back,
                       anticipation, squash_stretch, Spring, lerp, clamp01)
from PIL import Image, ImageDraw

W,H,FPS,DUR=540,960,24,5
N=FPS*DUR; GROUND=800
OUT=os.path.expanduser("~/workspace/your_files")
mp=MediaPipePose()
print("MediaPipe available:",mp.available,"version:",mp.version,"backend:",getattr(mp,'backend',None),"error:",mp.error)

def bg(d,t):
    for y in range(0,H,8):
        k=y/H; d.rectangle([0,y,W,y+8],fill=(int(24+40*k),int(16+10*k),int(52-20*k)))
    d.ellipse([-80,120,180,380],fill=(58,30,86))            # vulcano sx
    d.ellipse([380,90,640,380],fill=(52,26,80))             # vulcano dx
    d.polygon([(40,150),(70,150),(58,300),(50,300)],fill=(255,110,30))
    d.polygon([(500,130),(528,130),(518,290),(508,290)],fill=(255,90,25))
    for i in range(51):                                      # pubblico
        x=12+(i%17)*31; y=430+(i//17)*34+6*math.sin(t*6+i)
        c=[(255,180,60),(80,220,200),(240,110,160),(150,200,255)][i%4]
        d.ellipse([x,y,x+18,y+18],fill=c)
        d.ellipse([x+4,y+6,x+8,y+10],fill=(20,16,30)); d.ellipse([x+11,y+6,x+15,y+10],fill=(20,16,30))
    d.rectangle([0,GROUND,W,H],fill=(44,36,58))
    d.line([0,GROUND,W,GROUND],fill=(255,140,40),width=5)
    for i in range(9):
        x=(i*67+int(t*40))%W; d.line([x,GROUND+24,x+36,GROUND+24],fill=(255,90,30),width=3)

def limb(d,a,b,c,color,w):
    d.line([a,b],fill=color,width=w); d.line([b,c],fill=color,width=w)
    d.ellipse([b[0]-w//2,b[1]-w//2,b[0]+w//2,b[1]+w//2],fill=color)

def character(d,cx,scale,t,phase,after,rival=False):
    hip_y=GROUND-152*scale+ (3*scale*math.sin(t*math.pi*4) if after else 4*scale*abs(math.sin(t*math.pi*4)))
    hip=(cx,hip_y); l1,l2=80*scale,76*scale
    feet=[]
    for side,off in enumerate([0.0,0.5]):
        ph=(phase+off)%1.0; hx=cx+(14*scale if side else -14*scale)
        if after:
            g=gait_foot((hx,hip_y),ph,l1,l2,GROUND,step_len=76*scale,step_h=20*scale)
            knee,ankle=g["knee"],g["ankle"]; feet.append(g)
        else:
            # PRIMA: triangolo lineare, penetra suolo, ginocchio midpoint rigido
            tri=1-abs(2*ph-1); fx=hx+lerp(-38,38,tri)*scale
            fy=GROUND-26*scale*math.sin(math.pi*ph)+18*scale*math.sin(2*math.pi*ph)
            ankle=(fx,fy); knee=((hx+fx)/2,(hip_y+fy)/2)
            feet.append({"knee":knee,"ankle":ankle,"foot":ankle,"contact":fy>=GROUND-2,"bend_deg":0.0})
        col=(70,52,86) if rival else (24,24,38)
        limb(d,(hx,hip_y),knee,ankle,col,int(20*scale))
        d.ellipse([ankle[0]-16*scale,ankle[1]-8*scale,ankle[0]+22*scale,ankle[1]+8*scale],
                  fill=(52,38,66) if rival else (16,16,28))
    # torso + squash
    sx,sy=squash_stretch((t*2)%1.0,0.10) if after else (1,1)
    tw,th=52*scale*sx,105*scale*sy; top=hip_y-th
    body=(86,64,104) if rival else (22,22,36)
    d.rounded_rectangle([cx-tw,top,cx+tw,hip_y+18*scale],radius=int(30*scale),fill=body)
    if not rival:
        d.polygon([(cx-16*scale,top+8*scale),(cx+16*scale,top+8*scale),(cx,hip_y)],fill=(245,240,230))
        d.polygon([(cx-7*scale,top+14*scale),(cx+7*scale,top+14*scale),(cx+4*scale,top+62*scale),(cx-4*scale,top+62*scale)],fill=(240,180,40))
    else:
        d.ellipse([cx-34*scale,top+22*scale,cx+34*scale,top+86*scale],fill=(196,160,140))
    # braccia swing easing vs lineare
    for side in (-1,1):
        sw=math.sin(t*math.pi*4+ (0 if side<0 else math.pi))
        amt=(ease_in_out_cubic((sw+1)/2)*2-1) if after else sw
        sh=(cx+side*tw*0.9,top+22*scale)
        el=(sh[0]+side*30*scale,sh[1]+52*scale)
        ha=(el[0]+side*10*scale+amt*22*scale,el[1]+50*scale)
        limb(d,sh,el,ha,(120,92,140) if rival else (64,150,170),int(17*scale))
        d.ellipse([ha[0]-13*scale,ha[1]-13*scale,ha[0]+13*scale,ha[1]+13*scale],
                  fill=(150,116,170) if rival else (84,170,190))
    # testa
    hr=46*scale; hy=top-hr*0.72
    if rival:
        d.ellipse([cx-hr,hy-hr,cx+hr,hy+hr],fill=(96,72,118))
        d.ellipse([cx-hr*0.62,hy-hr*0.1,cx+hr*0.62,hy+hr*0.78],fill=(190,152,132))
        d.line([cx-hr*0.45,hy-hr*0.25,cx-hr*0.12,hy-hr*0.02],fill=(40,28,48),width=max(3,int(5*scale)))  # cicatrice sx
        d.ellipse([cx+hr*0.18,hy-hr*0.28,cx+hr*0.48,hy+hr*0.02],fill=(255,40,40))  # solo occhio dx rosso
        d.arc([cx-hr*0.4,hy+hr*0.18,cx+hr*0.4,hy+hr*0.72],15,165,fill=(60,36,40),width=max(3,int(5*scale)))
    else:
        spring_off=8*scale*math.sin(t*math.pi*4-0.7) if after else 0
        for i in range(14):  # criniera oro spring follow-through
            a=math.pi*(0.65+i/13*1.7); r=hr*1.28
            x=cx+math.cos(a)*r+spring_off*math.sin(a); y=hy+math.sin(a)*r*0.92
            d.ellipse([x-17*scale,y-17*scale,x+17*scale,y+17*scale],fill=(245,176,44))
        d.ellipse([cx-hr,hy-hr*0.92,cx+hr,hy+hr*0.92],fill=(86,168,188))
        d.polygon([(cx-hr*0.2,hy-hr*0.85),(cx+hr*0.25,hy-hr*1.35),(cx+hr*0.42,hy-hr*0.8)],fill=(70,150,172))
        d.ellipse([cx-hr*0.52,hy-hr*0.32,cx-hr*0.2,hy+hr*0.02],fill=(255,255,255))
        d.ellipse([cx+hr*0.2,hy-hr*0.32,cx+hr*0.52,hy+hr*0.02],fill=(255,255,255))
        d.ellipse([cx-hr*0.42,hy-hr*0.2,cx-hr*0.28,hy-hr*0.04],fill=(18,20,34))
        d.ellipse([cx+hr*0.3,hy-hr*0.2,cx+hr*0.44,hy-hr*0.04],fill=(18,20,34))
        d.arc([cx-hr*0.55,hy+hr*0.05,cx+hr*0.55,hy+hr*0.78],10,170,fill=(24,44,58),width=max(3,int(5*scale)))
        for i in range(6):
            x=cx-hr*0.42+i*hr*0.17
            d.polygon([(x,hy+hr*0.42),(x+hr*0.13,hy+hr*0.42),(x+hr*0.065,hy+hr*0.62)],
                      fill=(255,200,50) if i==4 else (255,255,255))  # 1 dente oro
    return feet

def frame(i,after=True):
    t=i/FPS; img=Image.new("RGB",(W,H)); d=ImageDraw.Draw(img); bg(d,t)
    phase=(t*1.6)%1.0
    fa=character(d,150,1.0,t,phase,after,rival=False)
    fr=character(d,385,1.615,t,phase,after,rival=True)
    # inset curve easing
    d.rounded_rectangle([18,18,252,150],radius=14,fill=(18,16,34),outline=(255,190,70),width=3)
    for name,fn,col in [("linear",lambda x:x,(150,150,160)),("in_out",ease_in_out_cubic,(80,230,210)),
                        ("out_back",ease_out_back,(255,190,70)),("anticip.",anticipation,(255,110,160))]:
        pts=[(30+(x/40)*200,132-fn(x/40)*96) for x in range(41)]
        d.line(pts,fill=col,width=3)
    d.text((30,26),"EASING  linear / cubic / back / anticipation",fill=(255,255,255))
    d.text((18,H-34),"DOPO foot IK+easing" if after else "PRIMA lineare rigido",fill=(255,220,120))
    return img,fa,fr

# metriche traiettorie
def metrics(after):
    ank=[]; pen=0.0; bends=[]; contact_err=[]
    for i in range(N):
        t=i/FPS; phase=(t*1.6)%1.0
        img,fa,fr=frame(i,after) if i in (0,N//2) else (None,None,None)
        # ricalcola solo traiettoria Aion piede sx (leggero)
        hip=(136,GROUND-152+ (3*math.sin(t*math.pi*4) if after else 4*abs(math.sin(t*math.pi*4))))
        if after:
            g=gait_foot(hip,phase,80,76,GROUND,step_len=76,step_h=20)
            ank.append(g["ankle"]); bends.append(g["bend_deg"])
            pen=max(pen,g["ankle"][1]-GROUND)
            if g["contact"]: contact_err.append(abs(g["ankle"][1]-GROUND))
        else:
            tri=1-abs(2*phase-1); fx=hip[0]+lerp(-38,38,tri)
            fy=GROUND-26*math.sin(math.pi*phase)+18*math.sin(2*math.pi*phase)
            ank.append((fx,fy)); bends.append(0.0); pen=max(pen,fy-GROUND)
            if fy>=GROUND-2: contact_err.append(abs(fy-GROUND))
    jerk=0.0
    for i in range(2,len(ank)):
        jerk+=abs(ank[i][1]-2*ank[i-1][1]+ank[i-2][1])+abs(ank[i][0]-2*ank[i-1][0]+ank[i-2][0])
    return {"penetrazione_suolo_px":round(max(0.0,pen),2),
            "errore_contatto_medio_px":round(sum(contact_err)/max(1,len(contact_err)),2),
            "bend_ginocchio_min_deg":round(min(bends),1),"bend_ginocchio_max_deg":round(max(bends),1),
            "jerk_totale_xy":round(jerk,1)}

before=metrics(False); after=metrics(True)
frames_dir="/tmp/aion-gruppo-a-frames"; os.makedirs(frames_dir,exist_ok=True)
hashes=[]
for i in range(N):
    img,_,_=frame(i,True); img.save(f"{frames_dir}/f{i:04d}.png")
    hashes.append(hash(img.tobytes()))
frozen=sum(1 for i in range(1,N) if hashes[i]==hashes[i-1])
subprocess.run(["ffmpeg","-y","-framerate",str(FPS),"-i",f"{frames_dir}/f%04d.png",
                "-c:v","libx264","-pix_fmt","yuv420p","-crf","20",
                f"{OUT}/aion-tool-gruppo-a-movimenti-proof-5s.mp4"],check=True,capture_output=True)
# contact prima/dopo
sheet=Image.new("RGB",(W*2,480))
for j,(idx,after_flag) in enumerate([(30,False),(30,True)]):
    im,_,_=frame(idx,after_flag); sheet.paste(im.resize((W,480)),(j*W,0))
sheet.save(f"{OUT}/aion-tool-gruppo-a-movimenti-prima-dopo.png")
gate={"gruppo":"A movimenti","tool":["MediaPipe Pose adapter","foot IK due ossa + foot plant","easing library + spring follow-through"],
 "mediapipe":{"installed":mp.available or mp.version is not None,"available":mp.available,
              "version":mp.version,"backend":getattr(mp,'backend',None),"error":mp.error,
              "licenza":"Apache-2.0","modello":"pose_landmarker_lite.task sha256 59929e1d...574a","detection_frame_cartoon":"None (stilizzato, dichiarato: usare driving umano/silhouette, fallback rig)"},
 "prima":before,"dopo":after,"frame":N,"fps":FPS,"durata_s":DUR,"frozen":frozen,
 "scala_rivale_aion":1.615,"zero_spend":True,"merge":"non mergiato, in attesa approvazione Mirko (merge ogni 3 tool)"}
gate["pass"]=bool(after["penetrazione_suolo_px"]<=0.01 and after["errore_contatto_medio_px"]<before["errore_contatto_medio_px"]
                  and after["bend_ginocchio_max_deg"]>25 and after["jerk_totale_xy"]<before["jerk_totale_xy"] and frozen==0)
json.dump(gate,open(f"{OUT}/aion-tool-gruppo-a-movimenti-gate.json","w"),indent=2,ensure_ascii=False)
print(json.dumps(gate,indent=2,ensure_ascii=False))
