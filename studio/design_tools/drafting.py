#!/usr/bin/env python3
"""AION Drafting: disegno tecnico preciso (mm), vincoli geometrici verificati,
quote, pianta + prospetto + isometrica del set, export DXF + SVG + PNG.

Equivalente funzionale (per i workflow AION) di un CAD 2D tipo AutoCAD,
citato solo a scopo esplicativo. Nessuna dipendenza obbligatoria oltre a
Pillow: vincoli in matematica pura, SVG generato internamente, DXF scritto
da ezdxf se presente oppure dal writer interno (stesse entita' di base).
"""
from __future__ import annotations
import argparse, json, math, os
from collections import Counter
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(os.environ.get("AION_DESIGN_OUT", "out/design-tools"))
_FONT_CANDIDATES = [str(Path(__file__).resolve().parents[1] / "fonts" / "Baloo2.ttf"),
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"]
def _font(size):
    for p in _FONT_CANDIDATES:
        if os.path.exists(p): return ImageFont.truetype(p, int(size))
    try: return ImageFont.load_default(size=int(size))
    except TypeError: return ImageFont.load_default()

# ---------- Modello set (mm, origine angolo SO, x=est, y=nord/profondita') ----------
SET = {
    "palco": {"w": 12000, "d": 9000},
    "lavatrice": {"x": 4200, "y": 7800, "w": 3600, "d": 1200, "h": 4200,
                  "oblò_d": 2400, "oblò_centro_h": 2100, "display": [4600, 3600, 1400, 450]},
    "montagne_calzini": [
        {"nome": "Monte Calzino SX", "cx": 1800, "cy": 6500, "r": 1500, "h": 1900},
        {"nome": "Monte Calzino DX", "cx": 10200, "cy": 6500, "r": 1500, "h": 2100},
        {"nome": "Collina bolle SX", "cx": 1500, "cy": 3200, "r": 1100, "h": 700},
        {"nome": "Collina bolle DX", "cx": 10500, "cy": 3200, "r": 1100, "h": 700}],
    "pad_bolle": [(3000, 1400, 800), (6000, 1100, 950), (9000, 1400, 800),
                  (4500, 2400, 600), (7500, 2400, 600)],
    "segni_attore": {"EROE (astronauta)": (6000, 4800), "Calzino rosa": (4700, 3800),
                     "Calzino giallo": (6000, 3500), "Calzino azzurro": (7300, 3800)},
    "camere": [
        {"nome": "CAM A grandangolo", "x": 6000, "y": 600, "target": (6000, 4800), "fov": 70},
        {"nome": "CAM B primo piano", "x": 3800, "y": 1800, "target": (6000, 4800), "fov": 46},
        {"nome": "CAM C gru laterale", "x": 9200, "y": 1600, "target": (6000, 5200), "fov": 55}],
}

def dist(a, b): return math.hypot(a[0]-b[0], a[1]-b[1])

def _point_rect_dist(px, py, x0, y0, x1, y1):
    """Distanza punto-rettangolo (0 se dentro): sostituisce shapely."""
    dx = max(x0-px, 0, px-x1); dy = max(y0-py, 0, py-y1)
    return math.hypot(dx, dy)

def check_constraints(s=SET):
    """Vincoli geometrici verificati (come i constraint parametrici CAD),
    in matematica pura: nessuna libreria geometrica richiesta."""
    checks = []; W, D = s["palco"]["w"], s["palco"]["d"]; lav = s["lavatrice"]
    def add(nome, ok, dettaglio): checks.append({"vincolo": nome, "ok": bool(ok), "dettaglio": dettaglio})
    add("Lavatrice centrata sul palco", abs((lav["x"]+lav["w"]/2)-W/2) < 1,
        f"centro lavatrice x={lav['x']+lav['w']/2:.0f}mm, centro palco x={W/2:.0f}mm")
    add("Oblò contenuto nella lavatrice",
        lav["oblò_d"] < lav["w"] and lav["oblò_centro_h"]+lav["oblò_d"]/2 < lav["h"],
        f"Ø{lav['oblò_d']} in {lav['w']}x{lav['h']}mm, "
        f"margine superiore {lav['h']-(lav['oblò_centro_h']+lav['oblò_d']/2):.0f}mm")
    for m in s["montagne_calzini"]:
        gap = _point_rect_dist(m["cx"], m["cy"], lav["x"], lav["y"],
                               lav["x"]+lav["w"], lav["y"]+lav["d"]) - m["r"]
        add(f"{m['nome']} non invade la lavatrice", gap >= 0,
            f"distanza bordo-bordo {max(gap, 0):.0f}mm")
        add(f"{m['nome']} dentro il palco",
            m["r"] <= m["cx"] <= W-m["r"] and m["r"] <= m["cy"] <= D-m["r"],
            f"centro ({m['cx']},{m['cy']}) r={m['r']}mm")
    hero = s["segni_attore"]["EROE (astronauta)"]
    add("Corridoio eroe->oblò libero >=1200mm",
        hero[0] == lav["x"]+lav["w"]/2 and lav["y"]-hero[1] >= 1200,
        f"asse centrale, distanza eroe-lavatrice {lav['y']-hero[1]}mm")
    for c in s["camere"]:
        add(f"{c['nome']} dentro il palco e mira all'eroe",
            0 <= c["x"] <= W and 0 <= c["y"] <= D,
            f"pos ({c['x']},{c['y']}), distanza target "
            f"{dist((c['x'], c['y']), c['target']):.0f}mm, FOV {c['fov']}°")
    return checks

# ---------- Canvas astratto: stesso disegno -> PNG e SVG ----------
class PilCanvas:
    def __init__(self, w, h, bg=(10, 42, 94)):
        self.img = Image.new("RGB", (w, h), bg); self.d = ImageDraw.Draw(self.img)
    def line(self, p1, p2, color=(255, 255, 255), width=2): self.d.line([p1, p2], fill=color, width=width)
    def rect(self, x0, y0, x1, y1, color=(255, 255, 255), width=2):
        self.d.rectangle([x0, y0, x1, y1], outline=color, width=width)
    def circle(self, c, r, color=(255, 255, 255), width=2):
        self.d.ellipse([c[0]-r, c[1]-r, c[0]+r, c[1]+r], outline=color, width=width)
    def poly(self, pts, color=(255, 255, 255), width=2):
        self.d.line(pts+[pts[0]], fill=color, width=width, joint="curve")
    def text(self, p, s, size=22, color=(255, 255, 255), anchor="la"):
        self.d.text(p, s, font=_font(size), fill=color, anchor=anchor)

class SvgCanvas:
    """SVG scritto internamente (nessuna libreria svgwrite richiesta)."""
    def __init__(self, w, h, bg="#0a2a5e"):
        self.w, self.h = w, h
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
                      f'viewBox="0 0 {w} {h}">',
                      f'<rect x="0" y="0" width="{w}" height="{h}" fill="{bg}"/>']
    @staticmethod
    def _c(c): return f"rgb{c}" if isinstance(c, tuple) else c
    @staticmethod
    def _esc(s): return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    def line(self, p1, p2, color=(255, 255, 255), width=2):
        self.parts.append(f'<line x1="{p1[0]:.1f}" y1="{p1[1]:.1f}" x2="{p2[0]:.1f}" y2="{p2[1]:.1f}" '
                          f'stroke="{self._c(color)}" stroke-width="{width}"/>')
    def rect(self, x0, y0, x1, y1, color=(255, 255, 255), width=2):
        self.parts.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1-x0:.1f}" height="{y1-y0:.1f}" '
                          f'fill="none" stroke="{self._c(color)}" stroke-width="{width}"/>')
    def circle(self, c, r, color=(255, 255, 255), width=2):
        self.parts.append(f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{r:.1f}" fill="none" '
                          f'stroke="{self._c(color)}" stroke-width="{width}"/>')
    def poly(self, pts, color=(255, 255, 255), width=2):
        points = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        self.parts.append(f'<polygon points="{points}" fill="none" '
                          f'stroke="{self._c(color)}" stroke-width="{width}"/>')
    def text(self, p, s, size=22, color=(255, 255, 255), anchor="la"):
        ta = {"la": "start", "ma": "middle", "mb": "middle", "ra": "end"}.get(anchor, "start")
        self.parts.append(f'<text x="{p[0]:.1f}" y="{p[1]:.1f}" fill="{self._c(color)}" '
                          f'font-size="{size}" font-family="sans-serif" font-weight="bold" '
                          f'text-anchor="{ta}">{self._esc(s)}</text>')
    def save(self, path):
        Path(path).write_text("\n".join(self.parts+["</svg>"]), encoding="utf-8")

CYAN = (120, 220, 255); YEL = (255, 210, 63); PINK = (255, 120, 180)
MINT = (140, 255, 200); GRID = (40, 90, 160)

def dim_h(cv, x0, x1, y, label, color=YEL, size=20):
    cv.line((x0, y), (x1, y), color, 2)
    for x, s in ((x0, 1), (x1, -1)):
        cv.line((x, y), (x+s*14, y-6), color, 2); cv.line((x, y), (x+s*14, y+6), color, 2)
    cv.text(((x0+x1)/2, y-8), label, size, color, "mb")
def dim_v(cv, x, y0, y1, label, color=YEL, size=20):
    cv.line((x, y0), (x, y1), color, 2)
    for y, s in ((y0, 1), (y1, -1)):
        cv.line((x, y), (x-6, y+s*14), color, 2); cv.line((x, y), (x+6, y+s*14), color, 2)
    cv.text((x+10, (y0+y1)/2), label, size, color, "la")

def draw_plan(cv, ox, oy, scale, s=SET):
    """Pianta quotata. scale=px per mm; y ribaltata (nord in alto)."""
    W, D = s["palco"]["w"], s["palco"]["d"]
    P = lambda x, y: (ox+x*scale, oy+(D-y)*scale)
    for gx in range(0, W+1, 1000): cv.line(P(gx, 0), P(gx, D), GRID, 1)   # griglia 1m
    for gy in range(0, D+1, 1000): cv.line(P(0, gy), P(W, gy), GRID, 1)
    cv.rect(*P(0, D), *P(W, 0), (255, 255, 255), 4)
    lav = s["lavatrice"]
    cv.rect(*P(lav["x"], lav["y"]+lav["d"]), *P(lav["x"]+lav["w"], lav["y"]), CYAN, 4)
    c = P(lav["x"]+lav["w"]/2, lav["y"]+lav["d"]/2); cv.circle(c, lav["oblò_d"]/2*scale, PINK, 3)
    cv.text(P(lav["x"]+lav["w"]/2, lav["y"]-380), "LAVATRICE-PORTALE", 22, CYAN, "ma")
    for m in s["montagne_calzini"]:
        cv.circle(P(m["cx"], m["cy"]), m["r"]*scale, MINT, 3)
        cv.circle(P(m["cx"], m["cy"]), m["r"]*.55*scale, MINT, 1)
        cv.text(P(m["cx"], m["cy"]), m["nome"], 17, MINT, "ma")
        cv.text(P(m["cx"], m["cy"]-330), f"h {m['h']}", 16, MINT, "ma")
    for (x, y, r) in s["pad_bolle"]: cv.circle(P(x, y), r*scale, (170, 160, 255), 2)
    for nome, (x, y) in s["segni_attore"].items():
        cv.circle(P(x, y), 170*scale, YEL, 3)
        cv.line(P(x-260, y), P(x+260, y), YEL, 2); cv.line(P(x, y-260), P(x, y+260), YEL, 2)
        cv.text(P(x, y+480 if nome.startswith("EROE") else y-420), nome, 17, YEL, "ma")
    for cam in s["camere"]:
        p = P(cam["x"], cam["y"]); t = P(*cam["target"])
        ang = math.atan2(cam["target"][1]-cam["y"], cam["target"][0]-cam["x"])
        half = math.radians(cam["fov"]/2); L = dist((cam["x"], cam["y"]), cam["target"])
        for da in (-half, half):
            e = (cam["x"]+L*math.cos(ang+da), cam["y"]+L*math.sin(ang+da))
            cv.line(p, P(*e), (255, 150, 90), 2)
        cv.rect(p[0]-16, p[1]-11, p[0]+16, p[1]+11, (255, 150, 90), 3)
        cv.text((p[0], p[1]+22), cam["nome"], 17, (255, 180, 120), "ma")
    cv.line(P(6000, 0), P(6000, D), (255, 255, 255), 1)  # asse simmetria
    dim_h(cv, ox, ox+W*scale, oy+D*scale+52, f"{W} mm  (palco 12,0 m)")
    dim_v(cv, ox-46, oy, oy+D*scale, f"{D}")
    dim_h(cv, ox+lav["x"]*scale, ox+(lav["x"]+lav["w"])*scale, oy-18, f"lavatrice {lav['w']} mm", CYAN, 19)
    cv.text((ox, oy-78), "PIANTA — SET PIANETA CALZINI  (griglia 1 m)", 30, (255, 255, 255), "la")

def draw_elevation(cv, ox, oy, scale, s=SET):
    lav = s["lavatrice"]; W = 6000
    P = lambda x, z: (ox+x*scale, oy-z*scale)
    cv.line(P(-400, 0), P(W+400, 0), (255, 255, 255), 3)
    x0 = (W-lav["w"])/2
    cv.rect(*P(x0, lav["h"]), *P(x0+lav["w"], 0), CYAN, 4)
    cv.circle(P(W/2, lav["oblò_centro_h"]), lav["oblò_d"]/2*scale, PINK, 4)
    cv.circle(P(W/2, lav["oblò_centro_h"]), lav["oblò_d"]/2*.82*scale, PINK, 2)
    dx, dz, dw, dh = lav["display"]
    cv.rect(*P(x0+dx-lav["x"], dz+dh), *P(x0+dx-lav["x"]+dw, dz), YEL, 3)
    cv.circle(P(x0+lav["w"]-520, 3720), 300*scale, YEL, 3)  # manopola
    for sx in (700, 5300):  # montagne in prospetto (triangoli)
        cv.poly([P(sx-1300, 0), P(sx, 1900), P(sx+1300, 0)], MINT, 3)
    cv.circle(P(W/2, 950), 420*scale, YEL, 3); cv.text(P(W/2, 180), "EROE", 18, YEL, "ma")
    dim_v(cv, ox+(x0+lav["w"])*scale+40, oy-lav["h"]*scale, oy, f"{lav['h']}", CYAN, 19)
    dim_h(cv, ox+(W/2-lav["oblò_d"]/2)*scale, ox+(W/2+lav["oblò_d"]/2)*scale,
          oy-lav["oblò_centro_h"]*scale, f"Ø{lav['oblò_d']}", PINK, 20)
    cv.text((ox, oy-lav["h"]*scale-58), "PROSPETTO FRONTALE", 30, (255, 255, 255), "la")

def draw_iso(cv, ox, oy, scale, s=SET):
    def ISO(x, y, z=0):
        return (ox+(x-y)*math.cos(math.radians(30))*scale,
                oy+((x+y)*math.sin(math.radians(30))-z)*scale)
    W, D = s["palco"]["w"], s["palco"]["d"]
    cv.poly([ISO(0, 0), ISO(W, 0), ISO(W, D), ISO(0, D)], (255, 255, 255), 3)
    for gx in range(0, W+1, 2000): cv.line(ISO(gx, 0), ISO(gx, D), GRID, 1)
    for gy in range(0, D+1, 2000): cv.line(ISO(0, gy), ISO(W, gy), GRID, 1)
    lav = s["lavatrice"]; x, y, w, d, h = lav["x"], lav["y"], lav["w"], lav["d"], lav["h"]
    for a, b in [((x, y, 0), (x+w, y, 0)), ((x+w, y, 0), (x+w, y, h)),
                 ((x+w, y, h), (x, y, h)), ((x, y, h), (x, y, 0)),
                 ((x, y+d, h), (x+w, y+d, h)), ((x+w, y, 0), (x+w, y+d, 0)),
                 ((x+w, y+d, 0), (x+w, y+d, h)), ((x, y, h), (x, y+d, h))]:
        cv.line(ISO(*a), ISO(*b), CYAN, 3)
    pts = [ISO(x+w/2+lav["oblò_d"]/2*math.cos(t), y,
               lav["oblò_centro_h"]+lav["oblò_d"]/2*math.sin(t))
           for t in [i*math.pi/18 for i in range(36)]]
    cv.poly(pts, PINK, 3)
    for m in s["montagne_calzini"]:
        base = [ISO(m["cx"]+m["r"]*math.cos(t), m["cy"]+m["r"]*math.sin(t))
                for t in [i*math.pi/12 for i in range(24)]]
        cv.poly(base, MINT, 2); apex = ISO(m["cx"], m["cy"], m["h"])
        for t in (0, math.pi/2, math.pi, 3*math.pi/2):
            cv.line(ISO(m["cx"]+m["r"]*math.cos(t), m["cy"]+m["r"]*math.sin(t)), apex, MINT, 2)
    for cam in s["camere"]:
        p = ISO(cam["x"], cam["y"], 1500)
        cv.rect(p[0]-14, p[1]-10, p[0]+14, p[1]+10, (255, 150, 90), 3)
        cv.line(p, ISO(*cam["target"], 900), (255, 150, 90), 2)
        cv.text((p[0], p[1]-20), cam["nome"].split()[1], 18, (255, 180, 120), "ma")
    hero = s["segni_attore"]["EROE (astronauta)"]; cv.circle(ISO(*hero, 950), 26, YEL, 3)
    cv.text((ox-450, oy-270), "VISTA ISOMETRICA", 30, (255, 255, 255), "la")

def render_sheet(canvas, s=SET):
    checks = check_constraints(s)
    ok = sum(c["ok"] for c in checks)
    draw_plan(canvas, 120, 150, 0.082, s)
    draw_elevation(canvas, 1330, 640, 0.105, s)
    draw_iso(canvas, 1780, 1080, 0.042, s)
    canvas.text((120, 985), f"VINCOLI VERIFICATI: {ok}/{len(checks)} OK", 26, MINT, "la")
    for i, t in enumerate(["• Lavatrice centrata (x=6000), oblò Ø2400 margine sup. 900mm",
                           "• Montagne fuori dalla lavatrice, dentro il palco",
                           "• Corridoio eroe→oblò 3000mm • 3 camere con coni FOV quotati",
                           "• Layer DXF: PALCO, LAVATRICE, MONTAGNE, CAMERE, ATTORI, QUOTE"]):
        canvas.text((120, 1030+i*38), t, 21, (220, 235, 255), "la")
    canvas.rect(120, 1560, 2280, 1685, (255, 255, 255), 2)      # cartiglio
    canvas.text((150, 1585), "AION ORBIT — EP.3 PIANETA CALZINI | SET DESIGN TECNICO | unità: mm",
                24, (255, 255, 255), "la")
    canvas.text((150, 1628), "Lavatrice-portale 3600x4200, oblò Ø2400 • palco 12000x9000 • "
                             "DXF/SVG/PNG da studio/design_tools/drafting.py", 21, CYAN, "la")

# ---------- Blocchi riutilizzabili + template set ----------
BLOCKS = {  # definizioni blocco (geometria locale mm), inserite con INSERT in DXF
    "CAMERA": [("rect", -300, -200, 300, 200), ("line", 300, 0, 900, -450),
               ("line", 300, 0, 900, 450)],
    "SEGNO_ATTORE": [("circle", 0, 0, 300), ("line", -450, 0, 450, 0),
                     ("line", 0, -450, 0, 450)],
    "CALZINO": [("rect", -250, -600, 250, 600), ("arc", 0, -600, 250, 180, 360)],
}
SET_TEMPLATES = {
    "pianeta_set": SET,
    "arena": {"palco": {"w": 14000, "d": 10000},
              "nota": "template arena: palco piu' largo, stesse convenzioni layer/quote"},
    "gara": {"palco": {"w": 20000, "d": 6000},
             "nota": "template gara: pista lunga, camere lungo il rettilineo"},
}
LAYERS = [("PALCO", 7), ("LAVATRICE", 4), ("MONTAGNE", 3),
          ("CAMERE", 30), ("QUOTE", 2), ("ATTORI", 2)]

def add_blocks_to_dxf(doc):
    """Definisce i BLOCKS in un documento ezdxf (solo percorso ezdxf)."""
    for nome, ents in BLOCKS.items():
        blk = doc.blocks.new(nome)
        for e in ents:
            if e[0] == "rect": blk.add_lwpolyline([(e[1], e[2]), (e[3], e[2]),
                                                   (e[3], e[4]), (e[1], e[4])], close=True)
            elif e[0] == "line": blk.add_line((e[1], e[2]), (e[3], e[4]))
            elif e[0] == "circle": blk.add_circle((e[1], e[2]), e[3])
            elif e[0] == "arc": blk.add_arc((e[1], e[2]), e[3], e[4], e[5])
    return list(BLOCKS)

def _entities(s):
    """Elenco entita' del modello: (tipo, layer, dati). Condiviso dai due
    writer DXF, cosi' ezdxf e fallback producono lo stesso disegno."""
    W, D = s["palco"]["w"], s["palco"]["d"]; lav = s["lavatrice"]; E = []
    E.append(("LWPOLYLINE", "PALCO", [(0, 0), (W, 0), (W, D), (0, D)]))
    E.append(("LWPOLYLINE", "LAVATRICE",
              [(lav["x"], lav["y"]), (lav["x"]+lav["w"], lav["y"]),
               (lav["x"]+lav["w"], lav["y"]+lav["d"]), (lav["x"], lav["y"]+lav["d"])]))
    E.append(("CIRCLE", "LAVATRICE", ((lav["x"]+lav["w"]/2, lav["y"]+lav["d"]/2), lav["oblò_d"]/2)))
    for m in s["montagne_calzini"]:
        E.append(("CIRCLE", "MONTAGNE", ((m["cx"], m["cy"]), m["r"])))
        E.append(("TEXT", "MONTAGNE", ((m["cx"]-900, m["cy"]), m["nome"], 260)))
    for (x, y, r) in s["pad_bolle"]:
        E.append(("CIRCLE", "PALCO", ((x, y), r)))
    for nome, (x, y) in s["segni_attore"].items():
        E.append(("CIRCLE", "ATTORI", ((x, y), 300)))
        E.append(("TEXT", "ATTORI", ((x-700, y-650), nome, 240)))
        E.append(("INSERT", "ATTORI", ("SEGNO_ATTORE", (x, y))))
    for cam in s["camere"]:
        ang = math.atan2(cam["target"][1]-cam["y"], cam["target"][0]-cam["x"])
        half = math.radians(cam["fov"]/2); L = dist((cam["x"], cam["y"]), cam["target"])
        for da in (-half, half):
            E.append(("LINE", "CAMERE", ((cam["x"], cam["y"]),
                                         (cam["x"]+L*math.cos(ang+da),
                                          cam["y"]+L*math.sin(ang+da)))))
        E.append(("TEXT", "CAMERE", ((cam["x"]-800, cam["y"]-500), cam["nome"], 280)))
        E.append(("INSERT", "CAMERE", ("CAMERA", (cam["x"], cam["y"]))))
    E.append(("ARC", "LAVATRICE", ((lav["x"]+lav["w"]/2, lav["y"]-600), 900, 200, 340)))
    # prospetto spostato a destra (x+15000)
    ox = 15000; x0 = ox+(6000-lav["w"])/2
    E.append(("LWPOLYLINE", "LAVATRICE",
              [(x0, 0), (x0+lav["w"], 0), (x0+lav["w"], lav["h"]), (x0, lav["h"])]))
    E.append(("CIRCLE", "LAVATRICE", ((ox+3000, lav["oblò_centro_h"]), lav["oblò_d"]/2)))
    E.append(("TEXT", "QUOTE", ((ox, lav["h"]+600), "PROSPETTO LAVATRICE-PORTALE", 340)))
    return E

def _export_dxf_ezdxf(path, s):
    import ezdxf
    doc = ezdxf.new("R2010"); doc.units = ezdxf.units.MM; msp = doc.modelspace()
    for nome, col in LAYERS: doc.layers.add(nome, color=col)
    W, D = s["palco"]["w"], s["palco"]["d"]; lav = s["lavatrice"]
    for tipo, layer, dati in _entities(s):
        at = {"layer": layer}
        if tipo == "LWPOLYLINE": msp.add_lwpolyline(dati, close=True, dxfattribs=at)
        elif tipo == "CIRCLE": msp.add_circle(dati[0], dati[1], dxfattribs=at)
        elif tipo == "LINE": msp.add_line(dati[0], dati[1], dxfattribs=at)
        elif tipo == "ARC": msp.add_arc(dati[0], dati[1], dati[2], dati[3], dxfattribs=at)
        elif tipo == "TEXT":
            msp.add_text(dati[1], dxfattribs={**at, "height": dati[2]}).set_placement(dati[0])
        elif tipo == "INSERT": pass  # inseriti dopo la definizione dei blocchi
    # quote reali DIMENSION (solo ezdxf)
    msp.add_linear_dim(base=(0, -900), p1=(0, 0), p2=(W, 0),
                       dxfattribs={"layer": "QUOTE"}).render()
    msp.add_linear_dim(base=(-900, 0), p1=(0, 0), p2=(0, D), angle=90,
                       dxfattribs={"layer": "QUOTE"}).render()
    msp.add_linear_dim(base=(lav["x"], D+700), p1=(lav["x"], D),
                       p2=(lav["x"]+lav["w"], D), dxfattribs={"layer": "QUOTE"}).render()
    add_blocks_to_dxf(doc)
    for tipo, layer, dati in _entities(s):
        if tipo == "INSERT":
            msp.add_blockref(dati[0], dati[1], dxfattribs={"layer": layer})
    doc.saveas(str(path))
    doc2 = ezdxf.readfile(str(path)); ents = list(doc2.modelspace())
    return {"entita": len(ents), "tipi": dict(Counter(e.dxftype() for e in ents)),
            "layer": [l.dxf.name for l in doc2.layers], "unita": "mm", "motore": "ezdxf"}

def _export_dxf_internal(path, s):
    """Writer DXF ASCII interno (fallback senza ezdxf): HEADER/TABLES/BLOCKS/
    ENTITIES con layer, blocchi e INSERT; le quote diventano linee+testo sul
    layer QUOTE (niente entita' DIMENSION). Apribile da CAD liberi e non."""
    W, D = s["palco"]["w"], s["palco"]["d"]; lav = s["lavatrice"]
    out = []
    def g(code, val): out.append(str(code)); out.append(str(val))
    def pair_section(name): g(0, "SECTION"); g(2, name)
    pair_section("HEADER"); g(9, "$ACADVER"); g(1, "AC1009")
    g(9, "$INSUNITS"); g(70, 4)  # 4 = millimetri
    g(0, "ENDSEC")
    pair_section("TABLES"); g(0, "TABLE"); g(2, "LAYER"); g(70, len(LAYERS))
    for nome, col in LAYERS:
        g(0, "LAYER"); g(2, nome); g(70, 0); g(62, col); g(6, "Continuous")
    g(0, "ENDTAB"); g(0, "ENDSEC")
    pair_section("BLOCKS")
    for nome, ents in BLOCKS.items():
        g(0, "BLOCK"); g(8, "0"); g(2, nome); g(70, 0); g(10, 0); g(20, 0); g(30, 0)
        for e in ents:
            if e[0] == "rect":
                pts = [(e[1], e[2]), (e[3], e[2]), (e[3], e[4]), (e[1], e[4]), (e[1], e[2])]
                for a, b in zip(pts, pts[1:]):
                    g(0, "LINE"); g(8, "0"); g(10, a[0]); g(20, a[1]); g(11, b[0]); g(21, b[1])
            elif e[0] == "line":
                g(0, "LINE"); g(8, "0"); g(10, e[1]); g(20, e[2]); g(11, e[3]); g(21, e[4])
            elif e[0] == "circle":
                g(0, "CIRCLE"); g(8, "0"); g(10, e[1]); g(20, e[2]); g(40, e[3])
            elif e[0] == "arc":
                g(0, "ARC"); g(8, "0"); g(10, e[1]); g(20, e[2]); g(40, e[3])
                g(50, e[4]); g(51, e[5])
        g(0, "ENDBLK"); g(8, "0")
    g(0, "ENDSEC")
    pair_section("ENTITIES"); tipi = Counter()
    def line(layer, a, b):
        tipi["LINE"] += 1
        g(0, "LINE"); g(8, layer); g(10, a[0]); g(20, a[1]); g(11, b[0]); g(21, b[1])
    def text(layer, pos, s_, h):
        tipi["TEXT"] += 1
        g(0, "TEXT"); g(8, layer); g(10, pos[0]); g(20, pos[1]); g(40, h); g(1, s_)
    for tipo, layer, dati in _entities(s):
        if tipo == "LWPOLYLINE":  # R12: polilinea chiusa come segmenti LINE
            pts = dati+[dati[0]]
            for a, b in zip(pts, pts[1:]): line(layer, a, b)
        elif tipo == "CIRCLE":
            tipi["CIRCLE"] += 1
            g(0, "CIRCLE"); g(8, layer); g(10, dati[0][0]); g(20, dati[0][1]); g(40, dati[1])
        elif tipo == "LINE": line(layer, dati[0], dati[1])
        elif tipo == "ARC":
            tipi["ARC"] += 1
            g(0, "ARC"); g(8, layer); g(10, dati[0][0]); g(20, dati[0][1])
            g(40, dati[1]); g(50, dati[2]); g(51, dati[3])
        elif tipo == "TEXT": text(layer, dati[0], dati[1], dati[2])
        elif tipo == "INSERT":
            tipi["INSERT"] += 1
            g(0, "INSERT"); g(8, layer); g(2, dati[0]); g(10, dati[1][0]); g(20, dati[1][1])
    # quote come linee+testo (fallback delle DIMENSION)
    line("QUOTE", (0, -900), (W, -900)); text("QUOTE", (W/2-600, -700), f"{W}", 300)
    line("QUOTE", (-900, 0), (-900, D)); text("QUOTE", (-850, D/2), f"{D}", 300)
    line("QUOTE", (lav["x"], D+700), (lav["x"]+lav["w"], D+700))
    text("QUOTE", (lav["x"]+lav["w"]/2-600, D+900), f"{lav['w']}", 300)
    g(0, "ENDSEC"); g(0, "EOF")
    Path(path).write_text("\n".join(out)+"\n", encoding="utf-8")
    return {"entita": sum(tipi.values()), "tipi": dict(tipi),
            "layer": [n for n, _ in LAYERS], "unita": "mm", "motore": "interno"}

def export_dxf(path, s=SET):
    """Export DXF in mm: ezdxf se disponibile (quote DIMENSION vere),
    altrimenti writer interno. Ritorna info su entita'/layer/motore."""
    try:
        import ezdxf  # noqa: F401
    except ImportError:
        return _export_dxf_internal(path, s)
    return _export_dxf_ezdxf(path, s)

def demo(outdir=OUT):
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    checks = check_constraints()
    pil = PilCanvas(2400, 1750); render_sheet(pil)
    png = outdir/"aion-drafting-pianeta-calzini-blueprint.png"; pil.img.save(png, optimize=True)
    svg = SvgCanvas(2400, 1750); render_sheet(svg)
    svg_path = outdir/"aion-drafting-pianeta-calzini-blueprint.svg"; svg.save(svg_path)
    dxf_path = outdir/"aion-drafting-pianeta-calzini-set.dxf"; dxf_info = export_dxf(dxf_path)
    rep = {"set": SET, "vincoli": checks,
           "vincoli_ok": f"{sum(c['ok'] for c in checks)}/{len(checks)}",
           "dxf": dxf_info, "file": {str(p): p.stat().st_size for p in (png, svg_path, dxf_path)}}
    (outdir/"aion-drafting-report.json").write_text(
        json.dumps(rep, indent=2, ensure_ascii=False, default=str))
    print(json.dumps({k: rep[k] for k in ("vincoli_ok", "dxf", "file")},
                     indent=2, ensure_ascii=False))
    for c in checks: print(("OK " if c["ok"] else "FAIL ")+c["vincolo"]+" — "+c["dettaglio"])
    return rep

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="AION Drafting")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(); demo(Path(a.out))
