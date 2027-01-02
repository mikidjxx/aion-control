"""Completamento18-30: ottimizzatore finishing AION a 64 micro-strati.
Cerca automaticamente i parametri (griglia deterministica) che massimizzano
il dettaglio verso il benchmark Mecha Cat senza clipping/saturazione eccessiva,
poi applica 8 famiglie x 8 micro-passi (regola Mirko 64 strati).
Originale, numpy+Pillow, zero GPU, nessun codice esterno.
"""
import itertools, json
import numpy as np
from PIL import Image, ImageFilter

BENCH = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
SOGLIA_DETTAGLIO = 0.025

def blur(a, r):
    # blur economico down/up-sample (VM contesa): equivalente morbido per dettaglio/bloom
    h, w = a.shape[:2]
    k = max(2, int(r*2))
    im = Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8))
    small = im.resize((max(8,w//k), max(8,h//k)), Image.BILINEAR)
    return np.asarray(small.resize((w,h), Image.BILINEAR), dtype=np.float64)/255.0

def metriche(a):
    mx, mn = a.max(2), a.min(2)
    sat = float(np.mean(np.where(mx>1e-6,(mx-mn)/np.maximum(mx,1e-6),0)))
    g = a.mean(2)
    det = float((np.abs(np.diff(g,axis=1)).mean()+np.abs(np.diff(g,axis=0)).mean())/2)
    con = float(g.std())
    clip = float(np.mean((a>=0.999)|(a<=0.001)))
    return {"saturazione":round(sat,4),"dettaglio":round(det,4),
            "contrasto":round(con,4),"clipping":round(clip,4)}

def famiglia(a, nome, p):
    """Una famiglia di finishing a piena forza; i micro-passi interpolano."""
    if nome=="esposizione":
        return np.clip(a*p["exp"],0,1)
    if nome=="qualifier":  # via ciano Aion -> grigio-blu, oro/rosso protetti
        r,g,b = a[...,0],a[...,1],a[...,2]
        ciano = np.clip((np.minimum(g,b)-r)*3,0,1)[...,None]
        target = a*np.array([1.06,0.92,1.02])
        return np.clip(a*(1-ciano*p["qual"])+target*ciano*p["qual"],0,1)
    if nome=="vibrance":
        g = a.mean(2,keepdims=True)
        return np.clip(g+(a-g)*(1+p["vib"]),0,1)
    if nome=="dettaglio":  # multi-scala 3 raggi, in scena (non grana)
        out = a.copy()
        for r,w in ((1,0.55),(2.5,0.35),(6,0.25)):
            out = out + (a-blur(a,r))*w*p["det"]
        return np.clip(out,0,1)
    if nome=="contrasto":  # S-curve morbida
        x = np.clip(a,0,1); s = x*x*(3-2*x)
        return np.clip(x*(1-p["con"])+s*p["con"],0,1)
    if nome=="bloom":  # solo alte luci emissive (lava/oro/occhio)
        hi = np.clip(a-0.72,0,1)/0.28
        return np.clip(a+blur(hi*a,4)*p["bloom"],0,1)
    if nome=="atmosfera":  # viola nelle ombre, profondita'
        g = a.mean(2,keepdims=True)
        ombra = np.clip(1-g*2.2,0,1)
        return np.clip(a+ombra*np.array([0.05,0.0,0.09])*p["atm"],0,1)
    if nome=="vignetta":
        h,w = a.shape[:2]
        y,x = np.mgrid[0:h,0:w]
        d = ((x-w/2)/(w/2))**2+((y-h/2)/(h/2))**2
        return np.clip(a*(1-p["vig"]*np.clip(d-0.55,0,1))[...,None],0,1)
    raise ValueError(nome)

FAMIGLIE = ["esposizione","qualifier","vibrance","dettaglio",
            "contrasto","bloom","atmosfera","vignetta"]

def applica_64(a, p):
    """64 micro-strati: 8 famiglie x 8 passi di interpolazione 1/8."""
    for nome in FAMIGLIE:
        pieno = famiglia(a, nome, p)
        for i in range(8):
            a = a + (pieno-a)/ (8-i) * 1.0 if i<7 else pieno
            # interpolazione progressiva: passo max ~1/8 della famiglia
            a = np.clip(a,0,1)
    return a

def punteggio(m):
    """Score pixel 0-100 vs benchmark, penalita' clipping/saturazione eccessiva."""
    s = (min(m["saturazione"]/BENCH["saturazione"],1)*30
         + min(m["dettaglio"]/BENCH["dettaglio"],1)*45
         + min(m["contrasto"]/BENCH["contrasto"],1)*25)
    s -= max(0,m["clipping"]-0.08)*200
    s -= max(0,m["saturazione"]-0.60)*60
    return round(float(s),2)

def ottimizza(frames):
    """Griglia deterministica: sceglie i parametri migliori sui frame campione."""
    base = {"exp":1.0,"qual":0.5,"vib":0.15,"det":1.0,"con":0.3,
            "bloom":0.25,"atm":0.5,"vig":0.18}
    best, best_score, provati = None, -1, 0
    for det, vib, con in itertools.product((0.8,1.2,1.6,2.0),(0.05,0.25),(0.15,0.45)):
        p = dict(base, det=det, vib=vib, con=con); provati += 1
        ms = [metriche(applica_64(f,p)) for f in frames]
        med = {k: float(np.median([m[k] for m in ms])) for k in ms[0]}
        sc = punteggio(med)
        if sc > best_score:
            best, best_score, best_med = p, sc, med
    return best, best_score, best_med, provati

if __name__ == "__main__":
    print(json.dumps({"benchmark":BENCH,"famiglie":FAMIGLIE,"micro_strati":64}))
