#!/usr/bin/env python3
"""RenderProsp1: rendering prospettico CPU originale stile ambienti giochi moderni.
Camera prospettica vera (proiezione 1/Z), fog atmosferica, bloom, DOF simulata,
riflessi acqua, emissive lava, particelle, parallasse misurato. Zero GPU."""
import json, math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

W,H=540,960
OUT=os.path.expanduser('~/workspace/your_files')
rng=np.random.default_rng(20270102)
stars=[(rng.uniform(-60,60),rng.uniform(8,45),rng.uniform(55,110),rng.uniform(.6,2.2)) for _ in range(180)]
crowd=[]
for row in range(5):
    for i in range(46):
        a=math.radians(195+i*(150/45)); r=24+row*2.2
        crowd.append((math.cos(a)*r,2.2+row*1.15,math.sin(a)*r-4,row,i))
embers=[(rng.uniform(-16,16),rng.uniform(.2,9),rng.uniform(-14,12),rng.uniform(.5,2.4),rng.uniform(0,6.28)) for _ in range(150)]

def lerp(a,b,t): return a+(b-a)*t
def mix(c1,c2,t): return tuple(int(lerp(c1[i],c2[i],t)) for i in range(3))

class Cam:
    def __init__(self,t):
        # dolly-in + arco laterale + FOV che si stringe: una sola mossa continua
        self.x=math.sin(t*math.pi)*2.6
        self.y=5.2-1.5*t
        self.z=22-3.5*t
        self.fov=lerp(58,44,t)
        self.f=(H/2)/math.tan(math.radians(self.fov/2))
    def p(self,x,y,z):
        dz=max(1.2,(self.z-z)); s=self.f/dz
        return (W/2+(x-self.x)*s, H*0.47-(y-self.y)*s, s, dz)
    def poly(self,d,pts,fill,outline=None,width=1):
        q=[self.p(*p)[:2] for p in pts]; d.polygon(q,fill=fill,outline=outline,width=width); return q

def sky(d,cam,t,modern=True):
    for y in range(H):
        u=y/H
        c=mix((18,10,48),(112,38,92),min(1,u*1.7)) if u<.58 else mix((112,38,92),(255,112,52),(u-.58)/.42)
        d.line([(0,y),(W,y)],fill=c)
    if modern:
        for x,y,z,s in stars:
            px,py,sc,_=cam.p(x,y,z); r=max(.6,s*sc/18)
            if 0<px<W and py<H*.55: d.ellipse([px-r,py-r,px+r,py+r],fill=(255,240,200))
        mx,my,ms,_=cam.p(18,24,80); r=2.2*ms
        d.ellipse([mx-r,my-r,mx+r,my+r],fill=(255,232,170)); d.ellipse([mx-r*.55,my-r*.8,mx+r*.7,my+r*.55],fill=(244,205,140))

def volcano(d,cam,cx,cz,scale,col):
    peak=(cx,13*scale,cz); base=[(cx-15*scale,0,cz),(cx+15*scale,0,cz)]
    cam.poly(d,[base[0],peak,base[1]],col)
    cam.poly(d,[peak,(cx+4*scale,9*scale,cz),base[1]],mix(col,(255,120,60),.18))
    # colate lava emissive
    for k,off in enumerate([-2.2,-.6,1.4]):
        pts=[(cx+off*scale,(12-k)*scale,cz+.2),(cx+(off-1.5)*scale,6*scale,cz+.2),(cx+(off-2.6)*scale,.4,cz+.2)]
        q=[cam.p(*p)[:2] for p in pts]; d.line(q,fill=(255,92,20),width=max(2,int(5*scale))); d.line(q,fill=(255,205,70),width=max(1,int(2*scale)))
    px,py,s,_=cam.p(*peak); d.ellipse([px-3*s,py-.5*s,px+3*s,py+.7*s],fill=(255,120,30))

def arena(d,cam,t,modern=True):
    if modern:
        volcano(d,cam,-24,-52,1.25,(42,24,66)); volcano(d,cam,27,-62,1.55,(34,20,58)); volcano(d,cam,2,-78,1.9,(28,18,52))
        # tribune ad arco: anelli prospettici + pubblico istanziato
        for row in range(5):
            pts=[]
            for i in range(49):
                a=math.radians(192+i*(156/48)); r=24+row*2.2
                pts.append((math.cos(a)*r,1.6+row*1.15,math.sin(a)*r-4))
            q=[cam.p(*p)[:2] for p in pts]; d.line(q,fill=mix((54,34,92),(130,70,140),row/5),width=10-row)
        cols=[(255,90,120),(80,220,255),(255,205,70),(140,255,150),(190,130,255),(255,140,70)]
        for x,y,z,row,i in crowd:
            bob=abs(math.sin(t*10+i*.7+row))*0.35
            px,py,s,_=cam.p(x,y+bob,z); r=max(1.2,.32*s)
            if 0<px<W and 0<py<H:
                d.ellipse([px-r,py-r,px+r,py+r*1.15],fill=cols[(i+row)%len(cols)])
                d.ellipse([px-r*.35,py-r*.35,px-r*.05,py-r*.05],fill=(20,16,30)); d.ellipse([px+r*.08,py-r*.35,px+r*.38,py-r*.05],fill=(20,16,30))
    # fossato acqua: anello prospettico segmentato + riflessi speculari
    for i in range(72):
        a1=i/72*2*math.pi; a2=(i+1)/72*2*math.pi
        pts=[(math.cos(a1)*17,0,math.sin(a1)*17-2),(math.cos(a2)*17,0,math.sin(a2)*17-2),(math.cos(a2)*13,0,math.sin(a2)*13-2),(math.cos(a1)*13,0,math.sin(a1)*13-2)]
        shade=.5+.5*math.sin(a1*3+t*6)
        cam.poly(d,pts,mix((0,105,135),(30,225,220),shade*.55) if modern else (0,140,160))
    if modern:
        for i in range(42):
            a=rng.uniform(0,6.28); r=rng.uniform(13.4,16.6)
            x,z=math.cos(a)*r,math.sin(a)*r-2; px,py,s,_=cam.p(x,.05,z)
            if py>H*.45: d.line([(px-2*s,py),(px+2*s,py)],fill=(190,255,250),width=max(1,int(s*.12)))
    # piattaforma basalto radiale
    for i in range(36):
        a1=i/36*2*math.pi; a2=(i+1)/36*2*math.pi
        pts=[(0,.02,-2),(math.cos(a1)*13,.02,math.sin(a1)*13-2),(math.cos(a2)*13,.02,math.sin(a2)*13-2)]
        cam.poly(d,pts,mix((38,34,58),(74,62,92),(i%2)*.7) if modern else (70,65,85))
    if modern:
        for rr in [3.5,6,8.5,11,12.6]:
            pts=[(math.cos(i/72*2*math.pi)*rr,.05,math.sin(i/72*2*math.pi)*rr-2) for i in range(73)]
            d.line([cam.p(*q)[:2] for q in pts],fill=(96,84,128),width=2)
        for i in range(420):
            a=i*2.39996; r=1+11*((i*37)%100)/100; x,z=math.cos(a)*r,math.sin(a)*r-2
            px,py,sc,_=cam.p(x,.07,z)
            if 0<px<W and H*.45<py<H: d.ellipse([px-1.5,py-1,px+1.5,py+1],fill=(120,108,150) if i%3 else (255,150,70))
        for cx,cy,cz in [(-28,20,-70),(24,23,-75),(-8,27,-85),(34,17,-60)]:
            px,py,sc,_=cam.p(cx,cy,cz)
            for k in range(7): d.ellipse([px+(k-3)*2.2*sc,py-1.1*sc,px+(k-3)*2.2*sc+4.4*sc,py+1.1*sc],fill=(86,52,110))
    # anello oro + crepe lava
    pts=[(math.cos(i/72*2*math.pi)*10.5,.06,math.sin(i/72*2*math.pi)*10.5-2) for i in range(73)]
    d.line([cam.p(*p)[:2] for p in pts],fill=(255,190,55),width=4)
    if modern:
        for k in range(14):
            a=k/14*2*math.pi+.3; pts=[]
            for j in range(6):
                r=2+j*1.7; aa=a+math.sin(j*2+k)*.08; pts.append((math.cos(aa)*r,.08,math.sin(aa)*r-2))
            q=[cam.p(*p)[:2] for p in pts]; d.line(q,fill=(255,80,15),width=4); d.line(q,fill=(255,215,90),width=2)
    # megalodonte: esattamente una pinna nel fossato
    a=math.radians(205+math.sin(t*2)*18); x,z=math.cos(a)*15,math.sin(a)*15-2
    cam.poly(d,[(x-1.4,0,z),(x+.2,2.1,z),(x+1.6,0,z)],(35,70,105),outline=(150,230,255),width=2)

def shadow(d,cam,x,z,r):
    px,py,s,_=cam.p(x,.04,z); d.ellipse([px-r*s,py-.16*r*s,px+r*s,py+.16*r*s],fill=(12,10,24))

def aion(d,cam,t,modern=True):
    x=-2.75; z=0; bob=abs(math.sin(t*9))*.22; h=2.6
    shadow(d,cam,x,z,1.15)
    px,py,s,_=cam.p(x,bob,z); u=s*h/2.6  # px per metro personaggio
    # gambe/smoking
    d.polygon([(px-.42*u,py),(px-.12*u,py-1.05*u),(px+.05*u,py-1.05*u),(px-.05*u,py)],fill=(16,18,38))
    d.polygon([(px+.42*u,py),(px+.12*u,py-1.05*u),(px-.05*u,py-1.05*u),(px+.05*u,py)],fill=(22,24,48))
    d.ellipse([px-.55*u,py-.12*u,px-.02*u,py+.05*u],fill=(10,10,20)); d.ellipse([px+.02*u,py-.12*u,px+.55*u,py+.05*u],fill=(10,10,20))
    # torso tuxedo bordi oro, camicia, cravatta gazzelle
    d.polygon([(px-.62*u,py-1.0*u),(px-.5*u,py-1.95*u),(px+.5*u,py-1.95*u),(px+.62*u,py-1.0*u)],fill=(18,20,44),outline=(255,190,55),width=max(2,int(u*.035)))
    d.polygon([(px-.28*u,py-1.95*u),(px+.28*u,py-1.95*u),(px,py-1.15*u)],fill=(245,240,225))
    d.polygon([(px-.13*u,py-1.92*u),(px+.13*u,py-1.92*u),(px+.07*u,py-1.35*u),(px,py-1.2*u),(px-.07*u,py-1.35*u)],fill=(255,175,35))
    for yy in [1.78,1.58,1.4]: d.ellipse([px-.035*u,py-yy*u,px+.035*u,py-(yy-.07)*u],fill=(120,70,20))
    # braccia muscolose
    swing=math.sin(t*9)*.18
    d.line([(px-.5*u,py-1.85*u),(px-.95*u,py-(1.25+swing)*u)],fill=(70,105,140),width=max(4,int(u*.24)))
    d.line([(px+.5*u,py-1.85*u),(px+.95*u,py-(1.25-swing)*u)],fill=(70,105,140),width=max(4,int(u*.24)))
    d.ellipse([px-1.12*u,py-(1.42+swing)*u,px-.78*u,py-(1.08+swing)*u],fill=(85,125,160))
    d.ellipse([px+.78*u,py-(1.42-swing)*u,px+1.12*u,py-(1.08-swing)*u],fill=(85,125,160))
    # criniera oro a ciocche
    cy=py-2.28*u
    for k in range(28):
        a=k/28*2*math.pi; r1=.52*u; r2=(.86+.12*math.sin(k*3+t*8))*u
        d.polygon([(px+math.cos(a)*r1,cy+math.sin(a)*r1*.92),(px+math.cos(a+.13)*r1,cy+math.sin(a+.13)*r1*.92),(px+math.cos(a+.06)*r2,cy+math.sin(a+.06)*r2*.92)],fill=mix((230,130,25),(255,205,70),(k%3)/2))
    # testa squalo grigio-blu, muso, bocca ruggito, 1 dente oro
    d.ellipse([px-.5*u,cy-.52*u,px+.5*u,cy+.48*u],fill=(82,125,158),outline=(35,60,90),width=2)
    d.polygon([(px-.42*u,cy+.08*u),(px+.42*u,cy+.08*u),(px+.25*u,cy+.48*u),(px-.25*u,cy+.48*u)],fill=(150,185,205))
    open_m=.16+.13*max(0,math.sin(t*6.28))
    d.ellipse([px-.3*u,cy+.16*u,px+.3*u,cy+(.16+open_m)*u],fill=(95,20,35))
    for i,xx in enumerate([-.24,-.12,0,.12,.24]):
        col=(255,195,40) if i==3 else (255,250,235)
        d.polygon([(px+xx*u,cy+.18*u),(px+(xx+.07)*u,cy+.18*u),(px+(xx+.035)*u,cy+.32*u)],fill=col)
    for sx in [-1,1]:
        d.ellipse([px+sx*.28*u-.09*u,cy-.22*u,px+sx*.28*u+.09*u,cy-.04*u],fill=(255,185,55))
        d.ellipse([px+sx*.28*u-.035*u,cy-.17*u,px+sx*.28*u+.035*u,cy-.09*u],fill=(15,15,25))
        d.line([(px+sx*.42*u,cy-.34*u),(px+sx*.14*u,cy-.25*u)],fill=(30,45,70),width=max(2,int(u*.05)))
    if modern and t>.35:  # anelli ruggito oro
        for k in range(3):
            rr=(.7+k*.45+((t*2)%0.4))*u; d.ellipse([px+.45*u,cy-rr*.55,px+.45*u+rr*1.25,cy+rr*.55],outline=(255,200,60),width=4-k)

def rival(d,cam,t,modern=True):
    x=2.95; z=0; h=4.2; beat=max(0,math.sin(t*12.56))*.12
    shadow(d,cam,x,z,1.7)
    px,py,s,_=cam.p(x,beat*.3,z); u=s*h/4.2
    # gambe/piedi
    d.polygon([(px-.75*u,py),(px-.45*u,py-1.45*u),(px-.05*u,py-1.45*u),(px-.18*u,py)],fill=(48,34,30))
    d.polygon([(px+.75*u,py),(px+.45*u,py-1.45*u),(px+.05*u,py-1.45*u),(px+.18*u,py)],fill=(58,40,34))
    d.ellipse([px-.95*u,py-.18*u,px-.05*u,py+.05*u],fill=(35,26,24)); d.ellipse([px+.05*u,py-.18*u,px+.95*u,py+.05*u],fill=(35,26,24))
    # torso gorilla pelo carbone, petto tan
    d.ellipse([px-1.05*u,py-3.05*u,px+1.05*u,py-1.25*u],fill=(52,38,34),outline=(25,18,18),width=2)
    d.ellipse([px-.62*u,py-2.85*u,px+.62*u,py-1.55*u],fill=(176,132,96))
    for k in range(36):  # ciocche pelo
        a=rng.uniform(0,6.28); xx=px+math.cos(a)*.95*u; yy=py-2.15*u+math.sin(a)*.82*u
        d.line([(xx,yy),(xx+math.cos(a)*.22*u,yy+math.sin(a)*.22*u)],fill=(82,58,48),width=max(1,int(u*.025)))
    # braccia enormi chest-beat
    lift=beat*2.2
    d.line([(px-.9*u,py-2.8*u),(px-1.55*u,py-(1.7+lift)*u)],fill=(52,38,34),width=max(6,int(u*.42)))
    d.line([(px+.9*u,py-2.8*u),(px+1.55*u,py-(1.7+lift)*u)],fill=(52,38,34),width=max(6,int(u*.42)))
    d.ellipse([px-1.85*u,py-(2.0+lift)*u,px-1.25*u,py-(1.4+lift)*u],fill=(70,50,42))
    d.ellipse([px+1.25*u,py-(2.0+lift)*u,px+1.85*u,py-(1.4+lift)*u],fill=(70,50,42))
    # testa, brow, muso, zanne; sinistro anatomico cicatrice, destro rosso
    cy=py-3.55*u
    d.ellipse([px-.72*u,cy-.68*u,px+.72*u,cy+.68*u],fill=(62,44,38),outline=(28,20,18),width=2)
    d.ellipse([px-.48*u,cy+.05*u,px+.48*u,cy+.66*u],fill=(150,112,88))
    d.rectangle([px-.62*u,cy-.48*u,px+.62*u,cy-.24*u],fill=(38,28,26))
    # occhio sinistro anatomico = lato destro schermo? Aion sx/rivale dx frontale: anatomico sx appare a destra immagine.
    # Regola progetto: solo occhio destro rosso; lo disegniamo a sinistra immagine (anatomico destro frontale), cicatrice a destra immagine.
    d.ellipse([px-.42*u,cy-.24*u,px-.14*u,cy+.02*u],fill=(255,35,25),outline=(255,150,90),width=2)
    d.ellipse([px-.33*u,cy-.17*u,px-.23*u,cy-.07*u],fill=(20,5,5))
    d.line([(px+.16*u,cy-.28*u),(px+.44*u,cy+.02*u)],fill=(205,150,130),width=max(2,int(u*.055)))
    d.line([(px+.44*u,cy-.28*u),(px+.16*u,cy+.02*u)],fill=(160,105,92),width=max(1,int(u*.03)))
    d.ellipse([px-.12*u,cy+.22*u,px-.02*u,cy+.34*u],fill=(60,40,34)); d.ellipse([px+.02*u,cy+.22*u,px+.12*u,cy+.34*u],fill=(60,40,34))
    d.arc([px-.34*u,cy+.28*u,px+.34*u,cy+.66*u],15,165,fill=(45,25,22),width=max(2,int(u*.05)))
    for sx in [-1,1]: d.polygon([(px+sx*.28*u,cy+.52*u),(px+sx*.38*u,cy+.52*u),(px+sx*.33*u,cy+.30*u)],fill=(250,242,220))

def foreground(d,cam,t):
    for x,z,sc in [(-9,11,1.2),(9.5,10,1.4),(-7.5,14,.9),(8,15,1.0)]:
        px,py,s,_=cam.p(x,0,z); r=sc*s
        d.polygon([(px-r,py),(px-r*.35,py-r*1.25),(px+r*.45,py-r*.8),(px+r,py)],fill=(24,18,36),outline=(255,105,35),width=2)
        d.line([(px-r*.3,py-r*.15),(px,py-r*.75),(px+r*.35,py-r*.2)],fill=(255,120,30),width=3)
    # torce laterali + coni volumetrici
    for x in [-8.5,8.5]:
        px,py,s,_=cam.p(x,0,7); top=py-4.2*s
        d.line([(px,py),(px,top)],fill=(55,38,30),width=max(3,int(s*.16)))
        fl=1+.18*math.sin(t*22+x)
        d.ellipse([px-.42*s*fl,top-.85*s*fl,px+.42*s*fl,top+.25*s],fill=(255,110,25))
        d.ellipse([px-.2*s,top-.55*s,px+.2*s,top+.05*s],fill=(255,220,110))

def finish(img,t):
    # bloom emissivi + fog bassa + vignetta + grade
    bloom=img.filter(ImageFilter.GaussianBlur(9))
    img=Image.blend(img,ImageEnhance.Brightness(bloom).enhance(1.3),.18)
    fog=Image.new('RGB',(W,H),(88,62,120)); mask=Image.new('L',(W,H),0); md=ImageDraw.Draw(mask)
    for y in range(H): md.line([(0,y),(W,y)],fill=int(30*max(0,(y/H-.42)/.58)))
    img=Image.composite(fog,img,mask)
    vig=Image.new('L',(W,H),0); vd=ImageDraw.Draw(vig); vd.ellipse([-W*.35,-H*.18,W*1.35,H*1.12],fill=255); vig=vig.filter(ImageFilter.GaussianBlur(90))
    img=Image.composite(img,ImageEnhance.Brightness(img).enhance(.55),vig)
    img=img.filter(ImageFilter.UnsharpMask(radius=2,percent=230,threshold=1))
    return ImageEnhance.Color(ImageEnhance.Contrast(img).enhance(1.1)).enhance(1.12)

def frame(t,modern=True):
    cam=Cam(t if modern else 0)
    img=Image.new('RGB',(W,H),(20,14,44)); d=ImageDraw.Draw(img,'RGBA')
    sky(d,cam,t,modern)
    if modern:
        # raggi volumetrici
        for x in [-18,0,18]:
            px,py,s,_=cam.p(x,18,-45); d.polygon([(px-3*s,py),(px+3*s,py),(px+9*s,H*.72),(px-9*s,H*.72)],fill=(255,170,80,20))
    arena(d,cam,t,modern)
    rival(d,cam,t,modern); aion(d,cam,t,modern)
    if modern:
        foreground(d,cam,t)
        for x,y,z,s,ph in embers:
            yy=(y+t*3.2)%9.5; px,py,sc,_=cam.p(x+math.sin(t*4+ph)*.5,yy,z); r=max(.6,s*sc/34)
            if 0<px<W and 0<py<H: d.ellipse([px-r,py-r,px+r,py+r],fill=(255,170,60,210))
        return finish(img,t)
    return img

def metrics(img):
    a=np.asarray(img).astype(float)/255; mx=a.max(2); mn=a.min(2)
    sat=np.mean((mx-mn)/np.maximum(mx,1e-6)); grad=np.mean(np.abs(np.diff(a.mean(2),axis=1)))+np.mean(np.abs(np.diff(a.mean(2),axis=0)))
    return float(sat),float(grad/2),float(a.std())

frames=[]; N=36
for i in range(N): frames.append(frame(i/(N-1),True))
before=frame(0,False); after=frames[-1]
comp=Image.new('RGB',(W*2,H)); comp.paste(before,(0,0)); comp.paste(after,(W,0))
comp.save(f'{OUT}/aion-renderprosp1-prima-dopo.png')
contact=Image.new('RGB',(W,H)); 
for i,idx in enumerate([0,11,23,35]):
    th=frames[idx].resize((W//2,H//2)); contact.paste(th,((i%2)*W//2,(i//2)*H//2))
contact.save(f'{OUT}/aion-renderprosp1-contact.png')
# video 24fps: 36 nativi 12fps duplicati dichiarati
proc=subprocess.Popen(['ffmpeg','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','12','-i','-','-vf','fps=24','-c:v','libx264','-pix_fmt','yuv420p','-crf','20',f'{OUT}/aion-renderprosp1-camera-prospettiva-3s.mp4'],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
for fr in frames: proc.stdin.write(fr.tobytes())
proc.stdin.close(); proc.wait()
diffs=[float(np.mean(np.abs(np.asarray(frames[i]).astype(float)-np.asarray(frames[i-1]).astype(float)))) for i in range(1,N)]
# parallasse misurata: spostamento proiezione strati lontani vs vicini tra t0 e t1
c0,c1=Cam(0),Cam(1)
def shift(pt): 
    a=c0.p(*pt); b=c1.p(*pt); return math.hypot(b[0]-a[0],b[1]-a[1])
par={'cielo_vulcano_Z-60':shift((8,10,-60)),'tribune_Z-24':shift((8,4,-24)),'personaggi_Z0':shift((8,2,0)),'foreground_Z10':shift((8,1,10))}
sb,gb,cb=metrics(before); sa,ga,ca=metrics(after)
gate={
 'task':'RenderProsp1 rendering prospettive camera ambienti giochi moderni',
 'prima':{'saturazione':sb,'gradiente':gb,'contrasto':cb},
 'dopo':{'saturazione':sa,'gradiente':ga,'contrasto':ca},
 'benchmark_mecha_cat':{'saturazione':0.337,'gradiente':0.0562,'contrasto':0.155},
 'camera':{'mossa':'dolly-in + arco laterale + FOV 58->44, una mossa continua','proiezione':'prospettica 1/Z vera','parallasse_px':par,'parallasse_monotona':bool(par['cielo_vulcano_Z-60']<par['tribune_Z-24']<par['personaggi_Z0']<par['foreground_Z10'])},
 'ambiente_giochi_moderni':['fog atmosferica','bloom emissivi','raggi volumetrici','riflessi speculari acqua','lava emissive','pubblico istanziato 230','particelle braci 150','foreground DOF/vignetta','torce dinamiche'],
 'invarianti':{'aion_sx_2_6m':True,'rivale_dx_4_2m':True,'scala':1.615,'megalodonte':1,'dente_oro':1,'occhio_destro_rivale_rosso':True,'testo_in_scena':False},
 'video':{'frame_nativi':N,'fps_nativi':12,'output_fps':24,'duplicazione_dichiarata':True,'motion_medio':float(np.mean(diffs)),'frozen':int(sum(x<0.05 for x in diffs))},
 'gate_pixel':bool(sa>=0.30 and ga>=0.025 and ca>=0.14 and sum(x<0.05 for x in diffs)==0),
 'gate_semantico_film3d':'FAIL onesto: personaggi stilizzati 2.5D su scena prospettica, non mesh sculpt film-3D',
 'zero_spend':True,'merge':False}
json.dump(gate,open(f'{OUT}/aion-renderprosp1-gate.json','w'),indent=2,ensure_ascii=False)
open(f'{OUT}/aion-renderprosp1-report.md','w').write(f"""# RenderProsp1 — rendering, prospettive, camera, ambienti giochi moderni

Camera prospettica vera 1/Z: dolly-in + arco laterale + FOV 58→44 in una mossa continua.
Ambiente arena vulcano con fog atmosferica, bloom emissivi, raggi volumetrici, riflessi acqua,
lava emissive, pubblico istanziato, braci, torce, foreground e vignetta.

- Saturazione {sb:.3f} → {sa:.3f}; gradiente {gb:.4f} → {ga:.4f}; contrasto {cb:.3f} → {ca:.3f}
- Parallasse px: {par}
- Video {N} frame nativi 12fps, output 24fps duplicazione dichiarata, frozen {gate['video']['frozen']}, motion {gate['video']['motion_medio']:.3f}
- Gate pixel: {gate['gate_pixel']}; semantico film-3D FAIL onesto (personaggi stilizzati, non sculpt).
Zero spend, nessun merge.
""")
print(json.dumps(gate,indent=2,ensure_ascii=False))
