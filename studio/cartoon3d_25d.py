"""Look 3D CARTOON per il motore AION: pseudo-3D volumetrico + preset di stile.

Mirko: «Deve essere un 3D cartoon» (stile Pixar/DreamWorks stilizzato, non
pupazzi piatti). Questo modulo e' il percorso pseudo-3D che gira SEMPRE,
senza GPU e senza Blender:

- shading volumetrico vero per-pixel (diffuse + specular + fresnel/rim su
  sfere e capsule, luce da una direzione coerente);
- arena in prospettiva (pavimento ellittico con anelli e raggi, pilastri
  trapezoidali, gradinate), parallasse multi-strato (cielo/montagne/folla/
  pilastri/primo piano si muovono a velocita' diverse);
- ombre dinamiche a contatto che si stringono/sbiadiscono con l'altezza;
- illusione di orbita camera (gli strati ruotano/traslano per profondita',
  i raggi del pavimento ruotano, i combattenti cambiano scala);
- profondita' di campo (primo piano e fondo sfocati, bokeh), rim/specular;
- post-processing "3d-cartoon" applicabile a QUALSIASI frame del motore
  (film v3, arena, cartone, gara): saturazione, luce volumetrica, glow sui
  bordi (rim), DOF a bande, vignetta.

Il percorso 3D vero (Blender/Cycles) vive in blender3d_25d.py; il preset
"3d-cartoon-blender" lo usa quando Blender e' presente e ricade qui sopra
(con nota onesta nei metadati) quando non lo e'.

Onesta': resta pseudo-3D procedurale. Non e' parita' Pixar: niente mesh,
niente simulazione capelli/stoffa, niente global illumination vera. Il
salto e' volume, luce coerente, prospettiva e profondita'.
"""
import json
import math
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

INK = (26, 18, 48)

# --- Preset di stile selezionabili (CLI / JSON / pagina engine) -------------
STYLE_PRESETS = {
    "2.5d-classico": {
        "label": "2.5D classico (piatto)",
        "descrizione": "Look storico del motore: pupazzi a strati, colori piatti.",
        "volumetrico": False, "parallasse": 1.0, "orbita": 0.0,
        "dof": 0.0, "rim": 0.0, "saturazione": 1.0, "blender": False,
    },
    "3d-cartoon": {
        "label": "3D cartoon (pseudo-3D volumetrico)",
        "descrizione": ("Volume, luce coerente, prospettiva, parallasse, ombre "
                        "dinamiche, rim/specular e DOF. Gira ovunque, zero GPU."),
        "volumetrico": True, "parallasse": 1.6, "orbita": 1.0,
        "dof": 1.0, "rim": 1.0, "saturazione": 1.24, "blender": False,
    },
    "3d-cartoon-blender": {
        "label": "3D cartoon Blender (3D vero, Cycles CPU)",
        "descrizione": ("Mesh 3D low-poly stilizzate renderizzate con Blender "
                        "headless (Cycles CPU; Eevee vuole OpenGL/EGL). Se "
                        "Blender manca, ricade sul pseudo-3D con nota onesta."),
        "volumetrico": True, "parallasse": 1.6, "orbita": 1.0,
        "dof": 1.0, "rim": 1.0, "saturazione": 1.12, "blender": True,
    },
    "aion-rubber-hose": {
        "label": "Stile AION Rubber-Hose (semplice ufficiale)",
        "descrizione": ("Cartoon retro semplice da riprodurre sempre uguale: "
                        "arti a tubo flessibili, occhi pie-cut, guanti bianchi, "
                        "contorni spessi, palette rosa/viola/giallo-sole/azzurro, "
                        "sfondi vintage semplici a strati, rimbalzo squash & "
                        "stretch. Identita' AION intatta. Modulo: "
                        "studio/simple_style_25d.py, bibbia: "
                        "docs/stile-aion-rubber-hose.md."),
        "volumetrico": False, "parallasse": 1.2, "orbita": 0.3,
        "dof": 0.0, "rim": 0.2, "saturazione": 1.15, "blender": False,
        "semplice": True, "rubber_hose": True,
    },
    "classico-animato-aion": {
        "label": "Classico animato AION (appeal da film animato, identita' nostra)",
        "descrizione": ("Forme tonde e appeal, occhi grandi e acting facciale, "
                        "linea pulita con cel shading morbido, sfondi dipinti "
                        "lussureggianti, colore caldo cinematografico, squash "
                        "& stretch — fusi con l'identita' AION: mascotte "
                        "squalo-leone dente d'oro/smoking/cravatta gazzella, "
                        "criceto e papera, arena, cavernicoli, contorni bold, "
                        "palette rosa/viola/giallo-sole/azzurro, comicita' "
                        "assurda. Riferimento di stile soltanto: personaggi "
                        "originali AION, nessuna copia di personaggi altrui."),
        "volumetrico": True, "parallasse": 1.4, "orbita": 0.7,
        "dof": 0.7, "rim": 0.7, "saturazione": 1.18, "blender": False,
        "dipinto": True, "caldo": 1.0,
        "identita_aion": ["mascotte squalo-leone dente d'oro smoking cravatta gazzella",
                          "criceto e papera protagonisti", "AION ARENA",
                          "cavernicoli", "contorni bold",
                          "palette rosa viola giallo-sole azzurro",
                          "comicita' assurda, DNA geometrico-cartoon evoluto"],
    },
}
DEFAULT_STYLE = "aion-rubber-hose"


def validate_style(style):
    style = str(style or DEFAULT_STYLE)
    if style not in STYLE_PRESETS:
        raise ValueError("visual_style non valido: %s (validi: %s)"
                         % (style, ", ".join(STYLE_PRESETS)))
    return style


def style_spec(style=DEFAULT_STYLE):
    style = validate_style(style)
    return {"visual_style": style, **STYLE_PRESETS[style],
            "presets_disponibili": list(STYLE_PRESETS)}


def is_3d(style):
    return validate_style(style) != "2.5d-classico"


AION_PALETTE = {"rosa": (255, 90, 170), "viola": (130, 80, 220),
                "giallo-sole": (255, 205, 50), "azzurro": (70, 180, 255)}


def identity_qa(img):
    """QA identita' AION su un frame: palette firma presente e satura.

    Controlla che lo stile classico non cancelli il DNA AION: almeno 3 dei
    4 colori firma devono comparire con copertura minima nel frame.
    """
    arr = np.asarray(img.convert("RGB").resize((160, 284))).astype(np.int16)
    present = {}
    for name, (r, g, b) in AION_PALETTE.items():
        dist = np.abs(arr - np.array([r, g, b], dtype=np.int16)).sum(axis=2)
        present[name] = round(float((dist < 190).mean()), 4)
    ok = sum(1 for v in present.values() if v > 0.004) >= 3
    return {"ok": ok, "palette_aion": present,
            "tratti": STYLE_PRESETS["classico-animato-aion"]["identita_aion"]}


# --- Shading volumetrico ----------------------------------------------------
_GRID_CACHE = {}


def _grid(w, h):
    key = (w, h)
    if key not in _GRID_CACHE:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        nx = (x / max(1, w - 1)) * 2 - 1
        ny = (y / max(1, h - 1)) * 2 - 1
        r2 = nx * nx + ny * ny
        nz = np.sqrt(np.clip(1 - r2, 0, 1))
        _GRID_CACHE[key] = (nx, ny, nz, r2)
        if len(_GRID_CACHE) > 40:
            _GRID_CACHE.pop(next(iter(_GRID_CACHE)))
    return _GRID_CACHE[key]


def _shade_rgb(color, f):
    return tuple(max(0, min(255, int(c * f))) for c in color)


def ball(img, cx, cy, rx, ry, color, light=(-0.45, -0.55), rim=(150, 220, 255),
         rim_strength=0.55, spec_strength=0.5, ambient=0.42, alpha=255,
         squash=0.0):
    """Ellissoide con shading volumetrico per-pixel: diffuse+specular+fresnel.

    E' il mattone del look 3D: la stessa luce (in alto a sinistra) modella
    ogni volume, il bordo opposto prende il rim celeste.
    """
    ry = ry * (1 - squash)
    rx = rx * (1 + squash * 0.7)
    w, h = max(4, int(rx * 2)), max(4, int(ry * 2))
    nx, ny, nz, r2 = _grid(w, h)
    lx, ly = light
    lz = math.sqrt(max(0.05, 1 - lx * lx - ly * ly))
    diffuse = np.clip(nx * lx + ny * ly + nz * lz, 0, 1)
    # Cel morbido: quantizza leggermente il diffuse (toon) senza appiattire.
    diffuse = diffuse * 0.72 + (np.round(diffuse * 3) / 3) * 0.28
    half = np.clip((nx * lx + ny * ly + nz * (lz + 1) / 1.6), 0, 1)
    specular = np.power(half, 26) * spec_strength
    fresnel = np.power(1 - nz, 2.6) * rim_strength
    # Il rim vive sul lato opposto alla luce.
    fresnel = fresnel * np.clip(0.35 - nx * lx, 0, 1)
    base = np.array(color, dtype=np.float32)[None, None, :]
    shade = ambient + (1 - ambient) * diffuse
    rgb = base * shade[:, :, None]
    rgb += np.array(rim, dtype=np.float32)[None, None, :] * fresnel[:, :, None]
    rgb += 255.0 * specular[:, :, None]
    a = np.where(r2 <= 1.0, alpha, 0).astype(np.uint8)
    # Antialias del bordo: sfuma l'ultimo anello.
    edge = np.clip((1.0 - np.sqrt(r2)) * min(rx, ry) * 0.9, 0, 1)
    a = (a * edge).astype(np.uint8)
    patch = Image.fromarray(
        np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), a]), "RGBA")
    img.alpha_composite(patch, (int(cx - rx), int(cy - ry)))
    return patch


def capsule(d, a, b, width, color, rim=(150, 220, 255)):
    """Arto volumetrico: ombra, base, luce e specular lungo la stessa direzione."""
    dark = _shade_rgb(color, 0.55)
    mid = _shade_rgb(color, 0.88)
    lite = _shade_rgb(color, 1.22)
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = max(1.0, math.hypot(dx, dy))
    px, py = -dy / length, dx / length  # perpendicolare
    # Luce in alto a sinistra: il lato chiaro e' quello verso (-1,-1).
    side = 1 if (px * -1 + py * -1) >= 0 else -1
    ox, oy = px * side, py * side
    for off, col, wdt in ((0.30, dark, width), (0.0, mid, width * 0.96),
                          (-0.24, lite, width * 0.54)):
        a2 = (a[0] - ox * width * off, a[1] - oy * width * off)
        b2 = (b[0] - ox * width * off, b[1] - oy * width * off)
        d.line([a2, b2], fill=col + (255,), width=max(2, int(wdt)))
        for p in (a2, b2):
            r = wdt / 2
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col + (255,))
    # Specular sottile + rim sul lato opposto.
    for off, col, wdt, al in ((-0.30, (255, 255, 255), width * 0.09, 38),
                              (0.40, rim, width * 0.09, 36)):
        a2 = (a[0] - ox * width * off, a[1] - oy * width * off)
        b2 = (b[0] - ox * width * off, b[1] - oy * width * off)
        d.line([a2, b2], fill=col + (al,), width=max(1, int(wdt)))


def contact_shadow(img, cx, cy, rx, lift=0.0, alpha=150):
    """Ombra a contatto dinamica: piu' il personaggio e' in aria, piu'
    l'ombra si stringe, si sbiadisce e si sposta opposta alla luce."""
    k = max(0.35, 1 - lift / 260.0)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    d.ellipse([cx - rx * k + lift * 0.22, cy - rx * 0.20 * k,
               cx + rx * k + lift * 0.22, cy + rx * 0.20 * k],
              fill=(24, 14, 44, int(alpha * k)))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)))


# --- Post-processing 3d-cartoon su frame esistenti --------------------------
_POST_CACHE = {}


def _post_masks(w, h):
    key = (w, h)
    if key not in _POST_CACHE:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        light = np.clip(1.15 - (xx / w * 0.55 + yy / h * 0.75), 0, 1) ** 1.6
        cool = (yy / h) ** 2
        vig = 1 - 0.34 * np.clip(
            ((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2) * 2.4, 0, 1)
        _POST_CACHE[key] = (light, cool, vig)
        if len(_POST_CACHE) > 6:
            _POST_CACHE.pop(next(iter(_POST_CACHE)))
    return _POST_CACHE[key]


def postprocess(img, t=0.0, style=DEFAULT_STYLE, orbit=0.0):
    """Applica il look 3D cartoon a un frame gia' disegnato dal motore.

    Saturazione/contrasto, luce volumetrica dall'alto, rim-glow sui bordi,
    DOF a bande (fondo e primo piano), vignetta. Deterministico.
    """
    preset = STYLE_PRESETS[validate_style(style)]
    if not preset["volumetrico"]:
        return img.convert("RGB")
    rgb = np.asarray(img.convert("RGB")).astype(np.float32)
    h, w = rgb.shape[:2]
    # Saturazione + contrasto morbido (curva a S leggera).
    gray = rgb.mean(axis=2, keepdims=True)
    rgb = gray + (rgb - gray) * preset["saturazione"]
    x = np.clip(rgb / 255.0, 0, 1)
    rgb = (x * x * (3 - 2 * x) * 0.35 + x * 0.65) * 255
    if preset.get("dipinto"):
        # Sfondi dipinti: smoothing pittorico (downscale+blur) mescolato al
        # frame, cel morbido e velo caldo — appeal classico, identita' AION.
        base = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
        paint = base.resize((max(2, w // 3), max(2, h // 3)), Image.BILINEAR) \
            .filter(ImageFilter.GaussianBlur(2.2)).resize((w, h), Image.BILINEAR)
        rgb = np.asarray(base).astype(np.float32) * 0.55 + \
            np.asarray(paint).astype(np.float32) * 0.45
        rgb[:, :, 0] = np.clip(rgb[:, :, 0] * 1.06 + 6, 0, 255)   # caldo
        rgb[:, :, 2] = np.clip(rgb[:, :, 2] * 0.94, 0, 255)
    # Luce volumetrica: gradiente caldo dall'alto-sinistra, aria fredda in basso.
    light, cool, vig = _post_masks(w, h)
    rgb += light[:, :, None] * np.array([46, 34, 8], dtype=np.float32)
    rgb += cool[:, :, None] * np.array([4, 8, 26], dtype=np.float32)
    out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    # Raggi di luce volumetrici dall'alto + riflesso lucido sul pavimento:
    # sono loro a vendere il volume sopra un frame nato piatto.
    from PIL import ImageDraw as _Draw
    sw, sh = max(2, w // 4), max(2, h // 4)
    shafts = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    sd = _Draw.Draw(shafts)
    drift = (orbit * 0.06 + 0.5) * sw
    for i in range(4):
        x0 = drift + (i - 1.5) * sw * 0.30
        sd.polygon([(x0, -sh * 0.05), (x0 + sw * 0.10, -sh * 0.05),
                    (x0 - sw * 0.16, sh * 0.85), (x0 - sw * 0.30, sh * 0.85)],
                   fill=(255, 238, 190, 26))
    sd.ellipse([-sw * 0.2, sh * 0.80, sw * 1.2, sh * 1.12],
               fill=(255, 226, 170, 30))
    base = out.convert("RGBA")
    base.alpha_composite(shafts.filter(ImageFilter.GaussianBlur(5))
                         .resize((w, h), Image.BILINEAR))
    out = base.convert("RGB")
    # Rim-glow: bordi forti -> alone celeste sfocato (fresnel da poveri, ma vero).
    if preset["rim"] > 0:
        small = out.convert("L").resize((max(2, w // 2), max(2, h // 2)),
                                         Image.BILINEAR)
        g = np.asarray(small).astype(np.float32)
        gx = np.abs(np.gradient(g, axis=1))
        gy = np.abs(np.gradient(g, axis=0))
        edge = np.clip((gx + gy - 20) / 80, 0, 1)
        glow = np.zeros((g.shape[0], g.shape[1], 4), dtype=np.uint8)
        glow[:, :, 0] = 140
        glow[:, :, 1] = 215
        glow[:, :, 2] = 255
        glow[:, :, 3] = (edge * 120 * preset["rim"]).astype(np.uint8)
        glow_img = Image.fromarray(glow, "RGBA").filter(
            ImageFilter.GaussianBlur(1.6)).resize((w, h), Image.BILINEAR)
        base = out.convert("RGBA")
        base.alpha_composite(glow_img)
        out = base.convert("RGB")
    # DOF: fondo (alto) e primo piano (basso) sfocati con maschera a gradiente.
    if preset["dof"] > 0:
        blurred = out.filter(ImageFilter.GaussianBlur(5.5 * preset["dof"]))
        mask = np.zeros((h, w), dtype=np.float32)
        top = int(h * 0.16)
        bot = int(h * 0.94)
        mask[:top] = np.linspace(1, 0, top)[:, None] ** 1.5
        mask[bot:] = np.linspace(0, 1, h - bot)[:, None] ** 1.5
        a = np.asarray(out).astype(np.float32)
        b = np.asarray(blurred).astype(np.float32)
        m = (mask * 0.85)[:, :, None]
        out = Image.fromarray(
            np.clip(a * (1 - m) + b * m, 0, 255).astype(np.uint8))
    # Vignetta cinematografica (maschera in cache).
    arr = np.asarray(out).astype(np.float32) * vig[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def perspective_floor(img, cx, cy, rx, ry, orbit=0.0, t=0.0,
                      sand=(238, 183, 106), ring=(196, 128, 64)):
    """Pavimento arena in prospettiva: ellisse, anelli concentrici che si
    stringono verso il fondo, raggi che ruotano con l'orbita camera."""
    d = ImageDraw.Draw(img, "RGBA")
    # Ombra portata del bordo arena + disco con gradiente verticale.
    d.ellipse([cx - rx, cy - ry + ry * 0.10, cx + rx, cy + ry + ry * 0.10],
              fill=(90, 52, 30, 255))
    for i in range(24, 0, -1):
        k = i / 24
        col = _shade_rgb(sand, 0.72 + 0.38 * (1 - k))
        d.ellipse([cx - rx * k, cy - ry * k, cx + rx * k, cy + ry * k],
                  fill=col + (255,))
    for k in (0.82, 0.58, 0.34):
        d.ellipse([cx - rx * k, cy - ry * k, cx + rx * k, cy + ry * k],
                  outline=ring + (200,), width=max(2, int(rx * 0.012)))
    for i in range(16):
        a = i / 16 * math.tau + orbit * 0.55
        d.line([(cx + math.cos(a) * rx * 0.34, cy + math.sin(a) * ry * 0.34),
                (cx + math.cos(a) * rx * 0.97, cy + math.sin(a) * ry * 0.97)],
               fill=ring + (110,), width=max(1, int(rx * 0.006)))
    # Emblema centrale: stella AION.
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = rx * (0.20 if i % 2 == 0 else 0.085)
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r * (ry / rx)))
    d.polygon(pts, fill=(255, 214, 80, 235), outline=(150, 90, 20, 255),
              width=max(2, int(rx * 0.008)))


# --- Scena campione pseudo-3D completa --------------------------------------
def _fighter_hero(img, cx, ground_y, s, t, punch):
    """Eroe volumetrico: testa grande, tunica, clava. punch 0..1."""
    bounce = abs(math.sin(t * 4.2)) * 16 * s
    squash = math.sin(t * 8.4) * 0.045
    hip_y = ground_y - 132 * s - bounce
    contact_shadow(img, cx, ground_y + 8 * s, 92 * s, lift=bounce)
    d = ImageDraw.Draw(img, "RGBA")
    # Gambe (capsule) e scarpe volumetriche.
    step = math.sin(t * 8.4) * 20 * s
    for side, ph in ((-1, step), (1, -step)):
        foot = (cx + side * 48 * s + ph, ground_y - abs(ph) * 0.35)
        knee = (cx + side * 44 * s + ph * 0.4, (hip_y + foot[1]) / 2)
        capsule(d, (cx + side * 30 * s, hip_y), knee, 38 * s, (150, 96, 52))
        capsule(d, knee, foot, 32 * s, (140, 88, 48))
        ball(img, foot[0] + 8 * s, foot[1] - 6 * s, 30 * s, 15 * s, (90, 52, 30))
    d = ImageDraw.Draw(img, "RGBA")
    # Braccio posteriore.
    capsule(d, (cx - 58 * s, hip_y - 108 * s),
            (cx - 108 * s, hip_y - 40 * s + math.sin(t * 4.2) * 12 * s),
            32 * s, (244, 190, 140))
    # Torso volumetrico (tunica) + cintura + emblema.
    ball(img, cx, hip_y - 82 * s, 76 * s, 92 * s, (232, 122, 44),
         squash=squash, spec_strength=0.35)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([cx - 70 * s, hip_y - 26 * s, cx + 70 * s,
                         hip_y + 2 * s], radius=12 * s, fill=(110, 64, 32, 255))
    ball(img, cx, hip_y - 96 * s, 20 * s, 20 * s, (255, 214, 80),
         spec_strength=0.8)
    # Braccio che colpisce + clava (segue il pugno).
    shoulder = (cx + 58 * s, hip_y - 112 * s)
    reach = 78 * s + punch * 88 * s
    hand = (shoulder[0] + reach, shoulder[1] + 26 * s - punch * 30 * s)
    elbow = ((shoulder[0] + hand[0]) / 2, (shoulder[1] + hand[1]) / 2 + 30 * s * (1 - punch))
    capsule(d, shoulder, elbow, 36 * s, (244, 190, 140))
    capsule(d, elbow, hand, 32 * s, (244, 190, 140))
    ball(img, hand[0], hand[1], 24 * s, 24 * s, (244, 190, 140))
    club_end = (hand[0] + 30 * s + punch * 46 * s, hand[1] - 86 * s + punch * 58 * s)
    capsule(d, hand, club_end, 30 * s, (140, 92, 48))
    ball(img, club_end[0], club_end[1], 34 * s, 40 * s, (168, 112, 58))
    # Testa grande volumetrico + capelli a punte + faccia.
    head_cy = hip_y - 212 * s
    ball(img, cx, head_cy, 72 * s, 68 * s, (244, 190, 140), squash=squash * 0.6)
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(7):
        a = math.pi * (0.05 + i * 0.15)
        bx = cx - math.cos(a) * 58 * s
        by = head_cy - math.sin(a) * 50 * s
        ball(img, bx, by - 16 * s, 32 * s, 38 * s, (84, 52, 30),
             spec_strength=0.25)
    d = ImageDraw.Draw(img, "RGBA")
    _face(d, cx, head_cy, s, look=1, expr="determinato" if punch > 0.4 else "pronto")
    return hand


def _fighter_monster(img, cx, ground_y, s, t, hit):
    """Mostro gorilla volumetrico: massa, pancia, braccia lunghe, zanne."""
    bounce = abs(math.sin(t * 3.1 + 1.2)) * 10 * s
    lean = hit * 26 * s
    hip_y = ground_y - 150 * s - bounce
    contact_shadow(img, cx, ground_y + 10 * s, 118 * s, lift=bounce, alpha=165)
    d = ImageDraw.Draw(img, "RGBA")
    for side in (-1, 1):
        foot = (cx + side * 66 * s, ground_y)
        knee = (cx + side * 58 * s, (hip_y + ground_y) / 2)
        capsule(d, (cx + side * 42 * s, hip_y), knee, 50 * s, (84, 70, 102))
        capsule(d, knee, foot, 44 * s, (78, 64, 96))
        ball(img, foot[0], foot[1] - 8 * s, 38 * s, 18 * s, (60, 48, 78))
    d = ImageDraw.Draw(img, "RGBA")
    # Braccia lunghe da gorilla (dietro e davanti).
    swing = math.sin(t * 3.1) * 18 * s
    capsule(d, (cx - 92 * s, hip_y - 128 * s),
            (cx - 138 * s, hip_y + 26 * s + swing), 48 * s, (98, 84, 112))
    ball(img, cx - 140 * s, hip_y + 34 * s + swing, 36 * s, 36 * s, (84, 70, 102))
    # Corpo massiccio + pancia chiara.
    ball(img, cx + lean * 0.4, hip_y - 104 * s, 104 * s, 118 * s,
         (98, 84, 112), squash=math.sin(t * 6.2) * 0.03, spec_strength=0.3)
    ball(img, cx + lean * 0.4, hip_y - 66 * s, 66 * s, 76 * s,
         (196, 178, 182), spec_strength=0.25)
    d = ImageDraw.Draw(img, "RGBA")
    capsule(d, (cx + 92 * s + lean * 0.4, hip_y - 128 * s),
            (cx + 142 * s, hip_y + 20 * s - swing), 48 * s, (98, 84, 112))
    ball(img, cx + 144 * s, hip_y + 28 * s - swing, 36 * s, 36 * s, (84, 70, 102))
    # Testa con brow, muso e zanne.
    head_cx, head_cy = cx + lean, hip_y - 252 * s
    ball(img, head_cx, head_cy, 66 * s, 60 * s, (110, 94, 124))
    ball(img, head_cx - 6 * s, head_cy + 26 * s, 44 * s, 32 * s, (196, 178, 182))
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([head_cx - 58 * s, head_cy - 40 * s, head_cx + 46 * s,
                         head_cy - 16 * s], radius=12 * s, fill=(70, 56, 88, 255))
    _face(d, head_cx - 6 * s, head_cy - 2 * s, s * 0.92, look=-1,
          expr="colpito" if hit > 0.45 else "ruggito")
    for dx in (-30, 18):
        d.polygon([(head_cx + dx * s, head_cy + 40 * s),
                   (head_cx + (dx + 14) * s, head_cy + 40 * s),
                   (head_cx + (dx + 7) * s, head_cy + 16 * s)],
                  fill=(255, 252, 240, 255), outline=INK + (255,),
                  width=max(1, int(2 * s)))
    # Cresta rosa.
    for i in range(5):
        ball(img, head_cx - 30 * s + i * 15 * s,
             head_cy - 58 * s - math.sin(i / 4 * math.pi) * 16 * s,
             15 * s, 20 * s, (255, 110, 180))


def _face(d, cx, cy, s, look=1, expr="pronto"):
    for side in (-1, 1):
        ex = cx + side * 27 * s + look * 5 * s
        if expr == "colpito":
            for a, b in (((-11, -11), (11, 11)), ((-11, 11), (11, -11))):
                d.line([(ex + a[0] * s, cy - 8 * s + a[1] * s),
                        (ex + b[0] * s, cy - 8 * s + b[1] * s)],
                       fill=INK + (255,), width=max(2, int(5 * s)))
        else:
            d.ellipse([ex - 14 * s, cy - 24 * s, ex + 14 * s, cy + 6 * s],
                      fill=(255, 255, 255, 255), outline=INK + (255,),
                      width=max(1, int(3 * s)))
            d.ellipse([ex - 6 * s + look * 4 * s, cy - 16 * s,
                       ex + 6 * s + look * 4 * s, cy - 2 * s],
                      fill=INK + (255,))
            d.ellipse([ex - 3 * s + look * 4 * s, cy - 15 * s,
                       ex + 2 * s + look * 4 * s, cy - 10 * s],
                      fill=(255, 255, 255, 255))
        brow_y = cy - 34 * s + (6 * s if expr in ("determinato", "ruggito") else 0)
        d.line([(ex - 15 * s, brow_y + (8 * s if side * look > 0 else 0)),
                (ex + 15 * s, brow_y)], fill=INK + (255,),
               width=max(2, int(6 * s)))
    if expr in ("ruggito", "colpito"):
        d.ellipse([cx - 20 * s + look * 4 * s, cy + 16 * s,
                   cx + 20 * s + look * 4 * s, cy + 44 * s],
                  fill=(120, 36, 48, 255), outline=INK + (255,),
                  width=max(1, int(3 * s)))
    else:
        d.arc([cx - 24 * s, cy + 8 * s, cx + 24 * s, cy + 40 * s],
              start=15, end=150, fill=INK + (255,), width=max(2, int(5 * s)))


def _pillar(img, x, base_y, wdt, height, shade=1.0, blur=0):
    """Pilastro trapezoidale ombreggiato: faccia chiara, faccia scura, capitello."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    top_y = base_y - height
    tw = wdt * 0.78
    stone = (222, 196, 158)
    d.polygon([(x - wdt / 2, base_y), (x - tw / 2, top_y),
               (x + tw * 0.08, top_y), (x + wdt * 0.08, base_y)],
              fill=_shade_rgb(stone, 1.08 * shade) + (255,))
    d.polygon([(x + wdt * 0.08, base_y), (x + tw * 0.08, top_y),
               (x + tw / 2, top_y), (x + wdt / 2, base_y)],
              fill=_shade_rgb(stone, 0.62 * shade) + (255,))
    for k in (0.25, 0.5, 0.75):
        y = base_y - height * k
        ww = wdt * (1 - 0.22 * k)
        d.line([(x - ww / 2, y), (x + ww / 2, y)],
               fill=_shade_rgb(stone, 0.8 * shade) + (200,),
               width=max(2, int(wdt * 0.045)))
    d.rounded_rectangle([x - tw * 0.68, top_y - wdt * 0.30, x + tw * 0.68,
                         top_y + wdt * 0.06], radius=wdt * 0.08,
                        fill=_shade_rgb(stone, 0.92 * shade) + (255,))
    d.rounded_rectangle([x - wdt * 0.62, base_y - wdt * 0.16, x + wdt * 0.62,
                         base_y + wdt * 0.10], radius=wdt * 0.06,
                        fill=_shade_rgb(stone, 0.85 * shade) + (255,))
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(layer)


def frame_cartoon3d(params, t, font_fn=None):
    """Frame campione pseudo-3D: arena in prospettiva, duello volumetrico,
    orbita camera, parallasse a 5 strati, DOF in primo piano."""
    p = params or {}
    w, h = int(p.get("width", 720)), int(p.get("height", 1280))
    s = w / 720.0
    orbit = math.sin(t * 0.45)          # -1..1 illusione orbita
    push = 1 + 0.05 * math.sin(t * 0.30 + 1)
    # Cielo con gradiente + sole volumetrico + nuvole (strato lontano).
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    top = np.array([62, 130, 235], dtype=np.float32)
    mid = np.array([150, 205, 250], dtype=np.float32)
    low = np.array([255, 205, 150], dtype=np.float32)
    grad = np.where(yy < 0.55, top + (mid - top) * (yy / 0.55),
                    mid + (low - mid) * ((yy - 0.55) / 0.45))
    img = Image.fromarray(
        np.repeat(np.clip(grad, 0, 255).astype(np.uint8), w, axis=1)).convert("RGBA")
    sun_x = w * 0.80 - orbit * 14 * s
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([sun_x - 150 * s, h * 0.05, sun_x + 150 * s, h * 0.05 + 300 * s],
               fill=(255, 230, 150, 120))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(40 * s)))
    ball(img, sun_x, h * 0.115, 52 * s, 52 * s, (255, 214, 80),
         rim=(255, 240, 180), spec_strength=0.2)
    clouds = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for i in range(5):
        cx = ((i * 263 + t * (10 + i * 4)) % (w + 320 * s)) - 160 * s - orbit * 10 * s
        cy = h * (0.07 + i * 0.05)
        for dx, r in ((0, 58), (52, 42), (-52, 40), (20, 48)):
            ball(clouds, cx + dx * s, cy - (r - 40) * 0.4 * s, r * s, r * 0.55 * s,
                 (252, 253, 255), ambient=0.62, rim_strength=0.25,
                 spec_strength=0.1)
    img.alpha_composite(clouds.filter(ImageFilter.GaussianBlur(3 * s)))
    # Montagne con rim (parallasse lenta).
    d = ImageDraw.Draw(img, "RGBA")
    for layer, (base, amp, col, par) in enumerate(
            [(0.46, 0.13, (104, 128, 190), 16), (0.52, 0.10, (86, 140, 150), 30)]):
        pts = [(-80, h * 0.60)]
        for i in range(9):
            x = i * (w + 160) / 8 - 80 - orbit * par * s
            y = h * base - (amp * h if i % 2 else amp * h * 0.3)
            pts.append((x, y))
        pts.append((w + 80, h * 0.60))
        d.polygon(pts, fill=col + (255,))
        d.line(pts[1:-1], fill=(220, 240, 255, 170), width=max(2, int(3 * s)))
    # Gradinate colosseo + folla (strato medio, leggero blur = profondita').
    crowd = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(crowd, "RGBA")
    cd.ellipse([w * 0.5 - w * 0.72 - orbit * 22 * s, h * 0.30,
                w * 0.5 + w * 0.72 - orbit * 22 * s, h * 0.66],
               fill=(196, 150, 104, 255))
    cd.ellipse([w * 0.5 - w * 0.62 - orbit * 22 * s, h * 0.335,
                w * 0.5 + w * 0.62 - orbit * 22 * s, h * 0.625],
               fill=(222, 178, 124, 255))
    cols = [(235, 90, 90), (90, 160, 235), (250, 200, 80), (120, 220, 140),
            (220, 130, 230), (250, 240, 220)]
    import random as _random
    rng = _random.Random(7)
    for row in range(6):
        ry = h * (0.375 + row * 0.038)
        span = w * (0.52 - row * 0.012)
        n = 30 - row * 2
        for i in range(n):
            x = w / 2 - span + 2 * span * i / max(1, n - 1) - orbit * 22 * s
            x += rng.uniform(-4, 4) * s
            jump = abs(math.sin(t * 5 + i * 1.7 + row)) * 5 * s
            r = (10 - row * 0.7) * s
            cd.ellipse([x - r, ry - jump - r, x + r, ry - jump + r],
                       fill=(244, 200, 160, 255))
            cd.ellipse([x - r * 1.2, ry - jump + r * 0.7, x + r * 1.2,
                        ry - jump + r * 2.4], fill=cols[(i + row) % 6] + (255,))
    img.alpha_composite(crowd.filter(ImageFilter.GaussianBlur(1.6 * s)))
    # Pilastri di fondo + stendardi.
    for side in (-1, 1):
        _pillar(img, w / 2 + side * w * 0.44 - orbit * 34 * s, h * 0.60,
                74 * s, h * 0.30, shade=0.94)
        bx = w / 2 + side * w * 0.335 - orbit * 30 * s
        d = ImageDraw.Draw(img, "RGBA")
        wave = math.sin(t * 3 + side) * 8 * s
        d.polygon([(bx - 34 * s, h * 0.335), (bx + 34 * s, h * 0.335),
                   (bx + 30 * s + wave, h * 0.47), (bx, h * 0.435),
                   (bx - 30 * s + wave, h * 0.47)],
                  fill=(196, 44, 74, 255) if side < 0 else (44, 96, 196, 255))
        ball(img, bx + wave * 0.4, h * 0.385, 15 * s, 15 * s, (255, 214, 80))
    # Terreno sotto l'arena: niente vuoto sotto il disco.
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(28):
        k = i / 28
        y0 = h * (0.70 + 0.30 * k)
        d.rectangle([0, y0, w, y0 + h * 0.012],
                    fill=_shade_rgb((196, 132, 74), 1.02 - 0.45 * k) + (255,))
    # Pavimento in prospettiva (ruota con l'orbita).
    floor_cy = h * 0.775
    perspective_floor(img, w / 2 - orbit * 18 * s, floor_cy,
                      w * 0.62 * push, h * 0.165 * push, orbit=orbit, t=t)
    # Duello: ciclo pugno -> impatto -> reazione.
    cycle = (t % 2.4) / 2.4
    punch = max(0.0, math.sin(min(1.0, cycle * 1.6) * math.pi)) if cycle < 0.62 else 0.0
    hit = max(0.0, math.sin((cycle - 0.30) / 0.32 * math.pi)) if 0.30 < cycle < 0.62 else 0.0
    ground_y = h * 0.862
    hero_x = w * 0.30 - orbit * 26 * s + punch * 30 * s
    mon_x = w * 0.72 - orbit * 20 * s + hit * 22 * s
    scale_h = s * 1.12 * push * (1 + orbit * 0.03)
    scale_m = s * 1.12 * push * (1 - orbit * 0.03)
    _fighter_monster(img, mon_x, ground_y, scale_m * 1.02, t, hit)
    hand = _fighter_hero(img, hero_x, ground_y, scale_h, t, punch)
    # Impatto: stella + anello d'urto + polvere.
    if hit > 0.25:
        ix, iy = hand[0] + 70 * s, hand[1] - 30 * s
        d = ImageDraw.Draw(img, "RGBA")
        r = (30 + hit * 74) * s
        pts = []
        for i in range(16):
            a = i / 16 * math.tau + t * 2
            rr = r if i % 2 == 0 else r * 0.42
            pts.append((ix + math.cos(a) * rr, iy + math.sin(a) * rr))
        d.polygon(pts, fill=(255, 224, 90, int(230 * hit)),
                  outline=(255, 140, 40, int(255 * hit)), width=max(2, int(4 * s)))
        d.ellipse([ix - r * 1.5, iy - r * 1.5, ix + r * 1.5, iy + r * 1.5],
                  outline=(255, 255, 255, int(150 * hit)),
                  width=max(2, int(5 * s)))
    dust = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dust)
    for i in range(26):
        r = _random.Random(100 + i)
        x = (r.random() * w + t * (14 + r.random() * 30) * s) % w
        y = h * (0.62 + r.random() * 0.30) + math.sin(t * 2 + i) * 8 * s
        rad = (2 + r.random() * 4) * s
        dd.ellipse([x - rad, y - rad, x + rad, y + rad],
                   fill=(255, 236, 190, 130))
    img.alpha_composite(dust.filter(ImageFilter.GaussianBlur(1.2 * s)))
    # Primo piano sfocato (DOF): pilastri ai bordi + bokeh.
    for side in (-1, 1):
        _pillar(img, w / 2 + side * w * 0.58 - orbit * 64 * s, h * 1.04,
                150 * s, h * 0.62, shade=0.55, blur=7 * s)
    bokeh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bokeh)
    for i in range(9):
        r = _random.Random(300 + i)
        x = r.random() * w - orbit * 50 * s
        y = h * (0.86 + r.random() * 0.13)
        rad = (14 + r.random() * 30) * s
        bd.ellipse([x - rad, y - rad, x + rad, y + rad],
                   fill=(255, 220, 160, 46))
    img.alpha_composite(bokeh.filter(ImageFilter.GaussianBlur(9 * s)))
    # Titolo.
    if font_fn is not None:
        d = ImageDraw.Draw(img, "RGBA")
        title = str(p.get("title", "AION ARENA 3D"))
        fnt = font_fn(max(12, int(54 * s)))
        tw = d.textlength(title, font=fnt)
        d.rounded_rectangle([(w - tw) / 2 - 26 * s, h * 0.028,
                             (w + tw) / 2 + 26 * s, h * 0.028 + 78 * s],
                            radius=24 * s, fill=(22, 16, 48, 205),
                            outline=(255, 214, 80, 255), width=max(2, int(4 * s)))
        d.text(((w - tw) / 2, h * 0.028 + 10 * s), title, font=fnt,
               fill=(255, 240, 200, 255))
    return postprocess(img, t, p.get("visual_style", DEFAULT_STYLE), orbit)


def _sample_audio(path, seconds):
    sr = 44100
    total = int(seconds * sr)
    audio = np.zeros(total)
    notes = [261.63, 329.63, 392.0, 523.25, 392.0, 329.63]
    beat = 0.4
    for i in range(int(seconds / beat) + 1):
        f = notes[i % len(notes)]
        start = int(i * beat * sr)
        n = min(int(beat * 1.7 * sr), total - start)
        if n <= 0:
            break
        tt = np.arange(n) / sr
        audio[start:start + n] += (np.sin(2 * np.pi * f * tt) * 0.18 +
                                   np.sin(2 * np.pi * f * 2 * tt) * 0.05) * np.exp(-tt * 3)
        audio[start:start + n] += np.sin(2 * np.pi * 65 * tt) * 0.22 * np.exp(-tt * 9)
    # Impatti sincronizzati col ciclo del pugno (ogni 2.4 s).
    t_hit = 0.72
    while t_hit < seconds:
        start = int(t_hit * sr)
        n = min(int(0.22 * sr), total - start)
        tt = np.arange(n) / sr
        audio[start:start + n] += np.sin(2 * np.pi * (150 - 90 * tt) * tt) * 0.4 * np.exp(-tt * 16)
        t_hit += 2.4
    audio = np.clip(audio, -0.92, 0.92)
    stereo = np.stack([audio, np.roll(audio, 240)], 1)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(sr)
        out.writeframes((stereo * 32767).astype("<i2").tobytes())


def render_sample(out_path, duration=12.0, fps=24, width=720, height=1280,
                  title="AION ARENA 3D", font_fn=None):
    """Renderizza la clip campione pseudo-3D e misura i tempi per frame."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    frames = int(round(duration * fps))
    wav = out_path.with_suffix(".wav")
    _sample_audio(wav, duration)
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "%dx%d" % (width, height), "-r", str(fps), "-i", "-",
           "-i", str(wav), "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-crf", "19", "-preset", "veryfast", "-c:a", "aac", "-b:a", "128k",
           "-shortest", "-movflags", "+faststart", str(out_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    p = {"width": width, "height": height, "title": title,
         "visual_style": DEFAULT_STYLE}
    start = time.time()
    try:
        for i in range(frames):
            img = frame_cartoon3d(p, i / fps, font_fn)
            proc.stdin.write(img.tobytes())
        proc.stdin.close()
    except BrokenPipeError:
        pass
    err = proc.stderr.read().decode("utf-8", "replace")
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg: " + err[-500:])
    seconds = time.time() - start
    wav.unlink(missing_ok=True)
    return {"file": str(out_path), "bytes": out_path.stat().st_size,
            "duration": duration, "fps": fps, "frames": frames,
            "width": width, "height": height,
            "render_seconds": round(seconds, 2),
            "seconds_per_frame": round(seconds / max(1, frames), 3),
            "style": style_spec(DEFAULT_STYLE)}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Look 3D cartoon AION (pseudo-3D)")
    ap.add_argument("--out", default="aion-3d-cartoon.mp4")
    ap.add_argument("--duration", type=float, default=12)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--width", type=int, default=720)
    ap.add_argument("--height", type=int, default=1280)
    ap.add_argument("--title", default="AION ARENA 3D")
    ap.add_argument("--style", choices=list(STYLE_PRESETS), default=DEFAULT_STYLE)
    ap.add_argument("--frame", help="scrivi un singolo frame PNG e basta")
    ap.add_argument("--time", type=float, default=1.0)
    ap.add_argument("--info", action="store_true")
    args = ap.parse_args(argv)
    if args.info:
        print(json.dumps({"presets": STYLE_PRESETS, "default": DEFAULT_STYLE},
                         ensure_ascii=False, indent=2))
        return 0
    font_fn = None
    try:
        from PIL import ImageFont
        font_path = Path(__file__).resolve().parent / "fonts" / "Baloo2.ttf"
        font_fn = lambda size: ImageFont.truetype(str(font_path), size)
    except Exception:
        font_fn = None
    if args.frame:
        img = frame_cartoon3d({"width": args.width, "height": args.height,
                               "title": args.title, "visual_style": args.style},
                              args.time, font_fn)
        img.save(args.frame)
        print(json.dumps({"frame": args.frame, "time": args.time}))
        return 0
    result = render_sample(args.out, args.duration, args.fps, args.width,
                           args.height, args.title, font_fn)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
