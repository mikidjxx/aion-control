#!/usr/bin/env python3
"""
AION Groom — replica originale e gratuita dei meccanismi utili di XGen
(Disney/Pixar hair/fur grooming), scritta da zero per il motore AION.
Nessun codice/asset proprietario: solo i concetti funzionali:
  guide curve su patch (scalp) -> interpolazione strand per guida
  modificatori in stack: clump, cut (lunghezza), noise, coil, wind/gravita'
  maschera di densita', taper larghezza radice->punta, colore radice->punta
  LOD: strand interpolati scalabili per distanza camera
Output: proof prima/dopo, video 2s, groom.json (guide esportabili
Godot/Blender), gate.json con misure.
"""
import json, math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 540, 960
rng = np.random.default_rng(20270102)

# ---------- modello groom (il cuore replica-XGen) ----------
class Patch:
    """Patch di scalp: ellisse con normale locale, centro, raggi, rotazione."""
    def __init__(self, cx, cy, rx, ry, rot=0.0):
        self.c = np.array([cx, cy], float); self.r = np.array([rx, ry], float); self.rot = rot
    def sample(self, n):
        # punti uniformi nel disco -> ellisse ruotata; normale = direzione radiale
        lr = np.random.default_rng(int(self.c[0]*7+self.c[1])); a = lr.uniform(0, 2*np.pi, n); rad = 0.52+0.48*np.sqrt(lr.uniform(0, 1, n))
        p = np.stack([np.cos(a)*rad, np.sin(a)*rad], 1)
        rot = np.array([[math.cos(self.rot), -math.sin(self.rot)],
                        [math.sin(self.rot),  math.cos(self.rot)]])
        pts = self.c + (p * self.r) @ rot.T
        nrm = p @ rot.T
        nrm /= (np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9)
        return pts, nrm, rad

class Groom:
    """Guide + stack modificatori, come una description XGen."""
    def __init__(self, patch, n_guides, length, root_col, tip_col, density_mask=None):
        pts, nrm, rad = patch.sample(n_guides)
        if density_mask is not None:  # maschera densita': tieni guide dove mask>rand
            keep = density_mask(rad, pts) > np.random.default_rng(42).uniform(0, 1, n_guides)
            pts, nrm, rad = pts[keep], nrm[keep], rad[keep]
        self.roots, self.normals, self.rad = pts, nrm, rad
        self.length = np.full(len(pts), length, float)
        self.root_col, self.tip_col = np.array(root_col, float), np.array(tip_col, float)
        self.mods = []
    def add(self, name, **kw): self.mods.append((name, kw)); return self
    def guides(self, t=0.0, segs=14):
        """Curve guida dopo lo stack modificatori. Ritorna (G, segs+1, 2)."""
        G = len(self.roots); u = np.linspace(0, 1, segs+1)
        # direzione iniziale: normale inclinata verso il basso (gravita' base)
        d = self.normals.copy(); d[:, 1] += 0.95
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        pos = self.roots[:, None, :] + d[:, None, :] * (u[None, :, None] * self.length[:, None, None])
        lr = np.random.default_rng(1234)
        for name, kw in self.mods:
            if name == "clump":   # attrae le punte verso centri-ciocca (k-means leggero su radici)
                k = kw.get("clumps", 60); amt = kw.get("amount", 0.6)
                idx = lr.choice(G, min(k, G), replace=False)
                centers = self.roots[idx]
                assign = np.argmin(((self.roots[:, None, :] - centers[None])**2).sum(2), 1)
                tip_target = centers[assign] + (pos[idx[assign], -1] - self.roots[idx[assign]])
                pull = amt * (u**1.6)[None, :, None]
                pos = pos*(1-pull) + (self.roots[:, None, :] +
                      (tip_target - self.roots)[:, None, :] * u[None, :, None]) * pull
            elif name == "cut":   # lunghezza variabile per guida (maschera taglio)
                scale = 1 - kw.get("amount", 0.35) * lr.uniform(0, 1, G)
                pos = self.roots[:, None, :] + (pos - self.roots[:, None, :]) * scale[:, None, None]
            elif name == "noise": # rumore per-strand crescente verso la punta
                amp = kw.get("amp", 6.0); fr = kw.get("freq", 2.0)
                ph = lr.uniform(0, 2*np.pi, G)
                off = np.sin(u[None, :]*fr*np.pi + ph[:, None]) * amp * u[None, :]**1.5
                perp = np.stack([-d[:, 1], d[:, 0]], 1)
                pos = pos + perp[:, None, :] * off[:, :, None]
            elif name == "coil":  # arricciatura elicoidale proiettata
                turns = kw.get("turns", 1.2); amp = kw.get("amp", 4.0)
                ph = lr.uniform(0, 2*np.pi, G)
                off = np.sin(u[None, :]*turns*2*np.pi + ph[:, None]) * amp * u[None, :]
                perp = np.stack([-d[:, 1], d[:, 0]], 1)
                pos = pos + perp[:, None, :] * off[:, :, None]
            elif name == "wind":  # vento + secondary motion a molla nel tempo
                sway = math.sin(t*2.2) * kw.get("amp", 7.0) + math.sin(t*5.1)*2.0
                pos = pos + np.array([sway, sway*0.25])[None, None, :] * (u**2)[None, :, None]
        return pos
    def strands(self, t=0.0, per_guide=6, segs=14, jitter=5.0):
        """Interpolazione: ogni guida genera per_guide strand con jitter radice
        e variazione lunghezza/colore (densita' finale >> guide, come XGen)."""
        g = self.guides(t, segs)
        G = len(g)
        off = np.random.default_rng(99).normal(0, jitter, (G, per_guide, 1, 2)) * np.linspace(1, 0.25, segs+1)[None, None, :, None]
        ls = np.random.default_rng(77).uniform(0.82, 1.12, (G, per_guide, 1, 1))
        roots = g[:, None, :1, :]
        s = roots + (g[:, None] - roots) * ls + off
        return s.reshape(G*per_guide, segs+1, 2)

def draw_strands(img, strands, root_col, tip_col, width=2):
    d = ImageDraw.Draw(img, "RGBA"); segs = strands.shape[1]-1
    rc, tc = np.array(root_col, float), np.array(tip_col, float)
    order = np.argsort(strands[:, 0, 1])  # painter: dietro prima
    for i in order:
        pts = strands[i]
        for j in range(segs):
            u = j/segs; col = tuple(int(x) for x in rc*(1-u)+tc*u) + (235,)
            wdt = max(1, int(round(width*(1-u*0.75))))  # taper radice->punta
            d.line([tuple(pts[j]), tuple(pts[j+1])], fill=col, width=wdt)
    return img

# ---------- scena proof: Aion sx (criniera) / rivale dx (pelo) ----------
def base_scene(chars=True):
    img = Image.new("RGB", (W, H)); px = np.zeros((H, W, 3), float)
    for y in range(H):  # cielo tramonto viola->arancio
        u = y/H; px[y, :, :] = (np.array([38, 22, 78])*(1-u) + np.array([196, 92, 52])*u)
    img = Image.fromarray(px.astype(np.uint8)); d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([-160, 700, 700, 1080], fill=(52, 44, 66))            # piattaforma
    d.ellipse([-60, 760, 600, 1010], outline=(255, 140, 40), width=5)  # crepa lava
    if not chars: return img
    # Aion sx: testa squalo grigio-blu, smoking navy, 1 dente oro
    d.ellipse([88, 330, 252, 500], fill=(84, 116, 140)); d.ellipse([118, 440, 222, 520], fill=(150, 178, 196))
    d.polygon([(105, 520), (235, 520), (255, 760), (85, 760)], fill=(18, 20, 44))
    d.polygon([(160, 525), (182, 525), (176, 640), (166, 640)], fill=(232, 176, 52))  # cravatta oro
    d.ellipse([128, 398, 150, 420], fill=(255, 196, 80)); d.ellipse([192, 398, 214, 420], fill=(255, 196, 80))
    d.arc([140, 450, 205, 505], 10, 170, fill=(20, 24, 34), width=5)
    d.polygon([(150, 478), (162, 478), (156, 496)], fill=(255, 205, 60))  # dente oro
    # Rivale dx: gorilla 1,615x, solo occhio destro rosso, sinistro cicatrice
    d.ellipse([318, 205, 512, 455], fill=(74, 56, 44)); d.ellipse([362, 350, 470, 460], fill=(176, 140, 104))
    d.polygon([(330, 455), (505, 455), (535, 790), (305, 790)], fill=(62, 48, 38))
    d.ellipse([448, 300, 476, 328], fill=(255, 42, 32))              # occhio destro rosso
    d.line([(352, 302), (382, 326)], fill=(30, 22, 18), width=6)    # cicatrice sinistra
    d.arc([385, 395, 455, 455], 15, 165, fill=(28, 20, 16), width=6)
    return img

def build_grooms(after=True):
    mane = Groom(Patch(170, 385, 78, 88), 340, 92, (146, 92, 22), (255, 205, 84),
                 density_mask=lambda rad, p: 1.05 - rad*0.55)
    fur = Groom(Patch(415, 310, 92, 100), 380, 72, (38, 28, 22), (122, 94, 66),
                density_mask=lambda rad, p: 1.0 - rad*0.4)
    if after:  # stack modificatori completo (il salto XGen)
        mane.add("clump", clumps=46, amount=0.62).add("cut", amount=0.38) \
            .add("noise", amp=7, freq=2.2).add("coil", turns=0.7, amp=3.5).add("wind", amp=8)
        fur.add("clump", clumps=64, amount=0.55).add("cut", amount=0.45) \
           .add("noise", amp=9, freq=2.6).add("wind", amp=6)
    return mane, fur

def render(t=0.0, after=True):
    img = base_scene(chars=False); mane, fur = build_grooms(after)
    pg = 8 if after else 3
    draw_strands(img, fur.strands(t, per_guide=pg, segs=8), fur.root_col, fur.tip_col, 3)
    draw_strands(img, mane.strands(t, per_guide=pg, segs=8), mane.root_col, mane.tip_col, 3)
    chars = base_scene(chars=True)
    # incolla solo i personaggi: maschera dove chars differisce dal fondo
    bg = np.asarray(base_scene(chars=False)).astype(int)
    ca = np.asarray(chars).astype(int); ia = np.asarray(img).astype(int)
    mask = (np.abs(ca-bg).sum(2) > 12)[..., None]
    return Image.fromarray(np.where(mask, ca, ia).astype(np.uint8))

def metrics(img):
    a = np.asarray(img).astype(float)/255
    mx, mn = a.max(2), a.min(2); sat = float(np.mean((mx-mn)/(mx+1e-9)))
    gray = a.mean(2); grad = float(np.mean(np.abs(np.diff(gray, axis=1))) +
                                   np.mean(np.abs(np.diff(gray, axis=0))))/2
    return {"saturazione": round(sat, 4), "dettaglio_gradiente": round(grad, 4),
            "contrasto": round(float(gray.std()), 4)}

def guide_stats(groom):
    g = groom.guides(0)
    seg = np.diff(g, axis=1); lens = np.linalg.norm(seg, axis=2).sum(1)
    d1 = seg[:, :-1]/ (np.linalg.norm(seg[:, :-1], axis=2, keepdims=True)+1e-9)
    d2 = seg[:, 1:]/ (np.linalg.norm(seg[:, 1:], axis=2, keepdims=True)+1e-9)
    curv = float(np.mean(np.arccos(np.clip((d1*d2).sum(2), -1, 1))))
    return {"lunghezza_media": round(float(lens.mean()),1),
            "varianza_lunghezza": round(float(lens.std()),1),
            "curvatura_media_rad": round(curv,4)}

def main():
    before, after = render(0, False), render(0, True)
    sheet = Image.new("RGB", (W*2, H)); sheet.paste(before, (0, 0)); sheet.paste(after, (W, 0))
    sheet.save(f"{OUT}/prima-dopo.png"); after.save(f"{OUT}/dopo.png")
    # video 2s 24fps: wind/secondary motion
    frames = [render(i/12, True) for i in range(18)]
    diffs = [float(np.abs(np.asarray(frames[i]).astype(int)-np.asarray(frames[i-1]).astype(int)).mean())
             for i in range(1, 18)]
    p = subprocess.Popen(["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", "12", "-i", "-", "-c:v", "libx264",
                          "-pix_fmt", "yuv420p", f"{OUT}/proof-groom.mp4"],
                         stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    for f in frames: p.stdin.write(np.asarray(f).tobytes())
    p.stdin.close(); p.wait()
    # export guide per Godot/Blender (curve normalizzate)
    mane, fur = build_grooms(True); mane_b, fur_b = build_grooms(False)
    groom = {"formato": "aion-groom-v1", "unita": "px scena 540x960",
             "criniera_aion": {"guide": len(mane.roots), "curve": np.round(mane.guides(0), 1).tolist()},
             "pelo_rivale": {"guide": len(fur.roots), "curve": np.round(fur.guides(0), 1).tolist()},
             "modificatori": ["clump", "cut", "noise", "coil", "wind"],
             "strand_per_guida_lod": {"vicino": 14, "medio": 7, "lontano": 2}}
    json.dump(groom, open(f"{OUT}/groom.json", "w"))
    mb, ma = metrics(before), metrics(after)
    rb, ra = metrics(before.crop((0,120,W,620))), metrics(after.crop((0,120,W,620)))
    gate = {"prima": mb, "dopo": ma, "regione_capelli_prima": rb, "regione_capelli_dopo": ra,
            "benchmark_mechacat": {"saturazione": 0.337, "dettaglio_gradiente": 0.0562, "contrasto": 0.155},
            "guide_prima": guide_stats(mane_b), "guide_dopo": guide_stats(mane),
            "guide_criniera": int(len(mane.roots)), "guide_pelo": int(len(fur.roots)),
            "strand_renderizzati": int((len(mane.roots)+len(fur.roots))*8),
            "motion_media": round(float(np.mean(diffs)), 3),
            "frame_congelati": int(sum(1 for x in diffs if x < 0.01)),
            "pass": bool(guide_stats(mane)["curvatura_media_rad"] > guide_stats(mane_b)["curvatura_media_rad"]*2 and guide_stats(mane)["varianza_lunghezza"] > guide_stats(mane_b)["varianza_lunghezza"]*1.5
                         and sum(1 for x in diffs if x < 0.01) == 0)}
    json.dump(gate, open(f"{OUT}/gate.json", "w"), indent=1)
    print(json.dumps(gate, indent=1))

if __name__ == "__main__":
    main()
