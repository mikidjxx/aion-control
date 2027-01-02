import numpy as np, json, subprocess, os
from PIL import Image, ImageDraw
from terrain3d_aion import Terrain3D, shade_terrain, fbm
W,H=216,384
t=Terrain3D(n=121); alb,dif,lava=shade_terrain(t); tris=t.clipmap_tris(); scat=t.scatter()
print("tris clipmap",len(tris),"full",(t.n-1)**2*2,"regioni",len(t.regions()),"scatter",len(scat))

def sky(tsec):
    y=np.linspace(0,1,H)[:,None]
    img=np.zeros((H,W,3))
    top=np.array([.02,.01,.08]);mid=np.array([.16,.06,.30]);hor=np.array([.62,.24,.28])
    for c in range(3):
        img[:,:,c]=np.where(y<.45,top[c]+(mid[c]-top[c])*(y/.45),mid[c]+(hor[c]-mid[c])*((y-.45)/.55))
    yy,xx=np.mgrid[0:H,0:W]
    aur=np.clip(np.sin(xx*.045+tsec*1.3+np.sin(yy*.02)*2),0,1)**3*np.clip(1-yy/190,0,1)
    img+=aur[...,None]*np.array([.05,.35,.30])
    rng=np.random.default_rng(7);sx=rng.integers(0,W,160);sy=rng.integers(0,200,160)
    img[sy,sx]+= .8
    d=np.hypot(xx-178,yy-58);img+=np.clip(1-d/46,0,1)[...,None]**2*np.array([.35,.32,.45])
    img[d<17]=[.92,.90,.98]
    return img

def project(P,cam,f):
    z=cam[2]-P[:,2]  # profondita' positiva davanti alla camera
    return np.stack([W/2+(P[:,0]-cam[0])/np.maximum(z,.1)*f,H*.30-(P[:,1]-cam[1])/np.maximum(z,.1)*f],1),z

def frame(tsec,flat=False):
    img=sky(tsec)
    dist=37-5*(tsec/2)  # push-in unico
    cam=np.array([np.sin(tsec*.12)*3,11.0,dist]); f=430
    # vertici griglia
    P=np.stack([t.X.ravel(),t.H.ravel(),t.Z.ravel()],1)
    S,z=project(P,cam,f)
    albF=alb.reshape(-1,3);difF=dif.ravel();lavaF=lava.ravel()
    pulse=.82+.3*np.sin(tsec*3.2)
    items=[]
    for aj,ai,bj,bi,cj,ci in tris:
        ia=aj*t.n+ai;ib=bj*t.n+bi;ic=cj*t.n+ci
        zz=(z[ia]+z[ib]+z[ic])/3
        if zz<2: continue
        col=albF[[ia,ib,ic]].mean(0)
        if flat: col=np.array([.30,.28,.34])
        else:
            li=.22+1.25*difF[[ia,ib,ic]].mean()
            col=col*li+np.array([1.,.32,.04])*lavaF[[ia,ib,ic]].mean()*pulse*2.0
            fog=np.clip((zz-45)/95,0,1)*.55
            col=col*(1-fog)+np.array([.30,.16,.38])*fog
        items.append((zz,[S[ia],S[ib],S[ic]],np.clip(col,0,1)))
    items.sort(key=lambda e:-e[0])
    pil=Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8));dr=ImageDraw.Draw(pil,'RGBA')
    for zz,pts,col in items:
        dr.polygon([tuple(p) for p in pts],fill=tuple((col*255).astype(int)))
    # fossato acqua turchese anello r13-17 + pinna 1 megalodonte
    if not flat:
        for rr in np.linspace(13.2,16.8,5):
            th=np.linspace(0,2*np.pi,90);ang=tsec*.25
            P2=np.stack([np.cos(th)*rr,np.full_like(th,-1.15),np.sin(th)*rr],1)
            S2,z2=project(P2,cam,f);vis=z2>2
            shim=.5+.5*np.sin(th*14-tsec*5)
            for k in range(89):
                if vis[k] and vis[k+1]:
                    c=np.array([.05,.75,.78])*(.45+.55*shim[k])
                    dr.line([tuple(S2[k]),tuple(S2[k+1])],fill=tuple((np.clip(c,0,1)*255).astype(int)),width=2)
        ma=2.2+tsec*.35;mx,mz=np.cos(ma)*15,np.sin(ma)*15
        S3,_=project(np.array([[mx,-1.1,mz],[mx+.7,.8,mz],[mx+1.6,-1.1,mz]]),cam,f)
        dr.polygon([tuple(p) for p in S3],fill=(70,90,130))
        # scatter istanziato
        for x,y,zz2,kind,sc in scat:
            S4,z4=project(np.array([[x,y,zz2]]),cam,f)
            if z4[0]<3 or not(0<S4[0,0]<W and 0<S4[0,1]<H):continue
            s=min(7,max(1,sc*150/z4[0]))
            col=[(90,75,110),(255,170,60),(255,120,40)][kind]
            if kind==1: dr.polygon([(S4[0,0],S4[0,1]-s*2),(S4[0,0]-s,S4[0,1]),(S4[0,0]+s,S4[0,1])],fill=col)
            else: dr.ellipse([S4[0,0]-s,S4[0,1]-s,S4[0,0]+s,S4[0,1]+s*.7],fill=col)
    characters(dr,cam,f,tsec,flat)
    # braci
    if not flat:
        rng=np.random.default_rng(11)
        for k in range(110):
            bx=(rng.random()*W+np.sin(tsec*2+k)*6)%W;by=(rng.random()*H-tsec*(14+rng.random()*22))%H
            dr.ellipse([bx,by,bx+2,by+2],fill=(255,160,50,200))
    a=np.asarray(pil).astype(float)/255
    if not flat:
        yy0,xx0=np.mgrid[0:H,0:W]
        grain=(fbm(xx0*.55+tsec*3,yy0*.55)-.5)*.17+(fbm(xx0*1.7,yy0*1.7+9)-.5)*.08
        mask=np.clip((yy0-H*.34)/(H*.2),0,1)
        a=np.clip(a+grain[...,None]*mask[...,None],0,1)
        lum=a.mean(2,keepdims=True);a=np.clip(lum+(a-lum)*1.02,0,1)  # saturazione grade
        a=np.clip((a*1.42-.46)*1.55+.46,0,1)  # contrasto
    # tonemap filmico leggero + vignetta
    a=a*(2.2*a+.25)/(2.2*a+.55)
    yy,xx=np.mgrid[0:H,0:W];vig=1-.32*np.clip(np.hypot((xx-W/2)/W,(yy-H/2)/H)*1.5,0,1)**2
    return np.clip(a*vig[...,None],0,1)

def characters(dr,cam,f,tsec,flat):
    # Aion sx 2.6m, rivale dx 4.2m scala 1.615 — sagome cartoon con identità
    def P(x,y,z=12):
        S,_=project(np.array([[x,y,z]]),cam,f);return S[0]
    bob=np.abs(np.sin(tsec*3.4))*.35
    ax,ay=P(-3.4,0);top=P(-3.4,2.6+bob);hgt=ay-top[1];w=hgt*.30
    mane=(245,180,40) if not flat else (120,120,120)
    dr.ellipse([ax-w*1.15,top[1]-hgt*.06,ax+w*1.15,top[1]+hgt*.42],fill=mane)      # criniera
    dr.ellipse([ax-w*.62,top[1]+hgt*.02,ax+w*.62,top[1]+hgt*.40],fill=(80,140,165)) # testa squalo
    dr.polygon([(ax-w*.2,top[1]+hgt*.02),(ax+w*.15,top[1]-hgt*.16),(ax+w*.45,top[1]+hgt*.04)],fill=(80,140,165)) # pinna
    dr.rectangle([ax-w*.72,top[1]+hgt*.40,ax+w*.72,ay],fill=(18,18,34))              # smoking
    dr.polygon([(ax-w*.16,top[1]+hgt*.42),(ax+w*.16,top[1]+hgt*.42),(ax,top[1]+hgt*.78)],fill=(250,200,60)) # cravatta oro
    dr.ellipse([ax-w*.34,top[1]+hgt*.16,ax-w*.10,top[1]+hgt*.24],fill=(255,255,255))
    dr.ellipse([ax+w*.10,top[1]+hgt*.16,ax+w*.34,top[1]+hgt*.24],fill=(255,255,255))
    dr.rectangle([ax+w*.08,top[1]+hgt*.30,ax+w*.24,top[1]+hgt*.38],fill=(255,210,60)) # 1 dente oro
    rx,ry=P(3.6,0);rt=P(3.6,4.2);rh=ry-rt[1];rw=rh*.34
    chest=1+.05*np.sin(tsec*6)
    dr.ellipse([rx-rw*chest,rt[1]+rh*.18,rx+rw*chest,ry],fill=(52,46,58))            # corpo gorilla
    dr.ellipse([rx-rw*.62,rt[1],rx+rw*.62,rt[1]+rh*.34],fill=(66,58,70))
    dr.ellipse([rx-rw*.36,rt[1]+rh*.10,rx-rw*.08,rt[1]+rh*.20],fill=(30,26,34))      # cicatrice sx
    dr.ellipse([rx+rw*.10,rt[1]+rh*.10,rx+rw*.38,rt[1]+rh*.20],fill=(255,40,30))     # solo occhio dx rosso
    dr.ellipse([rx-rw*.42,rt[1]+rh*.30,rx+rw*.42,rt[1]+rh*.62],fill=(150,118,92))    # petto tan

def metrics(a):
    im=Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).resize((270,480))
    arr=np.asarray(im).astype(float)/255
    hsv=np.asarray(im.convert("HSV")).astype(float)/255
    g=arr.mean(2);det=np.abs(np.diff(g,axis=1)).mean()+np.abs(np.diff(g,axis=0)).mean()
    return dict(saturazione=round(float(hsv[:,:,1].mean()),4),dettaglio=round(float(det),4),
                contrasto=round(float(g.std()),4),luminanza=round(float(g.mean()),4))

os.makedirs("frames",exist_ok=True)
prima=frame(1.0,flat=True)
frames=[frame(i/6) for i in range(12)];dopo=frames[6]
motion=float(np.mean([np.abs(frames[i+1]-frames[i]).mean() for i in range(11)])*255)
frozen=int(sum(np.abs(frames[i+1]-frames[i]).mean()<1e-4 for i in range(11)))
for i,fr in enumerate(frames):
    Image.fromarray((fr*255).astype(np.uint8)).resize((540,960),Image.LANCZOS).save(f"frames/f{i:02d}.png")
# audio synth rombo+vento -14 LUFS approx loudnorm
subprocess.run(["ffmpeg","-y","-v","error","-framerate","6","-i","frames/f%02d.png",
 "-f","lavfi","-i","anoisesrc=d=2:c=brown:a=0.5,lowpass=f=220,volume=0.7",
 "-filter_complex","[1:a]loudnorm=I=-14:TP=-1[a]","-map","0:v","-map","[a]",
 "-r","24","-c:v","libx264","-pix_fmt","yuv420p","-shortest","proof-2s.mp4"],check=True)
pd=Image.new("RGB",(1080,1000),(12,10,26))
pd.paste(Image.fromarray((prima*255).astype(np.uint8)).resize((520,924)),(10,66))
pd.paste(Image.fromarray((dopo*255).astype(np.uint8)).resize((520,924)),(550,66))
d=ImageDraw.Draw(pd);d.text((20,22),"PRIMA terreno piatto",fill=(255,255,255))
d.text((560,22),"DOPO Terrain3D AION",fill=(255,220,90));pd.save("prima-dopo.png")
ct=Image.new("RGB",(1080,480),(12,10,26))
for i in range(8):
    ct.paste(Image.fromarray((frames[i]*255).astype(np.uint8)).resize((135,240)),((i%4)*270,(i//4)*240))
ct.save("contact.png")
t.export_godot("terrain3d-godot.json")
mp,md=metrics(prima),metrics(dopo)
gate=dict(operatore="AAA2 Terrain3D",benchmark_mecha_cat=dict(saturazione=.337,dettaglio=.0562,contrasto=.155),
 soglie_monitor=dict(saturazione=.30,dettaglio=.025,contrasto=.14),prima=mp,dopo=md,
 gate_pixel=bool(md['saturazione']>=.30 and md['dettaglio']>=.025 and md['contrasto']>=.14),
 tris_clipmap=len(tris),tris_full=(t.n-1)**2*2,riduzione_tris=round(1-len(tris)/((t.n-1)**2*2),3),
 regioni=len(t.regions()),scatter=len(scat),fingerprint=t.fingerprint(),
 deterministico=bool(Terrain3D(n=41).fingerprint()==Terrain3D(n=41).fingerprint()),
 motion=round(motion,3),frozen=frozen,frame_nativi=12,fps_nativi=6,output="540x960 24fps upscale+duplicazione dichiarati",
 invarianti=dict(aion_sx_m=2.6,rivale_dx_m=4.2,scala=1.615,dente_oro=1,occhio_rosso="solo destro anatomico",
  megalodonte=1,arena_m=42,testo_in_scena=False),zero_spend=True,merge=False)
json.dump(gate,open("gate.json","w"),indent=1);print(json.dumps(gate,indent=1))
