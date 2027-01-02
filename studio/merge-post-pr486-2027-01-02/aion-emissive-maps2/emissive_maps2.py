"""AION EmissiveMaps2 — mappe emissive originali, zero GPU, solo numpy/Pillow.

Meccanismi generici ricostruiti originalmente (nessun codice/asset proprietario):
- emissive map RGB separata dall'albedo + strength map (logica glTF KHR_materials_emissive_strength,
  Unreal/Unity emissive color+intensity, Blender Principled Emission Color/Strength);
- maschere procedurali tileable: crepe lava (ridged noise), scintille acqua, venature oro;
- animazione emissive: scroll UV lava, pulso occhio/ruggito, flicker torce deterministico;
- bloom selettivo a soglia (solo pixel emissivi >1 in HDR lineare) + tonemap filmico ACES approx.
Uso motore: genera_mappe() -> dict nome->(albedo, emissive, strength); applica_emissive()
compone base lineare + emissive*strength e bloom. Export PNG per Godot/Blender/GLB.
"""
import numpy as np
from PIL import Image, ImageFilter

def _noise_tileable(h, w, celle, rng):
    """Value noise tileable (wrap) a una ottava."""
    g = rng.random((celle, celle)).astype(np.float32)
    ys = np.linspace(0, celle, h, endpoint=False); xs = np.linspace(0, celle, w, endpoint=False)
    y0 = np.floor(ys).astype(int) % celle; x0 = np.floor(xs).astype(int) % celle
    fy = (ys - np.floor(ys))[:, None]; fx = (xs - np.floor(xs))[None, :]
    sy = fy*fy*(3-2*fy); sx = fx*fx*(3-2*fx)
    a = g[np.ix_(y0, x0)]; b = g[np.ix_(y0, (x0+1) % celle)]
    c = g[np.ix_((y0+1) % celle, x0)]; d = g[np.ix_((y0+1) % celle, (x0+1) % celle)]
    return (a*(1-sx)*(1-sy) + b*sx*(1-sy) + c*(1-sx)*sy + d*sx*sy).astype(np.float32)

def fbm(h, w, seed=7, ottave=5, base=4):
    rng = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 0.5; tot = 0
    for i in range(ottave):
        out += amp * _noise_tileable(h, w, base*(2**i), rng); tot += amp; amp *= 0.5
    return out / tot

def _rgb(maschera, colore):
    return (maschera[..., None] * np.array(colore, np.float32)[None, None, :]).astype(np.float32)

def genera_mappe(size=256):
    """Ritorna {nome: (albedo, emissive, strength)} float32 0..1 (emissive puo' superare 1 via strength)."""
    h = w = size; mappe = {}
    # Lava: basalto scuro albedo, crepe ridged emissive arancio->giallo, strength alta nelle crepe
    n = fbm(h, w, 11); ridged = 1 - np.abs(2*n - 1)
    crepe = np.clip((n - 0.60) / 0.40, 0, 1) ** 2.0  # pozze lava, non fulmini
    caldo = np.clip((n - 0.84) / 0.16, 0, 1)
    albedo = _rgb(0.10 + 0.16*fbm(h, w, 12), (0.55, 0.48, 0.62))
    emissive = _rgb(crepe, (1.0, 0.32, 0.04)) + _rgb(caldo, (1.0, 0.75, 0.25))
    mappe['lava'] = (albedo, np.clip(emissive, 0, 1), (0.6 + 3.4*crepe).astype(np.float32))
    # Oro (dente/cravatta/anello): venature emissive calde deboli, strength bassa (metallo, non neon)
    ven = np.clip((fbm(h, w, 21) - 0.55) / 0.45, 0, 1)
    mappe['oro'] = (_rgb(0.75 + 0.25*ven, (1.0, 0.72, 0.22)),
                    _rgb(ven, (1.0, 0.62, 0.15)), (0.15 + 0.55*ven).astype(np.float32))
    # Occhio rosso rivale: iride radiale emissive forte al centro
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx-w/2)/(w/2))**2 + ((yy-h/2)/(h/2))**2)
    iride = np.clip(1-r, 0, 1) ** 1.4
    mappe['occhio_rosso'] = (_rgb(iride, (0.45, 0.05, 0.05)),
                             _rgb(iride, (1.0, 0.08, 0.05)), (0.3 + 3.2*iride).astype(np.float32))
    # Acqua turchese: scintille emissive fredde sparse
    scint = np.clip((fbm(h, w, 31, ottave=6, base=8) - 0.78) / 0.22, 0, 1) ** 2
    mappe['acqua'] = (_rgb(0.35 + 0.3*fbm(h, w, 32), (0.05, 0.65, 0.72)),
                      _rgb(scint, (0.35, 0.95, 1.0)), (0.1 + 1.4*scint).astype(np.float32))
    # Criniera oro: punte emissive (gradiente verticale = radice->punta)
    grad = np.linspace(0, 1, h, dtype=np.float32)[:, None] * np.ones((1, w), np.float32)
    ciocche = 0.5 + 0.5*np.sin(xx/w*np.pi*2*18 + 3*fbm(h, w, 41))
    punte = (grad**2) * ciocche
    mappe['criniera'] = (_rgb(0.65 + 0.35*ciocche, (1.0, 0.68, 0.20)),
                         _rgb(punte, (1.0, 0.55, 0.10)), (0.1 + 0.9*punte).astype(np.float32))
    # Torcia/fiamma: nucleo bianco-giallo emissive fortissimo
    fiamma = np.clip(1 - np.sqrt(((xx-w/2)/(w*0.32))**2 + ((yy-h*0.55)/(h*0.5))**2), 0, 1)
    mappe['fiamma'] = (_rgb(fiamma, (0.9, 0.4, 0.08)),
                       _rgb(fiamma, (1.0, 0.72, 0.30)), (0.5 + 4.0*fiamma**2).astype(np.float32))
    return mappe

def campiona(mappa, u, v):
    """Campiona mappa (H,W,...) a coordinate UV float con wrap (scroll animato)."""
    h, w = mappa.shape[:2]
    xi = (np.mod(u, 1.0) * w).astype(int) % w; yi = (np.mod(v, 1.0) * h).astype(int) % h
    return mappa[yi, xi]

def bloom_hdr(hdr, soglia=1.0, raggio=3, forza=0.55):
    """Bloom selettivo: solo l'eccesso sopra soglia (emissive vero), blur gaussiano multiscala."""
    eccesso = np.clip(hdr - soglia, 0, None)
    img = Image.fromarray((np.clip(eccesso, 0, 4) / 4 * 255).astype(np.uint8))
    out = np.zeros_like(hdr)
    for r, peso in ((raggio//2, 0.5), (raggio, 0.35), (raggio*2, 0.15)):
        out += np.asarray(img.filter(ImageFilter.GaussianBlur(max(r, 1))), np.float32) / 255 * 4 * peso
    return hdr + out * forza

def tonemap_aces(x):
    return np.clip((x*(2.51*x+0.03)) / (x*(2.43*x+0.59)+0.14), 0, 1)

def applica_emissive(base_lineare, emissive_rgb, strength, bloom=True):
    hdr = base_lineare + emissive_rgb * strength[..., None]
    if bloom:
        hdr = bloom_hdr(hdr)
    return tonemap_aces(hdr)

def salva_mappe(mappe, cartella):
    import os
    os.makedirs(cartella, exist_ok=True); paths = []
    for nome, (alb, emi, st) in mappe.items():
        for suff, arr in (('albedo', alb), ('emissive', emi)):
            p = f"{cartella}/{nome}_{suff}.png"
            Image.fromarray((np.clip(arr, 0, 1)*255).astype(np.uint8)).save(p); paths.append(p)
        p = f"{cartella}/{nome}_strength.png"
        Image.fromarray((np.clip(st/4.5, 0, 1)*255).astype(np.uint8)).save(p); paths.append(p)
    return paths
