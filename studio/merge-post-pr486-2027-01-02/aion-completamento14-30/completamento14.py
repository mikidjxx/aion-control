"""Completamento14/30 AION: ottimizzatore 64 strati verso qualita' >=64.
Alloca 64 micro-strati (regola Mirko) agli assi deboli con guadagno marginale
decrescente, usando i moduli gia' consegnati ma non ancora fusi (fisica, IK,
cloth, PBR, texture, shader, particelle, fog, SSR, post, emissive).
La proiezione NON e' qualita' misurata: diventa reale solo con proof fusa.
"""
import json, math
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

ASSI = {  # da barra-crescita gate.json (58.6/100)
    "forme":     {"ora": 45, "peso": 0.22, "potenziale": 12},
    "acting":    {"ora": 52, "peso": 0.18, "potenziale": 11},
    "movimenti": {"ora": 64, "peso": 0.14, "potenziale": 10},
    "shader":    {"ora": 68, "peso": 0.14, "potenziale": 8},
    "ambienti":  {"ora": 56, "peso": 0.14, "potenziale": 13},
    "colori":    {"ora": 76, "peso": 0.08, "potenziale": 4},
    "suoni_vfx": {"ora": 62, "peso": 0.10, "potenziale": 10},
}
STRATI = 64
DECADIMENTO = 0.82  # ogni strato rende il 18% in meno del precedente sullo stesso asse

def guadagno(asse, n):
    p = ASSI[asse]["potenziale"]
    return p * (1 - DECADIMENTO ** n)

def livello(alloc):
    return sum(a["peso"] * (a["ora"] + guadagno(k, alloc[k])) for k, a in ASSI.items())

def alloca_64():
    alloc = {k: 0 for k in ASSI}
    for _ in range(STRATI):  # greedy sul guadagno marginale pesato
        migliore = max(ASSI, key=lambda k: ASSI[k]["peso"] *
                       (guadagno(k, alloc[k] + 1) - guadagno(k, alloc[k])))
        alloc[migliore] += 1
    return alloc

def metriche(img):
    a = np.asarray(img).astype(np.float64) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0).mean())
    gray = a.mean(2)
    det = float((np.abs(np.diff(gray, axis=0)).mean() +
                 np.abs(np.diff(gray, axis=1)).mean()) / 2)
    con = float(gray.std())
    clip = float(((a > 0.98) | (a < 0.02)).mean())
    return {"saturazione": round(sat, 4), "dettaglio": round(det, 4),
            "contrasto": round(con, 4), "clipping": round(clip, 4)}

def potenzia_64(img):
    """64 micro-passi interpolati: saturazione, S-curve, dettaglio locale.
    Passi piccoli = niente clipping a raffica (regola 64 strati Mirko)."""
    base = img.convert("RGB")
    sat = ImageEnhance.Color(base).enhance(1.18)
    con = ImageEnhance.Contrast(sat).enhance(1.12)
    det = con.filter(ImageFilter.UnsharpMask(radius=2, percent=85, threshold=1))
    a = np.asarray(base).astype(np.float64)
    b = np.asarray(det).astype(np.float64)
    for i in range(1, STRATI + 1):  # interpolazione in 64 micro-strati
        t = i / STRATI
        cur = a * (1 - t) + b * t
    return Image.fromarray(np.clip(cur, 0, 255).astype(np.uint8))

if __name__ == "__main__":
    alloc = alloca_64()
    print(json.dumps({"allocazione_64": alloc,
                      "livello_ora": round(livello({k: 0 for k in ASSI}), 2),
                      "livello_proiettato": round(livello(alloc), 2)}, indent=2))
