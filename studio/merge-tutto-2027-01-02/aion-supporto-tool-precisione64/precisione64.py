#!/usr/bin/env python3
"""AION SupportoTool: correzione colore a 64 micro-strati precisi.

Idea Mirko: non 7 filtri grossi, ma 64 strati piccoli. Ogni strato lavora in
float32 senza clipping ne' quantizzazione intermedia; solo alla fine soft-gamut
+ dither ordinato. Risultato: stessa forza visiva, meno clipping/banding e
meno deriva tinta rispetto alla catena grossa a 7 strati con clip uint8.
CPU leggera, zero spend, nessuna dipendenza nuova (numpy/Pillow/OpenCV vendor).
"""
import sys, json, time
sys.path.insert(0, "/home/hatch/workspace/aion-tool-install/vendor")
import numpy as np
import cv2
from PIL import Image, ImageDraw

BASE = "/home/hatch/workspace/your_files"
OUT = f"{BASE}/aion-supporto-tool-precisione64"
SRC = f"{BASE}/aion-agente1-v008-mechacat/frames/beauty_014.png"

def lum(f): return (0.2126*f[...,0] + 0.7152*f[...,1] + 0.0722*f[...,2])
def blur(x, sigma):
    # blur grandi a 1/4 risoluzione: stessa maschera morbida, molto meno CPU video
    if sigma >= 4:
        small = cv2.resize(x, (max(1,x.shape[1]//4), max(1,x.shape[0]//4)), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0,0), sigma/4)
        return cv2.resize(small, (x.shape[1], x.shape[0]), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(x, (0,0), sigma)
def soft_clip(f, lo=0.0, hi=1.0, knee=0.08):
    # spalla morbida: comprime oltre soglia invece di tagliare
    x = f.copy()
    over = x > hi-knee
    x[over] = (hi-knee) + knee*np.tanh((x[over]-(hi-knee))/knee)
    under = x < lo+knee
    x[under] = (lo+knee) - knee*np.tanh(((lo+knee)-x[under])/knee)
    return x

def strati_64(rgb_u8):
    """Applica esattamente 64 micro-strati. Ritorna (uint8, elenco strati)."""
    f = rgb_u8.astype(np.float32)/255.0
    h, w = f.shape[:2]
    hsv = cv2.cvtColor(rgb_u8, cv2.COLOR_RGB2HSV).astype(np.float32)
    hue, sat0 = hsv[...,0]*2.0, hsv[...,1]/255.0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r2 = ((xx-w/2)/(w/2))**2 + ((yy-h/2)/(h/2))**2
    nomi = []

    # 1-8 esposizione / white balance micro (totale: R+3%, G+0.5%, B-3.5%, lift, gamma)
    for i in range(8):
        f *= np.array([1.03, 1.005, 0.965], np.float32)**(1/8)
        f += 0.018/8 * (1.0-lum(f))[...,None]
        f = np.clip(f, 0, None) ** (0.98**(1/8))
        nomi.append(f"{len(nomi)+1:02d} esposizione/WB micro {i+1}/8")

    # 9-16 curva toni per 8 bande di luminanza (S morbida, pesi gaussiani)
    for i, c in enumerate(np.linspace(0.0625, 0.9375, 8)):
        L = lum(f); peso = np.exp(-((L-c)/0.11)**2)
        delta = 0.055*(c-0.5) + 0.012*(1-c)**2 - 0.010*c**3
        f += (peso*delta)[...,None]
        nomi.append(f"{len(nomi)+1:02d} curva toni banda L={c:.2f}")

    # 17-24 saturazione per 8 settori tinta (oro/rosso spinti, ciano frenato via Aion)
    fattori = [1.10, 1.16, 1.14, 1.04, 0.90, 1.05, 1.08, 1.06]  # R arancio giallo verde ciano blu viola magenta
    for i, fat in enumerate(fattori):
        centro = i*45.0
        dist = np.minimum(np.abs(hue-centro), 360-np.abs(hue-centro))
        peso = np.exp(-(dist/34.0)**2) * np.clip(sat0*1.6, 0, 1)
        L = lum(f)[...,None]
        f = L + (f-L)*(1.0 + (fat-1.0)*peso[...,None])
        nomi.append(f"{len(nomi)+1:02d} saturazione settore tinta {centro:.0f}deg x{fat}")

    # 25-32 split-tone per 8 bande: ombre viola-blu, alte luci oro
    for i, c in enumerate(np.linspace(0.0625, 0.9375, 8)):
        L = lum(f); peso = np.exp(-((L-c)/0.13)**2)
        t = (c-0.5)*2  # -1 ombre .. +1 alte
        vettore = np.array([0.020*t, 0.004*t, -0.024*t], np.float32) if t > 0 \
            else np.array([0.010*t, 0.002*t, -0.020*t], np.float32)
        f += peso[...,None]*vettore
        nomi.append(f"{len(nomi)+1:02d} split-tone banda L={c:.2f}")

    # 33-40 contrasto locale multiscala (8 raggi, incrementi piccoli)
    for i, sigma in enumerate([1, 2, 3, 5, 8, 13, 21, 34]):
        L = lum(f); dettaglio = L - blur(L, sigma)
        bordo = np.clip(np.abs(dettaglio)*6, 0, 1)
        f += (dettaglio*0.10*(1-bordo*0.55))[...,None]
        nomi.append(f"{len(nomi)+1:02d} contrasto locale sigma={sigma}")

    # 41-48 nitidezza multiscala protetta sui bordi forti (niente aloni)
    for i, sigma in enumerate([0.6, 0.9, 1.3, 1.8, 2.4, 3.2, 4.2, 5.5]):
        L = lum(f); dettaglio = L - blur(L, sigma)
        protezione = 1.0/(1.0 + (np.abs(dettaglio)/0.045)**2)
        f += (dettaglio*0.16*protezione)[...,None]
        nomi.append(f"{len(nomi)+1:02d} nitidezza protetta sigma={sigma}")

    # 49-56 pulizia croma / denoise edge-aware micro (luminanza intatta)
    for i, sigma in enumerate([0.8, 1.2, 1.8, 2.6, 3.6, 5.0, 7.0, 10.0]):
        L0 = lum(f)
        sfocato = np.stack([blur(f[...,c], sigma) for c in range(3)], -1)
        grad = np.abs(L0 - blur(L0, 1.0))
        alpha = (0.10/(1.0+(grad/0.03)**2))[...,None]
        f = f*(1-alpha) + sfocato*alpha
        f += (L0 - lum(f))[...,None]  # ripristina luminanza: solo croma pulita
        nomi.append(f"{len(nomi)+1:02d} pulizia croma sigma={sigma}")

    # 57-64 finitura: bloom, vignetta, spalle morbide, gamut, dither
    L = lum(f); alte = np.clip((L-0.72)/0.28, 0, 1)**2
    bloom = np.stack([blur((f*np.clip(alte,0,1)[...,None])[...,c], 9) for c in range(3)], -1)
    f += bloom*0.10; nomi.append("57 bloom alte luci oro")
    f *= (1.0 - 0.10*np.clip(r2-0.55, 0, 1))[...,None]; nomi.append("58 vignetta micro")
    f = soft_clip(f, knee=0.10); nomi.append("59 spalla alte luci morbida")
    f = soft_clip(f, knee=0.06); nomi.append("60 piede ombre morbido")
    L = lum(f)[...,None]; f = L + (f-L)*1.03; nomi.append("61 saturazione finale micro")
    f = 0.5 + (f-0.5)*1.025; nomi.append("62 contrasto finale micro")
    f = soft_clip(f, knee=0.045); nomi.append("63 soft-gamut per canale")
    bayer = (np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]], np.float32)/16.0-0.5)
    dither = np.tile(bayer, (h//4+1, w//4+1))[:h,:w]/255.0
    f = f + dither[...,None]; nomi.append("64 dither ordinato anti-banding")

    assert len(nomi) == 64, len(nomi)
    return np.clip(np.rint(f*255), 0, 255).astype(np.uint8), nomi

def strati_7_grossi(rgb_u8):
    """Baseline vecchia: 7 filtri grossi con clipping/quantizzazione a ogni strato."""
    img = rgb_u8.copy()
    def clip_u8(x): return np.clip(np.rint(x), 0, 255).astype(np.uint8)
    f = img.astype(np.float32); f *= [1.03, 1.005, 0.965]; f += 4.6; img = clip_u8(f)          # 1 WB/lift
    lut = np.clip(255*((np.arange(256)/255.0)**0.98 + 0.055*np.sin((np.arange(256)/255.0-0.5)*np.pi)),0,255).astype(np.uint8)
    img = lut[img]                                                                               # 2 S-curve
    f = img.astype(np.float32); L = lum(f/255)[...,None]*255; img = clip_u8(L+(f-L)*1.13)        # 3 saturazione
    f = img.astype(np.float32); t = ((lum(f/255)-0.5)*2)[...,None]
    img = clip_u8(f + t*np.array([5.1, 1.0, -6.1]))                                             # 4 split-tone
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB); l,a,b = cv2.split(lab)
    l = cv2.createCLAHE(clipLimit=1.6, tileGridSize=(8,8)).apply(l)
    img = cv2.cvtColor(cv2.merge((l,a,b)), cv2.COLOR_LAB2RGB)                                    # 5 CLAHE
    blur_img = cv2.GaussianBlur(img, (0,0), 2.0)
    img = clip_u8(img.astype(np.float32)*1.45 - blur_img.astype(np.float32)*0.45)                # 6 unsharp forte
    h, w = img.shape[:2]; yy, xx = np.mgrid[0:h,0:w].astype(np.float32)
    r2 = ((xx-w/2)/(w/2))**2 + ((yy-h/2)/(h/2))**2
    img = clip_u8(img.astype(np.float32)*(1.0-0.10*np.clip(r2-0.55,0,1))[...,None])              # 7 vignetta
    return img

def metriche(rgb, riferimento=None):
    f = rgb.astype(np.float32)/255.0
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)/255.0
    gx = np.abs(np.diff(gray, axis=1)).mean(); gy = np.abs(np.diff(gray, axis=0)).mean()
    hist = np.bincount((gray*255).astype(np.uint8).ravel(), minlength=256)
    occupati = np.where(hist > 0)[0]
    vuoti = int(sum(1 for i in range(occupati.min(), occupati.max()+1) if hist[i] == 0))
    m = {
        "saturazione": round(float(hsv[...,1].mean()/255.0), 4),
        "contrasto_std": round(float(gray.std()), 4),
        "luminanza_media": round(float(gray.mean()), 4),
        "dettaglio_gradiente": round(float((gx+gy)/2), 4),
        "clipping_totale_pct": round(float(((f<=0.004)|(f>=0.996)).mean()*100), 2),
        "clipping_alte_pct": round(float((f>=0.996).mean()*100), 2),
        "clipping_basse_pct": round(float((f<=0.004).mean()*100), 2),
        "banding_bin_vuoti": vuoti,
        "livelli_luminanza": int(len(occupati)),
    }
    if riferimento is not None:
        hsv0 = cv2.cvtColor(riferimento, cv2.COLOR_RGB2HSV).astype(np.float32)
        maschera = (hsv0[...,1] > 90) & (hsv[...,1] > 90)
        dh = np.abs(hsv[...,0]-hsv0[...,0])*2.0
        dh = np.minimum(dh, 360-dh)
        m["deriva_tinta_mediana_deg"] = round(float(np.median(dh[maschera])), 3) if maschera.any() else None
        m["deriva_tinta_p90_deg"] = round(float(np.percentile(dh[maschera], 90)), 3) if maschera.any() else None
    return m

def main():
    prima = np.array(Image.open(SRC).convert("RGB"))
    t0 = time.time(); dopo7 = strati_7_grossi(prima); t7 = time.time()-t0
    t0 = time.time(); dopo64, nomi = strati_64(prima); t64 = time.time()-t0
    m0, m7, m64 = metriche(prima), metriche(dopo7, prima), metriche(dopo64, prima)

    w, h = prima.shape[1], prima.shape[0]
    contact = Image.new("RGB", (w*3+24, h+48), (18,16,34))
    for i, (img, titolo) in enumerate([(prima, "PRIMA arena v008"),
                                       (dopo7, "7 STRATI GROSSI (clip ogni strato)"),
                                       (dopo64, "64 MICRO-STRATI PRECISI (float)")]):
        contact.paste(Image.fromarray(img), (i*(w+12), 48))
        ImageDraw.Draw(contact).text((i*(w+12)+10, 16), titolo, fill=(255,220,120))
    contact.save(f"{OUT}/prima-7-64-strati.png")
    Image.fromarray(dopo64).save(f"{OUT}/dopo-64-strati.png")

    gate = {
        "idea_mirko": "filtri a 64 strati invece di 7, piu precisi",
        "strati_64": nomi, "n_strati": len(nomi),
        "prima": m0, "strati_7_grossi": m7, "strati_64_precisi": m64,
        "tempi_s": {"7_strati": round(t7,3), "64_strati": round(t64,3)},
        "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio_gradiente": 0.0562, "contrasto_std": 0.155},
        "zero_spend": True, "merge": "NO senza approvazione Mirko",
    }
    gate["pass"] = bool(
        len(nomi) == 64
        and m64["clipping_totale_pct"] < m7["clipping_totale_pct"]
        and m64["banding_bin_vuoti"] <= m7["banding_bin_vuoti"]
        and m64["deriva_tinta_p90_deg"] < m7["deriva_tinta_p90_deg"]
        and m64["dettaglio_gradiente"] > m0["dettaglio_gradiente"]
        and m64["saturazione"] > m0["saturazione"]
        and m64["contrasto_std"] > m0["contrasto_std"])
    json.dump(gate, open(f"{OUT}/gate.json","w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: gate[k] for k in ("n_strati","prima","strati_7_grossi","strati_64_precisi","tempi_s","pass")}, indent=1, ensure_ascii=False))

if __name__ == "__main__":
    main()
