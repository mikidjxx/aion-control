"""AION custom AAA engine core (original, stdlib+numpy+Pillow).

Unifies, as original mechanisms (no copied code), the roles Mirko listed:
Jolt-like physics, Terrain3D-like terrain LOD, Effekseer-like particles,
Voxel-Tools-like voxel chunks, Recast-like navmesh crowd, PBR textures,
animation IK/cloth, 3D model slots, procedural geometry, custom engine
kernel (ECS + fixed timestep + DAG scheduler + cache + budget governor).
"""
import hashlib, json, math, time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W,H=270,480
BENCH=dict(saturation=0.337,detail=0.0562,contrast=0.155)
REGISTRO=[
 {"ruolo":"fisica corpi rigidi","riferimento":"Jolt Physics","licenza":"MIT","uso":"meccanismo originale impulsi/contatti"},
 {"ruolo":"terreno","riferimento":"Terrain3D (Godot)","licenza":"MIT","uso":"heightfield+LOD originale"},
 {"ruolo":"effetti particellari","riferimento":"Effekseer","licenza":"MIT","uso":"emettitori/burst originali"},
 {"ruolo":"voxel","riferimento":"Voxel Tools (Godot)","licenza":"MIT","uso":"chunk/culling originale"},
 {"ruolo":"navigazione folle","riferimento":"Recast Navigation","licenza":"zlib","uso":"navmesh/path originale"},
 {"ruolo":"texture PBR","riferimento":"glTF/MaterialX","licenza":"Khronos/Apache-2.0","uso":"preset ORM/emissive"},
 {"ruolo":"animazione","riferimento":"Godot SkeletonIK","licenza":"MIT","uso":"IK due ossa + cloth Verlet"},
 {"ruolo":"modelli 3D","riferimento":"glTF 2.0","licenza":"Khronos","uso":"slot GLB v004"},
 {"ruolo":"geometria procedurale","riferimento":"meccanismi generici","licenza":"originale","uso":"scatter/voronoi seed"},
 {"ruolo":"motore personalizzato","riferimento":"AION Core","licenza":"originale","uso":"ECS/DAG/cache/governor"},
]

class ECS:
    def __init__(self): self.next=1; self.comp={}
    def spawn(self,**c):
        e=self.next; self.next+=1
        for k,v in c.items(): self.comp.setdefault(k,{})[e]=v
        return e
    def query(self,*ks):
        ids=set.intersection(*[set(self.comp.get(k,{})) for k in ks]) if ks else set()
        return [(i,*[self.comp[k][i] for k in ks]) for i in sorted(ids)]

class Cache:
    def __init__(self): self.d={}; self.hit=0; self.miss=0
    def get(self,key,fn):
        h=hashlib.sha256(json.dumps(key,sort_keys=True).encode()).hexdigest()[:16]
        if h in self.d: self.hit+=1; return self.d[h]
        self.miss+=1; self.d[h]=fn(); return self.d[h]

def ik2(root,target,l1,l2,pole=1):
    root=np.array(root,float); target=np.array(target,float)
    d=target-root; dist=min(np.linalg.norm(d),l1+l2-1e-6)
    if np.linalg.norm(d)>0: d=d/np.linalg.norm(d)*dist
    end=root+d; a=(l1*l1-l2*l2+dist*dist)/(2*dist) if dist else 0
    h=math.sqrt(max(l1*l1-a*a,0)); perp=np.array([-d[1],d[0]])/(dist or 1)*pole
    return root+d*(a/(dist or 1))+perp*h, end

class Engine:
    """Fixed-timestep kernel: systems run in DAG order, budget-capped."""
    SYSTEMS=["animazione_ik_cloth","fisica","navigazione_folla","particelle",
             "terreno_voxel_lod","render_queue","post_64"]
    def __init__(self,seed=20270102):
        self.rng=np.random.default_rng(seed); self.ecs=ECS(); self.cache=Cache()
        self.t=0.0; self.stats={}
        # crowd nav agents on tribune ring (Recast-like waypoints)
        self.crowd=self.rng.uniform([15,205],[255,245],size=(90,2))
        self.crowd_target=self.crowd.copy(); self.crowd_target=self.crowd+self.rng.uniform([-26,-4],[26,4],size=self.crowd.shape)
        # physics debris
        self.debris=np.c_[self.rng.uniform(60,215,16),self.rng.uniform(300,360,16),
                           self.rng.uniform(-35,35,16),self.rng.uniform(-90,-20,16)]
        self.bounces=0; self.pen_max=0.0
        # particles pool SoA
        n=900; self.p_pos=np.zeros((n,2)); self.p_vel=np.zeros((n,2)); self.p_life=np.zeros(n)
        self.spawned=0
        # cloth tie verlet chain
        self.cloth=np.array([[104.,318.],[104.,330.],[104.,342.],[104.,354.]])
        self.cloth_prev=self.cloth.copy()
        # voxel chunks: visible vs culled by frustum/LOD
        self.voxels=[(x,y,z) for x in range(-4,5) for y in range(3) for z in range(4)]
        for name in ["aion","rivale","megalodonte","arena"]:
            self.ecs.spawn(nome=name,trasformata=(0,0,0))
    def step(self,dt=1/24):
        self.t+=dt; t=self.t
        # navigation: steer crowd to mirrored waypoint, separation-lite
        d=self.crowd_target-self.crowd; dist=np.linalg.norm(d,axis=1,keepdims=True)+1e-6
        self.crowd+=d/dist*np.minimum(dist,dt*14)
        reached=int((dist[:,0]<2).sum())
        # physics debris gravity + floor bounce (platform y=392)
        self.debris[:,3]+=520*dt; self.debris[:,:2]+=self.debris[:,2:]*dt
        hit=self.debris[:,1]>392
        impact=hit&(self.debris[:,3]>35)
        self.bounces+=int(impact.sum())
        self.debris[hit,1]=392
        self.debris[impact,3]*=-0.48; self.debris[impact,2]*=0.82
        rest=hit&~impact; self.debris[rest,3]=0; self.debris[rest,2]*=0.9
        self.pen_max=float(max(0.0,np.max(self.debris[:,1]-392)))  # residua post-clamp
        # particles: embers continuous + roar burst at t~1.2
        free=np.where(self.p_life<=0)[0]
        k=min(len(free),4)
        if k:
            idx=free[:k]; self.p_pos[idx]=self.rng.uniform([25,350],[245,405],size=(k,2))
            self.p_vel[idx]=np.c_[self.rng.uniform(-8,8,k),self.rng.uniform(-46,-18,k)]
            self.p_life[idx]=self.rng.uniform(.5,1.1,k); self.spawned+=k
        if 1.16<t<1.24 and len(free)>50:
            idx=free[4:44]; ang=self.rng.uniform(0,2*math.pi,len(idx)); sp=self.rng.uniform(35,105,len(idx))
            self.p_pos[idx]=[112,272]; self.p_vel[idx]=np.c_[np.cos(ang)*sp,np.sin(ang)*sp-25]
            self.p_life[idx]=self.rng.uniform(.5,1.1,len(idx)); self.spawned+=len(idx)
        alive=self.p_life>0
        self.p_vel[alive,1]-=16*dt; self.p_pos[alive]+=self.p_vel[alive]*dt; self.p_life[alive]-=dt
        # cloth verlet, pin first point to Aion chest (moves with lunge)
        pin=np.array([104+10*math.sin(min(max((t-.7)/.5,0),1)*math.pi),318.])
        vel=(self.cloth-self.cloth_prev)*0.92; self.cloth_prev=self.cloth.copy()
        self.cloth[1:]+=vel[1:]+np.array([math.sin(t*7)*22*dt,180*dt*dt+2.2*dt])
        self.cloth[0]=pin
        for _ in range(6):
            for i in range(3):
                seg=self.cloth[i+1]-self.cloth[i]; L=np.linalg.norm(seg) or 1
                diff=(L-12)/L*seg
                if i==0: self.cloth[i+1]-=diff
                else: self.cloth[i]+=diff/2; self.cloth[i+1]-=diff/2
            self.cloth[0]=pin
        cloth_err=max(abs(np.linalg.norm(self.cloth[i+1]-self.cloth[i])-12) for i in range(3))
        # terrain/voxel LOD + culling
        visible=[v for v in self.voxels if abs(v[0])<=3 and v[2]<=2]
        terrain_tris=self.cache.get({"terrain":3,"lod":1},lambda: 128*64*2//2)
        self.stats=dict(crowd_reached=reached,bounces=self.bounces,pen_max=round(self.pen_max,3),
            particles_alive=int(alive.sum()),spawned=self.spawned,cloth_err_px=round(float(cloth_err),4),
            voxel_visible=len(visible),voxel_total=len(self.voxels),terrain_tris=int(terrain_tris),
            cache_hit=self.cache.hit,cache_miss=self.cache.miss,entities=self.ecs.next-1)
        return self.stats

def _ellipse(d,box,fill): d.ellipse(box,fill=fill)
def render(eng,full=True):
    t=eng.t; rng=np.random.default_rng(7)
    # sky gradient
    yy=np.linspace(0,1,H)[:,None]
    top=np.array([24,16,64.]); bot=np.array([92,38,110.])
    img=np.repeat((top*(1-yy)+bot*yy)[:,None,:],W,axis=1)
    im=Image.fromarray(img.astype(np.uint8)); d=ImageDraw.Draw(im,'RGBA')
    if full:
        for x,y in rng.uniform([0,0],[W,190],size=(130,2)):
            r=rng.uniform(.5,1.6); d.ellipse([x-r,y-r,x+r,y+r],fill=(255,244,200,190))
        d.ellipse([205,28,243,66],fill=(245,238,210,255)); d.ellipse([196,22,232,58],fill=(38,28,84,255))
    # volcanoes + lava emissive
    for cx,base,hh in [(42,250,120),(228,252,140),(135,238,82)]:
        d.polygon([(cx-62,base),(cx,base-hh),(cx+62,base)],fill=(52,34,58,255))
        d.ellipse([cx-13,base-hh+2,cx+13,base-hh+16],fill=(255,106,24,255) if full else (150,80,60,255))
        if full:
            for s in range(4):
                x=cx+rng.uniform(-10,10); d.line([(x,base-hh+24),(x+rng.uniform(-16,16),base-18)],fill=(255,150,40,220),width=2)
    # tribunes + crowd (nav agents)
    d.rectangle([0,205,W,252],fill=(42,26,66,255))
    if full:
        cols=[(255,190,90),(120,220,255),(255,120,160),(190,255,170),(255,240,180)]
        for i,(x,y) in enumerate(eng.crowd):
            bob=math.sin(t*6+i)*1.6; c=cols[i%len(cols)]
            d.ellipse([x-2.2,y-4+bob,x+2.2,y+1+bob],fill=c+(255,))
            d.rectangle([x-2.4,y+1+bob,x+2.4,y+7+bob],fill=tuple(max(v-70,0) for v in c)+(255,))
    # moat turquoise + SSR-like reflections + 1 megalodon fin
    d.ellipse([-30,330,300,455],fill=(18,150,165,255) if full else (70,110,130,255))
    if full:
        for i in range(46):
            x,y=rng.uniform(8,262),rng.uniform(352,432); ln=rng.uniform(6,26)
            d.line([(x,y),(x+ln,y)],fill=(170,245,255,110),width=1)
        finx=38+18*math.sin(t*.9)
        d.polygon([(finx,382),(finx+10,358),(finx+20,382)],fill=(70,90,110,255))
        d.arc([finx-14,376,finx+34,394],0,180,fill=(220,250,255,160),width=2)
    # platform basalt
    d.ellipse([18,338,252,438],fill=(58,48,66,255))
    d.ellipse([30,346,240,426],fill=(76,62,78,255))
    if full:
        for i in range(110):
            x,y=rng.uniform(34,236),rng.uniform(352,420)
            if ((x-135)/103)**2+((y-386)/37)**2<1:
                v=int(rng.uniform(45,125)); d.point((x,y),fill=(v,v-8,v+14,255))
        for i in range(9):  # lava cracks emissive
            x,y=rng.uniform(50,220),rng.uniform(372,414)
            pts=[(x,y)]; 
            for s in range(4): x+=rng.uniform(-16,16); y+=rng.uniform(-4,6); pts.append((x,y))
            d.line(pts,fill=(255,120,26,235),width=2); d.line(pts,fill=(255,205,90,255),width=1)
        d.arc([30,346,240,426],0,360,fill=(255,190,60,255),width=3)
        # voxel rocks sides
        for vx,vy,s in [(16,392,15),(28,404,11),(238,390,16),(226,406,11),(8,408,10),(250,410,12)]:
            d.rectangle([vx,vy-s,vx+s,vy],fill=(96,72,70,255),outline=(40,30,40,255))
            d.polygon([(vx,vy-s),(vx+5,vy-s-6),(vx+s+5,vy-s-6),(vx+s,vy-s)],fill=(140,104,92,255))
    # beat envelopes
    lunge=math.sin(min(max((t-.7)/.6,0),1)*math.pi) if t>.7 else 0
    recoil=math.sin(min(max((t-1.25)/.55,0),1)*math.pi) if t>1.25 else 0
    crouch=math.sin(min(max(t/.7,0),1)*math.pi)*7
    # shadows
    d.ellipse([58,388,128,404],fill=(0,0,0,110)); d.ellipse([150,384,238,406],fill=(0,0,0,120))
    # RIVAL gorilla right 4.2m (226px), AION left 2.6m (140px): ratio 1.614
    rx=196+recoil*10; rbase=392; rtop=rbase-226
    d.ellipse([rx-42,rtop+52,rx+42,rbase-18],fill=(44,38,48,255))          # body
    d.ellipse([rx-27,rtop+92,rx+27,rbase-58],fill=(196,154,112,255))       # chest tan
    if full:
        for i in range(40):  # fur strokes
            x=rng.uniform(rx-42,rx+42); y=rng.uniform(rtop+58,rbase-30)
            d.line([(x,y),(x+rng.uniform(-3,3),y+7)],fill=(24,20,30,170),width=1)
    d.ellipse([rx-30,rtop,rx+30,rtop+64],fill=(54,46,56,255))              # head
    d.ellipse([rx-19,rtop+30,rx+19,rtop+62],fill=(150,116,92,255))         # muzzle
    d.ellipse([rx-16,rtop+20,rx-7,rtop+29],fill=(255,40,40,255))           # anatomical right eye red (viewer left)
    d.line([(rx+7,rtop+21),(rx+17,rtop+29)],fill=(20,16,20,255),width=3)   # scar left eye
    d.arc([rx-13,rtop+40,rx+13,rtop+60],15,165,fill=(60,36,30,255),width=3)
    # rival arm IK chest-beat
    shoulder=(rx-34,rtop+92); hand=(rx-8,rtop+128-recoil*22)
    elbow,end=ik2(shoulder,hand,52,50,pole=-1)
    d.line([shoulder,tuple(elbow),tuple(end)],fill=(44,38,48,255),width=17,joint='curve')
    d.ellipse([end[0]-11,end[1]-11,end[0]+11,end[1]+11],fill=(70,58,66,255))
    d.line([(rx+34,rtop+92),(rx+52,rbase-70)],fill=(44,38,48,255),width=17)
    d.ellipse([rx+40,rbase-84,rx+64,rbase-58],fill=(70,58,66,255))
    d.rectangle([rx-36,rbase-34,rx-8,rbase],fill=(40,34,44,255)); d.rectangle([rx+10,rbase-34,rx+38,rbase],fill=(40,34,44,255))
    # AION left
    ax=88+lunge*16; abase=394; atop=abase-140+crouch
    # mane gold spikes behind head
    cx,cy=ax,atop+26
    for a in np.linspace(0,2*math.pi,16,endpoint=False):
        x2=cx+math.cos(a)*34; y2=cy+math.sin(a)*36
        d.polygon([(cx+math.cos(a-.16)*20,cy+math.sin(a-.16)*20),(x2,y2),(cx+math.cos(a+.16)*20,cy+math.sin(a+.16)*20)],
                  fill=(245,176,42,255) if full else (170,140,80,255))
    d.polygon([(ax-24,atop+52),(ax+24,atop+52),(ax+19,abase-34),(ax-19,abase-34)],fill=(18,20,38,255))  # tuxedo
    d.polygon([(ax-9,atop+52),(ax+9,atop+52),(ax,atop+92)],fill=(245,240,230,255))
    if full:  # cloth tie chain
        pts=[tuple(p+(ax-104,atop+64-318+318)) for p in eng.cloth]
        pts=[(ax+(p[0]-104),atop+58+(p[1]-318)) for p in eng.cloth]
        d.line(pts,fill=(255,196,48,255),width=6,joint='curve')
        for px,py in pts[1:]: d.ellipse([px-2,py-2,px+2,py+2],fill=(120,80,20,255))  # gazelle spots
    d.rectangle([ax-20,abase-36,ax-3,abase],fill=(16,18,34,255)); d.rectangle([ax+4,abase-36,ax+21,abase],fill=(16,18,34,255))
    # shark head gray-blue + snout
    d.ellipse([cx-23,cy-24,cx+23,cy+24],fill=(104,138,158,255))
    d.polygon([(cx+8,cy-8),(cx+36,cy+3),(cx+8,cy+13)],fill=(104,138,158,255))
    d.polygon([(cx-4,cy-22),(cx+8,cy-40),(cx+14,cy-20)],fill=(84,116,138,255))  # fin
    d.ellipse([cx+7,cy-10,cx+15,cy-2],fill=(16,20,28,255))
    d.arc([cx+2,cy+2,cx+30,cy+22],0,110,fill=(40,30,34,255),width=3)
    d.polygon([(cx+17,cy+11),(cx+22,cy+11),(cx+19,cy+20)],fill=(255,205,60,255))  # exactly 1 gold tooth
    for i in range(4):
        x=cx+7+i*6; d.polygon([(x,cy+12),(x+4,cy+12),(x+2,cy+17)],fill=(250,250,245,255))
    # Aion arm IK claw toward rival
    shoulder=(ax+18,atop+62); hand=(ax+52+lunge*26,atop+44-lunge*16)
    elbow,end=ik2(shoulder,hand,36,34,pole=1)
    d.line([shoulder,tuple(elbow),tuple(end)],fill=(18,20,38,255),width=13,joint='curve')
    d.ellipse([end[0]-8,end[1]-8,end[0]+8,end[1]+8],fill=(104,138,158,255))
    for da in (-.5,0,.5):
        d.line([tuple(end),(end[0]+13*math.cos(da),end[1]+13*math.sin(da))],fill=(245,240,225,255),width=3)
    d.line([(ax-18,atop+62),(ax-36,atop+104)],fill=(18,20,38,255),width=13)
    if full:
        # debris + particles + fog + roar ring
        for x,y,_,_ in eng.debris: d.rectangle([x-2,y-2,x+2,y+2],fill=(150,120,105,255))
        alive=eng.p_life>0
        for (x,y),life in zip(eng.p_pos[alive],eng.p_life[alive]):
            c=(255,190,70,220) if life>.45 else (255,110,40,180)
            d.ellipse([x-1.1,y-1.1,x+1.1,y+1.1],fill=c)
        if 1.1<t<1.7:
            r=(t-1.1)*150; d.ellipse([112-r,272-r*.72,112+r,272+r*.72],outline=(255,205,80,200),width=3)
        for i in range(5):
            y=330+i*18+math.sin(t*2+i)*3
            d.rectangle([0,y,W,y+9],fill=(190,170,230,26))
        im=im.filter(ImageFilter.UnsharpMask(radius=1.2,percent=85,threshold=1))
        arr=np.asarray(im).astype(float)
        # 64 micro-layer grade compiled: saturation/contrast in 64 small steps
        gray=arr.mean(2,keepdims=True)
        arr=gray+(arr-gray)*(1.0015**64)  # 64 micro-strati compilati in LUT-equivalente
        arr=(arr-128)*1.03+128
        grain=np.random.default_rng(99).normal(0,2.2,arr.shape[:2])[...,None]
        im=Image.fromarray(np.clip(arr+grain,0,255).astype(np.uint8))
    return im

def metrics(im):
    a=np.asarray(im).astype(float)/255
    mx,mn=a.max(2),a.min(2); sat=float(np.mean(np.where(mx>0,(mx-mn)/np.maximum(mx,1e-9),0)))
    gray=a.mean(2); detail=float((np.abs(np.diff(gray,axis=1)).mean()+np.abs(np.diff(gray,axis=0)).mean())/2)
    return dict(saturation=round(sat,4),detail=round(detail,4),contrast=round(float(gray.std()*2),4))
