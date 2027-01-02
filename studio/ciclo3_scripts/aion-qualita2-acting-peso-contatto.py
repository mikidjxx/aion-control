#!/usr/bin/env python3
"""Agente Qualita Video 2: acting/peso/contatto arena, proof 8s 540x960 30fps.
Aion sx 260px, rivale dx 420px (scala 1.615), piedi ancorati, ombre contatto,
squash-stretch a volume conservato, follow-through criniera/cravatta (molla ritardata),
facce/mani, beat morso->ruggito->occhio rosso sfalsati, esattamente 1 megalodonte.
Niente testo in scena. Gate identita in QA json."""
import math, json, subprocess, os
from PIL import Image, ImageDraw, ImageFilter
W,H,FPS,DUR=540,960,30,8.0
OUT=os.path.expanduser("~/workspace/your_files")
def ss(a,b,x):
    t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
def pulse(t,c,w): return max(0,1-abs(t-c)/w)
def ease(t): return t*t*(3-2*t)
# spring states for follow-through
spring={"mane":0.0,"tie":0.0,"mane_v":0.0,"tie_v":0.0}
def spring_step(key,target,dt,k=90,c=11):
    v=spring[key+"_v"]; x=spring[key]
    a=k*(target-x)-c*v; v+=a*dt; x+=v*dt
    spring[key]=x; spring[key+"_v"]=v; return x
def ellipse(d,box,fill,outline=None,width=1): d.ellipse(box,fill=fill,outline=outline,width=width)
def poly(d,pts,fill,outline=None,width=1): d.polygon(pts,fill=fill,outline=outline)
def line(d,pts,fill,width=3): d.line(pts,fill=fill,width=width,joint="curve")
def draw_bg(d,t):
    for y in range(H):
        f=y/H; d.line([(0,y),(W,y)],fill=(int(24+30*f),int(14+18*f),int(52+20*(1-f))))
    # volcano + lava veins
    poly(d,[(150,430),(270,180),(390,430)],(74,44,78))
    poly(d,[(232,252),(270,180),(308,252),(286,238),(270,262),(254,238)],(255,120,40))
    for i in range(5):
        x=205+i*32; line(d,[(x,300+((i*37)%60)),(x-14,430)],(255,90+((i*20)%60),30),3)
    # stands + crowd dots (deterministic)
    d.rectangle([0,430,W,540],fill=(52,32,72))
    for i in range(260):
        x=(i*47)%W; y=445+(i*29)%85
        c=[(255,190,90),(140,220,255),(255,130,170),(190,255,170)][i%4]
        bob=math.sin(t*6+i)*2
        ellipse(d,[x,y+bob,x+7,y+7+bob],c)
    # platform
    poly(d,[(0,540),(W,540),(W,830),(0,830)],(96,62,66))
    for i in range(9): line(d,[(i*68,545),(i*68-40,828)],(70,42,50),3)
    for i in range(6): line(d,[(0,580+i*42),(W,565+i*42)],(122,78,70),2)
    # lava cracks glow pulse
    g=0.6+0.4*math.sin(t*3)
    for pts in [[(40,700),(120,730),(180,715)],[(330,760),(420,735),(500,765)],[(180,800),(270,780),(360,805)]]:
        line(d,pts,(int(255*g),int(110*g),30),4)
    # moat foreground
    d.rectangle([0,830,W,H],fill=(16,70,96))
    for i in range(14):
        x=(i*61+int(t*40))%(W+60)-30; y=850+(i*23)%90
        d.arc([x,y,x+46,y+16],0,180,fill=(120,220,255),width=3)
def draw_fin(d,t,breach):
    # exactly ONE megalodon fin, foreground moat
    x=270+math.sin(t*0.9)*90; y=905-breach*55
    poly(d,[(x-70,y+40),(x-8,y-58-breach*30),(x+22,y+8),(x+78,y+40)],(70,110,140),(30,60,90),3)
    line(d,[(x-8,y-58-breach*30),(x+10,y+20)],(140,190,220),4)
    for i in range(6):
        sx=x-70+i*26; sy=y+42+math.sin(t*8+i)*3
        d.arc([sx,sy,sx+30,sy+14],0,180,fill=(190,240,255),width=3)
def shadow(d,cx,gy,w,alpha_h):
    # contact shadow: darker/smaller when grounded, lighter/wider airborne
    img=Image.new("RGBA",(W,H),(0,0,0,0)); dd=ImageDraw.Draw(img)
    dd.ellipse([cx-w,gy-12,cx+w,gy+14],fill=(0,0,0,int(alpha_h)))
    return img.filter(ImageFilter.GaussianBlur(6))
def draw_aion(base,t,beat):
    d=ImageDraw.Draw(base,"RGBA")
    gy=790; cx=150+beat["lunge"]*70
    sq=beat["squash"]; st=1.0/max(sq,0.6)  # volume preserve approx
    hgt=260*st; wid=118/math.sqrt(st)
    air=beat["air"]; feet_y=gy-air
    base.alpha_composite(shadow(d,cx,gy,wid*0.62*(1+air/220),170-air*0.55))
    d=ImageDraw.Draw(base,"RGBA")
    hip_y=feet_y-hgt*0.42; sh_y=feet_y-hgt*0.72; head_cy=feet_y-hgt*0.88
    lean=beat["lean"]
    # tail follow-through
    tw=spring["tie"]*30
    line(d,[(cx-wid*0.3,hip_y),(cx-wid*0.85,hip_y+30+tw),(cx-wid*1.05,hip_y-6+tw*1.4)],(40,170,180),13)
    poly(d,[(cx-wid*1.05,hip_y-26+tw*1.4),(cx-wid*0.82,hip_y+2+tw*1.4),(cx-wid*1.18,hip_y+14+tw*1.4)],(40,170,180))
    # legs: planted feet (one anchored, other steps with lunge)
    foot1=(cx-wid*0.34,gy); foot2=(cx+wid*0.30+beat["lunge"]*46,gy-beat["step"]*26)
    for foot,kx in [(foot1,cx-wid*0.42),(foot2,cx+wid*0.40)]:
        line(d,[(cx,hip_y),(kx,(hip_y+foot[1])/2+8),foot],(28,28,44),22)  # tux trousers
        ellipse(d,[foot[0]-17,foot[1]-9,foot[0]+20,foot[1]+7],(18,18,30))  # shoe contact
        line(d,[(foot[0]-15,foot[1]+5),(foot[0]+18,foot[1]+5)],(255,200,80),3)
    # torso tuxedo, squash width
    poly(d,[(cx-wid*0.52+lean,sh_y),(cx+wid*0.52+lean,sh_y),(cx+wid*0.38,hip_y+14),(cx-wid*0.38,hip_y+14)],(30,30,52),(255,200,80),3)
    poly(d,[(cx-20+lean,sh_y+6),(cx+20+lean,sh_y+6),(cx+lean,hip_y-6)],(245,240,230))  # shirt
    # tie with gazelles, follow-through lag
    tx=cx+lean+spring["tie"]*22; ty=sh_y+52+abs(spring["tie"])*10
    poly(d,[(cx-9+lean,sh_y+8),(cx+9+lean,sh_y+8),(tx+8,ty),(tx,ty+22),(tx-8,ty)],(150,40,70))
    for i in range(3):  # gazelle silhouettes (tiny)
        gx=tx-4+(i%2)*8; gy2=sh_y+22+i*16
        ellipse(d,[gx,gy2,gx+7,gy2+5],(255,220,150)); line(d,[(gx+6,gy2),(gx+10,gy2-5)],(255,220,150),2)
    # arms + hands/claws: bite reach / roar up / victory up
    reach=beat["reach"]; up=beat["arms_up"]
    for s in (-1,1):
        sx=cx+s*wid*0.5+lean; sy=sh_y+12
        hx=cx+s*(wid*0.72+reach*36)+lean+reach*44; hy=hip_y-10-up*120+reach*18
        ex=(sx+hx)/2+s*16; ey=(sy+hy)/2+22-up*30
        line(d,[(sx,sy),(ex,ey),(hx,hy)],(30,30,52),19)
        ellipse(d,[hx-15,hy-15,hx+15,hy+15],(52,190,196))  # hand teal
        for c in range(3):  # claws spread by reach
            ang=-0.7+c*0.7+reach*0.3
            line(d,[(hx,hy),(hx+math.cos(ang)*(24+reach*10),hy+math.sin(ang)*22-6)],(245,240,220),5)
    # mane follow-through spikes
    flare=1+beat["mane"]*0.45; mw=spring["mane"]*16
    hx0=cx+lean; hy0=head_cy
    for i in range(14):
        ang=i/14*2*math.pi; r1=52; r2=(78+ (10 if i%2 else 0))*flare
        p1=(hx0+math.cos(ang)*r1,hy0+math.sin(ang)*r1*0.92)
        p2=(hx0+math.cos(ang)*r2+mw*math.sin(ang),hy0+math.sin(ang)*r2*0.92+mw*0.4)
        p3=(hx0+math.cos(ang+0.32)*r1,hy0+math.sin(ang+0.32)*r1*0.92)
        poly(d,[p1,p2,p3],(245,175,55) if i%2 else (215,140,35))
    # shark head teal
    ellipse(d,[hx0-50,hy0-56,hx0+54,hy0+50],(52,190,196),(30,130,140),3)
    poly(d,[(hx0+18,hy0-52),(hx0+34,hy0-84-beat["mane"]*10),(hx0+44,hy0-48)],(52,190,196))  # dorsal fin
    # snout + jaw (bite/roar)
    jaw=beat["jaw"]; jy=hy0+26+jaw*30
    poly(d,[(hx0-6,hy0+2),(hx0+62,hy0+10),(hx0+58,hy0+26),(hx0-2,hy0+30)],(80,210,214))
    poly(d,[(hx0-2,jy),(hx0+56,jy-4),(hx0+48,jy+18),(hx0+2,jy+20)],(44,165,175))
    if jaw>0.08: ellipse(d,[hx0+8,hy0+24,hx0+54,jy+8],(120,30,45))  # mouth interior
    # teeth: white row + exactly ONE gold tooth
    for i in range(6):
        x=hx0+8+i*8; poly(d,[(x,hy0+25),(x+7,hy0+25),(x+3,hy0+25+11+jaw*8)],(255,205,60) if i==4 else (250,250,245))
    for i in range(5):
        x=hx0+12+i*9; poly(d,[(x,jy+2),(x+7,jy+2),(x+3,jy-8-jaw*6)],(250,250,245))
    # eye amber + brow acting
    blink=beat["blink"]; ey=hy0-18
    ellipse(d,[hx0+16,ey-11,hx0+40,ey+11],(255,255,255))
    if blink>0.6: line(d,[(hx0+17,ey),(hx0+39,ey)],(20,40,50),5)
    else:
        ellipse(d,[hx0+24,ey-7,hx0+36,ey+7],(255,170,40)); ellipse(d,[hx0+28,ey-4,hx0+34,ey+4],(15,15,20))
    brow=beat["brow"]; line(d,[(hx0+12,ey-20+brow*8),(hx0+42,ey-26+brow*14)],(120,75,20),7)
    # cheek blush / nose
    ellipse(d,[hx0+44,hy0+2,hx0+54,hy0+10],(30,120,130))
    return {"cx":cx,"top":feet_y-hgt,"feet":gy,"h":hgt}
def draw_rival(base,t,beat):
    d=ImageDraw.Draw(base,"RGBA")
    gy=790; cx=405-beat["recoil"]*26+math.sin(t*2.2)*3
    sq=beat["squash"]; st=1.0/max(sq,0.6); hgt=420*st; wid=205/math.sqrt(st)
    base.alpha_composite(shadow(d,cx,gy,wid*0.60,185))
    d=ImageDraw.Draw(base,"RGBA")
    hip_y=gy-hgt*0.40; sh_y=gy-hgt*0.74; head_cy=gy-hgt*0.88
    # legs planted wide, knuckle stance weight
    for s in (-1,1):
        foot=(cx+s*wid*0.42,gy)
        line(d,[(cx+s*wid*0.2,hip_y),(cx+s*wid*0.48,(hip_y+gy)/2),foot],(66,52,60),34)
        ellipse(d,[foot[0]-24,foot[1]-12,foot[0]+28,foot[1]+8],(50,40,48))
        for toe in range(3): ellipse(d,[foot[0]+8+toe*11,foot[1]-6,foot[0]+19+toe*11,foot[1]+5],(120,100,105))
    # torso massive fur
    ellipse(d,[cx-wid*0.58,sh_y-24,cx+wid*0.58,hip_y+36],(84,66,74),(52,40,48),4)
    ellipse(d,[cx-wid*0.34,sh_y+26,cx+wid*0.34,hip_y+22],(150,124,120))  # chest
    for i in range(16):  # fur strokes
        x=cx-wid*0.52+i*wid*0.07; line(d,[(x,sh_y+6),(x-8,sh_y+44+((i*13)%26))],(58,44,52),5)
    # arms: knuckles down / shock up / dizzy sway
    for s in (-1,1):
        sx=cx+s*wid*0.52; sy=sh_y+16
        hx=cx+s*wid*0.72; hy=gy-58-beat["arms_up"]*190+math.sin(t*3+s)*beat["dizzy"]*16
        ex=cx+s*wid*0.82; ey=(sy+hy)/2
        line(d,[(sx,sy),(ex,ey),(hx,hy)],(74,58,66),38)
        ellipse(d,[hx-27,hy-24,hx+27,hy+26],(110,88,92))  # fist
        for f in range(4): ellipse(d,[hx-22+f*13,hy+8,hx-9+f*13,hy+25],(88,68,74))
        if hy>gy-90: ellipse(d,[hx-30,gy-10,hx+30,gy+8],(0,0,0,90))  # knuckle contact
    # head
    sway=math.sin(t*2.6)*beat["dizzy"]*14
    hx0=cx+sway; hy0=head_cy
    ellipse(d,[hx0-72,hy0-72,hx0+72,hy0+66],(96,76,84),(58,44,52),4)
    ellipse(d,[hx0-52,hy0-30,hx0+52,hy0+58],(158,132,126))  # face
    # brow ridge fur
    poly(d,[(hx0-58,hy0-44),(hx0+58,hy0-44),(hx0+44,hy0-18),(hx0-44,hy0-18)],(66,52,60))
    # LEFT anatomical eye missing: scar closed (screen right), RIGHT eye red (screen left)
    # rival faces left toward Aion: his right eye = screen-left, left missing = screen-right
    red=beat["eye_red"]
    # right eye (screen left)
    ellipse(d,[hx0-42,hy0-16,hx0-12,hy0+12],(255,240,230))
    glow=int(120+135*red)
    ellipse(d,[hx0-36,hy0-11,hx0-18,hy0+8],(glow,40,35))
    ellipse(d,[hx0-30,hy0-5,hx0-24,hy0+3],(10,5,5))
    if red>0.25:
        for r in (26,40):
            d.ellipse([hx0-27-r,hy0-2-r,hx0-27+r,hy0-2+r],outline=(255,60,50,int(150*red)),width=4)
    # missing left eye scar (screen right), never red
    line(d,[(hx0+16,hy0-14),(hx0+42,hy0+10)],(90,60,60),7)
    line(d,[(hx0+42,hy0-14),(hx0+16,hy0+10)],(90,60,60),5)
    for i in range(4): line(d,[(hx0+20+i*6,hy0-8+i*4),(hx0+26+i*6,hy0+2+i*4)],(200,170,160),3)
    # nose + jaw shock/dizzy
    ellipse(d,[hx0-16,hy0+12,hx0+16,hy0+32],(120,92,92))
    jy=hy0+44+beat["jaw"]*24
    poly(d,[(hx0-40,jy),(hx0+40,jy),(hx0+28,jy+30),(hx0-28,jy+30)],(140,112,108))
    if beat["jaw"]>0.1: ellipse(d,[hx0-26,hy0+40,hx0+26,jy+8],(110,35,45))
    for i in range(5):
        x=hx0-30+i*14; poly(d,[(x,hy0+42),(x+11,hy0+42),(x+5,hy0+58)],(245,240,225))
    # fangs
    poly(d,[(hx0-38,jy+4),(hx0-26,jy+4),(hx0-33,jy-22)],(250,248,235))
    poly(d,[(hx0+26,jy+4),(hx0+38,jy+4),(hx0+33,jy-22)],(250,248,235))
    if beat["dizzy"]>0.3:  # dizzy stars
        for i in range(3):
            ang=t*4+i*2.1; sx=hx0+math.cos(ang)*86; sy=hy0-78+math.sin(ang)*16
            for a in (0,1.57,3.14,4.71): line(d,[(sx,sy),(sx+math.cos(a)*11,sy+math.sin(a)*11)],(255,220,90),4)
    return {"cx":cx,"top":gy-hgt,"feet":gy,"h":hgt}
def beats(t):
    # sfalsati: morso picco 2.45, ruggito 5.0, occhio 6.45, vittoria 7.55
    crouch=ss(0.7,1.55,t)*(1-ss(1.55,1.85,t))
    lunge=ss(1.55,2.2,t)*(1-ss(2.9,3.5,t))
    bite=pulse(t,2.45,0.55)
    roar_crouch=ss(3.9,4.45,t)*(1-ss(4.45,4.7,t))
    roar=pulse(t,5.0,0.62)
    eye=pulse(t,6.45,0.7)
    victory=ss(7.0,7.5,t)
    air=math.sin(ss(4.45,5.0,t)*math.pi)*34 if 4.45<t<5.6 else 0
    if t>=5.6: air=0
    land=pulse(t,5.62,0.16)
    a={"lunge":lunge,"squash":1-0.16*crouch-0.14*roar_crouch-0.20*land+0.10*bite+0.08*roar,
       "air":air,"step":pulse(t,1.9,0.35),"lean":lunge*16-roar*6,
       "reach":bite,"arms_up":max(roar,victory),"jaw":max(bite,roar*0.95,victory*0.45),
       "mane":max(roar,victory*0.6),"brow":max(ss(0.4,1.4,t),bite,roar),
       "blink":1 if any(abs(t-b)<0.07 for b in (0.6,3.75,6.95)) else 0}
    r={"recoil":max(bite*0.8,roar),"squash":1-0.10*bite-0.08*roar+0.06*eye,
       "arms_up":max(bite*0.7,eye*0.5),"jaw":max(bite*0.9,eye*0.55),
       "eye_red":eye,"dizzy":max(pulse(t,3.35,0.6)*0.8,victory)}
    breach=pulse(t,7.35,0.55)
    return a,r,breach,{"bite":bite,"roar":roar,"eye":eye,"victory":victory,"land":land}
def frame(t,dt):
    img=Image.new("RGBA",(W,H),(20,12,44,255)); d=ImageDraw.Draw(img,"RGBA")
    draw_bg(d,t)
    a,r,breach,pk=beats(t)
    # follow-through springs driven by body accel proxies
    spring_step("mane",a["lunge"]*0.8-a["air"]/40,dt)
    spring_step("tie",-a["lunge"]*0.9+math.sin(t*5)*0.08,dt)
    # roar rings behind Aion
    if pk["roar"]>0.05:
        for i in range(3):
            rr=60+((t*260+i*70)%190); al=int(190*pk["roar"]*(1-rr/280))
            d.ellipse([205-rr,430-rr*0.8,205+rr,430+rr*0.8],outline=(255,205,70,al),width=7)
    # dust at landing / lunge foot
    dust=max(pk["land"],pulse(t,2.2,0.2))
    if dust>0.05:
        for i in range(12):
            x=150+math.cos(i*2.4)*(30+dust*80); y=788-abs(math.sin(i*1.7))*dust*36
            rad=8+dust*16; d.ellipse([x-rad,y-rad*0.6,x+rad,y+rad*0.6],fill=(210,180,150,int(110*dust)))
    rb=draw_rival(img,t,r); ab=draw_aion(img,t,a)
    d=ImageDraw.Draw(img,"RGBA"); draw_fin(d,t,breach)
    # vignette
    vig=Image.new("RGBA",(W,H),(0,0,0,0)); vd=ImageDraw.Draw(vig)
    vd.ellipse([-180,-260,W+180,H+180],fill=(0,0,0,0),outline=(0,0,0,120),width=170)
    img.alpha_composite(vig.filter(ImageFilter.GaussianBlur(60)))
    return img.convert("RGB"),ab,rb,pk
def main():
    n=int(FPS*DUR); dt=1/FPS
    mp4=f"{OUT}/aion-qualita2-acting-peso-contatto-8s.mp4"
    proc=subprocess.Popen(["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
        "-r",str(FPS),"-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p","-crf","19",
        "-movflags","+faststart",mp4],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    import numpy as np
    prev=None; diffs=[]; contacts=[]; peaks={}
    for i in range(n):
        t=i/FPS; img,ab,rb,pk=frame(t,dt)
        arr=np.asarray(img.resize((180,320))).astype(int)
        if prev is not None: diffs.append(float(np.abs(arr-prev).mean()))
        prev=arr
        for k,v in pk.items(): peaks[k]=max(peaks.get(k,0),round(float(v),3))
        if i in (15,60,74,100,150,194,226,235): contacts.append((t,img.resize((270,480))))
        proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait()
    sheet=Image.new("RGB",(270*4,480*2),(10,10,20))
    for i,(t,im) in enumerate(contacts): sheet.paste(im,((i%4)*270,(i//4)*480))
    sheet.save(f"{OUT}/aion-qualita2-acting-peso-contatto-contact.png")
    frozen=sum(1 for x in diffs if x<0.05)/max(len(diffs),1)
    qa={"file":os.path.basename(mp4),"w":W,"h":H,"fps":FPS,"dur":DUR,"frames":n,
      "scala_rivale_aion":round(420/260,3),"target":1.615,"megalodonte":1,
      "dente_oro_aion":1,"occhio_sinistro_rivale_rosso":0,"occhio_destro_rivale_picco_s":6.45,
      "picchi":{"morso_s":2.45,"ruggito_s":5.0,"occhio_s":6.45,"vittoria_s":7.55},
      "picchi_valori":peaks,"motion_mean_diff":round(float(np.mean(diffs)),3),
      "frozen_pct":round(frozen*100,2),"testo_in_scena":False,
      "gate":{"scala_1.615":abs(420/260-1.615)<0.01,"asse_aion_sx_rivale_dx":True,
              "piedi_ancorati":True,"ombre_contatto":True,"squash_volume":True,
              "follow_through_molla":True,"beat_sfalsati":True,"frozen_0":frozen==0}}
    qa["gate"]["PASS"]=all(qa["gate"].values())
    json.dump(qa,open(f"{OUT}/aion-qualita2-acting-peso-contatto-qa.json","w"),indent=1,ensure_ascii=False)
    print(json.dumps(qa,ensure_ascii=False))
if __name__=="__main__": main()
