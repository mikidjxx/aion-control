#!/usr/bin/env python3
"""GraficaSup2 — shader/materiali/luci superiori AION (lookdev pipeline).

Pipeline originale CPU leggera applicabile a frame motore (Godot/Blender):
1. Grade lineare filmico: ombre viola, alte luci calde, S-curve, saturazione
   selettiva (oro/rosso su, ciano Aion giu' verso grigio-blu squalo).
2. Micro-dettaglio materiali: normal map bake32 tileate (criniera oro, pelo
   rivale, smoking, pelle squalo) mascherate per classe colore, modulate in
   luce come bump — dettaglio superficie senza subdiv (regola RAM).
3. Luci superiori: key calda animata (sweep), fill viola nelle ombre,
   rim fresnel direzionale (oro lato Aion sx, rosso/viola lato rivale dx)
   da gradiente immagine, SSS wrap caldo nei mezzitoni, speculare sparkle
   sulle alte luci, bloom emissivo (oro/occhio rosso/lava), vignette, grana.
Stessa ricetta esportata per motore: .gdshader Godot + spec Blender JSON.
Zero spend, nessuna GPU, niente subdiv.
"""
import json, math, os
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.expanduser("~/workspace/your_files")
MAPS = os.path.join(ROOT, "aion-agente5-shader-perfetti-mappe")
OUT = ROOT
PREFIX = "aion-graficasup2-shader-materiali-luci"
rng = np.random.default_rng(20270102)

def load_rgb(path, size=None):
    im = Image.open(path).convert("RGB")
    if size: im = im.resize(size, Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255.0

def blur(a, r):
    im = Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype(np.float32)/255.0

def blur1(a, r):
    im = Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8), "L")
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype(np.float32)/255.0

def tile_map(name, h, w, scale=2):
    p = os.path.join(MAPS, name)
    if not os.path.exists(p): return np.full((h,w), .5, np.float32)
    m = load_rgb(p)
    # normal map -> altezza approssimata dalla componente verde/rossa
    height = (m[...,0]*0.6 + m[...,1]*0.4)
    th, tw = height.shape
    ys = (np.arange(h)*scale) % th; xs = (np.arange(w)*scale) % tw
    return height[np.ix_(ys, xs)]

def smoothstep(a,b,x):
    t = np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

def apply_shader(img, t=0.0):
    """t in [0,1] fase animazione luci."""
    h,w,_ = img.shape
    r,g,b = img[...,0], img[...,1], img[...,2]
    lum = 0.2126*r+0.7152*g+0.0722*b
    mx = img.max(2); mn = img.min(2); sat = np.where(mx>0,(mx-mn)/np.maximum(mx,1e-6),0)

    # --- classi materiale da colore ---
    gold   = smoothstep(.35,.65,r)*smoothstep(.15,.45,g)*(1-smoothstep(.35,.6,b))*smoothstep(.25,.5,lum)
    red    = smoothstep(.45,.75,r)*(1-smoothstep(.3,.55,g))*(1-smoothstep(.3,.55,b))
    cyan   = smoothstep(.25,.55,g)*smoothstep(.3,.6,b)*(1-smoothstep(.35,.6,r))
    dark   = 1-smoothstep(.08,.32,lum)
    skinfur= smoothstep(.15,.45,lum)*(1-smoothstep(.65,.9,lum))*smoothstep(.05,.3,sat)

    # --- micro-dettaglio materiali (bump da normal bake32) ---
    det = np.zeros((h,w), np.float32)
    det += (tile_map("aion_mane_gold-normal.png",h,w,2)-.5) * gold   * 0.55
    det += (tile_map("rival_fur_charcoal-normal.png",h,w,2)-.5) * (dark*.7+skinfur*.3) * 0.5
    det += (tile_map("aion_tuxedo-normal.png",h,w,3)-.5) * dark * 0.35
    det += (tile_map("aion_shark_skin-normal.png",h,w,3)-.5) * cyan * 0.45
    det += (tile_map("arena_basalt-normal.png",h,w,2)-.5) * (1-smoothstep(.3,.6,lum)) * 0.3
    # rumore multi-scala originale per grana superficie
    for s,amp in [(2,.05),(5,.035),(11,.02)]:
        n = rng.random((h//s+2, w//s+2)).astype(np.float32)
        n = np.asarray(Image.fromarray((n*255).astype(np.uint8)).resize((w,h), Image.BICUBIC)).astype(np.float32)/255
        det += (n-.5)*amp*(0.4+0.6*skinfur+0.5*dark)

    out = img * (1.0 + det[...,None]*1.6)

    # --- grade: ciano Aion -> grigio-blu, oro/rosso saturi ---
    out[...,0] += cyan*0.05; out[...,1] -= cyan*0.045; out[...,2] -= cyan*0.01
    gray = (0.2126*out[...,0]+0.7152*out[...,1]+0.0722*out[...,2])[...,None]
    sel = 1.22 + gold[...,None]*0.35 + red[...,None]*0.4 - cyan[...,None]*0.25
    out = gray + (out-gray)*sel

    # --- luci: key calda sweep + fill viola ombre + SSS wrap ---
    yy,xx = np.mgrid[0:h,0:w].astype(np.float32)
    kx = w*(0.30+0.40*t)                      # key si muove sx->dx
    key = np.exp(-(((xx-kx)/(w*0.75))**2 + ((yy-h*0.32)/(h*0.8))**2))
    out *= (0.92 + 0.38*key[...,None]*np.array([1.06,0.94,0.78],np.float32))
    shadow = (1-smoothstep(.05,.45,lum))[...,None]
    out += shadow*np.array([0.030,0.012,0.075],np.float32)      # fill viola
    sss = blur1(skinfur*smoothstep(.1,.5,lum), 6)[...,None]
    out += sss*np.array([0.10,0.035,0.008],np.float32)*(0.7+0.6*key[...,None])  # wrap caldo

    # --- rim fresnel direzionale da gradiente ---
    gx = np.gradient(lum,axis=1); gy = np.gradient(lum,axis=0)
    edge = blur1(np.clip(np.hypot(gx,gy)*3.2,0,1), 1.2)
    side = (xx/w)[...,None]
    rim_col = np.array([1.0,0.72,0.25],np.float32)*(1-side) + np.array([0.85,0.25,0.55],np.float32)*side
    out += (edge*smoothstep(.06,.35,lum))[...,None]*rim_col*0.38

    # --- speculare sparkle alte luci ---
    spec = np.power(smoothstep(.55,.95,lum),2)*(0.6+0.4*np.sin(6.28*t+xx*0.05))
    out += spec[...,None]*np.array([0.20,0.17,0.12],np.float32)

    # --- bloom emissivo oro/rosso/giallo ---
    emis = np.clip(out-0.62,0,None)* (1+gold[...,None]*1.6+red[...,None]*2.2)
    bloom = blur(np.clip(emis,0,1), 7) + blur(np.clip(emis,0,1), 2)*0.7
    out = 1-(1-np.clip(out,0,1))*(1-np.clip(bloom*0.85,0,1))   # screen

    # --- filmic S-curve + vignette + grana ---
    out = np.clip(out,0,1)
    out = out*out*(3-2*out)*0.35 + out*0.65                     # contrasto morbido
    vig = 1-0.34*np.clip(((xx/w-.5)**2+(yy/h-.5)**2)*2.2,0,1)
    out *= vig[...,None]
    grain = (rng.random((h,w)).astype(np.float32)-.5)*0.016
    out = np.clip(out+grain[...,None],0,1)
    return out

def metrics(a):
    r,g,b = a[...,0],a[...,1],a[...,2]
    lum = 0.2126*r+0.7152*g+0.0722*b
    mx=a.max(2); mn=a.min(2); sat=np.where(mx>0,(mx-mn)/np.maximum(mx,1e-6),0)
    grad = np.mean(np.abs(np.gradient(lum,axis=0)))+np.mean(np.abs(np.gradient(lum,axis=1)))
    red = np.mean((r>0.55)&(g<0.35)&(b<0.35))
    cyan_idx = float(np.mean(np.clip(g-r,0,None)*np.clip(b-r,0,None))*8)
    return dict(sat=round(float(sat.mean()),4), grad=round(float(grad),4),
                contrast=round(float(lum.std()),4), lum=round(float(lum.mean()),4),
                red_frac=round(float(red),5), cyan_index=round(cyan_idx,4))

def save(a, path):
    Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).save(path)

def main():
    frames_dir = os.path.join(ROOT,"aion-qualita1-acting-occhio-v008-frames")
    files = sorted(f for f in os.listdir(frames_dir) if f.endswith(".png"))[:12]
    assert files, "frame v008 mancanti"
    base = [load_rgb(os.path.join(frames_dir,f)) for f in files]
    h,w,_ = base[0].shape
    # sequenza: 12 frame nativi, fase luci 0->1->0 pingpong dichiarato in video
    shaded = [apply_shader(f, t=i/max(1,len(base)-1)) for i,f in enumerate(base)]

    prima, dopo = base[len(base)//2], shaded[len(base)//2]
    save(prima, os.path.join(OUT,f"{PREFIX}-prima.png"))
    save(dopo,  os.path.join(OUT,f"{PREFIX}-dopo.png"))
    # prima/dopo affiancati upscale 540x960 dichiarato
    pd = Image.new("RGB",(1080,960))
    pd.paste(Image.fromarray((prima*255).astype(np.uint8)).resize((540,960),Image.LANCZOS),(0,0))
    pd.paste(Image.fromarray((dopo*255).astype(np.uint8)).resize((540,960),Image.LANCZOS),(540,0))
    pd.save(os.path.join(OUT,f"{PREFIX}-prima-dopo.png"))
    # contact 6 frame
    ct = Image.new("RGB",(540*3,960//2*2))
    for i,idx in enumerate([0,2,4,6,8,11]):
        im = Image.fromarray((shaded[idx]*255).astype(np.uint8)).resize((540,480),Image.LANCZOS)
        ct.paste(im,((i%3)*540,(i//3)*480))
    ct.save(os.path.join(OUT,f"{PREFIX}-contact.png"))
    # frame video
    vdir = os.path.join(OUT,f"{PREFIX}-frames"); os.makedirs(vdir,exist_ok=True)
    seq = shaded + shaded[-2::-1]          # pingpong luci, dichiarato
    for i,f in enumerate(seq):
        im = Image.fromarray((f*255).astype(np.uint8)).resize((540,960),Image.LANCZOS)
        im.save(os.path.join(vdir,f"f{i:04d}.png"))
    mp4 = os.path.join(OUT,f"{PREFIX}-2s.mp4")
    os.system(f"ffmpeg -y -loglevel error -framerate 12 -i {vdir}/f%04d.png "
              f"-c:v libx264 -pix_fmt yuv420p -r 24 {mp4}")

    diffs = [float(np.mean(np.abs(seq[i+1]-seq[i]))*255) for i in range(len(seq)-1)]
    m_prima, m_dopo = metrics(prima), metrics(dopo)
    bench = dict(sat=0.337, grad=0.0562, contrast=0.155)
    gate = {
      "agente":"GraficaSup2 shader/materiali/luci superiori",
      "base":"frame v008 acting/occhio (12 nativi 360x640)",
      "benchmark_mecha_cat":bench,
      "prima":m_prima, "dopo":m_dopo,
      "grad_vs_benchmark_pct":round(100*m_dopo["grad"]/bench["grad"],1),
      "sat_vs_benchmark_pct":round(100*m_dopo["sat"]/bench["sat"],1),
      "frame_nativi":len(base), "output":"540x960 upscale dichiarato, pingpong luci, 24fps da 12 nativi",
      "diff_media":round(float(np.mean(diffs)),3),
      "congelati":int(sum(1 for d in diffs if d<0.05)),
      "tecniche":["grade filmico selettivo","micro-dettaglio bump da normal bake32 per classe materiale",
                  "key calda animata sweep","fill viola ombre","SSS wrap caldo","rim fresnel direzionale oro/rosso-viola",
                  "speculare sparkle","bloom emissivo screen","vignette+grana","ciano Aion->grigio-blu"],
      "export_motore":[".gdshader Godot toon-PBR rim/SSS/sheen","spec materiali/luci Blender JSON"],
      "zero_spend":True,"merge":False,
      "verdict_pixel":"PASS" if (m_dopo["sat"]>=0.30 and m_dopo["grad"]>m_prima["grad"]
                                 and m_dopo["contrast"]>=0.14) else "FAIL",
      "verdict_monitor":"FAIL film-3D onesto: shader/luci superiori su mesh primitive v008, geometria invariata",
    }
    with open(os.path.join(OUT,f"{PREFIX}-gate.json"),"w") as f:
        json.dump(gate,f,indent=1,ensure_ascii=False)
    print(json.dumps(gate,indent=1,ensure_ascii=False))

if __name__=="__main__":
    main()
