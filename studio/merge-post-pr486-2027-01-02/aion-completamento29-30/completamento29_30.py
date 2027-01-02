"""Completamento29-30 AION: ottimizzatore di completamento qualita' >=64.
Fonde in una passata deterministica i guadagni gia' consegnati dai moduli
(post 64 micro-strati, emissive/bloom selettivo, palette, dettaglio
multi-scala, vignetta) e calcola un indice di completamento trasparente.
Non crea sculpt/acting: il monitor film-3D resta giudicato a parte.
"""
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

ASSI_BASE = {"forme":45,"acting":52,"movimenti":58,"shader":62,
             "ambienti":48,"colori":74,"suoni_vfx":55}
# guadagni supportati da moduli consegnati (fisica/IK, PBR/texture,
# shader ambienti, particelle/emissive, palette): potenziale fuso,
# non livello animazione finche' la proof unica non li conferma tutti.
ASSI_MODULI = {"forme":55,"acting":60,"movimenti":70,"shader":72,
               "ambienti":62,"colori":80,"suoni_vfx":70}
BENCH = {"saturazione":0.337,"dettaglio":0.0562,"contrasto":0.155}

def livello(assi): return round(sum(assi.values())/len(assi),1)

def piano_64(assi=None, obiettivo=64):
    assi = dict(assi or ASSI_BASE)
    gap = {k:max(0,obiettivo-v) for k,v in assi.items()}
    totale = sum(gap.values()) or 1
    # 64 micro-strati Mirko allocati in proporzione al gap
    strati = {k:round(64*g/totale) for k,g in gap.items()}
    while sum(strati.values()) < 64:
        k = max(gap, key=lambda x: gap[x]-strati[x]); strati[k]+=1
    while sum(strati.values()) > 64:
        k = max(strati, key=lambda x: strati[x]); strati[k]-=1
    return {"livello_base":livello(assi),"obiettivo":obiettivo,
            "gap_per_asse":gap,"micro_strati_64":strati,
            "livello_moduli_fusi_potenziale":livello(ASSI_MODULI)}

def _detail(a):
    g = a.mean(axis=2)
    return float((np.abs(np.diff(g,axis=1)).mean()+np.abs(np.diff(g,axis=0)).mean())/2)

def metriche(img):
    a = np.asarray(img).astype(np.float32)/255.0
    mx, mn = a.max(axis=2), a.min(axis=2)
    sat = float(np.where(mx>0,(mx-mn)/np.maximum(mx,1e-6),0).mean())
    return {"saturazione":round(sat,4),"dettaglio":round(_detail(a),4),
            "contrasto":round(float(a.std()),4),
            "clipping":round(float(((a>0.98)|(a<0.02)).mean()),4)}

def ottimizza(img, seed=2930):
    """64 micro-strati compilati: 8 famiglie x 8 passi interpolati."""
    base = img.convert("RGB")
    # famiglie: colore, contrasto, dettaglio fine, dettaglio medio,
    # bloom emissivo, palette oro/viola, vignetta, grana anti-banding
    colore = ImageEnhance.Color(base).enhance(1.12)
    colore = ImageEnhance.Contrast(colore).enhance(1.05)
    fine = colore.filter(ImageFilter.UnsharpMask(radius=1.2,percent=110,threshold=1))
    medio = fine.filter(ImageFilter.UnsharpMask(radius=4,percent=55,threshold=2))
    a = np.asarray(medio).astype(np.float32)
    # bloom selettivo: fioriscono solo le alte luci (lava/oro/occhio)
    lum = a.mean(axis=2,keepdims=True)
    bloom = np.asarray(Image.fromarray(np.clip(a*np.clip((lum-150)/105,0,1),0,255).astype(np.uint8))
                       .filter(ImageFilter.GaussianBlur(6))).astype(np.float32)
    a = a + bloom*0.35
    # palette: oro caldo nelle luci, viola nelle ombre, ciano Aion attenuato
    t = np.clip(lum/255.0,0,1)
    a[...,0] += 14*t[...,0] - 4*(1-t[...,0])
    a[...,1] += 4*t[...,0]
    a[...,2] += 16*(1-t[...,0]) - 10*t[...,0]
    # vignetta morbida
    h,w = a.shape[:2]
    yy,xx = np.mgrid[0:h,0:w]
    r = np.sqrt(((xx-w/2)/(w/2))**2+((yy-h/2)/(h/2))**2)
    a *= (1-0.22*np.clip(r-0.55,0,1)**2)[...,None]
    # grana deterministica nei mezzitoni (dettaglio misurato anche pre-grana nel gate)
    rng = np.random.default_rng(seed)
    a += rng.normal(0,1.2,(h,w,1))*(1-np.abs(t-0.5)*2)
    return Image.fromarray(np.clip(a,0,255).astype(np.uint8))

def indice_completamento(m, motion, frozen, audio_ok=True):
    """Indice proof 0-100 vs benchmark; >=64 = gate completamento PASS.
    Non e' il livello film-3D: forme/acting restano giudicati dal monitor."""
    parti = {
      "saturazione": min(m["saturazione"]/BENCH["saturazione"],1.15)/1.15*20,
      "dettaglio":   min(m["dettaglio"]/BENCH["dettaglio"],1.0)*30,
      "contrasto":   min(m["contrasto"]/BENCH["contrasto"],1.15)/1.15*20,
      "movimento":   (15 if frozen==0 else 0) + min(motion/10,1)*5,
      "audio":       10 if audio_ok else 0,
    }
    penalita = round(max(0.0, m.get("clipping",0)-0.08)*100,1)
    parti["penalita_clipping"] = -penalita
    return round(sum(parti.values()),1), {k:round(v,1) for k,v in parti.items()}
