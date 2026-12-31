#!/usr/bin/env python3
"""AION Design Studio: template, griglia, tipografia, brand kit, formati
social, elementi/stickers, rimozione sfondo, magic resize.

Equivalente funzionale (per i workflow AION) di un editor di design tipo
Canva, citato solo a scopo esplicativo: nessun account, nessuna licenza,
solo librerie libere (Pillow/numpy; OpenCV opzionale per GrabCut).
"""
from __future__ import annotations
import argparse, json, math, os
from dataclasses import dataclass, field, asdict
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# Cartella di output: sovrascrivibile con AION_DESIGN_OUT, mai percorsi assoluti
# legati a una macchina specifica (il repo deve girare ovunque, anche in CI).
OUT = Path(os.environ.get("AION_DESIGN_OUT", "out/design-tools"))
# Font del repo (studio/fonts/) se presente, poi font di sistema, poi default Pillow.
_REPO_FONT = str(Path(__file__).resolve().parents[1] / "fonts" / "Baloo2.ttf")

# ---------- Brand kit AION (palette campionata dai frame Ep3) ----------
BRAND = {
    "nome": "AION ORBIT",
    "palette": {"viola": "#7B1FE0", "viola_scuro": "#2A0A4A", "rosa": "#FF5FA2",
                "giallo": "#FFD23F", "azzurro": "#4FC3F7", "menta": "#7CF5C8",
                "bianco": "#FFFFFF", "nero": "#14101F"},
    "font_titolo": [_REPO_FONT,
                    "/usr/share/fonts/truetype/noto/NotoSans-Black.ttf",
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
    "font_testo": [_REPO_FONT,
                   "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
    "logo_traits": "testo maiuscolo Black, contorno nero spesso, accento giallo/rosa, badge pillola rosa",
    # Qualita' cartoon: ogni colore piatto va reso in 4-6 bande di tono
    # (ombra -> luce), mai gradiente continuo ne' tinta unica.
    "toni_cartoon": {"bande_consigliate": [4, 5, 6], "bande_default": 5,
                     "regola": "ombra colorata (viola), luce calda (giallo), contorno nero"},
}

def palette_shades(colore, bands=5):
    """Scala di `bands` toni cartoon da un colore base (ombra viola -> luce
    calda), come hex: la stessa logica a bande del Photo Lab, per progettare
    personaggi/superfici coerenti prima del render."""
    if not 4 <= bands <= 6: raise ValueError("bands deve essere tra 4 e 6")
    base = np.array(hexrgb(colore), dtype=float)
    shadow = np.array(hexrgb(BRAND["palette"]["viola_scuro"]), dtype=float)
    light = np.array(hexrgb(BRAND["palette"]["giallo"]), dtype=float)
    shades = []
    for i in range(bands):
        t = i/(bands-1)  # 0 ombra profonda, 0.5 colore base, 1 luce
        if t < 0.5: rgb = shadow+(base-shadow)*(t*2)
        else: rgb = base+(light-base)*((t-0.5)*2*0.55)
        shades.append("#%02X%02X%02X" % tuple(np.clip(rgb, 0, 255).astype(int)))
    return shades

# Campioni materiale: colore brand + preset Photo Lab corrispondente
# (studio/design_tools/photo_lab.py MATERIAL_PRESETS), per superfici definite.
MATERIAL_SWATCHES = {
    "calzino_rosa":    {"colore": "#FF5FA2", "preset": "tessuto_calzino", "bande": 5},
    "calzino_giallo":  {"colore": "#FFD23F", "preset": "tessuto_calzino", "bande": 5},
    "calzino_azzurro": {"colore": "#4FC3F7", "preset": "tessuto_calzino", "bande": 5},
    "lavatrice":       {"colore": "#4FC3F7", "preset": "plastica_lucida", "bande": 5},
    "montagne":        {"colore": "#7CF5C8", "preset": "velluto_morbido", "bande": 4},
    "astronave":       {"colore": "#7B1FE0", "preset": "metallo_cartoon", "bande": 6},
    "bolla":           {"colore": "#4FC3F7", "preset": "vetro_bolla", "bande": 6},
    "pavimento":       {"colore": "#7B1FE0", "preset": "legno_dipinto", "bande": 5},
}
FORMATS = {  # nome: (w,h,uso)
    "9:16": (1080, 1920, "TikTok/Reels/Shorts cover"),
    "1:1": (1080, 1080, "Instagram post"),
    "16:9": (1920, 1080, "thumbnail orizzontale"),
    "poster": (1240, 1754, "Poster A4 @150dpi"),
}

def hexrgb(h): h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
def font(paths, size):
    for p in paths:
        if os.path.exists(p): return ImageFont.truetype(p, int(size))
    try: return ImageFont.load_default(size=int(size))  # Pillow >= 10.1
    except TypeError: return ImageFont.load_default()

# ---------- Griglia di layout ----------
@dataclass
class Grid:
    w: int; h: int; margin_ratio: float = 0.055; columns: int = 6; gutter_ratio: float = 0.02
    @property
    def margin(self): return int(min(self.w, self.h) * self.margin_ratio)
    @property
    def safe(self):  # area sicura (x0,y0,x1,y1): niente testo fuori
        m = self.margin; return (m, m, self.w-m, self.h-m)
    def col_x(self, i):
        x0, _, x1, _ = self.safe; cw = (x1-x0)/self.columns; return x0+cw*i
    def draw_debug(self, img):
        d = ImageDraw.Draw(img, "RGBA"); x0, y0, x1, y1 = self.safe
        d.rectangle([x0, y0, x1, y1], outline=(255, 255, 0, 200), width=3)
        for i in range(1, self.columns): d.line([self.col_x(i), y0, self.col_x(i), y1], fill=(255, 255, 0, 90), width=2)
        d.line([self.w/2, 0, self.w/2, self.h], fill=(0, 255, 255, 90), width=2)
        d.line([0, self.h/2, self.w, self.h/2], fill=(0, 255, 255, 90), width=2)
        return img

# ---------- Tipografia: fit automatico ----------
def fit_font(text, paths, max_w, start_size):
    size = start_size
    while size > 10:
        f = font(paths, size); d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
        if d.textlength(text, font=f) <= max_w: return f, size
        size = int(size*0.92)
    return font(paths, 10), 10

def draw_text_effect(img, xy, text, f, fill, stroke=(20, 16, 31), stroke_w=6,
                     shadow=True, anchor="ma", tracking=0):
    d = ImageDraw.Draw(img)
    if shadow: d.text((xy[0]+5, xy[1]+6), text, font=f, fill=(0, 0, 0), anchor=anchor,
                      stroke_width=stroke_w, stroke_fill=(0, 0, 0))
    d.text(xy, text, font=f, fill=fill, anchor=anchor, stroke_width=stroke_w, stroke_fill=stroke)

# ---------- Elementi / stickers generati ----------
def sticker_sock(size=240, body="#FF5FA2", cuff="#FFFFFF", toe="#FFFFFF"):
    """Calzino-personaggio disegnato con contorno nero (stile Ep3)."""
    s = size; img = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    B, C, T, K = hexrgb(body), hexrgb(cuff), hexrgb(toe), (20, 16, 31)
    d.rounded_rectangle([s*.30, s*.14, s*.62, s*.72], radius=s*.10, fill=B, outline=K, width=max(4, s//36))
    d.rounded_rectangle([s*.30, s*.58, s*.88, s*.86], radius=s*.13, fill=B, outline=K, width=max(4, s//36))
    d.ellipse([s*.70, s*.58, s*.90, s*.86], fill=T, outline=K, width=max(4, s//36))      # punta
    d.rounded_rectangle([s*.26, s*.08, s*.66, s*.26], radius=s*.08, fill=C, outline=K, width=max(4, s//36))  # bordo
    for i in range(3): d.arc([s*.33, s*(.30+i*.11), s*.59, s*(.42+i*.11)], 0, 180, fill=C, width=max(3, s//44))
    d.ellipse([s*.40, s*.50, s*.46, s*.57], fill=K); d.ellipse([s*.50, s*.50, s*.56, s*.57], fill=K)  # occhi
    d.ellipse([s*.45, s*.60, s*.52, s*.65], outline=K, width=max(3, s//50))               # bocca o
    return img

def sticker_star(size=160, color="#FFD23F"):
    s = size; img = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(img); pts = []
    for i in range(10):
        r = s*.46 if i % 2 == 0 else s*.20; a = -math.pi/2+i*math.pi/5
        pts.append((s/2+r*math.cos(a), s/2+r*math.sin(a)))
    d.polygon(pts, fill=hexrgb(color), outline=(20, 16, 31), width=max(3, s//40)); return img

def sticker_bubble(size=140):
    s = size; img = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.ellipse([4, 4, s-4, s-4], fill=(140, 220, 255, 110), outline=(255, 255, 255, 220), width=3)
    d.ellipse([s*.22, s*.16, s*.42, s*.34], fill=(255, 255, 255, 200)); return img

STICKERS = {"calzino_rosa": lambda s=240: sticker_sock(s, "#FF5FA2"),
            "calzino_giallo": lambda s=240: sticker_sock(s, "#FFD23F"),
            "calzino_azzurro": lambda s=240: sticker_sock(s, "#4FC3F7"),
            "stella": sticker_star, "bolla": sticker_bubble}

# ---------- Rimozione sfondo ----------
def remove_background(img: Image.Image, mode="grabcut", chroma=None, tol=42):
    """mode: 'chroma' (colore chiave) o 'grabcut' (segmentazione OpenCV).
    Senza OpenCV, 'grabcut' ricade su chroma dal colore dell'angolo.
    Ritorna (RGBA, copertura_alpha_%)."""
    rgb = np.array(img.convert("RGB"))
    if mode == "grabcut":
        try:
            import cv2
        except ImportError:
            mode = "chroma"
    if mode == "chroma":
        key = np.array(chroma if chroma is not None else rgb[0, 0], dtype=float)
        dist = np.sqrt(((rgb.astype(float)-key)**2).sum(axis=2))
        alpha = np.clip((dist-tol)/max(tol, 1), 0, 1)*255
    else:
        import cv2
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR); h, w = rgb.shape[:2]
        mask = np.zeros((h, w), np.uint8); bgd = np.zeros((1, 65), np.float64); fgd = np.zeros((1, 65), np.float64)
        rect = (int(w*.12), int(h*.08), int(w*.76), int(h*.84))
        cv2.grabCut(bgr, mask, rect, bgd, fgd, 5, cv2.GC_INIT_WITH_RECT)
        alpha = np.where((mask == 2) | (mask == 0), 0, 255).astype(np.uint8)
        alpha = cv2.GaussianBlur(alpha, (5, 5), 0)
    out = np.dstack([rgb, alpha.astype(np.uint8)])
    return Image.fromarray(out, "RGBA"), round(float((alpha > 128).mean()*100), 1)

# ---------- Template / design dichiarativo + magic resize ----------
@dataclass
class Design:
    titolo: str = "PIANETA"; titolo2: str = "CALZINI"; kicker: str = "AION ORBIT"
    badge: str = "EP. 3"; immagine: str = ""; focal: tuple = (0.5, 0.42)
    bande_tono: int = 5  # bande toon del design (4-6), vedi BRAND["toni_cartoon"]
    stickers: list = field(default_factory=lambda: [("calzino_rosa", 0.06, 0.78, 0.20),
                                                    ("stella", 0.84, 0.10, 0.13), ("bolla", 0.80, 0.70, 0.12)])
    def to_json(self): return asdict(self)

def cover_crop(img, w, h, focal=(0.5, 0.42)):
    scale = max(w/img.width, h/img.height); nw, nh = int(img.width*scale+1), int(img.height*scale+1)
    im = img.resize((nw, nh), Image.LANCZOS)
    x = int(np.clip(focal[0]*nw-w/2, 0, nw-w)); y = int(np.clip(focal[1]*nh-h/2, 0, nh-h))
    return im.crop((x, y, x+w, y+h))

def render(design: Design, fmt: str, debug_grid=False) -> Image.Image:
    """Magic resize vero: stesso design, layout ri-ancorato per formato
    (titolo in alto, badge in basso, tipo scalata sulla dimensione minore),
    non un semplice stretch/crop dell'immagine finita."""
    w, h, _ = FORMATS[fmt]; g = Grid(w, h); x0, y0, x1, y1 = g.safe; unit = min(w, h)
    src = Image.open(design.immagine).convert("RGB") if design.immagine else synthetic_hero()
    canvas = cover_crop(src, w, h, design.focal).convert("RGBA")
    veil = Image.new("RGBA", (w, h), (0, 0, 0, 0)); vd = ImageDraw.Draw(veil)
    top_h = int(h*0.30 if h >= w else h*0.34)
    for yy in range(top_h):
        vd.line([(0, yy), (w, yy)], fill=(26, 6, 54, int(185*(1-yy/top_h))))
    for yy in range(int(h*0.16)):
        vd.line([(0, h-yy), (w, h-yy)], fill=(26, 6, 54, int(150*(1-yy/(h*0.16)))))
    canvas.alpha_composite(veil)
    pal = BRAND["palette"]
    f, _ = fit_font(design.kicker, BRAND["font_titolo"], (x1-x0)*0.7, int(unit*0.062))
    draw_text_effect(canvas, (w/2, y0), design.kicker, f, hexrgb(pal["giallo"]), stroke_w=max(3, unit//180))
    ty = y0+int(unit*0.085)
    f1, _ = fit_font(design.titolo, BRAND["font_titolo"], x1-x0, int(unit*0.145))
    draw_text_effect(canvas, (w/2, ty), design.titolo, f1, hexrgb(pal["bianco"]), stroke_w=max(4, unit//130))
    f2, _ = fit_font(design.titolo2, BRAND["font_titolo"], x1-x0, int(unit*0.145))
    draw_text_effect(canvas, (w/2, ty+int(unit*0.145)), design.titolo2, f2, hexrgb(pal["rosa"]), stroke_w=max(4, unit//130))
    for name, nx, ny, ns in design.stickers:
        st = STICKERS[name](int(unit*ns)); canvas.alpha_composite(st, (int(w*nx), int(h*ny)))
    fb, _ = fit_font(design.badge, BRAND["font_titolo"], unit*0.4, int(unit*0.055))
    d = ImageDraw.Draw(canvas); tw = d.textlength(design.badge, font=fb)
    bw, bh = tw+unit*0.11, unit*0.095; bx, by = w/2-bw/2, y1-bh
    d.rounded_rectangle([bx, by, bx+bw, by+bh], radius=bh/2, fill=hexrgb(pal["rosa"]),
                        outline=(20, 16, 31), width=max(3, unit//220))
    d.text((w/2, by+bh/2), design.badge, font=fb, fill=(255, 255, 255), anchor="mm",
           stroke_width=max(2, unit//300), stroke_fill=(20, 16, 31))
    if debug_grid: g.draw_debug(canvas)
    return canvas.convert("RGB")

def magic_resize(design, formats=("9:16", "1:1", "16:9", "poster"), outdir=OUT, prefix="aion-design-ep3"):
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True); results = {}
    for fmt in formats:
        img = render(design, fmt); name = f"{prefix}-{fmt.replace(':', 'x')}.png"; p = outdir/name
        img.save(p, optimize=True); results[fmt] = {"file": str(p), "size": img.size, "bytes": p.stat().st_size}
    return results

TEMPLATES = {
    "cover_verticale": Design(),
    "thumbnail_orizzontale": Design(kicker="AION ORBIT • NUOVO EPISODIO", badge="GUARDA ORA"),
    "poster": Design(badge="EP. 3 • AION ORBIT"),
}

def synthetic_hero(size=(720, 1280)):
    """Immagine hero generata (nessun asset binario nel repo): gradiente viola,
    bolle e calzino grande. Usata da demo/test quando manca un frame vero."""
    w, h = size
    grad = np.zeros((h, w, 3), np.uint8)
    top, bottom = np.array(hexrgb(BRAND["palette"]["viola_scuro"])), np.array(hexrgb(BRAND["palette"]["viola"]))
    for i in range(3): grad[:, :, i] = np.linspace(top[i], bottom[i], h)[:, None]
    img = Image.fromarray(grad).convert("RGBA")
    for (x, y, s) in [(0.08, 0.55, 150), (0.78, 0.42, 190), (0.62, 0.72, 120), (0.18, 0.82, 100)]:
        img.alpha_composite(sticker_bubble(s), (int(w*x), int(h*y)))
    img.alpha_composite(sticker_sock(int(w*0.62)), (int(w*0.19), int(h*0.38)))
    img.alpha_composite(sticker_star(150), (int(w*0.72), int(h*0.16)))
    return img.convert("RGB")

def demo(immagine=None, outdir=OUT):
    """Demo completa; senza `immagine` usa l'hero sintetico (zero asset)."""
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    design = Design(immagine=immagine or "")
    res = magic_resize(design, outdir=outdir)
    sheet = Image.new("RGBA", (1200, 420), (42, 10, 74, 255)); x = 20
    for name, fn in STICKERS.items():
        sheet.alpha_composite(fn(360), (x, 30)); x += 235
    sheet.convert("RGB").save(outdir/"aion-design-elementi-stickers.png", optimize=True)
    hero = Image.open(immagine) if immagine else synthetic_hero()
    cut, cov = remove_background(hero, "grabcut")
    cut.thumbnail((540, 960)); cut.save(outdir/"aion-design-sfondo-rimosso.png", optimize=True)
    render(design, "1:1", debug_grid=True).save(outdir/"aion-design-griglia-layout-1x1.png", optimize=True)
    report = {"brand_kit": BRAND, "formati": {k: {"px": v[:2], "uso": v[2]} for k, v in FORMATS.items()},
              "design_unico": design.to_json(), "magic_resize": res,
              "rimozione_sfondo": {"metodo": "GrabCut OpenCV (fallback chroma)", "copertura_soggetto_%": cov},
              "stickers": list(STICKERS), "template": list(TEMPLATES)}
    (outdir/"aion-design-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str))
    print(json.dumps(report, indent=2, ensure_ascii=False, default=str)); return report

# ===== Modello progetto/pagine/elementi (editor) =====
@dataclass
class Element:
    tipo: str            # testo|immagine|sticker|badge|forma
    nome: str; x: float; y: float; w: float; h: float  # coordinate normalizzate 0..1
    contenuto: str = ""; stile: dict = field(default_factory=dict); bloccato: bool = False
@dataclass
class Page:
    nome: str; formato: str; elementi: list = field(default_factory=list)
@dataclass
class Project:
    nome: str; pagine: list = field(default_factory=list)
    brand_kit: dict = field(default_factory=lambda: BRAND)
    def to_json(self): return json.dumps(asdict(self), indent=2, ensure_ascii=False, default=str)
    @classmethod
    def from_json(cls, s):
        d = json.loads(s)
        d["pagine"] = [Page(p["nome"], p["formato"], [Element(**e) for e in p["elementi"]]) for p in d["pagine"]]
        return cls(**d)

def episode_project(design: Design) -> Project:
    """Preset episodio: 3 pagine (cover, card, thumbnail) da un design."""
    pages = []
    for nome, fmt in [("Cover verticale", "9:16"), ("Card episodio", "1:1"), ("Thumbnail", "16:9")]:
        pages.append(Page(nome, fmt, [
            Element("immagine", "hero", 0, 0, 1, 1, design.immagine, {"focal": list(design.focal)}),
            Element("testo", "kicker", .1, .03, .8, .06, design.kicker, {"colore": "giallo", "peso": "Black"}),
            Element("testo", "titolo", .05, .10, .9, .16, design.titolo, {"colore": "bianco", "contorno": "nero"}),
            Element("testo", "titolo2", .05, .24, .9, .16, design.titolo2, {"colore": "rosa", "contorno": "nero"}),
            Element("badge", "episodio", .35, .90, .3, .07, design.badge, {"forma": "pillola", "colore": "rosa"}),
        ] + [Element("sticker", n, x, y, s, s, n) for n, x, y, s in design.stickers]))
    return Project("AION ORBIT Ep.3 — Pianeta Calzini", pages)

def export_mp4_cover(png_path, mp4_path, seconds=3, fps=24):
    """Cover animata MP4 (zoom lento) da PNG, via ffmpeg. Ritorna bytes.
    Richiede ffmpeg nel PATH; solleva RuntimeError se assente."""
    import shutil, subprocess
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg non trovato nel PATH: cover MP4 non generata")
    frames = seconds*fps
    cmd = ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(png_path),
           "-vf", f"scale=1080:1920,zoompan=z='min(zoom+0.0012,1.12)':d={frames}:s=720x1280:fps={fps}",
           "-t", str(seconds), "-c:v", "libx264", "-pix_fmt", "yuv420p", str(mp4_path)]
    subprocess.run(cmd, check=True); return Path(mp4_path).stat().st_size

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="AION Design Studio")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--immagine"); ap.add_argument("--formato", default="9:16")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    if a.demo or not a.immagine:
        demo(a.immagine, Path(a.out))
    else:
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        p = out/f"aion-design-custom-{a.formato.replace(':', 'x')}.png"
        render(Design(immagine=a.immagine), a.formato).save(p); print(p)
