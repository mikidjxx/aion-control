#!/usr/bin/env python3
"""EffettiSpeciali2 AION: VFX stratificati originali CPU su proof rig/mani.
Aura/particelle, anelli ruggito, shockwave, scintille, braci parallasse,
crepe lava, polvere, god-ray. Nessun asset esterno, zero spend."""
import json, math, subprocess, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageChops

ROOT=Path.home()/"workspace/your_files"; OUT=ROOT/"aion-effetti-speciali2"; OUT.mkdir(exist_ok=True)
SRC=ROOT/"aion-agente4-rig-mani-grandi-4s.mp4"
W,H,FPS,N=540,960,12,48  # 12fps nativi VFX, output duplicato 24 dichiarato
rng=np.random.default_rng(20270102)
# particelle deterministiche: x,y,velocita,dimensione,fase,strato profondita
embers=np.column_stack([rng.uniform(0,W,260),rng.uniform(0,H,260),rng.uniform(18,95,260),rng.uniform(1,4.2,260),rng.uniform(0,6.28,260),rng.integers(0,3,260)])
sparks=np.column_stack([rng.uniform(0,6.28,150),rng.uniform(60,330,150),rng.uniform(1,3.4,150),rng.uniform(0,1,150)])
yy,xx=np.mgrid[0:H,0:W]; _dist=np.sqrt(((xx-W/2)/(W*.72))**2+((yy-H/2)/(H*.72))**2); VIGNETTE=(1-.22*np.clip(_dist-.55,0,1)[...,None]).astype(np.float32)
dust=np.column_stack([rng.uniform(0,W,90),rng.uniform(690,900,90),rng.uniform(8,42,90),rng.uniform(0,6.28,90)])

def screen(base, layer, strength=1.0):
    if strength!=1.0: layer=layer.point(lambda v:int(v*strength))
    return ImageChops.screen(base,layer)

def glow_layer(draw_fn, blur=10):
    # glow a mezza risoluzione: stessa resa visiva, circa 4x meno CPU
    im=Image.new('RGB',(W,H),(0,0,0)); d=ImageDraw.Draw(im,'RGBA'); draw_fn(d)
    small=im.resize((W//2,H//2),Image.BILINEAR).filter(ImageFilter.GaussianBlur(max(1,blur//2)))
    return small.resize((W,H),Image.BILINEAR)

def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3

def frame_fx(img,t):
    # micro camera shake solo impatto 2.0-2.35s, crop sicuro
    if 2.0<=t<2.35:
        amp=5*(1-(t-2.0)/.35); dx=int(amp*math.sin(t*95)); dy=int(amp*.6*math.cos(t*83))
        img=img.transform((W,H),Image.AFFINE,(1,0,-dx,0,1,-dy),resample=Image.BILINEAR)
    img=ImageEnhance.Color(img).enhance(1.10); img=ImageEnhance.Contrast(img).enhance(1.05)
    # crepe lava pavimento: polilinee prospettiche pulsanti
    pulse=.55+.45*math.sin(t*5.2)
    def lava(d):
        pts=[[(20,900),(130,858),(245,884),(370,842),(525,878)],[(55,945),(180,900),(300,930),(455,895)],[(110,820),(205,850),(330,822),(470,852)]]
        for i,p in enumerate(pts):
            d.line(p,fill=(255,72,0,int(120+100*pulse)),width=13-i*2)
            d.line(p,fill=(255,190,45,int(150+90*pulse)),width=4)
    img=screen(img,glow_layer(lava,5),1.0)
    # braci 3 strati parallasse: lontane piccole/lente, vicine grandi/veloci
    def ember_draw(d):
        for x,y,v,s,ph,z in embers:
            yy=(y-v*t*(0.45+0.35*z))%H; xx=x+math.sin(t*1.7+ph)*(4+5*z)
            r=s*(0.9+0.8*z); col=(255,120+int(90*z),25,90+55*int(z))
            d.ellipse([xx-r,yy-r,xx+r,yy+r],fill=col)
    img=screen(img,glow_layer(ember_draw,3),.9)
    # aura spirale Aion carica/vittoria
    aura=max(ease(t/1.0)*(1-ease((t-1.0)/.5)),ease((t-3.0)/.6))
    if aura>0.02:
        def aura_draw(d):
            cx,cy=150,560
            for k in range(90):
                a=k*.42+t*3.4; rad=55+105*((k/90)+.18*math.sin(t*2+k))%1
                x=cx+math.cos(a)*rad*.72; y=cy+math.sin(a)*rad*1.55
                r=3.5+6*aura*(1-k/120); d.ellipse([x-r,y-r,x+r,y+r],fill=(255,185,35,int(190*aura)))
            d.ellipse([cx-105,cy-245,cx+105,cy+245],outline=(255,170,30,int(95*aura)),width=10)
        img=screen(img,glow_layer(aura_draw,6),1.0)
    # anelli ruggito oro 1.0-2.0 da bocca Aion verso rivale
    if 1.0<=t<2.05:
        def rings(d):
            for i in range(5):
                p=((t-1.0)*1.15-i*.16)%1.0; cx=165+210*p; cy=438+18*math.sin(p*5)
                rx=28+190*p; ry=18+118*p; alpha=int(230*(1-p))
                d.ellipse([cx-rx,cy-ry,cx+rx,cy+ry],outline=(255,190,40,alpha),width=max(4,int(16*(1-p))))
                d.ellipse([cx-rx*.72,cy-ry*.72,cx+rx*.72,cy+ry*.72],outline=(255,240,170,int(alpha*.65)),width=2)
        img=screen(img,glow_layer(rings,3),1.0)
    # impatto 2.0: shockwave ellittica pavimento + scintille radiali mani/centro
    if 2.0<=t<3.0:
        p=(t-2.0)
        def impact(d):
            for i in range(3):
                q=max(0,min(1,p*1.5-i*.18)); rx=40+300*q; ry=12+72*q
                d.ellipse([285-rx,805-ry,285+rx,805+ry],outline=(255,205,80,int(220*(1-q))),width=max(4,int(16*(1-q))))
            for ang,vel,s,off in sparks:
                q=max(0,min(1,p*1.7-off*.25)); x=285+math.cos(ang)*vel*q; y=610+math.sin(ang)*vel*q*.62+130*q*q
                d.line([x,y,x-math.cos(ang)*16,y-math.sin(ang)*10],fill=(255,225,130,int(235*(1-q))),width=max(2,int(s*1.6)))
        img=screen(img,glow_layer(impact,5),1.0)
    # polvere suolo sempre, piu forte dopo impatto
    dust_a=.35+.65*ease((t-2.0)/.4) if t>2 else .35
    def dust_draw(d):
        for x,y,r,ph in dust:
            xx=x+math.sin(t*.7+ph)*18; yy=y-math.sin(t+ph)*5
            d.ellipse([xx-r,yy-r*.35,xx+r,yy+r*.35],fill=(190,150,120,int(34*dust_a)))
    base=np.asarray(img).astype(np.float32); lay=np.asarray(glow_layer(dust_draw,14)).astype(np.float32)
    img=Image.fromarray((base+lay*.45).clip(0,255).astype(np.uint8))
    # god rays vittoria
    if t>=3.0:
        q=ease((t-3.0)/.7)
        def rays(d):
            for i,x in enumerate(range(-80,620,95)):
                d.polygon([(x,0),(x+42,0),(x+190,H),(x+70,H)],fill=(255,205,90,int(28*q)))
        img=screen(img,glow_layer(rays,18),.8)
    # vignetta leggera
    arr=np.asarray(img).astype(np.float32)*VIGNETTE
    return Image.fromarray(arr.clip(0,255).astype(np.uint8))

def metrics(frames):
    sats=[]; grads=[]; cons=[]; clips=[]
    for im in frames[::8]:
        a=np.asarray(im).astype(np.float32)/255; mx=a.max(2); mn=a.min(2)
        sats.append(float(((mx-mn)/np.maximum(mx,1e-6)).mean())); gray=a.mean(2)
        grads.append(float(np.abs(np.diff(gray,axis=1)).mean()+np.abs(np.diff(gray,axis=0)).mean()))  # metrica monitor: somma gradienti x+y
        cons.append(float(gray.std())); clips.append(float((a>0.985).mean()))
    diffs=[float(np.abs(np.asarray(frames[i]).astype(np.int16)-np.asarray(frames[i-1]).astype(np.int16)).mean()) for i in range(1,len(frames))]
    lum=[float(np.asarray(f).mean()) for f in frames]
    flashes=sum(1 for i in range(1,len(lum)) if abs(lum[i]-lum[i-1])>28)
    return dict(saturazione=round(float(np.mean(sats)),4),dettaglio_gradiente=round(float(np.mean(grads)),4),
      contrasto=round(float(np.mean(cons)),4),clipping_alte=round(float(np.mean(clips)),4),
      motion_medio=round(float(np.mean(diffs)),3),frozen=sum(1 for d in diffs if d<0.05),flash_eventi=flashes)

def main():
    dec=subprocess.Popen(['ffmpeg','-v','error','-i',str(SRC),'-vf','fps=12','-frames:v',str(N),'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    raw=dec.stdout.read(W*H*3*N); dec.wait(); assert len(raw)==W*H*3*N,len(raw)
    before=[Image.frombytes('RGB',(W,H),raw[i*W*H*3:(i+1)*W*H*3]) for i in range(N)]
    after=[frame_fx(im.copy(),i/FPS) for i,im in enumerate(before)]
    out=OUT/'proof-effetti-speciali2-4s.mp4'
    enc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',str(SRC),'-map','0:v','-map','1:a?','-vf','fps=24','-c:v','libx264','-pix_fmt','yuv420p','-crf','19','-c:a','aac','-shortest',str(out)],stdin=subprocess.PIPE)
    for im in after: enc.stdin.write(np.asarray(im).tobytes())
    enc.stdin.close(); enc.wait(); assert enc.returncode==0
    # prima/dopo stesso beat impatto + contact 6 beat
    pd=Image.new('RGB',(W*2,H)); pd.paste(before[27],(0,0)); pd.paste(after[27],(W,0)); pd.save(OUT/'prima-dopo.png')
    contact=Image.new('RGB',(270*3,480*2))
    for j,idx in enumerate([3,15,27,33,42,47]): contact.paste(after[idx].resize((270,480)),((j%3)*270,(j//3)*480))
    contact.save(OUT/'contact.png')
    mb,ma=metrics(before),metrics(after)
    gate=dict(agente='EffettiSpeciali2',base=str(SRC),proof=str(out),frame=N,fps=FPS,output_fps=24,duplicazione_dichiarata=True,durata_s=4.0,
      effetti=['aura spirale Aion','5 anelli ruggito oro','shockwave pavimento','150 scintille impatto','260 braci 3 strati parallasse','crepe lava pulsanti','polvere suolo','god rays vittoria','micro shake impatto','vignetta'],
      prima=mb,dopo=ma,benchmark_mecha_cat=dict(saturazione=0.337,dettaglio=0.0562,contrasto=0.155),
      gate_pixel_pass=bool(ma['saturazione']>=0.30 and ma['dettaglio_gradiente']>=0.025 and ma['contrasto']>=0.14 and ma['frozen']==0),
      monitor_film3d='FAIL onesto: VFX stratificati su mesh primitive, non sculpt/acting film-3D',
      sha256=hashlib.sha256(out.read_bytes()).hexdigest())
    (OUT/'gate.json').write_text(json.dumps(gate,indent=2,ensure_ascii=False))
    (OUT/'report.md').write_text(f"""# EffettiSpeciali2 — intensificazione VFX\n\nProof 4s su rig/mani grandi: aura spirale, anelli ruggito, shockwave, scintille, braci a 3 profondita, crepe lava, polvere, god rays, micro-shake impatto.\n\nPrima: {mb}\n\nDopo: {ma}\n\nGate pixel: {'PASS' if gate['gate_pixel_pass'] else 'FAIL'}; monitor film-3D FAIL onesto per mesh primitive sotto i VFX. Audio originale conservato. Zero spend, nessun merge.\n""")
    print(json.dumps(gate,indent=2,ensure_ascii=False))
if __name__=='__main__': main()
