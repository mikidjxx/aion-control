#!/usr/bin/env python3
"""AION Sculpt — replica originale e gratuita dei meccanismi utili di sculpt digitale
(brush, maschere, alpha, simmetria, dyntopo-like detail) dentro il motore AION.
Nessun codice/asset proprietario: implementazione originale NumPy+PIL.
"""
import json, math, subprocess, os
import numpy as np
from PIL import Image, ImageDraw

OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(20270102)

def sphere(nu=110, nv=76):
    u = np.linspace(0, 2*np.pi, nu, endpoint=False)
    v = np.linspace(0.02, np.pi-0.02, nv)
    U, V = np.meshgrid(u, v)
    x = np.sin(V)*np.cos(U); y = np.cos(V); z = np.sin(V)*np.sin(U)
    verts = np.stack([x.ravel(), y.ravel(), z.ravel()], 1).astype(np.float64)
    faces = []
    for j in range(nv-1):
        for i in range(nu):
            a=j*nu+i; b=j*nu+(i+1)%nu; c=(j+1)*nu+i; d=(j+1)*nu+(i+1)%nu
            faces += [(a,c,b),(b,c,d)]
    return verts, np.array(faces), nu, nv

def normals(v, f):
    n = np.zeros_like(v)
    tri = v[f]
    fn = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
    for k in range(3): np.add.at(n, f[:,k], fn)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)

class SculptMesh:
    """Brush engine: inflate/clay/pinch/move/smooth/trim + mask + alpha + simmetria X."""
    def __init__(self, verts, faces, nu, nv):
        self.v=verts.copy(); self.base=verts.copy(); self.f=faces; self.nu=nu; self.nv=nv
        self.mask=np.zeros(len(verts)); self.strokes=0; self.log=[]
    def _falloff(self, center, radius):
        d=np.linalg.norm(self.base-center,axis=1)
        t=np.clip(1-d/radius,0,1)
        return t*t*(3-2*t)  # smoothstep, come falloff brush
    def brush(self, kind, center, radius=0.45, strength=0.08, alpha=None,
              symmetry=True, direction=None):
        centers=[np.array(center,float)]
        if symmetry and abs(center[0])>1e-6:
            centers.append(np.array([-center[0],center[1],center[2]],float))
        n=normals(self.v,self.f)
        for c in centers:
            w=self._falloff(c,radius)*(1-self.mask)
            if alpha=="scales":
                w*=0.55+0.45*np.sin(38*self.base[:,0]+30*self.base[:,1])**2
            elif alpha=="fur":
                w*=0.5+0.5*np.abs(np.sin(46*self.base[:,0]+14*self.base[:,1]))
            if kind in ("inflate","clay"):
                self.v += n*(w*strength)[:,None]
            elif kind=="pinch":
                tang=c-self.v; tang-=n*np.sum(tang*n,axis=1,keepdims=True)
                self.v += tang*(w*strength)[:,None]
            elif kind=="move":
                d=np.array(direction,float); d[0]*=np.sign(c[0]) if symmetry else 1
                self.v += d*(w*strength)[:,None]
            elif kind=="trim":
                plane=np.dot(self.v-c,c/np.linalg.norm(c))
                self.v -= (c/np.linalg.norm(c))*(np.clip(plane,0,None)*w*strength)[:,None]
            elif kind=="smooth":
                grid=self.v.reshape(self.nv,self.nu,3)
                avg=(np.roll(grid,1,1)+np.roll(grid,-1,1)+np.roll(grid,1,0)+np.roll(grid,-1,0))/4
                delta=(avg-grid).reshape(-1,3)
                self.v += delta*(w*strength)[:,None]
            else: raise ValueError(kind)
        self.strokes+=1; self.log.append({"brush":kind,"radius":radius,"strength":strength,"alpha":alpha})
    def paint_mask(self, center, radius=0.4, value=1.0, symmetry=True):
        centers=[np.array(center,float)]
        if symmetry: centers.append(np.array([-center[0],center[1],center[2]],float))
        for c in centers:
            f=self._falloff(c,radius)
            self.mask=np.maximum(self.mask, np.where(f>0.5, value, f*value))
    def clear_mask(self): self.mask[:]=0
    def dyntopo_detail(self, amount=0.012):
        """Dettaglio adattivo tipo dyntopo: micro-displacement dove la curvatura è alta."""
        n=normals(self.v,self.f)
        grid=n.reshape(self.nv,self.nu,3)
        curv=np.linalg.norm(grid-np.roll(grid,1,1),axis=2).ravel()
        w=np.clip(curv/np.percentile(curv,92),0,1)
        noise=np.sin(52*self.base[:,0])*np.sin(47*self.base[:,1]+31*self.base[:,2])
        self.v += n*(w*noise*amount)[:,None]
        return float(w.mean())

def sculpt_aion():
    v,f,nu,nv=sphere(); m=SculptMesh(v,f,nu,nv)
    m.v*=np.array([0.82,0.92,1.0])
    b=m.base
    m.v[:,0]*=1-0.30*np.clip(-b[:,1],0,1)**1.5      # mento/mascella affusolati
    m.v[:,2]+=0.22*np.clip(b[:,2],0,1)**3*(1-np.abs(b[:,1]))  # muso squalo in avanti
    m.v[:,1]-=0.10*np.clip(b[:,2],0,1)**2
    # muso squalo affusolato + mascella
    m.brush("move",[0,-0.08,0.95],0.62,0.16,direction=[0,-0.12,1],symmetry=False)
    m.brush("pinch",[0,0.02,1.05],0.5,0.14,symmetry=False)
    m.brush("inflate",[0.42,-0.28,0.72],0.42,0.10)          # guance (simmetria)
    m.brush("inflate",[0.34,0.38,0.78],0.34,0.085)           # arcate
    m.brush("inflate",[0,-0.52,0.62],0.5,0.13,symmetry=False) # mascella
    m.brush("trim",[0,0.95,0.1],0.55,0.5,symmetry=False)     # cranio
    # maschera protegge il muso mentre si scolpisce il resto
    m.paint_mask([0,-0.05,1.0],0.42)
    protected=m.v.copy()
    m.brush("inflate",[0,0,0.9],0.9,0.2,symmetry=False)
    sel=m.mask>0.85
    mask_err=float(np.max(np.linalg.norm(m.v-protected,axis=1)[sel])) if sel.any() else -1.0
    m.clear_mask()
    m.brush("clay",[0.55,0.25,0.35],0.65,0.012,alpha="scales") # alpha pelle
    m.brush("smooth",[0,0.1,0.8],0.8,0.35,symmetry=False)
    det=m.dyntopo_detail(0.004)
    return m, mask_err, det

def sculpt_rival():
    v,f,nu,nv=sphere(); m=SculptMesh(v,f,nu,nv)
    m.v*=np.array([1.02,0.98,0.92])
    b=m.base
    m.v[:,1]=np.where(b[:,1]>0.55,0.55+(b[:,1]-0.55)*0.45,m.v[:,1])  # cranio piatto
    m.v[:,0]*=1+0.16*np.exp(-((b[:,1]+0.1)/0.35)**2)                  # zigomi larghi
    m.v[:,2]+=0.26*np.clip(b[:,2],0,1)**2*np.clip(0.4-b[:,1],0,1)     # muso prognato
    m.brush("inflate",[0,0.34,0.82],0.72,0.16,symmetry=False)  # brow ridge pesante
    m.brush("move",[0,-0.38,0.85],0.6,0.30,direction=[0,-0.18,1],symmetry=False) # muso prognato
    m.brush("inflate",[0.62,-0.05,0.45],0.5,0.13)              # zigomi/massetere
    m.brush("inflate",[0,0.78,-0.1],0.6,0.12,symmetry=False)   # cresta cranica
    m.brush("pinch",[0,-0.62,0.75],0.45,0.3,symmetry=False)    # mento
    m.brush("clay",[0.6,0.45,0.1],0.75,0.016,alpha="fur")       # alpha pelo
    m.brush("smooth",[0,0,0.85],0.75,0.3,symmetry=False)
    det=m.dyntopo_detail(0.005)
    return m, det

def render(mesh, size, center, scale, base_rgb, yaw=0.0, mane=False, rival=False):
    img=Image.new("RGB",size,(16,12,38)); dr=ImageDraw.Draw(img,"RGBA")
    # fondale arena semplice: luna, vulcano, braci
    dr.ellipse([size[0]*0.72,40,size[0]*0.72+54,94],fill=(255,214,120))
    dr.polygon([(0,size[1]),(size[0]*0.3,size[1]*0.62),(size[0]*0.55,size[1])],fill=(42,26,58))
    dr.polygon([(size[0],size[1]),(size[0]*0.72,size[1]*0.66),(size[0]*0.5,size[1])],fill=(36,22,52))
    for _ in range(90):
        x,y=rng.uniform(0,size[0]),rng.uniform(size[1]*0.55,size[1])
        r=rng.uniform(1,3); dr.ellipse([x-r,y-r,x+r,y+r],fill=(255,150,50,180))
    v=mesh.v.copy()
    cy,sy=math.cos(yaw),math.sin(yaw)
    rot=np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]]); v=v@rot.T
    n=normals(v,mesh.f)
    if mane:  # criniera oro a ciocche dietro la testa
        for i in range(34):
            a=i/34*2*np.pi; r1=scale*0.90; r2=scale*(1.10+0.30*abs(np.sin(i*2.7)))
            cx,cy2=center
            p1=(cx+math.cos(a)*r1,cy2+math.sin(a)*r1*1.05)
            p2=(cx+math.cos(a+0.10)*r2,cy2+math.sin(a+0.10)*r2*1.05)
            p3=(cx+math.cos(a+0.22)*r1,cy2+math.sin(a+0.22)*r1*1.05)
            col=(232,158,32) if i%2 else (196,118,18)
            dr.polygon([p1,p2,p3],fill=col)
    pts=np.stack([center[0]+v[:,0]*scale, center[1]-v[:,1]*scale],1)
    tri=v[mesh.f]; depth=tri[:,:,2].mean(1)
    fn=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-9)
    light=np.array([-0.45,0.75,0.65]); light/=np.linalg.norm(light)
    diff=np.clip(fn@light,0,1)
    rim=np.clip(1-np.abs(fn[:,2]),0,1)**2
    base=np.array(base_rgb,float)
    cols=np.clip(base[None,:]*(0.32+0.85*diff[:,None]) + np.array([255,190,80])[None,:]*rim[:,None]*0.35,0,255).astype(int)
    for idx in np.argsort(depth):
        if fn[idx,2]<-0.02: continue
        p=[tuple(pts[i]) for i in mesh.f[idx]]
        dr.polygon(p,fill=tuple(cols[idx]))
    # occhi / dente oro / cicatrice (identità AION)
    ex,ey=center[0]-scale*0.34,center[1]-scale*0.16
    ex2=center[0]+scale*0.34
    if rival:
        dr.ellipse([ex-13,ey-8,ex+13,ey+8],fill=(70,48,36))       # sinistro cicatrice chiusa
        dr.line([ex-14,ey+8,ex+14,ey-8],fill=(210,170,140),width=3)
        dr.ellipse([ex2-15,ey-11,ex2+15,ey+11],fill=(255,40,30))  # solo destro rosso
        dr.ellipse([ex2-5,ey-4,ex2+5,ey+4],fill=(255,190,170))
    else:
        for exx in (ex,ex2):
            dr.ellipse([exx-14,ey-10,exx+14,ey+10],fill=(255,176,40))
            dr.ellipse([exx-5,ey-7,exx+5,ey+7],fill=(20,16,30))
        mx,my=center[0],center[1]+scale*0.42
        dr.arc([mx-scale*0.34,my-scale*0.2,mx+scale*0.34,my+scale*0.22],15,165,fill=(240,248,255),width=5)
        dr.polygon([(mx+8,my+16),(mx+26,my+16),(mx+17,my+44)],fill=(255,196,32))  # 1 dente oro
    return img

def metrics(img):
    a=np.asarray(img).astype(float)/255
    mx,mn=a.max(2),a.min(2)
    sat=float(np.mean((mx-mn)/np.maximum(mx,1e-6)))
    gray=a.mean(2)
    grad=float(np.mean(np.abs(np.diff(gray,axis=0)))+np.mean(np.abs(np.diff(gray,axis=1))))/2
    return {"saturazione":round(sat,4),"dettaglio_gradiente":round(grad,4),
            "contrasto":round(float(gray.std()),4)}

def main():
    aion,mask_err,det_a=sculpt_aion(); rival,det_r=sculpt_rival()
    # prima: sfere lisce non scolpite
    v,f,nu,nv=sphere()
    plain_a=SculptMesh(v*np.array([0.82,0.92,1.0]),f,nu,nv)
    plain_r=SculptMesh(v*np.array([1.02,0.98,0.92]),f,nu,nv)
    W,H=540,960
    before=Image.new("RGB",(W,H),(16,12,38))
    before.paste(render(plain_a,(W,H//2),(W//2,H//4),150,(88,120,138),yaw=0.55),(0,0))
    before.paste(render(plain_r,(W,H//2),(W//2,H//4),165,(96,70,52),yaw=0.55,rival=True),(0,H//2))
    after=Image.new("RGB",(W,H),(16,12,38))
    after.paste(render(aion,(W,H//2),(W//2,H//4),150,(74,116,140),yaw=0.55,mane=True),(0,0))
    after.paste(render(rival,(W,H//2),(W//2,H//4),165,(104,72,50),yaw=0.55,rival=True),(0,H//2))
    sheet=Image.new("RGB",(W*2,H)); sheet.paste(before,(0,0)); sheet.paste(after,(W,0))
    d=ImageDraw.Draw(sheet); d.rectangle([W-2,0,W+2,H],fill=(255,210,60))
    sheet.save(f"{OUT}/prima-dopo.png"); after.save(f"{OUT}/dopo.png")
    for name,mesh in (("aion-testa-sculpt",aion),("rivale-testa-sculpt",rival)):
        with open(f"{OUT}/{name}.obj","w") as fh:
            fh.write("# AION Sculpt originale\n")
            for x,y,z in mesh.v: fh.write(f"v {x:.6f} {y:.6f} {z:.6f}\n")
            for a,b,c in mesh.f: fh.write(f"f {a+1} {b+1} {c+1}\n")
    # video turntable 2s: sculpt che ruota, prova movimento
    frames=[]
    for i in range(48):
        yaw=0.55*np.sin(i/48*2*np.pi)
        fr=Image.new("RGB",(W,H),(16,12,38))
        fr.paste(render(aion,(W,H//2),(W//2,H//4),150,(74,116,140),yaw=yaw,mane=True),(0,0))
        fr.paste(render(rival,(W,H//2),(W//2,H//4),165,(104,72,50),yaw=-yaw,rival=True),(0,H//2))
        frames.append(fr)
    diffs=[float(np.mean(np.abs(np.asarray(frames[i],float)-np.asarray(frames[i-1],float)))) for i in range(1,len(frames))]
    raw=b"".join(fr.tobytes() for fr in frames)
    subprocess.run(["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
                    "-r","24","-i","-","-c:v","libx264","-pix_fmt","yuv420p","-crf","18",
                    f"{OUT}/proof-sculpt-2s.mp4"],input=raw,capture_output=True,check=True)
    disp_a=np.linalg.norm(aion.v-aion.base*np.array([0.82,0.92,1.0]),axis=1)
    disp_r=np.linalg.norm(rival.v-rival.base*np.array([1.02,0.98,0.92]),axis=1)
    gate={
      "tool":"AION Sculpt (replica originale meccanismi ZBrush: brush/mask/alpha/simmetria/dyntopo-like)",
      "licenza":"codice originale AION, zero spend, nessuna carta",
      "brush_implementati":["inflate","clay","pinch","move","smooth","trim"],
      "stroke_aion":aion.strokes,"stroke_rivale":rival.strokes,
      "vertici_per_mesh":int(len(aion.v)),"triangoli_per_mesh":int(len(aion.f)),
      "vertici_mossi_aion":int((disp_a>0.01).sum()),"vertici_mossi_rivale":int((disp_r>0.01).sum()),
      "displacement_max_aion":round(float(disp_a.max()),4),
      "displacement_max_rivale":round(float(disp_r.max()),4),
      "errore_maschera_protetta":mask_err,
      "dyntopo_detail_medio":round((det_a+det_r)/2,4),
      "prima":metrics(before),"dopo":metrics(after),
      "benchmark_mechacat":{"saturazione":0.337,"dettaglio_gradiente":0.0562,"contrasto":0.155},
      "video":{"frame":48,"fps":24,"durata_s":2.0,"motion_medio":round(float(np.mean(diffs)),3),
               "frozen":int(sum(1 for x in diffs if x<0.01))},
      "identita":"Aion sx 1 dente oro criniera oro; rivale dx solo occhio destro rosso, sinistro cicatrice",
    }
    gate["gate_tool_pass"]=bool(gate["dopo"]["saturazione"]>=0.30 and gate["dopo"]["contrasto"]>=0.14
                                 and gate["video"]["frozen"]==0 and mask_err==0.0)
    gate["monitor_film3d"]="FAIL dettaglio sotto benchmark 0.0562 e mesh base sferica: tool sculpt vero, non salto film-3D"
    json.dump(gate,open(f"{OUT}/gate.json","w"),indent=2,ensure_ascii=False)
    print(json.dumps(gate,indent=2,ensure_ascii=False))

if __name__=="__main__": main()
