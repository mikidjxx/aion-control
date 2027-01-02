"""AION AnimeTech3 - tecniche anime originali dentro il motore (CPU, zero dipendenze oltre numpy/PIL).

Meccanismi replicati originalmente dalle tecnologie anime (software gratis di riferimento:
OpenToonz BSD-3, Krita GPL-3, Synfig GPL-3, Pencil2D GPL-2, Blender Grease Pencil GPL-3;
nessun codice copiato, solo tecniche):
- cel_shade: bande tonali discrete 2-3 toni (cel shading anime) preservando tinta
- ink_lines: contorno inchiostro da gradiente Sobel (line art)
- impact_frame: frame impatto silhouette bianco/nero 1-2 frame al picco (sakuga)
- speed_lines: linee velocita radiali concentrate (shuchu-sen)
- smear: strisciata orizzontale sul movimento rapido (smear frame)
- on_twos: timing limitato anime, disegno tenuto 2 frame a 24fps (12 disegni/s)
- line_boil: vibrazione linea disegnata a mano (jitter subpixel deterministico)
- mouth_flap: timing bocca aperta/chiusa 3 pose per dialoghi/ruggiti
"""
import numpy as np
from PIL import Image

def _f(img): return np.asarray(img.convert("RGB")).astype(np.float32)/255.0
def _im(a): return Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8))

def cel_shade(img, bands=4, strength=0.55):
    a=_f(img); lum=(0.2126*a[...,0]+0.7152*a[...,1]+0.0722*a[...,2])[...,None]
    q=np.round(lum*(bands-1))/(bands-1)
    scale=np.where(lum>1e-4, q/np.maximum(lum,1e-4), 1.0)
    cel=np.clip(a*scale,0,1)
    return _im(a*(1-strength)+cel*strength)

def ink_lines(img, threshold=0.16, strength=0.75, color=(0.05,0.03,0.10)):
    a=_f(img); g=0.2126*a[...,0]+0.7152*a[...,1]+0.0722*a[...,2]
    gx=np.zeros_like(g); gy=np.zeros_like(g)
    gx[:,1:-1]=g[:,2:]-g[:,:-2]; gy[1:-1,:]=g[2:,:]-g[:-2,:]
    mag=np.sqrt(gx*gx+gy*gy)
    ink=np.clip((mag-threshold)*4.0,0,1)[...,None]*strength
    return _im(a*(1-ink)+np.array(color,dtype=np.float32)*ink)

def impact_frame(img, invert=False):
    a=_f(img); g=0.2126*a[...,0]+0.7152*a[...,1]+0.0722*a[...,2]
    sil=(g>np.percentile(g,62)).astype(np.float32)
    if invert: sil=1-sil
    out=np.stack([sil,sil*0.92,sil*0.75],axis=-1)  # bianco caldo su nero
    return _im(out)

def speed_lines(img, center=(0.5,0.45), count=90, strength=0.5, seed=7):
    a=_f(img); h,w=a.shape[:2]; rng=np.random.default_rng(seed)
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32)
    cx,cy=center[0]*w,center[1]*h
    ang=np.arctan2(yy-cy,xx-cx); rad=np.sqrt((xx-cx)**2+(yy-cy)**2)/max(w,h)
    # vettoriale: quantizza angolo in `count` settori, linea dove settore acceso (seed)
    sector=((ang+np.pi)/(2*np.pi)*count).astype(np.int32)%count
    on=(rng.random(count)<0.55).astype(np.float32)
    frac=((ang+np.pi)/(2*np.pi)*count)%1.0
    thin=np.exp(-((frac-0.5)*6)**2)
    lines=on[sector]*thin*np.clip((rad-0.18)*2.2,0,1)
    m=(lines*strength)[...,None]
    return _im(a*(1-m)+m)  # linee bianche

def smear(img, pixels=14, strength=0.45):
    a=_f(img); acc=a.copy(); n=5
    for i in range(1,n+1):
        acc+=np.roll(a, int(pixels*i/n), axis=1)
    blurred=acc/(n+1)
    return _im(a*(1-strength)+blurred*strength)

def line_boil(img, frame_idx, amp=1):
    dx=int(round(np.sin(frame_idx*2.7)*amp)); dy=int(round(np.cos(frame_idx*3.1)*amp))
    return Image.fromarray(np.roll(np.asarray(img), (dy,dx), axis=(0,1)))

def on_twos(frames, hold=2):
    """Timing anime: ogni disegno tenuto `hold` frame (24fps -> 12 disegni/s con hold=2)."""
    out=[]
    for f in frames: out.extend([f]*hold)
    return out

def mouth_flap(t, rate=6.0):
    """3 pose bocca anime: 0 chiusa, 1 media, 2 aperta (ciclo deterministico)."""
    phase=(t*rate)%3.0
    return int(phase)

REGISTRY={
 "cel_shade":"bande tonali 2-3 toni, tinta preservata",
 "ink_lines":"contorno inchiostro Sobel",
 "impact_frame":"silhouette impatto sakuga 1-2 frame",
 "speed_lines":"linee velocita radiali shuchu-sen",
 "smear":"strisciata movimento rapido",
 "on_twos":"timing limitato 12 disegni/s a 24fps",
 "line_boil":"vibrazione linea a mano",
 "mouth_flap":"bocca 3 pose dialoghi/ruggiti",
}
SOFTWARE_GRATIS={
 "OpenToonz":"BSD-3-Clause, xsheet/livelli studio anime (Ghibli), uso commerciale libero",
 "Krita":"GPL-3, pittura frame-by-frame + timeline animazione",
 "Synfig":"GPL-3, vettoriale tweening + ossa",
 "Pencil2D":"GPL-2, disegno a mano leggero raster/vettoriale",
 "Blender Grease Pencil":"GPL-3, 2D nel 3D, line art modifier",
 "Tahoma2D":"BSD-3, fork OpenToonz stop-motion",
}
DA_EVITARE="CACANi/Live2D/Spine/Moho: proprietari a pagamento, replicare solo meccanismi (inbetween, deform mesh) originalmente."
