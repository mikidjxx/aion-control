#!/usr/bin/env python3
"""
AION Substance-like (replica originale gratuita, DisneyReplica4)
Meccanismi replicati da Substance Painter/Designer, codice originale:
- layer stack PBR con maschere (paint / generator / fill)
- generatori: curvature, ambient occlusion, position gradient, grunge noise
- smart material preset AION (pelle squalo, criniera oro, smoking, pelo gorilla,
  roccia lava, acqua turchese)
- export mappe tileable: albedo, roughness, metallic, normal, AO, emissive, height
- lookdev sfere PBR (diffuse + specular GGX approssimato + fresnel rim)
Nessun asset Adobe, nessuna dipendenza a pagamento: numpy + Pillow.
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.dirname(os.path.abspath(__file__))
MAPS = os.path.join(OUT, "maps")
os.makedirs(MAPS, exist_ok=True)
S = 256  # risoluzione mappe proof (motore: 512/1024 su hero)

# ---------- noise tileable ----------
def periodic_noise(size, cells, rng):
    lat = rng.random((cells, cells)).astype(np.float32)
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xs / size * cells; v = ys / size * cells
    x0 = np.floor(u).astype(int); y0 = np.floor(v).astype(int)
    fx = u - x0; fy = v - y0
    sx = fx * fx * (3 - 2 * fx); sy = fy * fy * (3 - 2 * fy)
    x0 %= cells; y0 %= cells; x1 = (x0 + 1) % cells; y1 = (y0 + 1) % cells
    a = lat[y0, x0]; b = lat[y0, x1]; c = lat[y1, x0]; d = lat[y1, x1]
    return (a * (1 - sx) + b * sx) * (1 - sy) + (c * (1 - sx) + d * sx) * sy

def fbm(size, base_cells, octaves, rng, gain=0.55):
    out = np.zeros((size, size), np.float32); amp = 1.0; tot = 0.0; cells = base_cells
    for _ in range(octaves):
        out += amp * periodic_noise(size, cells, rng); tot += amp; amp *= gain; cells *= 2
    return out / tot

def ridged(size, base_cells, octaves, rng):
    n = fbm(size, base_cells, octaves, rng)
    return 1.0 - np.abs(2 * n - 1)

def warp(field, amount, rng):
    """Domain warp tileable (come i nodi warp di Designer)."""
    size = field.shape[0]
    wx = (fbm(size, 4, 3, rng) - 0.5) * amount
    wy = (fbm(size, 4, 3, rng) - 0.5) * amount
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float32)
    xi = np.mod(xs + wx * size, size).astype(int); yi = np.mod(ys + wy * size, size).astype(int)
    return field[yi, xi]

# ---------- generatori maschera (stile Substance) ----------
def gen_curvature(height):
    lap = (np.roll(height,1,0)+np.roll(height,-1,0)+np.roll(height,1,1)+np.roll(height,-1,1)-4*height)
    c = np.clip(0.5 - lap * 6.0, 0, 1)
    return c.astype(np.float32)

def gen_ao(height, strength=1.0):
    blur = height.copy()
    for _ in range(6):
        blur = (blur + np.roll(blur,2,0)+np.roll(blur,-2,0)+np.roll(blur,2,1)+np.roll(blur,-2,1))/5.0
    return np.clip(1.0 - np.maximum(blur - height, 0) * 3.0 * strength, 0.25, 1).astype(np.float32)

def gen_position(size):
    ys, _ = np.mgrid[0:size, 0:size].astype(np.float32)
    return (ys / size).astype(np.float32)

def gen_grunge(size, rng, scale=6):
    g = fbm(size, scale, 5, rng)
    return np.clip((g - 0.35) / 0.5, 0, 1).astype(np.float32)

# ---------- layer stack ----------
class Layer:
    """Un layer Substance-like: fill PBR + maschera + blend."""
    def __init__(self, name, albedo, roughness, metallic=0.0, height=0.5,
                 emissive=(0,0,0), mask=None, opacity=1.0):
        self.name=name; self.albedo=np.array(albedo,np.float32)
        self.roughness=roughness; self.metallic=metallic; self.height=height
        self.emissive=np.array(emissive,np.float32); self.mask=mask; self.opacity=opacity

def compose_stack(layers, size):
    albedo = np.zeros((size,size,3),np.float32)
    rough = np.full((size,size),0.8,np.float32); metal=np.zeros((size,size),np.float32)
    height=np.full((size,size),0.5,np.float32); emis=np.zeros((size,size,3),np.float32)
    for L in layers:
        m = (np.ones((size,size),np.float32) if L.mask is None else L.mask) * L.opacity
        m3 = m[...,None]
        albedo = albedo*(1-m3) + L.albedo*m3
        rough = rough*(1-m) + L.roughness*m
        metal = metal*(1-m) + L.metallic*m
        height = height*(1-m) + L.height*m
        emis = emis*(1-m3) + L.emissive*m3
    return albedo, rough, metal, height, emis

def normal_from_height(height, strength=2.0):
    dx = (np.roll(height,-1,1)-np.roll(height,1,1))*strength
    dy = (np.roll(height,-1,0)-np.roll(height,1,0))*strength
    n = np.dstack([-dx,-dy,np.ones_like(dx)])
    n /= np.linalg.norm(n,axis=2,keepdims=True)+1e-9
    return n

# ---------- smart material AION ----------
def smart_materials():
    rng = np.random.default_rng(20270102)
    mats = {}
    # 1 pelle squalo Aion: base grigio-blu, squame voronoi-ish, ventre chiaro position, grunge
    h = ridged(S,10,4,rng)*0.6 + fbm(S,24,3,rng)*0.4
    mats["pelle-squalo-aion"] = compose_stack([
        Layer("base",(0.16,0.30,0.42),0.55,height=0.45),
        Layer("squame",(0.10,0.22,0.34),0.42,height=0.75,mask=np.clip(h*1.4-0.35,0,1)),
        Layer("luce-dorso",(0.35,0.55,0.65),0.35,height=0.6,mask=gen_curvature(h)*0.7),
        Layer("grunge",(0.08,0.14,0.18),0.85,height=0.3,mask=gen_grunge(S,rng)*0.45),
    ],S) + (h,)
    # 2 criniera oro: ciocche anisotrope (noise stirato), radici scure, punte oro chiaro
    strands = fbm(S,4,3,rng)
    strands = np.repeat(strands[:,::1],1,axis=1)
    ys,xs=np.mgrid[0:S,0:S].astype(np.float32)
    strand_h = 0.5+0.5*np.sin((2*np.pi*36*xs/S+fbm(S,6,3,rng)*22.0))
    mats["criniera-oro"] = compose_stack([
        Layer("radici",(0.72,0.47,0.13),0.8,height=0.35),
        Layer("ciocche",(0.88,0.58,0.16),0.55,height=0.8,mask=np.clip(strand_h*1.2-0.25,0,1)*0.55),
        Layer("punte-oro",(1.0,0.80,0.30),0.35,metallic=0.25,height=0.95,mask=np.clip(strand_h*2.2-1.25,0,1)),
        Layer("ombra",(0.30,0.16,0.03),0.9,height=0.25,mask=gen_ao(strand_h)*0.0+ (1-gen_ao(strand_h))*0.8),
    ],S) + (strand_h.astype(np.float32),)
    # 3 smoking nero: tessuto fine, bordi oro curvature, polvere grunge
    weave = 0.5+0.5*np.sin(2*np.pi*64*xs/S)*np.sin(2*np.pi*64*ys/S)
    h3 = (weave*0.3+fbm(S,16,3,rng)*0.7).astype(np.float32)
    mats["smoking-battaglia"] = compose_stack([
        Layer("tessuto",(0.03,0.04,0.09),0.85,height=0.45),
        Layer("trama",(0.07,0.09,0.16),0.7,height=0.65,mask=np.clip(weave*1.3-0.4,0,1)*0.8),
        Layer("bordo-oro",(0.95,0.70,0.20),0.3,metallic=0.9,height=0.8,mask=np.clip(gen_curvature(h3)*3.0-2.55,0,1)*0.8),
        Layer("polvere",(0.25,0.22,0.18),0.95,height=0.35,mask=gen_grunge(S,rng,4)*0.3),
    ],S) + (h3,)
    # 4 pelo gorilla rivale: ciocche scure, punte calde, sporco
    fh = 0.5+0.5*np.sin((2*np.pi*32*ys/S+fbm(S,5,3,rng)*26.0))
    mats["pelo-gorilla-rivale"] = compose_stack([
        Layer("sottopelo",(0.10,0.07,0.05),0.95,height=0.3),
        Layer("ciocche",(0.24,0.17,0.12),0.9,height=0.8,mask=np.clip(fh*1.2-0.25,0,1)*0.8),
        Layer("punte-calde",(0.45,0.30,0.17),0.8,height=0.95,mask=np.clip(fh*2.2-1.3,0,1)),
        Layer("sporco",(0.16,0.12,0.07),1.0,height=0.35,mask=gen_grunge(S,rng,5)*0.5),
    ],S) + (fh.astype(np.float32),)
    # 5 roccia lava arena: basalto, crepe emissive ridged, cenere position
    rock = ridged(S,7,5,rng)
    cracks = np.clip(rock*5.5-4.65,0,1)
    mats["roccia-lava-arena"] = compose_stack([
        Layer("basalto",(0.09,0.08,0.10),0.92,height=0.55),
        Layer("facce",(0.20,0.17,0.19),0.85,height=0.85,mask=np.clip(rock*1.6-0.55,0,1)),
        Layer("cenere",(0.38,0.34,0.32),1.0,height=0.7,mask=gen_position(S)*gen_grunge(S,rng,4)*0.7),
        Layer("lava",(1.0,0.35,0.05),0.4,height=0.25,emissive=(1.0,0.30,0.03),mask=cracks),
    ],S) + (rock.astype(np.float32),)
    # 6 acqua turchese fossato: onde warp, schiuma curvature, profondita
    waves = warp(fbm(S,8,4,rng),0.06,rng)
    mats["acqua-turchese-fossato"] = compose_stack([
        Layer("profondo",(0.02,0.30,0.38),0.25,height=0.4),
        Layer("onde",(0.05,0.62,0.66),0.15,height=0.75,mask=np.clip(waves*1.7-0.55,0,1)),
        Layer("schiuma",(0.85,0.98,0.97),0.5,height=0.9,mask=np.clip(waves*2.6-1.85,0,1)),
        Layer("riflesso-oro",(0.90,0.65,0.25),0.1,metallic=0.1,height=0.8,mask=gen_grunge(S,rng,3)*0.25),
    ],S) + (waves.astype(np.float32),)
    return mats

# ---------- export mappe ----------
def save_map(arr, path):
    Image.fromarray((np.clip(arr,0,1)*255).astype(np.uint8)).save(path)

def export_maps(mats):
    stats={}
    for name,(albedo,rough,metal,height,emis,hsrc) in mats.items():
        ao = gen_ao(height)
        normal = normal_from_height(height,2.2)*0.5+0.5
        d=os.path.join(MAPS,name); os.makedirs(d,exist_ok=True)
        save_map(albedo,os.path.join(d,"albedo.png"))
        save_map(rough,os.path.join(d,"roughness.png"))
        save_map(metal,os.path.join(d,"metallic.png"))
        save_map(normal,os.path.join(d,"normal.png"))
        save_map(ao,os.path.join(d,"ao.png"))
        save_map(emis,os.path.join(d,"emissive.png"))
        save_map(height,os.path.join(d,"height.png"))
        edge=float(np.mean(np.abs(albedo[:,0]-albedo[:,-1]))+np.mean(np.abs(albedo[0,:]-albedo[-1,:])))
        inner=float(np.mean(np.abs(np.diff(albedo,axis=1)))+np.mean(np.abs(np.diff(albedo,axis=0))))
        seam=edge/max(inner,1e-9)
        stats[name]={"mappe":7,"seam_tile":round(seam,4),
            "roughness_media":round(float(rough.mean()),3),
            "metallic_max":round(float(metal.max()),3),
            "emissive_max":round(float(emis.max()),3),
            "albedo_std":round(float(albedo.std()),4)}
    return stats

# ---------- lookdev sfere PBR ----------
def render_sphere(mat, size=300, textured=True):
    albedo,rough,metal,height,emis,hsrc = mat
    ys,xs=np.mgrid[0:size,0:size].astype(np.float32)
    cx=cy=size/2; r=size*0.42
    dx=(xs-cx)/r; dy=(ys-cy)/r; d2=dx*dx+dy*dy
    inside=d2<=1
    nz=np.sqrt(np.clip(1-d2,0,1))
    # UV sferiche semplici per campionare le mappe
    u=((np.arctan2(dx,nz)/math.pi)*0.5+0.5)
    v=((np.arcsin(np.clip(dy,-1,1))/math.pi)+0.5)
    ui=np.clip((u*(S-1)).astype(int),0,S-1); vi=np.clip((v*(S-1)).astype(int),0,S-1)
    if textured:
        alb=albedo[vi,ui]; rgh=rough[vi,ui]; met=metal[vi,ui]
        em=emis[vi,ui]; ao=gen_ao(height)[vi,ui]
        nmap=normal_from_height(height,2.2)[vi,ui]
        # perturba normale sfera con normal map (tangente approssimata)
        N=np.dstack([dx,dy,nz]); N/=np.linalg.norm(N,axis=2,keepdims=True)+1e-9
        N=N+np.dstack([nmap[...,0]*0.55,nmap[...,1]*0.55,np.zeros_like(dx)])
        N/=np.linalg.norm(N,axis=2,keepdims=True)+1e-9
    else:
        alb=np.broadcast_to(albedo.mean(axis=(0,1)),(size,size,3)).copy()
        rgh=np.full((size,size),float(rough.mean()),np.float32)
        met=np.zeros((size,size),np.float32); em=np.zeros((size,size,3),np.float32)
        ao=np.ones((size,size),np.float32)
        N=np.dstack([dx,dy,nz]); N/=np.linalg.norm(N,axis=2,keepdims=True)+1e-9
    L=np.array([-0.55,-0.65,0.75],np.float32); L/=np.linalg.norm(L)
    V=np.array([0,0,1],np.float32); H=(L+V)/np.linalg.norm(L+V)
    ndl=np.clip(np.sum(N*L,axis=2),0,1); ndh=np.clip(np.sum(N*H,axis=2),0,1)
    ndv=np.clip(N[...,2],0,1)
    # GGX approssimato
    a=np.clip(rgh,0.05,1)**2
    denom=(ndh**2*(a*a-1)+1)
    D=(a*a)/np.maximum(math.pi*denom*denom,1e-6)
    F0=0.04*(1-met[...,None])+alb*met[...,None]
    F=F0+(1-F0)*(1-ndh)[...,None]**5
    spec=np.clip(D[...,None]*F*ndl[...,None]*0.9,0,1.5)
    diffuse=alb*(ndl[...,None]*0.95+0.14)*ao[...,None]
    rim=(1-ndv)**3
    img=diffuse+spec+em*1.4+rim[...,None]*np.array([0.30,0.22,0.45],np.float32)*0.55
    # ombra contatto + fondo
    bg=np.zeros((size,size,3),np.float32)
    grad=(ys/size)[...,None]
    bg[:]=np.array([0.05,0.04,0.10],np.float32)*(1-grad)+np.array([0.13,0.08,0.20],np.float32)*grad
    shadow=np.exp(-(((xs-cx)/(r*0.85))**2+((ys-(cy+r*0.92))/(r*0.16))**2))
    bg*= (1-shadow[...,None]*0.55)
    out=np.where(inside[...,None],img,bg)
    # tonemap filmico semplice
    out=out/(out+0.65)*1.55
    return np.clip(out,0,1)

def metrics(img):
    g=img.mean(axis=2)
    grad=float(np.mean(np.abs(np.diff(g,axis=0)))+np.mean(np.abs(np.diff(g,axis=1))))/2
    mx=img.max(axis=2); mn=img.min(axis=2)
    sat=float(np.mean(np.where(mx>1e-6,(mx-mn)/np.maximum(mx,1e-6),0)))
    return {"gradiente_dettaglio":round(grad,4),"saturazione":round(sat,4),
            "contrasto":round(float(g.std()),4),
            "clipping_alte":round(float(np.mean(img>0.98)),4)}

def main():
    mats=smart_materials()
    stats=export_maps(mats)
    names=list(mats.keys())
    cell=300; label_h=34
    sheet_w=cell*3; sheet_h=(cell+label_h)*2+70
    before=np.zeros((sheet_h,sheet_w,3),np.float32)
    after=np.zeros((sheet_h,sheet_w,3),np.float32)
    for i,name in enumerate(names):
        col,row=i%3,i//3
        y0=70+row*(cell+label_h); x0=col*cell
        before[y0:y0+cell,x0:x0+cell]=render_sphere(mats[name],cell,textured=False)
        after[y0:y0+cell,x0:x0+cell]=render_sphere(mats[name],cell,textured=True)
    combo=np.hstack([before,after])
    im=Image.fromarray((combo*255).astype(np.uint8))
    dr=ImageDraw.Draw(im)
    try: font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",26)
    except Exception: font=ImageFont.load_default()
    try: small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",19)
    except Exception: small=font
    dr.text((24,18),"PRIMA: colore piatto",fill=(255,220,120),font=font)
    dr.text((sheet_w+24,18),"DOPO: Substance AION PBR layer+generatori",fill=(140,255,210),font=font)
    for i,name in enumerate(names):
        col,row=i%3,i//3; y0=70+row*(cell+label_h)+cell+5; x0=col*cell
        dr.text((x0+10,y0),name,fill=(240,240,255),font=small)
        dr.text((sheet_w+x0+10,y0),name,fill=(240,240,255),font=small)
    im.save(os.path.join(OUT,"prima-dopo.png"))
    # contact mappe un materiale (roccia lava)
    alb,rgh,met,hgt,em,_=mats["roccia-lava-arena"]
    tiles=[alb,rgh[...,None].repeat(3,2),normal_from_height(hgt,2.2)*0.5+0.5,
           gen_ao(hgt)[...,None].repeat(3,2),em,hgt[...,None].repeat(3,2)]
    contact=np.hstack([np.vstack(tiles[:3]),np.vstack(tiles[3:])])
    Image.fromarray((np.clip(contact,0,1)*255).astype(np.uint8)).save(os.path.join(OUT,"contact-mappe-lava.png"))
    mb,ma=metrics(before),metrics(after)
    max_seam=max(v["seam_tile"] for v in stats.values())
    gate={
      "materiali_smart":len(names),"mappe_per_materiale":7,
      "mappe_totali":len(names)*7,"risoluzione_mappe":S,
      "prima":mb,"dopo":ma,
      "dettaglio_x":round(ma["gradiente_dettaglio"]/max(mb["gradiente_dettaglio"],1e-9),2),
      "seam_tile_max":max_seam,
      "benchmark_mechacat":{"saturazione":0.337,"gradiente":0.0562,"contrasto":0.155},
      "stats_materiali":stats,
      "criteri":{
        "dettaglio_almeno_2x": ma["gradiente_dettaglio"]>=2*mb["gradiente_dettaglio"],
        "saturazione_sopra_benchmark": ma["saturazione"]>=0.337,
        "contrasto_sopra_benchmark": ma["contrasto"]>=0.155,
        "clipping_sotto_8pct": ma["clipping_alte"]<0.08,
        "seam_tile_basso": max_seam<3.0,
        "mappe_complete": len(names)*7==42},
    }
    gate["PASS"]=all(gate["criteri"].values())
    with open(os.path.join(OUT,"gate.json"),"w") as f: json.dump(gate,f,indent=2,ensure_ascii=False)
    print(json.dumps(gate,indent=2,ensure_ascii=False))

if __name__=="__main__":
    main()
