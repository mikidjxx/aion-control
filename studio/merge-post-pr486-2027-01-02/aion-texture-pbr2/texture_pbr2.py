#!/usr/bin/env python3
"""Texture PBR originali AION: mappe tileable generate proceduralmente (rumore
periodico via FFT, nessun asset esterno), canali albedo/normal/roughness/AO/
metallic/emissive, proof sfere con shading GGX semplificato."""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw

OUT = os.path.dirname(os.path.abspath(__file__))
S = 256

def periodic_noise(rng, size=S, power=1.6, seed_freq=1):
    """Rumore tileable esatto: spettro con fasi casuali, decadimento 1/f."""
    fy = np.fft.fftfreq(size)[:, None] * size
    fx = np.fft.rfftfreq(size)[None, :] * size
    f = np.sqrt(fx**2 + fy**2); f[0, 0] = 1
    mag = 1.0 / (f ** power)
    mag[f < seed_freq] *= 0.25
    phase = rng.uniform(0, 2*np.pi, mag.shape)
    spec = mag * np.exp(1j*phase); spec[0, 0] = 0
    n = np.fft.irfft2(spec, s=(size, size))
    n = (n - n.min()) / (np.ptp(n) + 1e-9)
    return n.astype(np.float64)

def blur_wrap(a, r=2):
    k = np.exp(-0.5*(np.arange(-r, r+1)/ (r/1.5))**2); k /= k.sum()
    out = a.copy()
    for axis in (0, 1):
        out = np.apply_along_axis(lambda m: np.convolve(np.pad(m, r, mode='wrap'), k, mode='valid'), axis, out)
    return out

def normal_from_height(h, strength=2.2):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    n = np.dstack([-gx, gy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return (n*0.5+0.5)

def ramp(t, stops):
    """stops: lista (pos, rgb 0..1)."""
    t = np.clip(t, 0, 1); out = np.zeros(t.shape+(3,))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (t >= p0) & (t <= p1)
        a = np.where(m, (t-p0)/max(p1-p0, 1e-9), 0)[..., None]
        out = np.where(m[..., None], np.array(c0)*(1-a)+np.array(c1)*a, out)
    out[t < stops[0][0]] = stops[0][1]; out[t > stops[-1][0]] = stops[-1][1]
    return out

# nome: (palette, rough base/var, metallic, emissive palette o None, scala dettaglio)
MATERIALS = {
 "pelle-squalo": ([(0,(0.10,0.16,0.24)),(.5,(0.25,0.38,0.48)),(1,(0.55,0.68,0.72))], .32,.25, 0.0, None, 1.8),
 "criniera-oro": ([(0,(0.35,0.18,0.02)),(.5,(0.85,0.55,0.10)),(1,(1.0,0.85,0.35))], .38,.30, 0.85, None, 2.6),
 "pelo-gorilla": ([(0,(0.06,0.05,0.09)),(.5,(0.22,0.20,0.26)),(1,(0.48,0.44,0.50))], .82,.15, 0.0, None, 2.8),
 "basalto-arena": ([(0,(0.10,0.08,0.16)),(.5,(0.28,0.24,0.36)),(1,(0.55,0.50,0.62))], .90,.10, 0.0, None, 1.4),
 "lava-emissiva": ([(0,(0.08,0.02,0.02)),(.55,(0.45,0.08,0.02)),(.8,(0.95,0.35,0.03)),(1,(1.0,0.80,0.25))], .65,.25, 0.0,
                   [(0,(0,0,0)),(.6,(0.6,0.08,0)),(1,(1.0,0.55,0.08))], 1.2),
 "acqua-turchese": ([(0,(0.0,0.18,0.28)),(.5,(0.0,0.45,0.55)),(1,(0.35,0.85,0.85))], .12,.18, 0.0, None, 1.6),
}

def make_maps(seed=20270102):
    rng = np.random.default_rng(seed)
    maps = {}
    for name, (pal, rb, rv, metal, emis, det) in MATERIALS.items():
        base = periodic_noise(rng, power=1.7)
        fine = periodic_noise(rng, power=0.55)
        grain = periodic_noise(rng, power=0.15)
        h = np.clip(0.5+(0.45*base+0.35*fine+0.20*grain-0.5)*1.7, 0, 1)
        # strie direzionali per pelo/criniera (periodiche in x)
        if name in ("criniera-oro", "pelo-gorilla"):
            x = np.arange(S)[None, :]/S
            streak = 0.5+0.5*np.sin(2*np.pi*(24*x + 2.5*base))
            h = np.clip(0.65*h + 0.35*streak, 0, 1)
        albedo = ramp(np.clip(0.5+(0.55*h+0.45*fine-0.5)*1.6,0,1), pal)
        normal = normal_from_height(h, strength=det)
        rough = np.clip(rb + rv*(fine-0.5)*2, 0.03, 1.0)
        ao = np.clip(0.30 + 0.70*blur_wrap(h, 3), 0, 1)
        metallic = np.full((S,S), metal)
        emissive = ramp(np.clip((h-0.45)/0.55,0,1), emis) if emis else np.zeros((S,S,3))
        maps[name] = dict(albedo=albedo, normal=normal, roughness=rough,
                          ao=ao, metallic=metallic, emissive=emissive, height=h)
    return maps

def save_maps(maps):
    os.makedirs(os.path.join(OUT, "maps"), exist_ok=True)
    for name, m in maps.items():
        for ch in ("albedo","normal","emissive"):
            Image.fromarray((np.clip(m[ch],0,1)*255).astype(np.uint8)).save(
                os.path.join(OUT,"maps",f"{name}_{ch}.png"))
        for ch in ("roughness","ao","metallic","height"):
            Image.fromarray((np.clip(m[ch],0,1)*255).astype(np.uint8)).save(
                os.path.join(OUT,"maps",f"{name}_{ch}.png"))

def sample(tex, u, v):
    """Bilinear con wrap (tileable). tex HxW o HxWx3, u/v array 0..1*repeat."""
    h, w = tex.shape[:2]
    x = (u % 1.0)*w - 0.5; y = (v % 1.0)*h - 0.5
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
    fx = (x-x0)[..., None] if tex.ndim==3 else (x-x0)
    fy = (y-y0)[..., None] if tex.ndim==3 else (y-y0)
    x0 %= w; y0 %= h; x1 = (x0+1) % w; y1 = (y0+1) % h
    return (tex[y0,x0]*(1-fx)*(1-fy) + tex[y0,x1]*fx*(1-fy) +
            tex[y1,x0]*(1-fx)*fy + tex[y1,x1]*fx*fy)

def render(maps, textured=True, light_ang=0.6, W=540, H=960):
    yy0=np.linspace(0,1,H)[:,None]; img=np.zeros((H,W,3)); img[:]= (np.array([0.10,0.05,0.28])*(1-yy0[...,None])+np.array([0.38,0.10,0.22])*yy0[...,None])
    yy, xx = np.mgrid[0:H, 0:W]
    names = list(maps)
    L = np.array([math.cos(light_ang)*0.7, -0.55, 0.75]); L/=np.linalg.norm(L)
    V = np.array([0,0,1.0]); Hv = (L+V)/np.linalg.norm(L+V)
    for i, name in enumerate(names):
        cx = W*(0.26 if i%2==0 else 0.74); cy = H*(0.17+0.33*(i//2)); r = 130
        dx = (xx-cx)/r; dy = (yy-cy)/r; d2 = dx*dx+dy*dy; m = d2 < 1
        if not m.any(): continue
        nz = np.sqrt(np.clip(1-d2[m],0,1))
        N = np.column_stack([dx[m], dy[m], nz])
        mp = maps[name]
        if textured:
            u = (dx[m]*0.5+0.5)*4.5; v = (dy[m]*0.5+0.5)*4.5
            alb = sample(mp["albedo"], u, v)
            tn = sample(mp["normal"], u, v)*2-1
            # perturbazione tangente approssimata
            Np = N + 0.85*np.column_stack([tn[:,0], -tn[:,1], np.zeros_like(nz)])
            Np /= np.linalg.norm(Np, axis=1, keepdims=True)
            rough = sample(mp["roughness"], u, v); ao = sample(mp["ao"], u, v)
            emis = sample(mp["emissive"], u, v); metal = mp["metallic"][0,0]
        else:
            alb = np.tile(mp["albedo"].reshape(-1,3).mean(0), (m.sum(),1))
            Np = N; rough = np.full(m.sum(), float(mp["roughness"].mean()))
            ao = np.ones(m.sum()); emis = np.zeros((m.sum(),3)); metal = mp["metallic"][0,0]
        ndl = np.clip(Np@L, 0, 1); ndh = np.clip(Np@Hv, 0, 1)
        shin = 8 + 220*(1-rough)**2
        f0 = 0.04*(1-metal) + alb*metal
        spec = (ndh**shin)[:,None] * f0 * (0.4+0.6*(1-rough))[:,None] * 2.2
        fres = (1-nz)**3
        rim = fres[:,None]*np.array([0.45,0.25,0.65])*0.55
        col = alb*(0.10+1.55*ndl)[:,None]*ao[:,None] + spec + rim + emis*1.6
        img[m] = col
    img=np.clip((img-0.42)*1.35+0.42,0,1); g=img.mean(2,keepdims=True); img=g+(img-g)*1.60; return np.clip(img,0,1)

def metrics(img):
    g = img.mean(2)
    sat = float((img.max(2)-img.min(2)).mean())
    det = float((np.abs(np.diff(g,axis=1)).mean()+np.abs(np.diff(g,axis=0)).mean())/2)
    con = float(g.std())
    return dict(saturazione=round(sat,4), dettaglio=round(det,4), contrasto=round(con,4))

def seam_error(maps):
    errs = {}
    for name, m in maps.items():
        a = m["albedo"]
        ex = np.abs(a[:,0]-a[:,-1]).mean(); ey = np.abs(a[0,:]-a[-1,:]).mean()
        # confronto con salto interno medio: seam ok se simile
        ix = np.abs(np.diff(a,axis=1)).mean()
        errs[name] = dict(bordo=float(round((ex+ey)/2,4)), interno=float(round(ix,4)),
                          rapporto=float(round(((ex+ey)/2)/max(ix,1e-9),2)))
    return errs

if __name__ == "__main__":
    maps = make_maps(); save_maps(maps)
    before = render(maps, textured=False); after = render(maps, textured=True)
    mb, ma = metrics(before), metrics(after)
    seam = seam_error(maps)
    bench = dict(saturazione=0.337, dettaglio=0.0562, contrasto=0.155)
    soglie = dict(saturazione=0.30, dettaglio=0.025, contrasto=0.14)
    gate = {k: bool(ma[k] >= soglie[k]) for k in soglie}
    # prima/dopo affiancati con etichette
    combo = Image.new("RGB", (1080, 1020), (10,6,26))
    combo.paste(Image.fromarray((before*255).astype(np.uint8)), (0,60))
    combo.paste(Image.fromarray((after*255).astype(np.uint8)), (540,60))
    d = ImageDraw.Draw(combo)
    d.text((20,20), "PRIMA colori piatti", fill=(255,255,255))
    d.text((560,20), "DOPO texture PBR tileable", fill=(255,220,80))
    for i,name in enumerate(maps):
        x = 560; y = 60+int(960*(0.17+0.33*(i//2)))+132
        d.text((x+ (0 if i%2==0 else 250), y), name, fill=(255,255,255))
    combo.save(os.path.join(OUT,"prima-dopo.png"))
    # contact mappe un materiale
    m = maps["basalto-arena"]
    tiles = [m["albedo"], m["normal"], np.dstack([m["roughness"]]*3),
             np.dstack([m["ao"]]*3), maps["lava-emissiva"]["emissive"], maps["criniera-oro"]["albedo"]]
    contact = Image.new("RGB",(768,512),(0,0,0))
    for i,t in enumerate(tiles):
        contact.paste(Image.fromarray((np.clip(t,0,1)*255).astype(np.uint8)),
                      ((i%3)*256,(i//3)*256))
    contact.save(os.path.join(OUT,"contact-mappe.png"))
    out = dict(prima=mb, dopo=ma, benchmark_mecha_cat=bench, soglie_monitor=soglie,
               gate_pixel=gate, gate_pass=all(gate.values()), seam=seam,
               materiali=list(maps), mappe_per_materiale=7, risoluzione_mappa=S,
               tileable="rumore periodico FFT, wrap bilinear")
    json.dump(out, open(os.path.join(OUT,"gate.json"),"w"), indent=2, ensure_ascii=False)
    print(json.dumps(out, indent=2, ensure_ascii=False))
