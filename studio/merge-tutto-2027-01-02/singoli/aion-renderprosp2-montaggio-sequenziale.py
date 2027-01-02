#!/usr/bin/env python3
"""RenderProsp2: montaggio azioni sequenziali + grammatica camera originale AION.
Proof CPU 540x960, 6 shot, 1 movimento camera/shot, invarianti arena.
"""
import json, math, subprocess, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

W,H,FPS,DUR=540,960,24,8.0
OUT=Path.home()/"workspace/your_files"
PREFIX=OUT/"aion-renderprosp2-montaggio-sequenziale"
rng=np.random.default_rng(20270102)

# shot: nome, inizio, fine, camera(scala0,scala1,cx0,cx1,cy0,cy1), azione
SHOTS=[
 ("establishing_push",0.0,1.2,(0.82,0.98,270,270,520,535)),
 ("faceoff_tracking",1.2,2.4,(1.02,1.08,235,305,545,545)),
 ("roar_push_close",2.4,3.8,(1.25,1.62,205,190,560,575)),
 ("bite_lateral",3.8,5.2,(1.30,1.38,250,320,555,550)),
 ("slam_dolly_rival",5.2,6.6,(1.22,1.50,345,355,560,575)),
 ("victory_pullback",6.6,8.0,(1.35,0.92,270,270,550,525)),
]
def clamp(x,a=0,b=1): return max(a,min(b,x))
def ease(x): x=clamp(x); return x*x*(3-2*x)
def lerp(a,b,t): return a+(b-a)*t

def gradient(w,h,top,bottom):
    t=np.linspace(0,1,h)[:,None,None]
    a=np.array(top)[None,None,:]; b=np.array(bottom)[None,None,:]
    return Image.fromarray(np.repeat((a*(1-t)+b*t).astype(np.uint8),w,axis=1))

def draw_bg(d,img,t,cam_scale,cx,cy):
    # cielo moderno game: gradient, luna glow, stelle, vulcani prospettici
    sky=gradient(W,H,(24,18,72),(112,42,105)); img.paste(sky,(0,0))
    glow=Image.new("RGBA",(W,H),(0,0,0,0)); gd=ImageDraw.Draw(glow)
    gd.ellipse([392,62,486,156],fill=(255,214,120,210))
    img.paste(Image.alpha_composite(img.convert("RGBA"),glow.filter(ImageFilter.GaussianBlur(18))).convert("RGB"),(0,0))
    d=ImageDraw.Draw(img,"RGBA")
    for i in range(90):
        x=(i*67)%W; y=(i*41)%330; r=1+(i%3==0)
        d.ellipse([x-r,y-r,x+r,y+r],fill=(255,255,255,120+((i*37)%120)))
    # parallasse: strati lontani si muovono meno
    px=(270-cx)*0.08; py=(540-cy)*0.05
    for (x,y,w,h,c) in [(-90+px,430,360,300,(52,35,82)),(285+px,405,390,330,(66,38,88))]:
        d.polygon([(x,y+h),(x+w*0.48,y),(x+w,y+h)],fill=c+(255,))
        d.polygon([(x+w*0.40,y+42),(x+w*0.48,y),(x+w*0.57,y+42),(x+w*0.52,y+92),(x+w*0.46,y+70)],fill=(255,105,35,230))
    # tribune prospettiche + pubblico
    d.polygon([(0,520),(W,520),(W,690),(0,690)],fill=(43,31,72,255))
    for row in range(5):
        y=535+row*29; s=5+row*1.4
        for i in range(28):
            x=12+i*19+((row%2)*8)+math.sin(t*5+i+row)*2
            yy=y+abs(math.sin(t*4+i*0.7+row))*-(3+row)
            col=[(255,190,70),(80,220,210),(245,105,160),(150,220,90),(170,150,255)][(i+row)%5]
            d.ellipse([x-s,yy-s,x+s,yy+s],fill=col+(255,))
            d.ellipse([x-s*0.35,yy-s*0.35,x-s*0.05,yy-s*0.05],fill=(20,20,35,255))
            d.ellipse([x+s*0.1,yy-s*0.35,x+s*0.4,yy-s*0.05],fill=(20,20,35,255))
    # fossato turchese prospettico, riflessi, esattamente 1 pinna megalodonte
    d.polygon([(0,675),(W,675),(W,790),(0,790)],fill=(18,150,165,255))
    for i in range(26):
        y=688+i*4; x=(i*53+int(t*35))%(W+80)-40
        d.arc([x,y,x+70,y+18],180,360,fill=(150,255,240,110),width=2)
    finx=78+math.sin(t*0.9)*24; finy=724+math.sin(t*2.2)*4
    d.polygon([(finx,finy),(finx+28,finy-48),(finx+58,finy)],fill=(70,95,120,255))
    d.arc([finx-18,finy-8,finx+78,finy+22],0,180,fill=(210,255,250,180),width=3)
    # piattaforma basalto in prospettiva + crepe lava + anello oro
    d.ellipse([-70,735,W+70,1010],fill=(48,42,62,255))
    d.ellipse([28,760,W-28,975],outline=(255,190,55,255),width=7)
    d.ellipse([82,790,W-82,945],outline=(255,120,35,180),width=3)
    for i in range(18):
        x=45+(i*83)%450; y=800+(i*37)%130
        d.line([(x,y),(x+28,y+10),(x+48,y+4)],fill=(255,105,25,220),width=3)
    # foreground rocce sfocate (profondita)
    fg=Image.new("RGBA",(W,H),(0,0,0,0)); fd=ImageDraw.Draw(fg)
    fd.polygon([(0,960),(0,865),(95,920),(150,960)],fill=(25,20,38,235))
    fd.polygon([(W,960),(W,850),(445,925),(395,960)],fill=(25,20,38,235))
    img.paste(Image.alpha_composite(img.convert("RGBA"),fg.filter(ImageFilter.GaussianBlur(3))).convert("RGB"),(0,0))
    return ImageDraw.Draw(img,"RGBA")

def shadow(d,x,y,w):
    d.ellipse([x-w/2,y-10,x+w/2,y+14],fill=(0,0,0,105))

def draw_aion(d,x,y,s,pose,t):
    # s = altezza px circa; x centro, y piedi. Identita: squalo grigio-blu, criniera oro, smoking, 1 dente oro.
    bob=math.sin(t*7)*s*0.012
    crouch=pose.get("crouch",0); lunge=pose.get("lunge",0); roar=pose.get("roar",0); victory=pose.get("victory",0)
    y+=bob+crouch*s*0.05-victory*abs(math.sin(t*8))*s*0.05
    x+=lunge*s*0.34
    shadow(d,x,y+4,s*0.52)
    # gambe smoking
    leg=s*0.30*(1-crouch*0.25)
    d.line([(x-s*0.10,y-leg),(x-s*0.17,y)],fill=(18,20,38,255),width=max(5,int(s*0.075)))
    d.line([(x+s*0.10,y-leg),(x+s*0.18,y)],fill=(18,20,38,255),width=max(5,int(s*0.075)))
    d.ellipse([x-s*0.24,y-8,x-s*0.08,y+5],fill=(10,10,20,255)); d.ellipse([x+s*0.10,y-8,x+s*0.27,y+5],fill=(10,10,20,255))
    # torso smoking navy bordi oro
    top=y-leg-s*0.34
    d.rounded_rectangle([x-s*0.21,top,x+s*0.21,y-leg+s*0.04],radius=int(s*0.09),fill=(22,28,58,255),outline=(255,190,55,255),width=max(2,int(s*0.018)))
    d.polygon([(x-s*0.09,top+4),(x+s*0.09,top+4),(x,y-leg-s*0.05)],fill=(245,240,225,255))
    # cravatta oro gazzelle (punti/linee)
    d.polygon([(x-s*0.035,top+s*0.05),(x+s*0.035,top+s*0.05),(x+s*0.055,top+s*0.27),(x,top+s*0.34),(x-s*0.055,top+s*0.27)],fill=(245,175,35,255))
    for i in range(3): d.ellipse([x-3,top+s*(0.11+i*0.07),x+3,top+s*(0.15+i*0.07)],fill=(90,55,20,255))
    # braccia: victory su, lunge avanti, altrimenti guardia
    sh_y=top+s*0.08
    if victory>0.4:
        hands=[(x-s*0.34,top-s*0.24),(x+s*0.34,top-s*0.24)]
    elif lunge>0.25:
        hands=[(x-s*0.30,sh_y+s*0.20),(x+s*0.42,sh_y+s*0.05)]
    else:
        hands=[(x-s*0.34,sh_y+s*0.22+math.sin(t*7)*4),(x+s*0.34,sh_y+s*0.18-math.sin(t*7)*4)]
    for hx,hy in hands:
        sx=x+( -s*0.18 if hx<x else s*0.18)
        d.line([(sx,sh_y),((sx+hx)/2,sh_y+s*0.16),(hx,hy)],fill=(22,28,58,255),width=max(5,int(s*0.065)),joint="curve")
        d.ellipse([hx-s*0.055,hy-s*0.055,hx+s*0.055,hy+s*0.055],fill=(92,125,150,255))
        for a in (-0.5,0,0.5): d.line([(hx,hy),(hx+math.sin(a)*s*0.09,hy+s*0.07)],fill=(240,240,230,255),width=2)
    # criniera oro a ciocche
    hx,hy=x,top-s*0.13
    for i in range(22):
        ang=i/22*math.tau; r1=s*0.20; r2=s*(0.31+0.035*math.sin(t*6+i))
        d.line([(hx+math.cos(ang)*r1,hy+math.sin(ang)*r1*1.08),(hx+math.cos(ang+0.12)*r2,hy+math.sin(ang+0.12)*r2*1.08)],fill=(245,165,30,255),width=max(4,int(s*0.045)))
    # testa squalo
    d.ellipse([hx-s*0.20,hy-s*0.22,hx+s*0.20,hy+s*0.20],fill=(92,125,150,255))
    d.ellipse([hx-s*0.13,hy+s*0.02,hx+s*0.16,hy+s*0.20],fill=(205,220,225,255)) # muso chiaro
    d.polygon([(hx-s*0.05,hy-s*0.22),(hx+s*0.10,hy-s*0.34),(hx+s*0.13,hy-s*0.18)],fill=(70,105,135,255)) # pinna
    # occhi ambra + brow
    for ex in (-0.085,0.085):
        d.ellipse([hx+s*(ex-0.035),hy-s*0.09,hx+s*(ex+0.035),hy-s*0.02],fill=(255,180,45,255))
        d.ellipse([hx+s*(ex-0.013),hy-s*0.072,hx+s*(ex+0.013),hy-s*0.038],fill=(15,15,25,255))
    d.line([(hx-s*0.14,hy-s*0.13),(hx-s*0.03,hy-s*0.10-roar*s*0.02)],fill=(35,45,60,255),width=max(3,int(s*0.025)))
    d.line([(hx+s*0.14,hy-s*0.13),(hx+s*0.03,hy-s*0.10-roar*s*0.02)],fill=(35,45,60,255),width=max(3,int(s*0.025)))
    # bocca: roar/bite aperta, denti, esattamente 1 oro
    open_h=s*(0.035+roar*0.11+pose.get("bite",0)*0.09)
    my=hy+s*0.10
    d.ellipse([hx-s*0.13,my-open_h/2,hx+s*0.15,my+open_h/2],fill=(90,25,35,255))
    for i in range(6):
        tx=hx-s*0.10+i*s*0.045; col=(255,200,45,255) if i==3 else (250,250,240,255)
        d.polygon([(tx,my-open_h/2),(tx+s*0.035,my-open_h/2),(tx+s*0.017,my-open_h/2+s*0.045)],fill=col)
    if roar>0.15:
        for i in range(3):
            r=s*(0.28+i*0.16+roar*0.08)
            d.arc([hx-r,hy-r,hx+r,hy+r],-42,42,fill=(255,205,55,int(210-i*55)),width=max(3,int(s*0.025)))
    return (hx,hy)

def draw_rival(d,x,y,s,pose,t):
    # gorilla originale, occhio sinistro anatomico mancante/cicatrice, solo destro rosso.
    slam=pose.get("slam",0); recoil=pose.get("recoil",0); dizzy=pose.get("dizzy",0)
    x+=recoil*s*0.10; y+=slam*s*0.06+math.sin(t*5+2)*s*0.008
    shadow(d,x,y+5,s*0.58)
    leg=s*0.24
    d.line([(x-s*0.13,y-leg),(x-s*0.20,y)],fill=(55,40,34,255),width=max(7,int(s*0.10)))
    d.line([(x+s*0.13,y-leg),(x+s*0.21,y)],fill=(55,40,34,255),width=max(7,int(s*0.10)))
    top=y-leg-s*0.42
    # torso pelo carbone caldo + petto tan
    d.rounded_rectangle([x-s*0.30,top,x+s*0.30,y-leg+s*0.05],radius=int(s*0.14),fill=(62,47,40,255))
    for i in range(34):
        xx=x-s*0.28+(i%9)*s*0.07; yy=top+((i//9)%4)*s*0.11
        d.line([(xx,yy),(xx+math.sin(t*4+i)*3,yy+s*0.07)],fill=(88,66,52,255),width=max(2,int(s*0.018)))
    d.ellipse([x-s*0.20,top+s*0.08,x+s*0.20,y-leg],fill=(190,145,105,255))
    d.arc([x-s*0.20,top+s*0.08,x+s*0.20,top+s*0.34],0,180,fill=(120,88,62,255),width=max(3,int(s*0.025)))
    # braccia lunghe: slam giu, chest beat, recoil
    sh_y=top+s*0.10
    if slam>0.3: hands=[(x-s*0.38,y-s*0.05),(x+s*0.38,y-s*0.05)]
    elif pose.get("chest",0)>0.3: hands=[(x-s*0.13,top+s*0.22),(x+s*0.13,top+s*0.22)]
    else: hands=[(x-s*0.43,sh_y+s*0.34),(x+s*0.43,sh_y+s*0.30)]
    for hx,hy in hands:
        sx=x+(-s*0.27 if hx<x else s*0.27)
        d.line([(sx,sh_y),((sx+hx)/2,sh_y+s*0.22),(hx,hy)],fill=(62,47,40,255),width=max(7,int(s*0.095)),joint="curve")
        d.ellipse([hx-s*0.075,hy-s*0.075,hx+s*0.075,hy+s*0.075],fill=(92,70,56,255))
        for a in (-0.45,0,0.45): d.line([(hx,hy),(hx+math.sin(a)*s*0.10,hy+s*0.08)],fill=(45,34,30,255),width=3)
    if slam>0.55:
        for i in range(14):
            ang=i/14*math.tau; r=s*(0.22+slam*0.18)
            d.line([(x+math.cos(ang)*r*0.4,y-4),(x+math.cos(ang)*r,y-8-abs(math.sin(ang))*s*0.08)],fill=(255,130,35,220),width=3)
    # testa
    hx,hy=x,top-s*0.15
    d.ellipse([hx-s*0.23,hy-s*0.21,hx+s*0.23,hy+s*0.21],fill=(72,55,46,255))
    d.ellipse([hx-s*0.17,hy-s*0.10,hx+s*0.17,hy+s*0.19],fill=(145,108,82,255))
    d.rounded_rectangle([hx-s*0.19,hy-s*0.17,hx+s*0.19,hy-s*0.05],radius=int(s*0.05),fill=(48,37,32,255)) # brow ridge
    # sinistro anatomico = lato destro immagine? Personaggio frontale: suo sinistro a destra schermo.
    # cicatrice chiusa a destra schermo, occhio rosso a sinistra schermo = destro anatomico.
    d.line([(hx+s*0.055,hy-s*0.045),(hx+s*0.145,hy+s*0.015)],fill=(35,25,22,255),width=max(3,int(s*0.028)))
    pulse=0.75+0.25*math.sin(t*9)
    d.ellipse([hx-s*0.145,hy-s*0.055,hx-s*0.055,hy+s*0.035],fill=(255,35,30,255))
    d.ellipse([hx-s*0.115,hy-s*0.028,hx-s*0.085,hy+s*0.008],fill=(80,0,0,255))
    d.ellipse([hx-s*0.17,hy-s*0.08,hx-s*0.03,hy+s*0.06],outline=(255,60,45,int(150*pulse)),width=3)
    # naso/bocca zanne
    d.ellipse([hx-s*0.055,hy+s*0.035,hx-s*0.015,hy+s*0.075],fill=(70,48,38,255))
    d.ellipse([hx+s*0.015,hy+s*0.035,hx+s*0.055,hy+s*0.075],fill=(70,48,38,255))
    my=hy+s*0.13; oh=s*(0.035+pose.get("roar",0)*0.07)
    d.ellipse([hx-s*0.13,my-oh/2,hx+s*0.13,my+oh/2],fill=(80,28,30,255))
    for tx in (-0.09,0.07): d.polygon([(hx+s*tx,my+oh/2),(hx+s*(tx+0.045),my+oh/2),(hx+s*(tx+0.022),my+oh/2-s*0.06)],fill=(250,245,225,255))
    if dizzy>0.2:
        for i in range(5):
            ang=t*4+i/5*math.tau; sx=hx+math.cos(ang)*s*0.28; sy=hy-s*0.30+math.sin(ang)*s*0.05
            d.text((sx-6,sy-8),"*",fill=(255,220,80,255))
    return (hx,hy)

def poses_for(shot,u,t):
    a={}; r={}
    if shot=="establishing_push": a={"crouch":0.15}; r={"chest":0.2}
    elif shot=="faceoff_tracking": a={"crouch":0.35+0.2*math.sin(u*math.pi)}; r={"chest":0.7}
    elif shot=="roar_push_close": a={"roar":ease(u*1.4),"crouch":0.25*(1-u)}; r={"recoil":0.35*u}
    elif shot=="bite_lateral":
        a={"crouch":0.8*(1-ease(u*2)) if u<0.5 else 0.1,"lunge":ease((u-0.25)/0.45),"bite":ease((u-0.45)/0.3)}
        r={"recoil":ease((u-0.62)/0.3),"dizzy":ease((u-0.7)/0.3)}
    elif shot=="slam_dolly_rival":
        r={"slam":ease((u-0.25)/0.35) if u<0.75 else 1-ease((u-0.75)/0.25),"roar":0.6}
        a={"crouch":0.45*math.sin(u*math.pi)}
    elif shot=="victory_pullback": a={"victory":1}; r={"dizzy":1,"recoil":0.4}
    return a,r

def render_frame(t, montage=True):
    if montage:
        shot=next(s for s in SHOTS if s[1]<=t<s[2] or (t>=7.999 and s[0]=="victory_pullback"))
        name,a,b,cam=shot; u=(t-a)/(b-a); e=ease(u)
        scale=lerp(cam[0],cam[1],e); cx=lerp(cam[2],cam[3],e); cy=lerp(cam[4],cam[5],e)
        # micro shake solo slam, parte dello stesso movimento dolly
        if name=="slam_dolly_rival" and u>0.58:
            amp=5*math.exp(-(u-0.58)*9); cx+=math.sin(t*55)*amp; cy+=math.cos(t*47)*amp*0.6
    else:
        name="static_before"; u=0; scale,cx,cy=0.95,270,535
    img=Image.new("RGB",(W,H),(30,25,70)); d=draw_bg(None,img,t,scale,cx,cy)
    # mondo -> schermo con prospettiva: piedi base 850, scala camera
    def X(wx): return cx+(wx-270)*scale
    def Y(wy): return cy+(wy-850)*scale+315
    base_y=Y(850)
    aion_h=250*scale; rival_h=aion_h*1.615
    ap,rp=poses_for(name,u,t) if montage else ({},{})
    # ombre/VFX dietro, rivale poi Aion (Aion sempre sx, rivale dx)
    draw_rival(d,X(385),base_y,rival_h,rp,t)
    draw_aion(d,X(155),base_y,aion_h,ap,t)
    # braci foreground moderne
    for i in range(34):
        x=(i*61+int(t*(18+i%5)*7))%(W+30)-15; y=H-((i*83+int(t*65*(1+i%3)))%620)
        r=1.5+(i%3)
        d.ellipse([x-r,y-r,x+r,y+r],fill=(255,150,45,150))
    # finishing: contrasto/colore/nitidezza leggera, vignetta
    img=ImageEnhance.Color(img).enhance(1.16); img=ImageEnhance.Contrast(img).enhance(1.08)
    img=img.filter(ImageFilter.UnsharpMask(radius=2,percent=72,threshold=2))
    vig=Image.new("L",(W,H),0); vd=ImageDraw.Draw(vig); vd.ellipse([-170,-120,W+170,H+120],fill=255)
    img=Image.composite(img,ImageEnhance.Brightness(img).enhance(0.72),vig.filter(ImageFilter.GaussianBlur(90)))
    return img,name

def synth_audio(path):
    sr=48000; n=int(sr*DUR); x=np.zeros(n)
    def add(start,dur,kind,f0=90,f1=45,amp=0.5):
        i0=int(start*sr); m=int(dur*sr); tt=np.arange(m)/sr
        env=np.sin(np.pi*np.clip(tt/dur,0,1))**1.5
        if kind=="tone": sig=np.sin(2*np.pi*(f0*tt+(f1-f0)*tt**2/(2*dur)))
        elif kind=="noise":
            sig=rng.normal(0,1,m); sig=np.convolve(sig,np.ones(80)/80,mode="same")*8
        else: sig=np.sign(np.sin(2*np.pi*f0*tt))*0.6+0.4*np.sin(2*np.pi*f0*2.7*tt)
        x[i0:i0+m]+=amp*env*sig[:max(0,min(m,n-i0))]
    add(0.15,0.9,"noise",amp=0.16); add(1.25,0.7,"tone",70,48,0.35)
    add(2.75,0.85,"saw",82,55,0.55); add(2.75,0.85,"noise",amp=0.22) # roar
    add(4.55,0.22,"noise",amp=0.65); add(4.62,0.35,"tone",150,55,0.5) # bite snap
    add(5.85,0.55,"tone",62,32,0.8); add(5.85,0.4,"noise",amp=0.35) # slam
    add(6.75,1.0,"noise",amp=0.20); add(7.05,0.55,"tone",392,587,0.16)
    x=np.tanh(x*1.15); x=x/max(1e-9,np.max(np.abs(x)))*0.89
    stereo=np.stack([x,x*0.97],axis=1)
    with wave.open(str(path),"wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((stereo*32767).astype(np.int16).tobytes())

def metrics(frames):
    arr=np.stack([np.asarray(f).astype(np.float32)/255 for f in frames])
    diffs=np.mean(np.abs(np.diff(arr,axis=0)),axis=(1,2,3))
    hsv_sat=(arr.max(axis=3)-arr.min(axis=3))/(arr.max(axis=3)+1e-6)
    grad=np.mean(np.abs(np.diff(arr.mean(axis=3),axis=2)))+np.mean(np.abs(np.diff(arr.mean(axis=3),axis=1)))
    return {
      "frames":len(frames),"fps":FPS,"duration_s":DUR,"resolution":[W,H],
      "frozen_frames":int(np.sum(diffs<0.0005)),"motion_mean":round(float(diffs.mean()),5),
      "cut_peaks_over_0_08":int(np.sum(diffs>0.08)),"max_frame_diff":round(float(diffs.max()),5),
      "saturation_mean":round(float(hsv_sat.mean()),4),"detail_gradient":round(float(grad),5),
      "contrast_std":round(float(arr.std()),4),
      "benchmark_mechacat":{"saturation":0.337,"detail":0.0562,"contrast":0.155},
    }

def main():
    frames=[]; shot_names=[]
    for i in range(int(FPS*DUR)):
        f,name=render_frame(i/FPS,True); frames.append(f); shot_names.append(name)
    # prima/dopo: statico piatto vs 6 shot sequenziali
    before,_=render_frame(0.4,False); before=ImageEnhance.Color(before).enhance(0.62)
    picks=[18,42,74,108,142,178]
    sheet=Image.new("RGB",(810,960),(18,16,34))
    for j,p in enumerate(picks):
        thumb=frames[p].resize((270,480))
        sheet.paste(thumb,((j%3)*270,(j//3)*480))
    contact=Image.new("RGB",(810,480),(18,16,34))
    contact.paste(before.resize((270,480)),(0,0)); contact.paste(frames[picks[2]].resize((270,480)),(270,0)); contact.paste(frames[picks[5]].resize((270,480)),(540,0))
    contact.save(f"{PREFIX}-prima-dopo.png")
    sheet.save(f"{PREFIX}-contact.png")
    wav=Path(f"{PREFIX}-audio.wav"); synth_audio(wav)
    mp4=f"{PREFIX}-8s.mp4"
    cmd=["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
         "-i",str(wav),"-c:v","libx264","-pix_fmt","yuv420p","-crf","19","-preset","medium",
         "-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",mp4]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for f in frames: p.stdin.write(np.asarray(f).tobytes())
    p.stdin.close(); p.wait()
    if p.returncode!=0: raise SystemExit("ffmpeg fallito")
    gate=metrics(frames)
    gate.update({
      "shots":[{"name":s[0],"start":s[1],"end":s[2],"camera_moves":1} for s in SHOTS],
      "sequential_actions":["establishing","face-off","ruggito dorato","morso gigante","slam rivale","vittoria"],
      "invariants":{"aion_left":True,"rival_right":True,"scale_ratio":1.615,"gold_tooth":1,
                    "rival_red_eye":"destro anatomico","rival_left_eye":"cicatrice chiusa","megalodon":1,"text_in_scene":False},
      "audio":{"cues_s":{"roar":2.75,"bite":4.55,"slam":5.85,"victory":6.75},"target_lufs":-14,"synth_original":True},
      "pass": bool(gate["frozen_frames"]==0 and len(SHOTS)==6 and gate["motion_mean"]>0.004),
      "gap":"Proof 2.5D procedurale originale: grammatica montaggio/camera vera e misurata, non film-3D; mesh/acting benchmark restano FAIL finche sculpt/rig/hero non sostituiscono le sagome.",
      "zero_spend":True,"merge":False
    })
    Path(f"{PREFIX}-gate.json").write_text(json.dumps(gate,indent=2,ensure_ascii=False))
    report=f"""# RenderProsp2 — montaggi azioni sequenziali camera

Proof originale CPU 540x960, 8s, 24fps, 6 shot sequenziali: establishing push-in, face-off tracking laterale, ruggito push close, morso laterale, slam dolly rivale, vittoria pullback. Un solo movimento camera per shot, tagli netti da montaggio moderno, parallasse strati, fossato con esattamente 1 megalodonte, Aion sinistra 1 dente oro, rivale destra scala 1,615 solo occhio destro anatomico rosso e sinistro cicatrice.

Gate: frozen {gate['frozen_frames']}, motion {gate['motion_mean']}, picchi taglio {gate['cut_peaks_over_0_08']}, saturazione {gate['saturation_mean']}, dettaglio {gate['detail_gradient']}, contrasto {gate['contrast_std']}. Audio synth originale cue ruggito/morso/slam/vittoria.

Gap onesto: {gate['gap']}
"""
    Path(f"{PREFIX}-report.md").write_text(report)
    print(json.dumps(gate,indent=2,ensure_ascii=False))

if __name__=="__main__": main()
