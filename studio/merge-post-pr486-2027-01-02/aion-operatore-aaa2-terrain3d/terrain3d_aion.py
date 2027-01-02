"""AION Terrain3D — meccanismi Terrain3D (Godot 4, MIT) ricostruiti originalmente.
Heightmap a regioni, clipmap LOD ad anelli, splatmap 4 layer da pendenza/altezza,
scatter istanziato deterministico, export regioni per Godot. Solo numpy."""
import numpy as np, json, hashlib

SEED=20270102
def _hash(ix,iz):
    n=(ix.astype(np.uint64)*374761393+iz.astype(np.uint64)*668265263+np.uint64(SEED*974711))&0xffffffff
    n=((n^(n>>13))*1274126177)&0xffffffff
    return ((n^(n>>16))&0xffff)/65535.0
def vnoise(x,z):
    ix,iz=np.floor(x).astype(int),np.floor(z).astype(int)
    fx,fz=x-ix,z-iz; ux,uz=fx*fx*(3-2*fx),fz*fz*(3-2*fz)
    a=_hash(ix,iz);b=_hash(ix+1,iz);c=_hash(ix,iz+1);d=_hash(ix+1,iz+1)
    return a+(b-a)*ux+(c-a)*uz+(a-b-c+d)*ux*uz
def fbm(x,z,oct=5):
    s=np.zeros_like(x);amp=.5;f=1.
    for _ in range(oct): s+=amp*vnoise(x*f,z*f);amp*=.5;f*=2.03
    return s

class Terrain3D:
    """Terreno arena vulcano: mondo 140m, regioni 32m (come Terrain3D), arena Ø42m."""
    def __init__(self,n=161,world=140.0):
        self.n=n;self.world=world
        ax=np.linspace(-world/2,world/2,n); self.X,self.Z=np.meshgrid(ax,ax)
        r=np.hypot(self.X,self.Z)
        h=(fbm(self.X*.045+9,self.Z*.045+3)-.5)*7.0
        # vulcani di fondo (3 coni con cratere)
        for cx,cz,rad,ht in [(-42,-52,26,17),(38,-58,30,20),(0,-78,36,24)]:
            d=np.hypot(self.X-cx,self.Z-cz); cone=np.clip(1-d/rad,0,1)**1.6*ht
            crater=np.clip(1-d/(rad*.22),0,1)**2*ht*.35
            h+=cone-crater
        h+=np.clip((r-34)/36,0,1)**2*6.0            # orlo esterno sale
        # arena: piattaforma r13 piatta, fossato r13-17, gradinate r17-21
        plat=np.clip((r-12.2)/2.2,0,1); h=h*plat+0.0*(1-plat)
        moat=np.exp(-((r-15)**2)/2.6)*-2.6; h+=moat*np.clip((r-12.5)/1.5,0,1)
        trib=np.clip((r-17.5)/3.5,0,1)*np.clip((24-r)/3,0,1)*3.2; h+=trib
        self.H=h; self.r=r
        gy,gx=np.gradient(h,world/(n-1)); self.slope=np.hypot(gx,gy)
        self.splat=self._splat()
    def _splat(self):
        """4 layer: basalto, cenere viola, lava (pendenza+crepe), sabbia oro orlo."""
        s=self.slope;h=self.H
        crepe=np.clip(1-np.abs(fbm(self.X*.16+40,self.Z*.16)-.5)*11,0,1)**3
        lava=np.clip(crepe*np.clip((self.r-13)/8,0,1)+np.clip(s-1.1,0,1)*.8,0,1)
        ash=np.clip(1-s*1.4,0,1)*np.clip((h+2)/8,0,1)
        gold=np.clip(1-np.abs(self.r-13.4)/.8,0,1)+np.clip(1-np.abs(self.r-21)/1.2,0,1)*.6
        bas=np.ones_like(h)
        w=np.stack([bas*1.6,ash*.55,lava*1.1,gold*1.6]); w/=w.sum(0,keepdims=True)
        return w
    def regions(self,reg=32.0):
        """Regioni Terrain3D: mappa altezze per regione + bounds (export Godot)."""
        out=[];half=self.world/2;step=self.world/(self.n-1)
        for rz in np.arange(-half,half,reg):
            for rx in np.arange(-half,half,reg):
                m=(self.X>=rx)&(self.X<rx+reg)&(self.Z>=rz)&(self.Z<rz+reg)
                if m.any(): out.append(dict(x=float(rx),z=float(rz),size=reg,
                    h_min=float(self.H[m].min()),h_max=float(self.H[m].max()),
                    verts=int(m.sum())))
        return out
    def clipmap_tris(self):
        """Anelli LOD: passo 1 vicino camera/arena, 2/4/8 lontano. Ritorna tris."""
        tris=[];n=self.n
        for j in range(n-1):
            for i in range(n-1):
                r=self.r[j,i]
                step=1 if r<26 else 2 if r<44 else 4 if r<62 else 8
                if i%step or j%step: continue
                i2,j2=min(i+step,n-1),min(j+step,n-1)
                tris.append((j,i,j,i2,j2,i));tris.append((j,i2,j2,i2,j2,i))
        return tris
    def scatter(self,count=420):
        """Istanze deterministiche: rocce/cristalli/torce su pendenza bassa, fuori arena."""
        rng=np.random.default_rng(SEED);pts=[]
        while len(pts)<count:
            x,z=rng.uniform(-66,66,2);r=np.hypot(x,z)
            if r<22 or z>26: continue
            i=int((x+70)/140*(self.n-1));j=int((z+70)/140*(self.n-1))
            if self.slope[j,i]>1.15: continue
            pts.append((float(x),float(self.H[j,i]),float(z),int(rng.integers(0,3)),
                        float(rng.uniform(.5,1.8))))
        return pts
    def export_godot(self,path):
        data=dict(engine="AION Terrain3D (meccanismi Terrain3D Godot MIT, originale)",
            world_m=self.world,grid=self.n,region_m=32,regions=self.regions(),
            layers=["basalto","cenere_viola","lava_emissive","oro_orlo"],
            arena=dict(diametro_m=42,piattaforma_r=13,fossato_r=[13,17],megalodonte=1),
            scatter=len(self.scatter()))
        json.dump(data,open(path,"w"),indent=1);return data
    def fingerprint(self):
        return hashlib.sha256(np.round(self.H,3).tobytes()).hexdigest()[:16]

PAL=np.array([[.26,.20,.38],[.42,.30,.52],[1.15,.42,.05],[1.05,.78,.16]])  # layer RGB
def shade_terrain(t):
    """Colore albedo da splatmap + micro-dettaglio in scena (grana materiale)."""
    alb=np.einsum('kij,kc->ijc',t.splat,PAL)
    micro=(fbm(t.X*1.4+70,t.Z*1.4)-.5)*.55+(fbm(t.X*4.5,t.Z*4.5+31)-.5)*.30
    alb=np.clip(alb*(1+micro[...,None]),0,1.6)
    gy,gx=np.gradient(t.H,140/(t.n-1))
    nrm=np.stack([-gx,np.ones_like(gx),-gy],-1);nrm/=np.linalg.norm(nrm,axis=-1,keepdims=True)
    sun=np.array([-.45,.75,-.5]);sun/=np.linalg.norm(sun)
    dif=np.clip(nrm@sun,0,1)
    return alb,dif,t.splat[2]  # albedo, diffuse, peso lava emissiva
