import math,json,os,subprocess,wave
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from angolazioni_riprese3 import SHOTS,W,H
OUT=os.path.dirname(os.path.abspath(__file__))
SEQ=[0,1,5,3]
# framing solver: frazione altezza rivale, orizzonte, x Aion/rivale, roll dutch
FRAME={0:(0.34,0.62,0.30,0.68,0),1:(0.50,0.78,0.30,0.62,0),5:(0.46,0.72,0.30,0.63,-4),3:(0.50,0.82,0.28,0.62,0)}
def frame(fi):
    si=fi//9;t=(fi%9)/8;shot=SHOTS[SEQ[si]]
    frac,hor,xa,xr,roll=FRAME[SEQ[si]]
    frac*=1+0.07*t  # unico movimento push-in
    yy=np.linspace(0,1,H)[:,None]
    arr=(np.array([22,12,58])*(1-yy)+np.array([88,38,110])*yy)[:,None,:].repeat(W,1)
    img=Image.fromarray(arr.astype(np.uint8));d=ImageDraw.Draw(img,'RGBA')
    az=shot[1]
    for i in range(110):
        x=(i*67-az*3)%W;y=(i*41)%int(H*hor);d.ellipse([x,y,x+2,y+2],fill=(255,240,200,190))
    d.ellipse([410-az*2,55,478-az*2,123],fill=(242,238,215,255))
    d.ellipse([428-az*2,50,486-az*2,118],fill=(52,32,88,110))
    hy=H*hor
    # vulcani: scala da FOV (tele=grandi), parallasse az
    vs=55/shot[4]
    for vx,vh in [(-60,300),(300,380),(560,260)]:
        cx=vx-az*4;hh=vh*vs
        d.polygon([(cx-hh*0.75,hy),(cx+hh*0.75,hy),(cx,hy-hh)],fill=(58,38,82,255))
        d.polygon([(cx-22*vs,hy-hh+34*vs),(cx+22*vs,hy-hh+34*vs),(cx,hy-hh)],fill=(255,112,28,255))
        for k in range(5):
            d.line([(cx,hy-hh+30),(cx-60+k*30,hy)],fill=(255,90,30,130),width=3)
    # tribune + pubblico
    d.rectangle([0,hy-58,W,hy],fill=(66,42,96,255))
    for i in range(220):
        x=(i*37)%W;y=hy-52+(i*23)%44+3*math.sin(fi*0.9+i)
        c=[(255,180,80),(120,220,255),(255,120,160),(170,255,170)][i%4]
        d.ellipse([x-3,y-3,x+3,y+3],fill=c+(255,))
    # fossato + piattaforma prospettica (ellissi, profondita da elevazione)
    depth=0.22+max(0,shot[2])*0.012
    d.ellipse([-W*0.35,hy-H*depth*0.35,W*1.35,H*1.12],fill=(18,175,195,255))
    d.ellipse([-W*0.12,hy-H*depth*0.18,W*1.12,H*1.05],fill=(48,42,62,255))
    # basalto texture + crepe lava radiali prospettiche
    for i in range(260):
        x=(i*53)%W;y=hy+((i*71)%int(H-hy));d.ellipse([x,y,x+5,y+2],fill=(78,70,92,160))
    cx,cy=W/2,hy+30
    for i in range(16):
        a=i/16*2*math.pi;d.line([(cx+math.cos(a)*40,cy+math.sin(a)*12),(cx+math.cos(a)*330,cy+math.sin(a)*190+120)],fill=(255,118,24,210),width=3)
    d.ellipse([30,hy+18,W-30,H-40],outline=(255,190,60,255),width=5)
    # 1 megalodonte pinna nel fossato
    mx=70+40*math.sin(fi*0.5);my=hy+26
    d.polygon([(mx-18,my),(mx+18,my),(mx,my-38)],fill=(72,94,114,255))
    boxes=[]
    def pers(xfrac,hpx,body,head,mane,rivale):
        x=W*xfrac;y=H*0.94;wpx=hpx*0.42
        d.ellipse([x-wpx*0.62,y-9,x+wpx*0.62,y+11],fill=(0,0,0,130))
        for sgn in(-1,1):
            d.ellipse([x+sgn*wpx*0.40-wpx*0.17,y-hpx*0.44,x+sgn*wpx*0.40+wpx*0.17,y],fill=body+(255,))
            ay=y-hpx*(0.60+0.07*math.sin(fi*0.7+sgn+(2 if rivale else 0)))
            d.ellipse([x+sgn*wpx*0.64-wpx*0.16,ay-hpx*0.32,x+sgn*wpx*0.64+wpx*0.16,ay],fill=body+(255,))
            d.ellipse([x+sgn*wpx*0.64-wpx*0.13,ay-hpx*0.36,x+sgn*wpx*0.64+wpx*0.13,ay-hpx*0.26],fill=head+(255,))
        d.ellipse([x-wpx/2,y-hpx*0.80,x+wpx/2,y-hpx*0.30],fill=body+(255,))
        # shading volume: luce sinistra, ombra destra, rim oro
        d.ellipse([x-wpx*0.46,y-hpx*0.78,x-wpx*0.05,y-hpx*0.34],fill=(255,255,255,38))
        d.arc([x-wpx/2,y-hpx*0.80,x+wpx/2,y-hpx*0.30],-70,70,fill=(255,190,70,220),width=5)
        if not rivale:
            d.polygon([(x-wpx*0.15,y-hpx*0.78),(x+wpx*0.15,y-hpx*0.78),(x,y-hpx*0.44)],fill=(246,241,231,255))
            d.polygon([(x-7,y-hpx*0.78),(x+7,y-hpx*0.78),(x+10,y-hpx*0.50),(x,y-hpx*0.41),(x-10,y-hpx*0.50)],fill=(255,185,40,255))
        else:
            d.ellipse([x-wpx*0.35,y-hpx*0.76,x+wpx*0.35,y-hpx*0.42],fill=(198,160,120,255))
            for k in range(7):d.arc([x-wpx*0.3,y-hpx*0.72+k*hpx*0.045,x+wpx*0.3,y-hpx*0.60+k*hpx*0.045],15,165,fill=(150,112,78,255),width=3)
        hr=hpx*0.175;hy2=y-hpx*0.885
        for k in range(16):
            a=k/16*2*math.pi;mx,my=x+math.cos(a)*hr*1.28,hy2+math.sin(a)*hr*1.28
            d.ellipse([mx-hr*0.44,my-hr*0.44,mx+hr*0.44,my+hr*0.44],fill=mane+(255,))
        d.ellipse([x-hr,hy2-hr,x+hr,hy2+hr],fill=head+(255,))
        d.ellipse([x-hr*0.8,hy2-hr*0.85,x-hr*0.1,hy2-hr*0.1],fill=(255,255,255,45))
        if rivale:
            d.ellipse([x+hr*0.16,hy2-hr*0.28,x+hr*0.58,hy2+hr*0.14],fill=(255,32,32,255))
            d.line([x-hr*0.58,hy2-hr*0.22,x-hr*0.18,hy2+hr*0.16],fill=(96,62,52,255),width=5)
            d.arc([x-hr*0.52,hy2+hr*0.08,x+hr*0.52,hy2+hr*0.78],10,170,fill=(58,30,24,255),width=6)
            for k in range(5):
                tx=x-hr*0.36+k*hr*0.18;d.polygon([(tx,hy2+hr*0.48),(tx+hr*0.12,hy2+hr*0.48),(tx+hr*0.06,hy2+hr*0.66)],fill=(240,235,220,255))
        else:
            for sgn in(-1,1):
                d.ellipse([x+sgn*hr*0.42-6,hy2-hr*0.28,x+sgn*hr*0.42+6,hy2],fill=(18,20,32,255))
                d.line([x+sgn*hr*0.62,hy2-hr*0.48,x+sgn*hr*0.2,hy2-hr*0.36],fill=(30,50,70,255),width=6)
            d.arc([x-hr*0.58,hy2+hr*0.02,x+hr*0.58,hy2+hr*0.82],10,170,fill=(36,58,78,255),width=6)
            d.polygon([(x+hr*0.16,hy2+hr*0.52),(x+hr*0.44,hy2+hr*0.52),(x+hr*0.30,hy2+hr*0.82)],fill=(255,200,40,255))
            d.polygon([(x-hr*0.1,hy2-hr*0.95),(x+hr*0.55,hy2-hr*0.62),(x-hr*0.05,hy2-hr*0.55)],fill=head+(255,))
        boxes.append([x-wpx*0.82,y-hpx*1.02,x+wpx*0.82,y])
    hr_px=H*frac;ha_px=hr_px/1.615
    pers(xa,ha_px,(30,32,56),(108,152,172),(246,166,36),False)
    pers(xr,hr_px,(54,48,52),(84,70,62),(42,38,42),True)
    for i in range(90):
        x=(i*83+fi*9)%W;y=H-((i*61+fi*15)%760);d.ellipse([x,y,x+4,y+4],fill=(255,162,52,205))
    if roll: img=img.rotate(roll,resample=Image.BICUBIC,fillcolor=(22,12,58))
    return img,boxes,shot[0]
frames=[];allboxes=[];shots=[]
for fi in range(36):
    im,b,nm=frame(fi);frames.append(im);allboxes+=b;shots.append(nm)
def metrics(im):
    a=np.asarray(im).astype(np.float32)/255;mx,mn=a.max(2),a.min(2)
    sat=np.where(mx>0,(mx-mn)/np.maximum(mx,1e-6),0).mean();g=a.mean(2)
    det=(np.abs(np.diff(g,axis=0)).mean()+np.abs(np.diff(g,axis=1)).mean())/2
    return float(sat),float(det),float(g.std())
ms=np.array([metrics(f) for f in frames]).mean(0)
diffs=[np.abs(np.asarray(frames[i]).astype(int)-np.asarray(frames[i-1]).astype(int)).mean() for i in range(1,36)]
pd=Image.new('RGB',(W*2,H));pd.paste(frames[0],(0,0));pd.paste(frames[31],(W,0));pd.save(f'{OUT}/prima-dopo.png')
ct=Image.new('RGB',(W*2,H*2))
for i,idx in enumerate([4,13,22,31]):ct.paste(frames[idx],((i%2)*W,(i//2)*H))
ct.save(f'{OUT}/contact.png')
os.makedirs(f'{OUT}/frames',exist_ok=True)
for i,f in enumerate(frames):f.save(f'{OUT}/frames/f{i:03d}.png')
sr=22050;tt=np.arange(sr*3)/sr
au=0.25*np.sin(2*np.pi*(90+40*np.sin(2*np.pi*2*tt))*tt)*np.exp(-tt*0.7)+0.15*np.sin(2*np.pi*55*tt)
au=(au/np.abs(au).max()*0.7*32767).astype(np.int16)
with wave.open(f'{OUT}/audio.wav','wb') as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(au.tobytes())
subprocess.run(['ffmpeg','-y','-framerate','12','-i',f'{OUT}/frames/f%03d.png','-i',f'{OUT}/audio.wav','-vf','fps=24','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-af','loudnorm=I=-14:TP=-1','-shortest',f'{OUT}/proof-3s.mp4'],check=True,capture_output=True)
marg=min(min(b[0],b[1],W-b[2],H-b[3]) for b in allboxes)
gate={"shot_usati":[SHOTS[i][0] for i in SEQ],"shot_libreria":len(SHOTS),
"saturazione":round(float(ms[0]),4),"dettaglio":round(float(ms[1]),4),"contrasto":round(float(ms[2]),4),
"benchmark_mecha_cat":{"saturazione":0.337,"dettaglio":0.0562,"contrasto":0.155},
"soglie_monitor":{"saturazione":0.30,"dettaglio":0.025,"contrasto":0.14},
"gate_pixel_pass":bool(ms[0]>=0.30 and ms[1]>=0.025 and ms[2]>=0.14),
"scala_rivale_aion":1.615,"margine_min_px":round(float(marg),1),
"frozen":int(sum(1 for x in diffs if x<0.01)),"motion_media":round(float(np.mean(diffs)),3),
"frame_nativi":36,"fps_nativi":12,"output":"540x960 24fps duplicazione dichiarata",
"un_movimento_camera_per_shot":True,
"invarianti":"Aion sx 2.6m 1 dente oro cravatta oro; rivale dx 4.2m scala 1.615 solo occhio destro anatomico rosso; 1 megalodonte; niente testo",
"monitor_film3d":"FAIL forme/acting primitivi 2.5D"}
json.dump(gate,open(f'{OUT}/gate.json','w'),indent=1);print(json.dumps(gate,indent=1))
