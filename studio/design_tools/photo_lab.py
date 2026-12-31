#!/usr/bin/env python3
"""AION Photo Lab: livelli/maschere/blend, pennelli, heal/clone, selezioni,
correzione colore/grading, filtri, compositing, effetti testo.

Equivalente funzionale (per i workflow AION) di un editor fotografico a
livelli tipo Photoshop, citato solo a scopo esplicativo. Export progetto
aperto: PNG per livello + manifest JSON (nessun formato proprietario).
OpenCV e' opzionale: heal/bacchetta hanno fallback Pillow/numpy.
"""
from __future__ import annotations
import argparse, json, os
from dataclasses import dataclass, field
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

try:
    import cv2
except ImportError:  # fallback puri sotto; il resto del modulo funziona uguale
    cv2 = None

OUT = Path(os.environ.get("AION_DESIGN_OUT", "out/design-tools"))
_FONT_CANDIDATES = [str(Path(__file__).resolve().parents[1] / "fonts" / "Baloo2.ttf"),
                    "/usr/share/fonts/truetype/noto/NotoSans-Black.ttf",
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
def _font(size):
    for p in _FONT_CANDIDATES:
        if os.path.exists(p): return ImageFont.truetype(p, int(size))
    try: return ImageFont.load_default(size=int(size))
    except TypeError: return ImageFont.load_default()

# ---------- Livelli / maschere / blend ----------
BLENDS = ("normal", "multiply", "screen", "overlay", "soft_light")
def blend(base: np.ndarray, top: np.ndarray, mode="normal", opacity=1.0):
    b, t = base.astype(float)/255, top.astype(float)/255
    if mode == "multiply": r = b*t
    elif mode == "screen": r = 1-(1-b)*(1-t)
    elif mode == "overlay": r = np.where(b < .5, 2*b*t, 1-2*(1-b)*(1-t))
    elif mode == "soft_light": r = (1-2*t)*b*b+2*t*b
    else: r = t
    return np.clip((b*(1-opacity)+r*opacity)*255, 0, 255).astype(np.uint8)

@dataclass
class Layer:
    nome: str; immagine: Image.Image; opacita: float = 1.0; blend_mode: str = "normal"
    maschera: Image.Image | None = None; visibile: bool = True; tipo: str = "pixel"
    def apply_mask(self):
        im = self.immagine.convert("RGBA")
        if self.maschera is not None:
            arr = np.array(im)
            arr[:, :, 3] = (arr[:, :, 3].astype(float)
                            * np.array(self.maschera.convert("L").resize(im.size)).astype(float)/255).astype(np.uint8)
            im = Image.fromarray(arr)
        return im

@dataclass
class Document:
    w: int; h: int; livelli: list = field(default_factory=list); nome: str = "documento"
    def add(self, layer): self.livelli.append(layer); return layer
    def flatten(self) -> Image.Image:
        base = np.zeros((self.h, self.w, 3), np.uint8)
        for L in self.livelli:
            if not L.visibile: continue
            im = L.apply_mask()
            if im.size != (self.w, self.h): im = im.resize((self.w, self.h))
            arr = np.array(im); alpha = (arr[:, :, 3:4].astype(float)/255)*L.opacita
            blended = blend(base, arr[:, :, :3], L.blend_mode, 1.0)
            base = np.clip(base*(1-alpha)+blended*alpha, 0, 255).astype(np.uint8)
        return Image.fromarray(base)
    def export_layers(self, outdir: Path):
        """Progetto aperto: cartella con PNG per livello (+maschera) e
        manifest JSON con ordine/blend/opacita'. Importabile a mano in
        qualsiasi editor a livelli (GIMP, Krita, ...)."""
        outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True); entries = []
        for i, L in enumerate(self.livelli):
            fn = f"{i:02d}-{L.nome}.png"; L.immagine.convert("RGBA").save(outdir/fn, optimize=True)
            mask_fn = None
            if L.maschera is not None:
                mask_fn = f"{i:02d}-{L.nome}-maschera.png"
                L.maschera.convert("L").save(outdir/mask_fn, optimize=True)
            entries.append({"ordine": i, "nome": L.nome, "tipo": L.tipo, "file": fn, "maschera": mask_fn,
                            "blend": L.blend_mode, "opacita": L.opacita, "visibile": L.visibile})
        manifest = {"formato": "AION-LIVELLI v1 (aperto, PNG + JSON)",
                    "documento": self.nome, "canvas": [self.w, self.h], "livelli": entries,
                    "import": "Carica i PNG in pila nell'ordine del manifest, imposta blend/opacita' "
                              "da questo JSON; maschere: aggiungi maschera al livello e incolla il PNG -maschera"}
        (outdir/"manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
        return manifest

# ---------- Pennelli / selezioni ----------
def brush_stroke(img, points, radius=18, color=(255, 95, 162), hardness=0.7, opacity=0.85):
    """Pennello con bordo morbido (hardness<1 = feather gaussiano)."""
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(overlay)
    if len(points) > 1: d.line(points, fill=color+(255,), width=radius*2, joint="curve")
    for p in points: d.ellipse([p[0]-radius, p[1]-radius, p[0]+radius, p[1]+radius], fill=color+(255,))
    if hardness < 1: overlay = overlay.filter(ImageFilter.GaussianBlur(radius*(1-hardness)))
    a = np.array(overlay); a[:, :, 3] = (a[:, :, 3]*opacity).astype(np.uint8)
    out = img.convert("RGBA"); out.alpha_composite(Image.fromarray(a)); return out

def selection_rect(size, box, feather=0):
    m = Image.new("L", size, 0); ImageDraw.Draw(m).rectangle(box, fill=255)
    return m.filter(ImageFilter.GaussianBlur(feather)) if feather else m
def selection_lasso(size, points, feather=2):
    m = Image.new("L", size, 0); ImageDraw.Draw(m).polygon(points, fill=255)
    return m.filter(ImageFilter.GaussianBlur(feather)) if feather else m
def selection_wand(img, seed, tolerance=32):
    """Bacchetta magica: flood-fill dal seme entro la tolleranza di colore.
    Con OpenCV usa floodFill; senza, flood-fill numpy/Python equivalente."""
    rgb = np.array(img.convert("RGB"))
    if cv2 is not None:
        arr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR); h, w = arr.shape[:2]
        mask = np.zeros((h+2, w+2), np.uint8)
        cv2.floodFill(arr, mask, seed, (0, 0, 0), (tolerance,)*3, (tolerance,)*3,
                      4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY)
        return Image.fromarray(mask[1:-1, 1:-1])
    h, w = rgb.shape[:2]; sx, sy = seed
    seed_col = rgb[sy, sx].astype(int)
    ok = (np.abs(rgb.astype(int)-seed_col) <= tolerance).all(axis=2)
    seen = np.zeros((h, w), bool); stack = [(sy, sx)]
    while stack:
        y, x = stack.pop()
        if seen[y, x] or not ok[y, x]: continue
        seen[y, x] = True
        if x > 0: stack.append((y, x-1))
        if x < w-1: stack.append((y, x+1))
        if y > 0: stack.append((y-1, x))
        if y < h-1: stack.append((y+1, x))
    return Image.fromarray((seen*255).astype(np.uint8))

# ---------- Ritocco: heal / clone stamp ----------
def heal(img, mask: Image.Image, radius=7):
    """Spot healing: inpainting Telea (OpenCV) guidato dalla maschera.
    Fallback senza OpenCV: riempimento con versione molto sfocata dell'immagine,
    incollata attraverso la maschera ammorbidita (buono per macchie piccole)."""
    if cv2 is not None:
        bgr = cv2.cvtColor(np.array(img.convert("RGB")), cv2.COLOR_RGB2BGR)
        m = (np.array(mask.convert("L")) > 0).astype(np.uint8)*255
        out = cv2.inpaint(bgr, m, radius, cv2.INPAINT_TELEA)
        return Image.fromarray(cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
    base = img.convert("RGB")
    filled = base.filter(ImageFilter.GaussianBlur(max(radius*2, 4)))
    soft = mask.convert("L").resize(base.size).filter(ImageFilter.GaussianBlur(max(radius//2, 1)))
    return Image.composite(filled, base, soft)
def clone_stamp(img, src_xy, dst_box):
    """Timbro clone: copia patch sorgente su destinazione con feather."""
    out = img.convert("RGBA").copy(); w = dst_box[2]-dst_box[0]; h = dst_box[3]-dst_box[1]
    patch = img.convert("RGBA").crop((src_xy[0], src_xy[1], src_xy[0]+w, src_xy[1]+h))
    mask = Image.new("L", (w, h), 0); ImageDraw.Draw(mask).ellipse([0, 0, w, h], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(8)); out.paste(patch, (dst_box[0], dst_box[1]), mask); return out

# ---------- Colore / grading / filtri ----------
def color_correct(img, brightness=1.0, contrast=1.0, saturation=1.0, temperature=0.0, gamma=1.0):
    im = img.convert("RGB")
    im = ImageEnhance.Brightness(im).enhance(brightness)
    im = ImageEnhance.Contrast(im).enhance(contrast)
    im = ImageEnhance.Color(im).enhance(saturation)
    arr = np.array(im).astype(float)
    arr[:, :, 0] = np.clip(arr[:, :, 0]*(1+temperature), 0, 255)
    arr[:, :, 2] = np.clip(arr[:, :, 2]*(1-temperature), 0, 255)
    arr = 255*(arr/255)**(1/max(gamma, 0.01)); return Image.fromarray(arr.astype(np.uint8))
def curves_lut(points):  # punti (in,out) 0..255 -> LUT 256
    xs = [p[0] for p in points]; ys = [p[1] for p in points]
    return np.interp(np.arange(256), xs, ys).astype(np.uint8)
def apply_lut(img, lut): return Image.fromarray(lut[np.array(img.convert("RGB"))])
def grade_teal_orange(img):  # split-tone semplice
    arr = np.array(img.convert("RGB")).astype(float); lum = arr.mean(axis=2, keepdims=True)/255
    arr[:, :, 0] += lum[:, :, 0]*18; arr[:, :, 2] += (1-lum[:, :, 0])*22; arr[:, :, 1] += 6
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
FILTERS = {"sharpen": lambda im: im.filter(ImageFilter.UnsharpMask(2, 140, 2)),
           "blur": lambda im: im.filter(ImageFilter.GaussianBlur(3)),
           "edge": lambda im: im.convert("L").filter(ImageFilter.FIND_EDGES).convert("RGB"),
           "posterize": lambda im: Image.fromarray((np.array(im.convert("RGB"))//42*42).astype(np.uint8)),
           "bloom": lambda im: Image.fromarray(np.clip(
               np.array(im.convert("RGB")).astype(float)
               + np.array(im.convert("RGB").filter(ImageFilter.GaussianBlur(18))).astype(float)*0.35,
               0, 255).astype(np.uint8))}
def vignette_layer(size, strength=0.55):
    w, h = size; y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt(((x-w/2)/(w/2))**2+((y-h/2)/(h/2))**2)
    alpha = np.clip((d-0.55)*strength*255, 0, 200).astype(np.uint8)
    arr = np.zeros((h, w, 4), np.uint8); arr[:, :, 3] = alpha; return Image.fromarray(arr, "RGBA")
def text_effect_layer(size, text, xy, size_px=90, fill=(255, 255, 255),
                      stroke=(20, 16, 31), glow=(255, 95, 162)):
    layer = Image.new("RGBA", size, (0, 0, 0, 0)); f = _font(size_px)
    glow_im = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(glow_im).text(xy, text, font=f, fill=glow+(255,), anchor="ma",
                                 stroke_width=10, stroke_fill=glow+(255,))
    layer.alpha_composite(glow_im.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(layer)
    d.text((xy[0]+4, xy[1]+5), text, font=f, fill=(0, 0, 0, 255), anchor="ma",
           stroke_width=8, stroke_fill=(0, 0, 0, 255))
    d.text(xy, text, font=f, fill=fill+(255,), anchor="ma", stroke_width=8, stroke_fill=stroke+(255,))
    return layer

def metrics(before, after):
    """Metriche prima/dopo in puro numpy (nessuna dipendenza da OpenCV)."""
    a = np.array(before.convert("RGB")).astype(float)
    b = np.array(after.convert("RGB")).astype(float)
    def saturation(x):
        mx, mn = x.max(axis=2), x.min(axis=2)
        return float(np.where(mx > 0, (mx-mn)/np.maximum(mx, 1)*255, 0).mean())
    def sharpness(x):
        g = x.mean(axis=2); p = np.pad(g, 1, mode="edge")
        lap = p[:-2, 1:-1]+p[2:, 1:-1]+p[1:-1, :-2]+p[1:-1, 2:]-4*g
        return float(lap.var())
    return {"luminosita_media_prima": round(float(a.mean()), 1),
            "luminosita_media_dopo": round(float(b.mean()), 1),
            "saturazione_media_prima": round(saturation(a), 1),
            "saturazione_media_dopo": round(saturation(b), 1),
            "nitidezza_laplaciano_prima": round(sharpness(a), 1),
            "nitidezza_laplaciano_dopo": round(sharpness(b), 1),
            "pixel_cambiati_%": round(float((np.abs(a-b).max(axis=2) > 8).mean()*100), 1)}

def synthetic_frame(size=(720, 1280)):
    """Frame sintetico con artefatti veri da rimuovere (nessun asset binario):
    pavimento viola, bolle, bastoncino nero, falce e macchia in alto."""
    w, h = size; img = Image.new("RGB", size, (42, 10, 74)); d = ImageDraw.Draw(img)
    d.rectangle([0, int(h*0.78), w, h], fill=(123, 31, 224))          # pavimento
    for (x, y, r) in [(90, 300, 46), (620, 520, 60), (150, 760, 38), (560, 240, 34)]:
        d.ellipse([x-r, y-r, x+r, y+r], fill=(140, 220, 255), outline=(255, 255, 255), width=3)
    d.ellipse([w*0.32, h*0.34, w*0.68, h*0.62], fill=(255, 95, 162), outline=(20, 16, 31), width=6)
    d.line([(438, 300), (452, 375)], fill=(0, 0, 0), width=14)        # artefatto: bastoncino
    d.arc([388, 18, 478, 112], 285, 155, fill=(0, 0, 0), width=26)    # artefatto: falce
    d.ellipse([52, 52, 92, 92], fill=(0, 0, 0))                       # artefatto: macchia
    return img

def demo(immagine=None, outdir=OUT):
    """Demo completa; senza `immagine` usa il frame sintetico con artefatti."""
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    src = Image.open(immagine).convert("RGB") if immagine else synthetic_frame()
    w, h = src.size; sx, sy = w/720, h/1280
    doc = Document(w, h, nome="frame-ritoccato")
    doc.add(Layer("base-originale", src.convert("RGBA")))
    heal_mask = Image.new("L", (w, h), 0); d = ImageDraw.Draw(heal_mask)
    d.line([(438*sx, 300*sy), (452*sx, 375*sy)], fill=255, width=max(4, int(16*sx)))
    d.arc([388*sx, 18*sy, 478*sx, 112*sy], 285, 155, fill=255, width=max(4, int(30*sx)))
    d.ellipse([52*sx, 52*sy, 92*sx, 92*sy], fill=255)
    healed = heal(src, heal_mask, radius=9)
    heal_mask_big = heal_mask.filter(ImageFilter.MaxFilter(15))
    doc.add(Layer("heal-artefatti", healed.convert("RGBA"), maschera=heal_mask_big, tipo="ritocco"))
    graded = FILTERS["sharpen"](grade_teal_orange(apply_lut(
        color_correct(healed.convert("RGB"), 1.04, 1.10, 1.32, 0.03, 1.05),
        curves_lut([(0, 8), (64, 52), (128, 132), (192, 208), (255, 248)]))))
    doc.add(Layer("grading-colore", graded.convert("RGBA"), tipo="regolazione"))
    box = (int(560*sx), int(820*sy), int(680*sx), int(940*sy))
    cloned = clone_stamp(graded, (int(10*sx), int(180*sy)), box)
    clone_mask = Image.new("L", (w, h), 0); ImageDraw.Draw(clone_mask).ellipse(box, fill=255)
    clone_mask = clone_mask.filter(ImageFilter.GaussianBlur(8))
    doc.add(Layer("clone-bolla", cloned, opacita=0.9, blend_mode="screen",
                  maschera=clone_mask, tipo="ritocco"))
    doc.add(Layer("bloom-luci", FILTERS["bloom"](graded).convert("RGBA"),
                  blend_mode="screen", opacita=0.14, tipo="filtro"))
    wand = selection_wand(graded, (w//2, int(h*0.92)), tolerance=38)
    glow = Image.new("RGBA", (w, h), (255, 95, 162, 120))
    doc.add(Layer("alone-pavimento-bacchetta", glow, blend_mode="soft_light",
                  opacita=0.35, maschera=wand, tipo="effetto"))
    doc.add(Layer("vignettatura", vignette_layer((w, h), 0.35), tipo="effetto"))
    doc.add(Layer("testo-ep3", text_effect_layer((w, h), "EP. 3", (w//2, h-int(190*sy)),
                                                 int(92*sx), fill=(255, 210, 63)), tipo="testo"))
    after = doc.flatten()
    sheet = Image.new("RGB", (w*2+24, h+70), (20, 16, 31))
    sheet.paste(src, (0, 70)); sheet.paste(after, (w+24, 70))
    sd = ImageDraw.Draw(sheet); f = _font(44)
    sd.text((24, 12), "PRIMA", font=f, fill=(255, 255, 255))
    sd.text((w+48, 12), "DOPO (heal+clone+grading)", font=f, fill=(255, 210, 63))
    sheet.save(outdir/"aion-photo-lab-prima-dopo.png", optimize=True)
    after.save(outdir/"aion-photo-lab-frame-pulito.png", optimize=True)
    manifest = doc.export_layers(outdir/"aion-photo-lab-livelli")
    rep = {"frame_sorgente": immagine or "sintetico (artefatti generati)",
           "operazioni": ["heal su 3 artefatti", "clone stamp bolla",
                          "curve S + brightness/contrast/saturation/temperatura/gamma",
                          "split-tone teal-orange", "bloom screen 14% + sharpen unsharp",
                          "bacchetta magica pavimento -> alone soft-light con maschera",
                          "vignettatura", "testo EP.3 con glow+contorno+ombra"],
           "livelli": [l["nome"] for l in manifest["livelli"]],
           "metriche": metrics(src, after)}
    (outdir/"aion-photo-lab-report.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False))
    print(json.dumps(rep, indent=2, ensure_ascii=False)); return rep

# ===== Livelli di regolazione + azioni batch =====
@dataclass
class AdjustmentLayer:
    """Regolazione non distruttiva: parametri serializzabili in JSON."""
    nome: str; regolazione: str; parametri: dict = field(default_factory=dict)
    opacita: float = 1.0; visibile: bool = True; tipo: str = "regolazione"
    def apply(self, img):
        if self.regolazione == "colore": return color_correct(img, **self.parametri)
        if self.regolazione == "curve":
            return apply_lut(img, curves_lut([tuple(p) for p in self.parametri["punti"]]))
        if self.regolazione in FILTERS: return FILTERS[self.regolazione](img)
        if self.regolazione == "split_tone": return grade_teal_orange(img)
        if self.regolazione == "toon": return toon_banding(img, **self.parametri)
        if self.regolazione == "materiale": return apply_material(img, self.parametri["preset"])
        raise ValueError(self.regolazione)

ACTIONS = {  # azioni registrate: sequenze riusabili
    "pop_cartoon": [("colore", {"brightness": 1.04, "contrast": 1.10, "saturation": 1.32}),
                    ("curve", {"punti": [[0, 8], [128, 134], [255, 248]]}), ("sharpen", {})],
    "morbido_bolle": [("colore", {"brightness": 1.06, "contrast": 0.96, "saturation": 1.10}),
                      ("bloom", {})],
    "toon_5_bande": [("toon", {"bands": 5, "outline": 0.5}),
                     ("colore", {"contrast": 1.06, "saturation": 1.15})],
}
def run_action(img, action_name):
    out = img.convert("RGB")
    for reg, par in ACTIONS[action_name]:
        out = AdjustmentLayer(reg, reg, par).apply(out)
    return out
def batch_action(paths, action_name, outdir):
    """Applica un'azione a piu' frame; ritorna lista file prodotti."""
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True); done = []
    for p in paths:
        out = run_action(Image.open(p), action_name)
        q = outdir/f"{Path(p).stem}-{action_name}.png"; out.save(q, optimize=True); done.append(str(q))
    return done

# ===== Qualita' cartoon: bande di tono, materiali, profondita' =====
# Passaggio qualita' AION: personaggi/superfici con 4-6 bande di tono nette
# (niente gradienti piatti), materiali definiti, profondita' vera.
def toon_banding(img, bands=5, outline=0.0):
    """Toon shading: quantizza la luminanza in `bands` bande (consigliate 4-6)
    conservando tinta e saturazione; `outline` 0..1 scurisce i bordi forti."""
    if not 2 <= bands <= 8: raise ValueError("bands deve essere tra 2 e 8 (consigliate 4-6)")
    arr = np.array(img.convert("RGB")).astype(float)
    lum = arr @ np.array([0.299, 0.587, 0.114])
    idx = np.clip(np.floor(lum/256.0*bands), 0, bands-1)  # banda 0..bands-1
    q = np.rint(idx/(bands-1)*255.0)                       # luminanza della banda
    scale = np.divide(q, lum, out=np.zeros_like(q), where=lum > 0)
    out = arr*scale[:, :, None]
    if outline > 0:
        gy, gx = np.gradient(lum)
        edge = np.clip((np.hypot(gx, gy)-28)/90, 0, 1)*outline
        out *= (1-edge[:, :, None]*0.85)
    return Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8))

def outline_layer(img, threshold=42, color=(20, 16, 31), width=1):
    """Livello RGBA con le sole linee di contorno (per rinforzare le superfici)."""
    lum = np.array(img.convert("L")).astype(float)
    gy, gx = np.gradient(lum)
    alpha = np.clip((np.hypot(gx, gy)-threshold)*4, 0, 255).astype(np.uint8)
    m = Image.fromarray(alpha, "L")
    if width > 1: m = m.filter(ImageFilter.MaxFilter(2*width-1))
    layer = Image.new("RGBA", img.size, color+(0,)); layer.putalpha(m); return layer

MATERIAL_PRESETS = {  # definizione superficie: bande, colore, luce, contorno
    "velluto_morbido":  {"bande": 4, "saturation": 1.05, "contrast": 0.95, "bloom": 0.25, "outline": 0.15,
                         "descrizione": "superfici morbide/opache, ombre larghe"},
    "plastica_lucida":  {"bande": 5, "saturation": 1.25, "contrast": 1.12, "bloom": 0.35, "outline": 0.50,
                         "descrizione": "giocattoli/props lucidi, highlight netto"},
    "gomma_opaca":      {"bande": 4, "saturation": 1.10, "contrast": 1.00, "bloom": 0.0, "outline": 0.60,
                         "descrizione": "pneumatici/suole, niente riflessi"},
    "metallo_cartoon":  {"bande": 6, "saturation": 0.85, "contrast": 1.25, "bloom": 0.50, "outline": 0.70,
                         "descrizione": "navi/robot: bande strette e contrasto alto"},
    "legno_dipinto":    {"bande": 5, "saturation": 1.15, "contrast": 1.05, "bloom": 0.0, "outline": 0.55,
                         "descrizione": "set/props dipinti a mano"},
    "tessuto_calzino":  {"bande": 5, "saturation": 1.20, "contrast": 1.02, "bloom": 0.10, "outline": 0.65,
                         "descrizione": "personaggi calzino: colore pieno, contorno forte"},
    "pelle_cartoon":    {"bande": 5, "saturation": 1.08, "contrast": 0.98, "bloom": 0.15, "outline": 0.35,
                         "descrizione": "volti/mani: bande morbide, niente posterizzazione dura"},
    "vetro_bolla":      {"bande": 6, "saturation": 1.10, "contrast": 1.15, "bloom": 0.60, "outline": 0.25,
                         "descrizione": "bolle/vetri: luce e trasparenza suggerita dal bloom"},
}
def apply_material(img, preset):
    """Applica un preset materiale: bande toon + colore + bloom + contorno."""
    if preset not in MATERIAL_PRESETS:
        raise ValueError(f"preset sconosciuto: {preset} (validi: {sorted(MATERIAL_PRESETS)})")
    p = MATERIAL_PRESETS[preset]
    out = toon_banding(img, bands=p["bande"], outline=p["outline"])
    out = color_correct(out, contrast=p["contrast"], saturation=p["saturation"])
    if p["bloom"]:
        glow = FILTERS["bloom"](out)
        out = Image.blend(out, glow, min(p["bloom"], 1.0))
    return out

def depth_gradient(size, horizon=0.62):
    """Mappa di profondita' sintetica (float h x w, 0=vicino in basso,
    1=lontano all'orizzonte e sopra): base per DOF e prospettiva aerea
    quando il motore non fornisce una depth map vera."""
    w, h = size; y = np.linspace(0, 1, h)[:, None]  # 0=alto, 1=basso
    # basso vicino (0), orizzonte e sopra lontano (1)
    depth = np.clip((1-y)/max(1-horizon, 0.01), 0, 1)
    return np.repeat(depth, w, axis=1).astype(float)

def atmospheric_perspective(img, depth, fog_color=(150, 180, 255), density=0.55):
    """Prospettiva atmosferica: il lontano schiarisce verso il colore nebbia
    (e perde contrasto), il vicino resta pieno: profondita' leggibile."""
    arr = np.array(img.convert("RGB")).astype(float)
    d = np.asarray(depth, dtype=float)
    if d.shape != arr.shape[:2]: raise ValueError("depth deve avere la stessa forma dell'immagine")
    a = (np.clip(d, 0, 1)**1.5*density)[:, :, None]
    fog = np.array(fog_color, dtype=float)[None, None, :]
    return Image.fromarray(np.clip(arr*(1-a)+fog*a, 0, 255).astype(np.uint8))

def depth_of_field(img, depth, focus=0.35, blur_radius=10, range_=0.45):
    """Profondita' di campo: nitido sul piano focale (depth=focus), sfocato
    progressivamente vicino e lontano."""
    base = img.convert("RGB")
    d = np.asarray(depth, dtype=float)
    if d.shape != (base.height, base.width):
        raise ValueError("depth deve avere la stessa forma dell'immagine")
    blurred = base.filter(ImageFilter.GaussianBlur(blur_radius))
    mask = Image.fromarray(
        (np.clip(np.abs(d-focus)/max(range_, 0.01), 0, 1)*255).astype(np.uint8), "L")
    mask = mask.filter(ImageFilter.GaussianBlur(3))
    return Image.composite(blurred, base, mask)

def split_depth_layers(img, depth, bands=3):
    """Divide l'immagine in `bands` livelli RGBA per fascia di profondita'
    (primo piano -> sfondo): pronti per multiplane/parallasse del motore."""
    base = img.convert("RGBA"); d = np.asarray(depth, dtype=float)
    layers = []
    for i in range(bands):
        lo, hi = i/bands, (i+1)/bands
        m = ((d >= lo) & (d < hi if i < bands-1 else d <= hi))
        arr = np.array(base); arr[:, :, 3] = np.where(m, arr[:, :, 3], 0)
        layers.append(Image.fromarray(arr, "RGBA"))
    return layers

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="AION Photo Lab")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--immagine"); ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(); demo(a.immagine, Path(a.out))
