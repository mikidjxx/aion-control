#!/usr/bin/env python3
"""
AION PostProcessing1 — logiche di post-processing integrate dentro AION.
Codice originale (numpy BSD + Pillow HPND), nessun codice/asset proprietario.

Meccanismi generici replicati dalle app di riferimento (solo logica, non copia):
- DaVinci Resolve : lift/gamma/gain, qualifier HSL, curve, scopes, soft clipping
- Nuke            : lavoro in lineare float32, grade, glow, merge screen/add
- Blender Comp.   : glare/bloom multi-scala, lens distortion, vignetta
- Unreal / Unity  : ACES filmic, bloom soft-knee, chromatic aberration, grain, vignette
- After Effects   : adjustment layer stack non distruttivo, bypass per nodo
- FFmpeg          : eq/hue/unsharp/vignette/noise come riferimento di parita'
Regola Mirko: 64 micro-strati (8 gruppi x 8 passi) invece di 7 filtri grossi,
compilati con interpolazione per precisione e clipping controllato.
Invarianti AION: via ciano su Aion, oro criniera/cravatta protetto, occhio
destro anatomico rivale rosso non desaturato, niente testo aggiunto.
"""
import hashlib, json
import numpy as np
from PIL import Image, ImageFilter

# ---------- utilita' colore ----------
def srgb_to_linear(x): return np.where(x <= 0.04045, x/12.92, ((x+0.055)/1.055)**2.4)
def linear_to_srgb(x):
    x = np.clip(x, 0, None)
    return np.where(x <= 0.0031308, x*12.92, 1.055*np.power(x, 1/2.4)-0.055)
def luma(x): return x @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
def aces(x):  # approssimazione filmica ACES (Krzysztof Narkowicz, formula pubblica)
    return np.clip((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14), 0, 1)
def blur_np(x, r):
    im = Image.fromarray((np.clip(x,0,1)*255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32)/255.0
def hsv_shift(rgb, hue_deg=0.0, sat_mul=1.0, val_mul=1.0):
    # conversione HSV vettoriale semplice
    mx, mn = rgb.max(-1), rgb.min(-1); d = mx-mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    r, g, b = rgb[...,0], rgb[...,1], rgb[...,2]
    idx = m & (mx == r); h[idx] = ((g-b)[idx]/d[idx]) % 6
    idx = m & (mx == g); h[idx] = (b-r)[idx]/d[idx] + 2
    idx = m & (mx == b); h[idx] = (r-g)[idx]/d[idx] + 4
    h = (h/6.0 + hue_deg/360.0) % 1.0
    s = np.where(mx > 1e-6, d/np.maximum(mx,1e-6), 0) * sat_mul
    v = mx * val_mul
    i = (h*6).astype(int) % 6; f = h*6 - np.floor(h*6)
    p, q, t = v*(1-s), v*(1-f*s), v*(1-(1-f)*s)
    # selezione per settore senza stack gigante (VM contesa)
    rr = np.select([i==0,i==1,i==2,i==3,i==4],[v,q,p,p,t],default=v)
    gg = np.select([i==0,i==1,i==2,i==3,i==4],[t,v,v,q,p],default=p)
    bb = np.select([i==0,i==1,i==2,i==3,i==4],[p,p,t,v,v],default=q)
    return np.clip(np.stack([rr,gg,bb],-1),0,1), h, np.clip(s,0,1), v

# ---------- nodi (adjustment stack non distruttivo) ----------
def node_exposure_wb(x, p, ctx):
    x = x * (2.0 ** p.get("ev", 0.12))
    x = x * np.array(p.get("wb", [1.03, 1.0, 0.96]), np.float32)  # caldo, via ciano
    return x
def node_lift_gamma_gain(x, p, ctx):
    lift = np.array(p.get("lift", [0.004,0.002,0.010]), np.float32)
    gamma = np.array(p.get("gamma", [0.96,0.97,1.02]), np.float32)
    gain = np.array(p.get("gain", [1.06,1.02,0.97]), np.float32)
    x = x*gain + lift*(1-x)
    return np.power(np.clip(x,0,None), gamma)
def node_contrast_curve(x, p, ctx):
    pivot, c = p.get("pivot",0.42), p.get("contrast",1.14)
    x = (x-pivot)*c + pivot
    # S-curve morbida (toe/shoulder, niente clipping duro)
    x = x + p.get("scurve",0.10)*np.sin(np.clip(x,0,1)*np.pi)*(x-0.5)*2*0.5
    return x
def node_qualifier_aion(x, p, ctx):
    """Qualifier HSL: ciano/teal -> grigio-blu profondo; oro e rosso protetti/boost."""
    rgb = np.clip(linear_to_srgb(np.clip(x,0,1)),0,1)
    _, h, s, v = hsv_shift(rgb)
    out = rgb.copy()
    # teal/ciano (hue ~0.45-0.58): desatura e scurisci leggermente
    teal = np.exp(-((h-0.52)/0.07)**2) * np.clip(s*1.6,0,1)
    gray = luma(rgb)[...,None]
    out = out*(1-0.45*teal[...,None]) + (gray*np.array([0.82,0.92,1.08],np.float32))*(0.45*teal[...,None])
    # oro (hue ~0.10-0.16): boost saturazione/valore
    gold = np.exp(-((h-0.13)/0.045)**2) * np.clip(s*1.8,0,1)
    out = out*(1+0.18*gold[...,None]) + np.array([0.05,0.03,-0.02],np.float32)*gold[...,None]
    # rosso occhio rivale (hue ~0/1, sat alta): proteggi
    red = (np.exp(-((h-0.0)/0.03)**2)+np.exp(-((h-1.0)/0.03)**2)) * np.clip((s-0.45)*2.2,0,1)
    out = out + np.array([0.10,-0.03,-0.03],np.float32)*np.clip(red,0,1)[...,None]
    return srgb_to_linear(np.clip(out,0,1))
def node_vibrance(x, p, ctx):
    rgb = np.clip(linear_to_srgb(np.clip(x,0,1)),0,1)
    _,_,s,_ = hsv_shift(rgb)
    amt = p.get("vibrance",0.22) * (1-s)[...,None] + p.get("saturation",0.06)
    gray = luma(rgb)[...,None]
    return srgb_to_linear(np.clip(gray + (rgb-gray)*(1+amt),0,1))
def node_aces(x, p, ctx):
    filmic = aces(np.clip(x,0,None) * p.get("aces_gain",1.05))
    display = linear_to_srgb(np.clip(x,0,1))
    mix = p.get("mix",0.55)  # ACES dosato: niente crush su plate gia' gradate
    return display*(1-mix) + filmic*mix
def node_bloom_halation(x, p, ctx):
    lum = luma(x)
    thr, knee = p.get("threshold",0.62), p.get("knee",0.25)
    soft = np.clip((lum-thr+knee)/(2*knee),0,1)**2
    hi = x * soft[...,None]
    bloom = blur_np(np.clip(hi,0,1),3)*0.55 + blur_np(np.clip(hi,0,1),9)*0.35 + blur_np(np.clip(hi,0,1),22)*0.25
    x = 1-(1-np.clip(x,0,1))*(1-np.clip(bloom*p.get("bloom",0.55),0,1))  # screen
    hal = blur_np(np.clip(hi,0,1),6) * np.array([1.0,0.38,0.16],np.float32)  # halation calda
    return x + hal*p.get("halation",0.16)
def node_local_detail(x, p, ctx):
    base = blur_np(np.clip(x,0,1),2.2)
    detail = x - base
    lum = luma(x)[...,None]
    protect = 1-np.clip(np.abs(lum-0.5)*1.4,0,0.65)  # niente halo su alte/basse luci
    return x + detail*p.get("detail",0.85)*protect
def node_chromatic_vignette(x, p, ctx):
    h,w = x.shape[:2]
    yy,xx = np.mgrid[0:h,0:w].astype(np.float32)
    cx,cy = (w-1)/2,(h-1)/2
    r2 = ((xx-cx)/cx)**2 + ((yy-cy)/cy)**2
    # CA radiale: sposta R/B di ~1px ai bordi (campionamento nearest vettoriale)
    shift = (np.sqrt(r2)*p.get("ca_px",1.1)).astype(int)
    xi = np.clip(xx.astype(int),0,w-1)
    out = x.copy()
    out[...,0] = x[yy.astype(int), np.clip(xi+shift,0,w-1), 0]
    out[...,2] = x[yy.astype(int), np.clip(xi-shift,0,w-1), 2]
    vig = 1 - p.get("vignette",0.30)*np.clip(r2-0.35,0,None)**1.15
    return out*np.clip(vig,0.45,1)[...,None]
def node_grain_dither(x, p, ctx):
    rng = np.random.default_rng(20270102 + ctx.get("frame",0)*7919)
    g = rng.normal(0, p.get("grain",0.012), x.shape[:2]).astype(np.float32)
    lum = luma(x)
    mask = 1-np.abs(lum-0.45)*1.1  # grana nei mezzitoni, non sulle alte luci
    x = x + (g*np.clip(mask,0.15,1))[...,None]
    dith = (rng.random(x.shape[:2]).astype(np.float32)-0.5)/255.0  # anti-banding
    return x + dith[...,None]

NODES = {
 "exposure_wb": node_exposure_wb, "lift_gamma_gain": node_lift_gamma_gain,
 "contrast_curve": node_contrast_curve, "qualifier_aion": node_qualifier_aion,
 "vibrance": node_vibrance, "aces": node_aces,
 "bloom_halation": node_bloom_halation, "local_detail": node_local_detail,
 "chromatic_vignette": node_chromatic_vignette, "grain_dither": node_grain_dither,
}
# Stack di default: ordine da color pipeline professionale
DEFAULT_STACK = [
 {"node":"exposure_wb","params":{"ev":0.22,"wb":[1.02,1.0,0.97]}},
 {"node":"lift_gamma_gain","params":{}},
 {"node":"qualifier_aion","params":{}},
 {"node":"contrast_curve","params":{"contrast":1.03,"scurve":0.03}},
 {"node":"vibrance","params":{"vibrance":0.05,"saturation":-0.08}},
 {"node":"aces","params":{"aces_gain":1.18,"mix":0.55}},
 {"node":"bloom_halation","params":{"threshold":0.62,"bloom":0.32,"halation":0.07}},
 {"node":"local_detail","params":{"detail":0.38}},
 {"node":"chromatic_vignette","params":{"ca_px":0.7,"vignette":0.14}},
 {"node":"grain_dither","params":{"grain":0.006}},
]

class PostStack:
    """Adjustment stack con bypass, hash cache e 64 micro-strati compilati."""
    def __init__(self, stack=None, micro_steps=64):
        self.stack = stack or [dict(s) for s in DEFAULT_STACK]
        self.micro_steps = micro_steps
        self._cache = {}
    def fingerprint(self):
        return hashlib.sha256(json.dumps(self.stack,sort_keys=True).encode()).hexdigest()[:16]
    def apply(self, rgb_u8, frame=0):
        x = srgb_to_linear(rgb_u8.astype(np.float32)/255.0)
        ctx = {"frame": frame}
        # 64 micro-strati: ogni nodo applicato a passi interpolati (precisione Mirko)
        per_node = max(1, self.micro_steps // max(1,len(self.stack)))
        for item in self.stack:
            if item.get("bypass"): continue
            fn = NODES[item["node"]]; params = item.get("params",{})
            target = fn(x.copy(), params, ctx)
            for i in range(1, per_node+1):  # blend progressivo = micro-strati
                x = x + (target-x)*(1.0/(per_node-i+1))
        return (np.clip(x,0,1)*255).round().astype(np.uint8)
    def to_json(self): return json.dumps({"stack":self.stack,"micro_steps":self.micro_steps,
                                          "fingerprint":self.fingerprint()}, indent=2)

# ---------- scopes / gate ----------
def metrics(rgb_u8):
    x = rgb_u8.astype(np.float32)/255.0
    mx, mn = x.max(-1), x.min(-1)
    sat = float(np.where(mx>1e-6,(mx-mn)/np.maximum(mx,1e-6),0).mean())
    g = luma(x)
    detail = float((np.abs(np.diff(g,axis=1)).mean()+np.abs(np.diff(g,axis=0)).mean())/2)
    contrast = float(g.std())
    clip_hi = float((x>=0.996).mean()); clip_lo = float((x<=0.004).mean())
    return {"saturazione":round(sat,4),"dettaglio":round(detail,4),
            "contrasto":round(contrast,4),"clip_alte_pct":round(clip_hi*100,2),
            "clip_basse_pct":round(clip_lo*100,2),"luma_media":round(float(g.mean()),4)}
BENCH = {"saturazione":0.337,"dettaglio":0.0562,"contrasto":0.155}  # Mecha Cat
SOGLIE = {"saturazione":0.30,"dettaglio":0.025,"contrasto":0.14}   # monitor

if __name__ == "__main__":
    print(PostStack().to_json())
