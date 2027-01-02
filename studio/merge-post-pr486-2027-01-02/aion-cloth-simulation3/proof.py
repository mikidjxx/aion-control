import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from cloth_simulation3 import Cloth

W,H,FRAMES=540,960,36
rng=np.random.default_rng(7)
embers=np.stack([rng.uniform(0,W,160),rng.uniform(0,H,160),rng.uniform(8,34,160)],axis=1)

def bg(t):
    y=np.linspace(0,1,H)[:,None]; x=np.linspace(0,1,W)[None,:]
    img=np.zeros((H,W,3))
    img[...,0]=26+90*(1-y)+40*np.exp(-((x-.5)**2+(y-.78)**2)*6)
    img[...,1]=14+34*(1-y); img[...,2]=58+70*(1-y)
    im=Image.fromarray(np.clip(img,0,255).astype(np.uint8)); d=ImageDraw.Draw(im,'RGBA')
    # luna + aurora
    d.ellipse([408,52,492,136],fill=(245,238,200,255)); d.ellipse([430,70,462,102],fill=(225,214,170,255))
    for k in range(3):
        pts=[(i*18,120+k*26+22*math.sin(i*.7+t*2+k)) for i in range(32)]
        d.line(pts,fill=(60,255,190,70),width=10)
    # vulcani
    for cx,hh,ww in [(70,300,240),(470,340,260),(270,210,300)]:
        d.polygon([(cx-ww//2,760),(cx,760-hh),(cx+ww//2,760)],fill=(38,26,58,255))
        d.polygon([(cx-26,760-hh+52),(cx,760-hh),(cx+26,760-hh+52)],fill=(255,96,20,255))
        for s in range(5):
            d.line([(cx,760-hh+40),(cx-40+s*20,760-hh+150+((s*37)%60))],fill=(255,140,30,200),width=4)
    # piattaforma + fossato turchese + pinna megalodonte (1)
    d.ellipse([-90,700,W+90,900],fill=(16,150,160,255))
    d.ellipse([40,712,W-40,862],fill=(52,44,66,255))
    d.ellipse([40,712,W-40,862],outline=(255,190,60,255),width=5)
    fx=270+150*math.sin(t*1.4)
    d.polygon([(fx,742),(fx+16,706),(fx+34,742)],fill=(30,60,90,255))
    for s in range(9):  # crepe lava
        x0=80+s*48; d.line([(x0,800+((s*29)%40)),(x0+26,820+((s*17)%30)),(x0+52,806+((s*23)%36))],fill=(255,110,25,230),width=3)
    for ex,ey,sp in embers:
        yy=(ey-t*sp*3)%H; d.ellipse([ex,yy,ex+3,yy+3],fill=(255,170,60,200))
    return im

def character(d,cx,base,scale,body,mane,eye_red=False,gold_tooth=False,bob=0):
    # corpo stilizzato: gambe, torso, braccia, testa
    d.line([(cx-24*scale,base),(cx-34*scale,base-110*scale)],fill=body,width=int(30*scale))
    d.line([(cx+24*scale,base),(cx+40*scale,base-110*scale)],fill=body,width=int(30*scale))
    d.rounded_rectangle([cx-52*scale,base-250*scale+bob,cx+52*scale,base-95*scale+bob],radius=int(36*scale),fill=body)
    d.line([(cx-48*scale,base-225*scale+bob),(cx-105*scale,base-150*scale+bob)],fill=body,width=int(26*scale))
    d.line([(cx+48*scale,base-225*scale+bob),(cx+105*scale,base-285*scale+bob)],fill=body,width=int(26*scale))
    if mane:
        for a in range(14):
            ang=a/14*2*math.pi; x2=cx+math.cos(ang)*78*scale; y2=base-320*scale+bob+math.sin(ang)*78*scale
            d.line([(cx,base-320*scale+bob),(x2,y2)],fill=mane,width=int(20*scale))
    d.ellipse([cx-52*scale,base-372*scale+bob,cx+52*scale,base-268*scale+bob],fill=body)
    d.polygon([(cx-40*scale,base-300*scale+bob),(cx+40*scale,base-300*scale+bob),(cx,base-252*scale+bob)],fill=(240,240,235,255))
    d.ellipse([cx-30*scale,base-340*scale+bob,cx-12*scale,base-322*scale+bob],fill=(20,20,30,255))
    ec=(255,40,40,255) if eye_red else (20,20,30,255)
    d.ellipse([cx+12*scale,base-340*scale+bob,cx+30*scale,base-322*scale+bob],fill=ec)
    if gold_tooth: d.rectangle([cx-8*scale,base-292*scale+bob,cx+4*scale,base-272*scale+bob],fill=(255,200,40,255))

def draw_cloth(d,cloth,base_color,stripe):
    g=cloth.grid()
    for r in range(cloth.rows-1):
        for c in range(cloth.cols-1):
            quad=[g[r,c],g[r,c+1],g[r+1,c+1],g[r+1,c]]
            # shading da normale approssimata (z) + pieghe
            nz=(quad[1][2]-quad[0][2])+(quad[3][2]-quad[0][2])
            shade=float(np.clip(0.72+nz*0.012,0.35,1.25))
            col=tuple(int(min(255,v*shade)) for v in base_color)+(255,)
            d.polygon([(float(p[0]),float(p[1])) for p in quad],fill=col)
            if c%4==0: d.line([(float(quad[0][0]),float(quad[0][1])),(float(quad[3][0]),float(quad[3][1]))],fill=stripe,width=2)

def metrics(im):
    a=np.asarray(im.convert('RGB')).astype(float)/255
    mx=a.max(2); mn=a.min(2); sat=np.where(mx>0,(mx-mn)/np.maximum(mx,1e-9),0)
    lum=a.mean(2); grad=np.mean(np.abs(np.diff(lum,axis=0)))+np.mean(np.abs(np.diff(lum,axis=1)))
    return float(sat.mean()),float(grad/2),float(lum.std())

# cloth: mantello oro Aion (sx) + mantello rosso rivale (dx), pin sulle spalle
cape_a=Cloth(16,20,(58,470),(120,210))
cape_r=Cloth(16,20,(386,360),(128,300))
for _ in range(36):  # warmup: niente transitorio iniziale nel gate
    cape_a.step(1/48,wind=(-220,0,60),spheres=[(150,605,0,44)],floor_y=800)
    cape_r.step(1/48,wind=(200,0,50),spheres=[(400,565,0,68)],floor_y=800)
frames=[]; res=[]; stretch=[]
for f in range(FRAMES):
    t=f/12
    gust=math.sin(t*2.6)+0.6*math.sin(t*5.1)
    for sub in range(4):
        cape_a.step(1/48,wind=(-260-180*gust,0,150*math.sin(t*3.4)),anchor_shift=(6*math.sin(t*2),4*math.sin(t*4)),
                    spheres=[(150,605,0,44)],floor_y=800)
        cape_r.step(1/48,wind=(240+170*gust,0,130*math.cos(t*3.0)),anchor_shift=(-5*math.sin(t*1.7),3*math.cos(t*3.6)),
                    spheres=[(400,565,0,68)],floor_y=800)
    r1,s1=cape_a.residual(); r2,s2=cape_r.residual(); res.append((r1+r2)/2); stretch.append(max(s1,s2))
    im=bg(t); d=ImageDraw.Draw(im,'RGBA')
    draw_cloth(d,cape_r,(150,34,52),(255,190,80))
    draw_cloth(d,cape_a,(232,168,32),(120,70,10))
    character(d,150,800,1.0,(70,110,140),(245,180,40),gold_tooth=True,bob=4*math.sin(t*4))
    character(d,400,800,1.615,(52,48,58),None,eye_red=True,bob=3*math.cos(t*3.6))
    # cravatta oro Aion (sopra torso)
    d.polygon([(142,548),(158,548),(154,640),(146,640)],fill=(255,200,40,255))
    frames.append(im)

os.makedirs('frames',exist_ok=True)
for i,im in enumerate(frames): im.save(f'frames/f{i:03d}.png')
# prima: cloth rigido piatto
prima=bg(0); d=ImageDraw.Draw(prima,'RGBA')
d.rectangle([58,470,178,680],fill=(232,168,32,255)); d.rectangle([352,360,492,660],fill=(150,34,52,255))
character(d,150,800,1.0,(70,110,140),(245,180,40),gold_tooth=True)
character(d,400,800,1.615,(52,48,58),None,eye_red=True)
dopo=frames[24]
sheet=Image.new('RGB',(W,H//2))
sheet.paste(prima.resize((W//2,H//2)),(0,0)); sheet.paste(dopo.resize((W//2,H//2)),(W//2,0))
sheet.save('prima-dopo.png')
contact=Image.new('RGB',(W//2*3,H//2*2))
for i,idx in enumerate([0,8,16,24,30,35]):
    contact.paste(frames[idx].resize((W//2,H//2)),((i%3)*W//2,(i//3)*H//2))
contact.save('contact.png')
diffs=[float(np.mean(np.abs(np.asarray(frames[i]).astype(float)-np.asarray(frames[i-1]).astype(float)))) for i in range(1,FRAMES)]
sat,det,con=metrics(dopo); psat,pdet,pcon=metrics(prima)
# spostamento punta mantello (follow-through)
tip=float(np.linalg.norm(cape_a.grid()[-1,8,:2]-np.array([118,680])))
gate={"saturazione_prima":round(psat,4),"saturazione":round(sat,4),"dettaglio_prima":round(pdet,4),
 "dettaglio":round(det,4),"contrasto":round(con,4),"benchmark":{"sat":0.337,"dettaglio":0.0562,"contrasto":0.155},
 "residuo_vincoli_medio":round(float(np.mean(res)),4),"stretch_p99":round(float(np.max(stretch)),3),
 "tip_displacement_px":round(tip,1),"motion":round(float(np.mean(diffs)),3),
 "frozen":int(sum(1 for x in diffs if x<0.05)),"frame_nativi":FRAMES,"fps_nativi":12}
json.dump(gate,open('gate.json','w'),indent=2)
print(gate)
