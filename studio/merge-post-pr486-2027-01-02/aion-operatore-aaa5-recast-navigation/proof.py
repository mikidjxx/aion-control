import json, math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from recast_navigation import build_navmesh, astar, funnel, crowd_step, PILLARS

rng = np.random.default_rng(7)
nav = build_navmesh()
raw, cost = astar(nav, (-10.0, -3.5), (10.0, 6.5))
path = funnel(nav, raw)
path_len = sum(math.hypot(path[i+1][0]-path[i][0], path[i+1][1]-path[i][1]) for i in range(len(path)-1))
straight = round((20**2+10**2)**.5,2)
# straight line crosses a pillar? sample
cross = any(math.hypot(-10+20*t/50-px, -3.5+10*t/50-pz) <= pr for t in range(51) for px,pz,pr in PILLARS)

# crowd: 60 monster audience agents on tribune ring -> opposite seats
NA = 60
ang = np.linspace(0, 2*math.pi, NA, endpoint=False) + rng.normal(0, .02, NA)
pos = np.stack([19.2*np.cos(ang), 19.2*np.sin(ang)], 1)
tgt_ang = ang + 0.5
targets = np.stack([19.2*np.cos(tgt_ang), 19.2*np.sin(tgt_ang)], 1)
vel = np.zeros_like(pos); frames_pos = []; min_dist = 9e9
for f in range(72):
    pos, vel = crowd_step(pos, vel, targets, 1/24, max_speed=3.2)
    # keep crowd on tribune ring band
    r = np.linalg.norm(pos, axis=1, keepdims=True)
    pos = pos/np.maximum(r,1e-6)*np.clip(r, 18.2, 20.4)
    if f % 2 == 0: frames_pos.append(pos.copy())
    d = np.linalg.norm(pos[:,None,:]-pos[None,:,:], axis=2); np.fill_diagonal(d, 9)
    min_dist = min(min_dist, float(d.min()))
reached = float(np.mean(np.linalg.norm(pos-targets, axis=1) < 3.0))

W,H = 360,640
def proj(x,z,y=0.0):
    return (W/2 + x*8.2, 365 + z*5.6 - y*10)
def ellipse(d,cx,cy,rx,ry,fill,outline=None,width=1):
    d.ellipse([cx-rx,cy-ry,cx+rx,cy+ry],fill=fill,outline=outline,width=width)

def fighter(d,x,z,h,body,head,mane=None,red_eye=False,gold=False):
    cx,cy = proj(x,z); s=h*16
    ellipse(d,cx,cy+4,s*.42,s*.13,(10,8,26))                 # contact shadow
    ellipse(d,cx,cy-s*.52,s*.34,s*.52,body)                  # torso
    ellipse(d,cx-s*.36,cy-s*.45,s*.13,s*.34,body)            # arms
    ellipse(d,cx+s*.36,cy-s*.45,s*.13,s*.34,body)
    if mane:
        for a in np.linspace(0,2*math.pi,14,endpoint=False):
            d.polygon([(cx+math.cos(a)*s*.30,cy-s*1.12+math.sin(a)*s*.30),
                       (cx+math.cos(a+.22)*s*.52,cy-s*1.12+math.sin(a+.22)*s*.52),
                       (cx+math.cos(a+.44)*s*.30,cy-s*1.12+math.sin(a+.44)*s*.30)],fill=mane)
    ellipse(d,cx,cy-s*1.12,s*.30,s*.30,head)
    ellipse(d,cx-s*.11,cy-s*1.16,3,4,(20,16,30))
    ellipse(d,cx+s*.11,cy-s*1.16,3,4,(220,30,40) if red_eye else (20,16,30))
    d.arc([cx-s*.13,cy-s*1.08,cx+s*.13,cy-s*.92],15,165,fill=(30,20,26),width=3)
    if gold: d.rectangle([cx+2,cy-s*.99,cx+6,cy-s*.93],fill=(255,196,40))
    d.polygon([(cx-4,cy-s*.78),(cx+4,cy-s*.78),(cx,cy-s*.45)],fill=(255,190,45))  # gold tie

def render(f, dopo=True):
    img = Image.new('RGB',(W,H),(24,16,54)); d = ImageDraw.Draw(img,'RGBA')
    for y in range(0,300,4):  # sky gradient + aurora
        t=y/300; d.rectangle([0,y,W,y+4],fill=(int(24+30*t),int(16+10*t),int(54+40*t)))
    for i in range(90):
        x,y = rng.uniform(0,W),rng.uniform(0,240); d.point((x,y),(230,230,255))
    ellipse(d,300,70,26,26,(245,240,210)); ellipse(d,292,64,22,22,(40,30,80))
    for vx,vs in [(40,120),(320,150),(180,90)]:  # volcanoes
        d.polygon([(vx-vs,330),(vx,330-vs*1.15),(vx+vs,330)],fill=(52,34,66))
        d.polygon([(vx-14,330-vs*1.15+16),(vx,330-vs*1.15),(vx+14,330-vs*1.15+16)],fill=(255,110,30))
    cx,cy = proj(0,0)
    ellipse(d,cx,cy,21*8.2,21*5.6,(66,44,92))                 # tribunes
    ellipse(d,cx,cy,17*8.2,17*5.6,(28,190,200))               # moat
    for i in range(40):                                       # water sparkle
        a=rng.uniform(0,2*math.pi); r=rng.uniform(13.4,16.6)
        x,y=proj(r*math.cos(a),r*math.sin(a)); d.line([x-4,y,x+4,y],fill=(190,250,255),width=2)
    ellipse(d,cx,cy,13*8.2,13*5.6,(74,62,88))                 # platform
    ellipse(d,cx,cy,13*8.2,13*5.6,None,(255,190,45),3)        # gold ring
    for i in range(26):                                       # lava cracks
        a=rng.uniform(0,2*math.pi); r=rng.uniform(2,12)
        x,y=proj(r*math.cos(a),r*math.sin(a)); d.line([x,y,x+rng.uniform(-14,14),y+rng.uniform(-5,5)],fill=(255,120,30),width=2)
    for gx in range(-20,21):  # basalt/tribune tile texture, in-scene detail
        for gz in range(-20,21):
            r=math.hypot(gx,gz)
            if r>20.6 or 13<r<=17: continue
            px,py=proj(gx,gz); sh=((gx*7+gz*13)%5)
            d.rectangle([px-3,py-2,px+3,py+2],fill=[(140,80,180),(100,60,160),(170,90,150),(80,90,200),(200,120,60)][sh])
    if dopo:  # navmesh walkable tint (sampled cells)
        ys,xs = np.where(nav['walk'])
        for y,x in zip(ys[::7],xs[::7]):
            wx,wz = -21+(x+.5)*.5,-21+(y+.5)*.5
            px,py = proj(wx,wz); d.rectangle([px-2,py-1,px+2,py+1],fill=(80,255,190,70))
    # crowd
    cp = frames_pos[min(f,len(frames_pos)-1)] if dopo else frames_pos[0]
    cols=[(255,120,160),(120,220,255),(255,210,90),(170,255,150),(210,160,255)]
    for i,(x,z) in enumerate(cp):
        px,py = proj(x,z,1.6); bob = math.sin(f*.7+i)*1.6 if dopo else 0
        ellipse(d,px,py+bob,4.4,5.6,cols[i%5]); ellipse(d,px,py-6+bob,3,3,cols[(i+2)%5])
    for px_,pz_,pr in PILLARS:
        x,y = proj(px_,pz_); d.rectangle([x-pr*7,y-46,x+pr*7,y],fill=(96,78,110))
        d.rectangle([x-pr*7,y-46,x+pr*7,y-38],fill=(255,170,50))
    # exactly one megalodon fin circling the moat
    a = f*.16 if dopo else .6; fx,fy = proj(15.2*math.cos(a),15.2*math.sin(a))
    d.polygon([(fx-13,fy+3),(fx+2,fy-17),(fx+14,fy+3)],fill=(70,90,120))
    d.arc([fx-20,fy-4,fx+20,fy+9],0,180,fill=(220,255,255),width=2)
    # path
    pts = [proj(x,z) for x,z in (path if dopo else [(-10,-3.5),(10,6.5)])]
    d.line(pts,fill=(60,255,170) if dopo else (255,70,70),width=4)
    for px,py in pts: ellipse(d,px,py,4,4,(255,255,255))
    # runner agent on path
    if dopo:
        total=path_len; dist=(f/35)*total; acc=0; rp=path[-1]
        for i in range(len(path)-1):
            seg=math.hypot(path[i+1][0]-path[i][0],path[i+1][1]-path[i][1])
            if acc+seg>=dist:
                t=(dist-acc)/max(seg,1e-9); rp=(path[i][0]+(path[i+1][0]-path[i][0])*t,
                                                path[i][1]+(path[i+1][1]-path[i][1])*t); break
            acc+=seg
        rx,ry=proj(*rp); ellipse(d,rx,ry-8,7,10,(255,90,200)); ellipse(d,rx,ry-20,5,5,(255,220,190))
    fighter(d,-8.5,2.5,2.6,(28,28,52),(96,150,175),mane=(245,175,45),gold=True)   # Aion left
    fighter(d, 8.5,2.5,4.2,(58,46,52),(120,96,80),red_eye=True)                    # rival right
    d.rectangle([0,560,W,H],fill=(70,26,70))
    for i in range(24):
        x,y=rng.uniform(0,W),rng.uniform(565,635); d.line([x,y,x+rng.uniform(10,40),y],fill=(255,110,25),width=3)
    for i in range(70):  # embers
        x,y=rng.uniform(0,W),rng.uniform(300,H); d.ellipse([x,y,x+2.4,y+2.4],fill=(255,170,60))
    return img

os.makedirs('frames',exist_ok=True)
metrics=[]
for f in range(36):
    im=render(f,True); im.resize((540,960),Image.LANCZOS).save(f'frames/f{f:03d}.png')
    a=np.asarray(im).astype(float)/255
    sat=float((a.max(2)-a.min(2)).mean()); det=float(np.abs(np.gradient(a.mean(2),axis=1)).mean())
    con=float(a.std()); metrics.append((sat,det,con))
prima=render(10,False); dopo=render(20,True)
sheet=Image.new('RGB',(W*2,H)); sheet.paste(prima,(0,0)); sheet.paste(dopo,(W,0))
sheet.save('prima-dopo.png'); dopo.resize((540,960),Image.LANCZOS).save('contact.png')
# audio synth + video
sr=44100; t=np.arange(sr*3)/sr
audio=.25*np.sin(2*np.pi*70*t)*np.exp(-t*1.2)+.12*np.sin(2*np.pi*440*t)*(t>1.4)*np.exp(-(t-1.4)*3)
audio=np.clip(audio,-.9,.9); (audio*32767).astype('<i2').tofile('audio.raw')
subprocess.run(['ffmpeg','-y','-framerate','12','-i','frames/f%03d.png','-f','s16le','-ar','44100','-ac','1',
 '-i','audio.raw','-filter_complex','[0:v]fps=24[v];[1:a]loudnorm=I=-14:TP=-1[a]','-map','[v]','-map','[a]',
 '-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-t','3','proof-3s.mp4'],check=True,capture_output=True)
sat,det,con=[float(np.mean([m[i] for m in metrics])) for i in range(3)]
gate=dict(navmesh_polys=nav['polys'],navmesh_tris=nav['tris'],regions=len(nav['region_sizes']),
 region_sizes=sorted(nav['region_sizes'],reverse=True),contour_edges=nav['contour_edges'],
 path_waypoints_raw=len(raw),path_waypoints_funnel=len(path),path_len_m=round(path_len,2),
 straight_len_m=straight,straight_crosses_pillar=bool(cross),astar_cost_m=round(cost,2),
 crowd_agents=NA,crowd_min_dist_m=round(min_dist,3),crowd_reached_frac=round(reached,3),
 megalodons=1,scale_rival_aion=round(4.2/2.6,3),frames_native=36,fps_native=12,
 saturation=round(sat,4),detail=round(det,4),contrast=round(con,4),
 benchmark=dict(saturation=.337,detail=.0562,contrast=.155),
 gate_nav='PASS' if path_len>straight and min_dist>0.35 else 'FAIL',
 gate_pixel='PASS' if sat>=.30 and det>=.025 and con>=.14 else 'FAIL')
json.dump(gate,open('gate.json','w'),indent=2); print(json.dumps(gate,indent=2))
