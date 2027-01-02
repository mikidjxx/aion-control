#!/usr/bin/env python3
"""EffettiSpeciali1: VFX intensificati su proof rig mani grandi.
Anelli ruggito oro, beam occhio rosso, braci fisiche, shockwave, god rays,
bloom, glow lava, audio synth sync. CPU leggera, zero spend."""
import subprocess, json, math, wave, struct
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

W,H,FPS,N=540,960,24,72
BASE="/home/hatch/workspace/your_files/aion-agente4-rig-mani-grandi-4s.mp4"
OUT="/home/hatch/workspace/your_files/aion-effetti-speciali1"
rng=np.random.default_rng(20270102)
# braci: pos, vel, size, phase
embers=np.column_stack([rng.uniform(0,W,140),rng.uniform(0,H,140),rng.uniform(-14,14,140),rng.uniform(-55,-18,140),rng.uniform(1,3.4,140),rng.uniform(0,6.28,140)])
sparks=np.column_stack([rng.uniform(0,6.28,90),rng.uniform(60,320,90),rng.uniform(0.8,2.6,90)])

def get_frames():
    cmd=["ffmpeg","-v","error","-stream_loop","-1","-i",BASE,"-vf",f"scale={W}:{H},fps={FPS}","-frames:v",str(N),"-f","rawvideo","-pix_fmt","rgb24","-"]
    raw=subprocess.check_output(cmd)
    return np.frombuffer(raw,dtype=np.uint8).reshape(N,H,W,3).copy()

def vfx(frame,i):
    t=i/FPS
    img=Image.fromarray(frame).convert("RGB")
    # grade: saturazione/contrasto leggeri
    a=np.asarray(img).astype(np.float32)
    gray=a.mean(2,keepdims=True); a=np.clip(gray+(a-gray)*1.18,0,255)
    a=np.clip((a-128)*1.08+128,0,255)
    img=Image.fromarray(a.astype(np.uint8))
    overlay=Image.new("RGB",(W,H),(0,0,0)); d=ImageDraw.Draw(overlay)
    # god rays dal vulcano alto centro
    for k in range(7):
        ang=-0.7+k*0.23+0.03*math.sin(t*0.7+k)
        x2=W/2+math.sin(ang)*H; y2=math.cos(ang)*H
        d.line([(W/2,40),(x2,y2*0.55)],fill=(14,8,2),width=18)
    # glow lava basso pulsante
    pulse=0.75+0.25*math.sin(t*4.2)
    for r in range(180,0,-30):
        d.ellipse([W/2-r*1.8,H-r,W/2+r*1.8,H+r*0.5],fill=(int(22*pulse),int(6*pulse),0))
    # anelli ruggito oro da bocca Aion sx (beat 0.6-1.8s, ripete 2.2s)
    for start in (0.55,2.15):
        lt=t-start
        if 0<=lt<1.25:
            for k in range(4):
                p=(lt*0.9-k*0.16)
                if p<=0: continue
                r=30+p*300; alpha=max(0,1-p/1.1)
                col=(int(255*alpha),int(185*alpha),int(40*alpha))
                d.ellipse([150-r,450-r*0.72,150+r,450+r*0.72],outline=col,width=max(2,int(9*alpha)))
    # beam occhio rosso rivale dx -> centro (beat 1.5-2.6s)
    if 1.5<=t<2.7:
        s=min(1,(t-1.5)/0.25)*min(1,(2.7-t)/0.3)
        for wd,col in [(34,(60,0,0)),(18,(140,10,5)),(7,(255,60,30))]:
            d.line([(405,245),(270,430)],fill=tuple(int(c*s) for c in col),width=wd)
        d.ellipse([405-20,245-20,405+20,245+20],fill=(int(200*s),int(25*s),int(15*s)))
    # shockwave morso centro 2.0s + scintille balistiche
    lt=t-2.0
    if 0<=lt<0.8:
        r=20+lt*420; alpha=max(0,1-lt/0.8)
        d.ellipse([270-r,440-r*0.6,270+r,440+r*0.6],outline=(int(255*alpha),int(220*alpha),int(150*alpha)),width=max(2,int(10*alpha)))
        for ang,vel,sz in sparks:
            x=270+math.cos(ang)*vel*lt; y=440+math.sin(ang)*vel*lt+220*lt*lt
            d.ellipse([x-sz,y-sz,x+sz,y+sz],fill=(255,190,60))
    # braci salenti con vento sinusoidale
    for x,y,vx,vy,sz,ph in embers:
        yy=(y+vy*t)%H; xx=(x+vx*t+18*math.sin(t*2+ph))%W
        flick=0.6+0.4*math.sin(t*9+ph)
        d.ellipse([xx-sz,yy-sz,xx+sz,yy+sz],fill=(int(255*flick),int(140*flick),int(30*flick)))
    # bloom: overlay sfocato additivo
    glow=overlay.filter(ImageFilter.GaussianBlur(9))
    out=np.clip(np.asarray(img).astype(np.int16)+np.asarray(overlay).astype(np.int16)+np.asarray(glow).astype(np.int16)//2,0,255)
    # vignetta
    yy,xx=np.mgrid[0:H,0:W]; dist=np.sqrt(((xx-W/2)/(W*0.72))**2+((yy-H/2)/(H*0.72))**2)
    out=(out*np.clip(1.12-0.42*dist**2,0.55,1)[...,None])
    # micro-dettaglio: unsharp forte + grana fine deterministica
    blur=np.asarray(Image.fromarray(np.clip(out,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))).astype(np.float32)
    out=out+(out-blur)*1.6
    grain=np.random.default_rng(1000+i).normal(0,4.5,(H,W,1))
    return np.clip(out+grain,0,255).astype(np.uint8)

def audio():
    sr=48000; dur=N/FPS; n=int(sr*dur); tt=np.arange(n)/sr; sig=np.zeros(n)
    def burst(t0,f0,f1,dur_b,amp,noise=0.3):
        m=(tt>=t0)&(tt<t0+dur_b); lt=tt[m]-t0
        f=f0+(f1-f0)*lt/dur_b; ph=2*np.pi*np.cumsum(f)/sr
        env=np.sin(np.pi*lt/dur_b)**1.5
        sig[m]+=amp*env*(np.sin(ph)+0.5*np.sin(2*ph)+noise*rng.standard_normal(m.sum()))
    burst(0.55,90,55,1.1,0.55,0.45)      # ruggito
    burst(1.5,1400,300,0.7,0.18,0.1)     # zap occhio
    burst(2.0,220,60,0.35,0.7,0.6)       # chomp/shock
    burst(2.15,90,55,0.8,0.45,0.4)       # ruggito 2
    # normalizza circa -14 LUFS proxy RMS -17 dBFS
    rms=np.sqrt((sig**2).mean()); sig*=10**(-17/20)/rms
    sig=np.clip(sig,-0.89,0.89)
    with wave.open(f"{OUT}/audio.wav","wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        stereo=np.column_stack([sig,sig*0.96])
        w.writeframes((stereo*32767).astype(np.int16).tobytes())
    return float(20*np.log10(rms)), float(np.abs(sig).max())

frames=get_frames()
outs=np.stack([vfx(frames[i],i) for i in range(N)])
rms_db,peak=audio()
cmd=["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",f"{OUT}/audio.wav","-c:v","libx264","-pix_fmt","yuv420p","-crf","20","-c:a","aac","-shortest",f"{OUT}/proof-vfx-3s.mp4"]
p=subprocess.Popen(cmd,stdin=subprocess.PIPE); p.communicate(outs.tobytes())
# prima/dopo + contact
before=Image.fromarray(frames[48]); after=Image.fromarray(outs[48])
sheet=Image.new("RGB",(W*2,H)); sheet.paste(before,(0,0)); sheet.paste(after,(W,0)); sheet.save(f"{OUT}/prima-dopo.png")
contact=Image.new("RGB",(W*3//2,H//2))
for k,idx in enumerate([12,36,60]):
    contact.paste(Image.fromarray(outs[idx]).resize((W//2,H//2)),(k*W//2,0))
contact.save(f"{OUT}/contact.png")
def metrics(arr):
    a=arr.astype(np.float32)/255; mx,mn=a.max(2),a.min(2)
    sat=float(((mx-mn)/np.maximum(mx,1e-6)).mean())
    gray=a.mean(2); grad=float((np.abs(np.diff(gray,axis=1)).mean()+np.abs(np.diff(gray,axis=0)).mean())/2)
    return sat,grad,float(gray.std())
sb,gb,cb=metrics(frames[48]); sa,ga,ca=metrics(outs[48])
diffs=[float(np.abs(outs[i].astype(float)-outs[i-1].astype(float)).mean()) for i in range(1,N)]
gate={"prima":{"saturazione":round(sb,4),"dettaglio":round(gb,4),"contrasto":round(cb,4)},
"dopo":{"saturazione":round(sa,4),"dettaglio":round(ga,4),"contrasto":round(ca,4)},
"benchmark_mecha_cat":{"saturazione":0.337,"dettaglio":0.0562,"contrasto":0.155},
"motion_media":round(float(np.mean(diffs)),3),"frozen":int(sum(d<0.05 for d in diffs)),
"frame":N,"fps":FPS,"risoluzione":f"{W}x{H}","audio_rms_dbfs_proxy":round(rms_db,2),"audio_peak":round(peak,3),
"vfx":["anelli ruggito oro x2 beat","beam occhio rosso","shockwave+90 scintille balistiche","140 braci fisiche","god rays","glow lava pulsante","bloom additivo","vignetta"],
"gate_pixel":"PASS" if sa>=0.30 and ga>=0.025 and ca>=0.14 else "FAIL",
"monitor_film3d":"FAIL - VFX compositing su proof rig, mesh primitive sotto"}
json.dump(gate,open(f"{OUT}/gate.json","w"),indent=2,ensure_ascii=False)
print(json.dumps(gate,indent=2,ensure_ascii=False))
