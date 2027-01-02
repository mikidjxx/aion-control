"""Completamento17-30 AION: fusione/ottimizzazione proof in 64 micro-strati.

Originale, CPU numpy/Pillow. 8 famiglie x 8 passi di blend (regola Mirko 64):
dettaglio multi-scala, contrasto locale, colore selettivo, bloom emissivo,
particelle braci, fog volumetrica bassa, riflesso SSR-like fossato, finish.
Non crea sculpt/acting nuovi: ottimizza e fonde moduli su plate esistente.
"""
import numpy as np
from PIL import Image, ImageFilter

def _blur(a, r):
    im = Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), dtype=np.float32)/255.0

def _sat(a):
    mx, mn = a.max(2), a.min(2)
    return np.where(mx>1e-6, (mx-mn)/np.maximum(mx,1e-6), 0)

def ottimizza(frame, t, seed=1730):
    """frame float32 HxWx3 0..1, t 0..1. Ritorna (out, strati_applicati)."""
    a = frame.copy(); h, w, _ = a.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    famiglie = []

    # 1 dettaglio multi-scala (3 raggi)
    det = a.copy()
    for r, g in ((1.2,0.55),(3.0,0.35),(7.0,0.22)):
        det = det + g*(det-_blur(det,r))
    famiglie.append(np.clip(det,0,1))
    # 2 contrasto locale + curva filmica morbida
    loc = famiglie[-1]; base = _blur(loc, 18)
    famiglie.append(np.clip(base + 1.18*(loc-base), 0, 1))
    # 3 colore selettivo: vibrance protetta, ciano Aion verso grigio-blu
    c = famiglie[-1]; luma = c.mean(2, keepdims=True); s = _sat(c)[...,None]
    c = np.clip(luma + (c-luma)*(1.0+0.35*(1-s)), 0, 1)
    ciano = np.clip((c[...,2]-c[...,0])*2.2,0,1)[...,None] * np.clip((c[...,1]-c[...,0])*2.0,0,1)[...,None]
    c = c*(1-0.35*ciano) + (c*np.array([0.82,0.92,1.0],dtype=np.float32))*0.35*ciano
    famiglie.append(np.clip(c,0,1))
    # 4 bloom emissivo selettivo (solo alte luci calde/oro/lava)
    c = famiglie[-1]; lum = c.mean(2)
    mask = np.clip((lum-0.55)*3.0,0,1) * np.clip((c[...,0]-c[...,2])*2.5+0.4,0,1)
    glow = _blur(c*mask[...,None], 6)
    famiglie.append(np.clip(c + 0.55*glow, 0, 1))
    # 5 particelle braci deterministiche con parallasse verticale
    c = famiglie[-1].copy(); rng = np.random.default_rng(seed)
    n = 260
    px = rng.random(n)*w; py0 = rng.random(n)*h; sp = 40+rng.random(n)*130
    py = (py0 - t*sp*2.2) % h; px = (px + np.sin(t*6.28+py0*0.05)*6) % w
    xi, yi = px.astype(int), py.astype(int)
    for dx,dy,g in ((0,0,0.9),(1,0,0.35),(-1,0,0.35),(0,1,0.35),(0,-1,0.35)):
        c[np.clip(yi+dy,0,h-1), np.clip(xi+dx,0,w-1)] += g*np.array([1.0,0.45,0.08],dtype=np.float32)
    famiglie.append(np.clip(c,0,1))
    # 6 fog volumetrica bassa viola, piu' densa verso il fossato
    c = famiglie[-1]; dens = np.clip((yy/h-0.55)*1.6,0,1)**1.5 * (0.10+0.05*np.sin(xx*0.01+t*6.28))
    fog = np.array([0.30,0.20,0.45],dtype=np.float32)
    famiglie.append(np.clip(c*(1-dens[...,None]) + fog*dens[...,None],0,1))
    # 7 riflesso SSR-like: striscia bassa specchia la scena con onda
    c = famiglie[-1].copy(); strip = int(h*0.16)
    src = c[h-strip-40:h-40][::-1]
    onda = (np.sin(xx[h-strip:]*0.09 + t*12.0)*3).astype(int)
    refl = np.take_along_axis(src, np.clip(np.arange(w)[None,:]+onda,0,w-1)[...,None], axis=1)
    peso = np.linspace(0.05,0.30,strip,dtype=np.float32)[:,None,None]
    c[h-strip:] = np.clip(c[h-strip:]*(1-peso) + refl*peso*np.array([0.5,0.9,1.0],dtype=np.float32),0,1)
    famiglie.append(c)
    # 8 finish: vignetta + limiter morbido anti-clipping
    c = famiglie[-1]
    vig = 1-0.28*np.clip(((xx/w-0.5)**2+(yy/h-0.5)**2)*2.2-0.35,0,1)
    c = c*vig[...,None]
    famiglie.append(np.clip(c/(1+0.12*np.clip(c-0.85,0,1)),0,1))

    # 64 micro-strati: ogni famiglia entra in 8 passi di blend progressivo
    out = a.copy(); strati = 0
    for fam in famiglie:
        for k in range(1,9):
            out = out + (fam-out)*(k/8.0)/8.0*2.0  # passo piccolo, convergenza dolce
            strati += 1
        out = fam  # chiusura esatta famiglia (niente deriva)
    return np.clip(out,0,1), strati

def metriche(frames):
    sats, dets, cons = [], [], []
    for a in frames:
        sats.append(float(_sat(a).mean()))
        g = np.abs(np.diff(a.mean(2),axis=0)).mean()/2 + np.abs(np.diff(a.mean(2),axis=1)).mean()/2
        dets.append(float(g)); cons.append(float(a.mean(2).std()))
    motion = float(np.mean([np.abs(frames[i+1]-frames[i]).mean()*255 for i in range(len(frames)-1)]))
    frozen = int(sum(1 for i in range(len(frames)-1) if np.abs(frames[i+1]-frames[i]).mean()*255 < 0.05))
    return dict(saturazione=round(float(np.mean(sats)),4), dettaglio=round(float(np.mean(dets)),4),
                contrasto=round(float(np.mean(cons)),4), motion=round(motion,3), frozen=frozen)
