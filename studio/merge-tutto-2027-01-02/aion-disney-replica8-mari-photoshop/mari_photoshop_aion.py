"""AION replica originale e gratuita dei meccanismi utili di Mari + Photoshop.

Non copia codice, UI o asset proprietari: reimplementa da zero, con numpy/PIL,
i concetti che servono al motore cartoon AION:
- Photoshop: stack di livelli RGBA float32, maschere, blend mode, opacita',
  adjustment layer (curves/levels/hue-sat/color-balance), pennello con
  falloff, selezione con feather, clone stamp, heal patch, smart filter.
- Mari: pittura texture multi-canale (albedo/roughness/bump/metalness),
  tile UDIM, projection painting su UV, triplanar, bleed/padding anti-seam,
  bake curvature/AO da height.
Licenza: codice originale AION, dipendenze numpy (BSD) + Pillow (HPND).
"""
from dataclasses import dataclass, field
import numpy as np
from PIL import Image, ImageFilter

def _clip(a): return np.clip(a, 0.0, 1.0).astype(np.float32)

def blend(base, top, mode):
    if mode == "normal": return top
    if mode == "multiply": return base * top
    if mode == "screen": return 1 - (1 - base) * (1 - top)
    if mode == "overlay":
        return np.where(base < 0.5, 2 * base * top, 1 - 2 * (1 - base) * (1 - top))
    if mode == "softlight":
        return (1 - 2 * top) * base ** 2 + 2 * top * base
    if mode == "add": return _clip(base + top)
    raise ValueError(mode)

def curves_lut(points):
    xs = np.array([p[0] for p in points], np.float32)
    ys = np.array([p[1] for p in points], np.float32)
    return np.interp(np.linspace(0, 1, 4096), xs, ys).astype(np.float32)

def apply_curves(img, points):
    lut = curves_lut(points)
    return lut[(img * 4095).astype(np.int32)]

def apply_levels(img, black=0.0, white=1.0, gamma=1.0):
    return _clip(np.clip((img - black) / max(white - black, 1e-6), 0, 1) ** (1.0 / gamma))

def rgb_to_hsv(a):
    mx, mn = a.max(-1), a.min(-1); d = mx - mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    idx = m & (mx == r); h[idx] = ((g - b)[idx] / d[idx]) % 6
    idx = m & (mx == g); h[idx] = (b - r)[idx] / d[idx] + 2
    idx = m & (mx == b); h[idx] = (r - g)[idx] / d[idx] + 4
    return np.stack([h / 6, np.where(mx > 0, d / np.maximum(mx, 1e-6), 0), mx], -1)

def hsv_to_rgb(a):
    h, s, v = a[..., 0] * 6, a[..., 1], a[..., 2]
    i = np.floor(h).astype(int) % 6; f = h - np.floor(h)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    out = np.zeros_like(a)
    for k, (rr, gg, bb) in enumerate([(v,t,p),(q,v,p),(p,v,t),(p,q,v),(t,p,v),(v,p,q)]):
        m = i == k; out[m] = np.stack([rr, gg, bb], -1)[m]
    return out

def hue_sat(img, dh=0.0, ds=1.0, dv=1.0):
    hsv = rgb_to_hsv(img)
    hsv[..., 0] = (hsv[..., 0] + dh) % 1.0
    hsv[..., 1] = _clip(hsv[..., 1] * ds); hsv[..., 2] = _clip(hsv[..., 2] * dv)
    return hsv_to_rgb(hsv)

def color_balance(img, shadows=(0,0,0), mids=(0,0,0), highs=(0,0,0)):
    lum = img.mean(-1, keepdims=True)
    w_s, w_h = (1 - lum) ** 2, lum ** 2; w_m = 1 - w_s - w_h
    return _clip(img + w_s*np.array(shadows) + w_m*np.array(mids) + w_h*np.array(highs))

def blur(img, radius):
    if radius <= 0: return img
    pil = Image.fromarray((_clip(img) * 255).astype(np.uint8))
    return np.asarray(pil.filter(ImageFilter.GaussianBlur(radius)), np.float32) / 255

def unsharp(img, radius=2.0, amount=0.8):
    return _clip(img + amount * (img - blur(img, radius)))

@dataclass
class Layer:
    name: str
    rgb: np.ndarray = None          # HxWx3 float32 (None = adjustment)
    alpha: np.ndarray = None        # HxW
    mask: np.ndarray = None         # HxW 0..1
    mode: str = "normal"
    opacity: float = 1.0
    adjustment: tuple = None        # ("curves", points) ecc.
    visible: bool = True

class Document:
    """Documento Photoshop-like: stack non distruttivo, flatten on demand."""
    def __init__(self, base_rgb):
        self.h, self.w = base_rgb.shape[:2]
        self.layers = [Layer("Sfondo", _clip(base_rgb), np.ones((self.h, self.w), np.float32))]
    def add(self, layer): self.layers.append(layer); return layer
    def add_adjustment(self, name, kind, params, mask=None, opacity=1.0):
        return self.add(Layer(name, None, None, mask, "normal", opacity, (kind, params)))
    def flatten(self, upto=None):
        out = self.layers[0].rgb.copy()
        for ly in self.layers[1:upto]:
            if not ly.visible: continue
            if ly.adjustment:
                kind, p = ly.adjustment
                adj = {"curves": lambda: apply_curves(out, p),
                       "levels": lambda: apply_levels(out, *p),
                       "hue_sat": lambda: hue_sat(out, *p),
                       "color_balance": lambda: color_balance(out, *p)}[kind]()
                m = np.ones((self.h, self.w), np.float32) if ly.mask is None else ly.mask
                out = _clip(out * (1 - m[..., None] * ly.opacity) + adj * m[..., None] * ly.opacity)
            else:
                a = (ly.alpha if ly.alpha is not None else np.ones((self.h, self.w), np.float32))
                if ly.mask is not None: a = a * ly.mask
                a = (a * ly.opacity)[..., None]
                out = _clip(out * (1 - a) + blend(out, ly.rgb, ly.mode) * a)
        return out

def brush_dab(alpha, cx, cy, radius, hardness=0.6, flow=1.0):
    h, w = alpha.shape; r = int(np.ceil(radius))
    x0, x1 = max(0, int(cx)-r), min(w, int(cx)+r+1)
    y0, y1 = max(0, int(cy)-r), min(h, int(cy)+r+1)
    if x1 <= x0 or y1 <= y0: return alpha
    y, x = np.mgrid[y0:y1, x0:x1]
    d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / max(radius, 1e-6)
    fall = np.clip((1 - d) / max(1 - hardness, 1e-6), 0, 1) ** 1.5
    alpha = alpha.copy()
    alpha[y0:y1, x0:x1] = np.maximum(alpha[y0:y1, x0:x1], (fall * flow).astype(np.float32))
    return alpha

def brush_stroke(alpha, pts, radius, hardness=0.6, flow=1.0, spacing=0.25):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(np.hypot(x1-x0, y1-y0) / max(radius*spacing, 1)))
        for i in range(n + 1):
            alpha = brush_dab(alpha, x0+(x1-x0)*i/n, y0+(y1-y0)*i/n, radius, hardness, flow)
    return alpha

def selection_ellipse(h, w, cx, cy, rx, ry, feather=8):
    y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt(((x-cx)/rx)**2 + ((y-cy)/ry)**2)
    m = np.clip((1 - d) * min(rx, ry) / max(feather, 1) + 0.5, 0, 1)
    return m.astype(np.float32)

def selection_color_range(img, target, tol=0.25, feather=0.15):
    d = np.sqrt(((img - np.array(target, np.float32)) ** 2).mean(-1))
    return np.clip((tol + feather - d) / max(feather, 1e-6), 0, 1).astype(np.float32)

def clone_stamp(img, src, dst, radius, feather=6):
    h, w = img.shape[:2]
    m = selection_ellipse(h, w, dst[0], dst[1], radius, radius, feather)
    shifted = np.roll(np.roll(img, dst[1]-src[1], 0), dst[0]-src[0], 1)
    return _clip(img * (1-m[..., None]) + shifted * m[..., None]), m

def heal_patch(img, cx, cy, radius):
    m = selection_ellipse(img.shape[0], img.shape[1], cx, cy, radius, radius, radius*0.6)
    soft = blur(img, radius * 0.5)
    return _clip(img * (1-m[..., None]*0.85) + soft * m[..., None]*0.85), m

# ---------------- Mari-like: canali, UDIM, proiezione, bleed, bake ----------------
CHANNELS = ("albedo", "roughness", "bump", "metalness")

class MariPaint:
    def __init__(self, tile=256, udims=(1001, 1002)):
        self.tile = tile; self.udims = udims
        self.data = {(u, c): Document(np.full((tile, tile, 3), 0.5, np.float32))
                     for u in udims for c in CHANNELS}
    def paint(self, udim, channel, pts, color, radius=24, hardness=0.5, mode="normal", opacity=1.0):
        doc = self.data[(udim, channel)]
        alpha = brush_stroke(np.zeros((self.tile, self.tile), np.float32), pts, radius, hardness)
        rgb = np.broadcast_to(np.array(color, np.float32), (self.tile, self.tile, 3)).copy()
        doc.add(Layer(f"paint-{channel}-{len(doc.layers)}", rgb, alpha, None, mode, opacity))
        return alpha
    def flatten(self, udim, channel): return self.data[(udim, channel)].flatten()
    def project_paint(self, udim, channel, paint_rgb, uv_u, uv_v, weight):
        """Projection painting: buffer camera -> UV, peso per facing/occlusione."""
        doc = self.data[(udim, channel)]
        rgb = np.zeros((self.tile, self.tile, 3), np.float32)
        alpha = np.zeros((self.tile, self.tile), np.float32)
        iu = np.clip((uv_u * (self.tile-1)).astype(int), 0, self.tile-1)
        iv = np.clip((uv_v * (self.tile-1)).astype(int), 0, self.tile-1)
        np.add.at(rgb, (iv.ravel(), iu.ravel()), (paint_rgb * weight[..., None]).reshape(-1, 3))
        np.add.at(alpha, (iv.ravel(), iu.ravel()), weight.ravel())
        nz = alpha > 1e-6
        rgb[nz] /= alpha[nz][..., None]
        doc.add(Layer("projection", _clip(rgb), np.clip(alpha, 0, 1)))
        return float(nz.mean())
    def bleed(self, udim, channel, mask, px=8):
        """Padding/dilatazione anti-seam: espande i texel validi fuori isola UV."""
        img = self.flatten(udim, channel); m = mask > 0.5
        out, filled = img.copy(), m.copy()
        for _ in range(px):
            acc = np.zeros_like(out); cnt = np.zeros(mask.shape, np.float32)
            for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
                s = np.roll(np.roll(out, dy, 0), dx, 1)
                sm = np.roll(np.roll(filled, dy, 0), dx, 1)
                acc += s * sm[..., None]; cnt += sm
            grow = (~filled) & (cnt > 0)
            out[grow] = acc[grow] / cnt[grow][..., None]; filled |= grow
        return out, float(filled.mean() - m.mean())

def bake_curvature_ao(height):
    """Bake semplificato: curvatura da laplaciano, AO da cavita' locali."""
    lap = (np.roll(height,1,0)+np.roll(height,-1,0)+np.roll(height,1,1)+np.roll(height,-1,1)-4*height)
    curv = _clip(0.5 + lap * 4)
    ao = _clip(1 - np.clip(blur(height, 6) - height, 0, None) * 3)
    return curv, ao

def triplanar(pos, normal, tex_x, tex_y, tex_z, sharp=4.0):
    w = np.abs(normal) ** sharp; w /= w.sum(-1, keepdims=True) + 1e-9
    def sample(tex, uv):
        iu = np.clip((uv[..., 0] % 1) * (tex.shape[1]-1), 0, tex.shape[1]-1).astype(int)
        iv = np.clip((uv[..., 1] % 1) * (tex.shape[0]-1), 0, tex.shape[0]-1).astype(int)
        return tex[iv, iu]
    return (sample(tex_x, pos[..., [1,2]]) * w[..., 0:1] +
            sample(tex_y, pos[..., [0,2]]) * w[..., 1:2] +
            sample(tex_z, pos[..., [0,1]]) * w[..., 2:3])
